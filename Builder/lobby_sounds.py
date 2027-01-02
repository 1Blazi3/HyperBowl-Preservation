"""Build five lobby previews. Yosemite already uses its original sound 164."""
from array import array
import math
import re
import struct

RATE = 44100
# Door, lobby sound ID, mix RMS, layers (sound ID, RMS, delay in seconds).
MIXES = (
    (1, 151, 3100, [(13, 2800, 0), (18, 1250, 0)]),
    (3, 187, 2111, [(178, 1757.5, 0), (21, 790, 0), (41, 1100, 1.3), (46, 895, 6)]),
    (4, 194, 1950, [(124, 1950, 0)]),
    (5, 196, 2700, [(64, 2000, 0), (67, 1050, 0)]),
    (6, 197, 3300, [(181, 2300, 0), (71, 1200, 3.25), (158, 1250, 9),
                    (180, 950, 6.5), (188, 950, 13)]),
)


def preview(records, target, layers):
    # Keep the full ambience cycle, including late traffic and water cues.
    bed = records[layers[0][0]]
    frames = RATE * 10
    if layers[0][0] != 13:
        frames = (len(bed) - 26) * RATE // struct.unpack_from('<I', bed, 16)[0]
    mix = array('f', [0]) * (2 * frames)
    for source, level, start in layers:
        record = records[source]
        fmt, channels, rate, _, _, bits = struct.unpack_from('<HHIIHH', record, 8)
        if fmt != 1 or bits != 16 or channels not in (1, 2) or rate not in (22050, 44099, RATE):
            raise ValueError(f'Unexpected PCM format for sound {source}')
        pcm = array('h', record[26:])
        repeat = 2 if rate == 22050 else 1
        length = len(pcm) // channels * repeat
        gain = level / math.sqrt(sum(v*v for v in pcm) / len(pcm))
        # Crossfade repeating ambience. Play short foreground effects once.
        offset = round(start * RATE)
        if level <= 0 or not 0 <= offset < frames:
            raise ValueError(f'Inactive lobby sound {source}')
        fade = min(RATE // 5, length // 8)
        # Preserve the starts of the Arcade traffic and trickling water.
        attack = RATE // 500 if source in (124, 181) else fade
        while offset < frames:
            count = min(length, frames - offset)
            for i in range(count):
                scale = gain * min(1, i / attack, (length-1-i) / fade)
                if source == 181:
                    # Lift the bus in the opening traffic, easing back over one second.
                    scale *= 1 + 0.18 * min(1, max(0, 8 - i / RATE))
                j = i // repeat * channels
                k = (offset + i) * 2
                mix[k] += pcm[j] * scale
                mix[k+1] += pcm[j+channels-1] * scale
            if source != 21:
                break
            offset += length - fade
    if layers[0][0] == 124:
        # Rome's trickle is embedded in the ambience. Lift the upper
        # frequencies gently before matching the overall loop level.
        alpha = 1 - math.exp(-2 * math.pi * 1800 / RATE)
        for channel in range(2):
            low = 0.0
            for i in range(channel, len(mix), 2):
                low += alpha * (mix[i] - low)
                mix[i] += 0.58 * (mix[i] - low)
    # Smooth the loop boundary and limit transient peaks without clipping.
    for i in range(RATE // 10):
        if layers[0][0] not in (124, 181):
            mix[i] *= i / (RATE // 10)
        mix[-1-i] *= i / (RATE // 10)
    gain = target / math.sqrt(sum(v*v for v in mix) / len(mix))
    pcm = array('h', (round(31000 * math.tanh(v * gain / 31000)) for v in mix))
    size = len(pcm) * 2
    return struct.pack('<IIHHIIHHH', size+22, size, 1, 2, RATE, RATE*4, 4, 16, 0) + pcm.tobytes()


def apply(data):
    bank = data / 'common.dat'
    script = data / 'v5-commonscenes.enc'
    invert = bytes(reversed(range(256)))
    scene = script.read_bytes().translate(invert)
    raw = bank.read_bytes()
    records = {}
    pos = 0
    for match in re.finditer(rb'(?im)^[ \t]*sound[ \t]+(\d+)[ \t]+[^\r\n]+', scene):
        total, size = struct.unpack_from('<II', raw, pos)
        if total != size + 22 or pos + 26 + size > len(raw) or int(match[1]) in records:
            raise ValueError('Sound bank and declarations disagree')
        records[int(match[1])] = raw[pos:pos+26+size]
        pos += 26 + size
        insertion = match.end()
    declarations = b''
    clips = []
    for door, index, target, layers in MIXES:
        if index in records:
            raise ValueError(f'Lobby sound ID {index} already in use')
        declarations += f'\r\nsound   {index}   lobby{door}.wav'.encode()
        clips.append(preview(records, target, layers))
    scene = scene[:insertion] + declarations + scene[insertion:]
    for door, index, _, _ in MIXES:
        pattern = rb'(?im)^(door\s+%d\s+\S+\s+\S+\s+)\d+\b' % door
        scene, count = re.subn(pattern, lambda m: m[1] + str(index).encode(), scene)
        if count != 1:
            raise ValueError(f'Expected one lobby door {door}')
    bank.write_bytes(raw[:pos] + b''.join(clips) + raw[pos:])
    script.write_bytes(scene.translate(invert))
