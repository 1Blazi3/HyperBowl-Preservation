"""Decode Arcade DAT audio and merge missing sounds into the Plus archive."""
import re
import struct
from geometry import lzss

def invert(data):
    """ENC scene files use a bytewise inversion."""
    return bytes(value ^ 255 for value in data)


def mu_law_sample(encoded):
    """Expand a G.711 mu-law sample to little-endian signed PCM."""
    code=encoded^255
    magnitude=(((code&15)*8+132)<<(code>>4&7))-132
    return struct.pack('<h',-magnitude if code&128 else magnitude)


MU_LAW=tuple(mu_law_sample(i) for i in range(256))


def extract_arcade_sounds(archive):
    """Read the DAT sound section and return decoded Plus-format records."""
    position=0
    sounds=[]
    while position+34<=len(archive):
        header_size, packed_size, pcm_size, repeated_size=struct.unpack_from('<4I',archive,position)
        if header_size!=26:
            break
        end=position+34+packed_size
        if packed_size<1 or packed_size!=repeated_size or end>len(archive):
            raise ValueError('Invalid Arcade sound record size')
        wave_format=archive[position+16:position+34]
        mode=archive[position+34]
        payload=archive[position+35:end]
        bits=struct.unpack_from('<H',wave_format,14)[0]
        # The encoding byte describes whether the PCM was companded to
        # mu-law, compressed with LZSS, or stored without either transform.
        if mode==0 and bits==16:
            pcm=payload
        elif mode in (1,2) and bits==16 and pcm_size%2==0:
            samples=lzss(payload,pcm_size//2) if mode==2 else payload
            if len(samples)!=pcm_size//2:
                raise ValueError('Invalid Arcade mu-law sample count')
            pcm=b''.join(MU_LAW[sample] for sample in samples)
        elif mode==3 and bits==8:
            pcm=lzss(payload,pcm_size)
        else:
            raise ValueError(f'Unknown Arcade sound encoding {mode} at byte {position}')
        if len(pcm)!=pcm_size:
            raise ValueError('Invalid Arcade decoded sound size')
        sounds.append(struct.pack('<II',pcm_size+22,pcm_size)+wave_format+pcm)
        position=end
    return sounds


def merge_sounds(arcade_archive, arcade_scene, plus_archive, plus_scene):
    # Keep Plus recordings for IDs already present. Import the remaining IDs
    # in Arcade script order and retain the Plus shared scene data verbatim.
    plus_records = []
    end = 0
    while end + 26 < len(plus_archive):
        total, size = struct.unpack_from('<II', plus_archive, end)
        if total != size + 22:
            break
        plus_records.append(plus_archive[end:end + 26 + size])
        end += 26 + size
    sound_line = re.compile(rb'\s*sound\s+(\d+)\s+\S+\.wav', re.I)

    def indexed(script, records):
        lines = invert(script).split(b'\n')
        indices = [(int(match[1]), i) for i, line in enumerate(lines)
                   if (match := sound_line.match(line))]
        assert len(indices) == len(records)
        entries = {sound_id: (record, lines[i]) for (sound_id, i), record in zip(indices, records)}
        assert len(entries) == len(records)
        return lines, {i for _, i in indices}, entries

    arc_records = extract_arcade_sounds(arcade_archive)
    _, _, arcade = indexed(arcade_scene, arc_records)
    plus_lines, replace_at, plus = indexed(plus_scene, plus_records)
    entries = {**arcade, **plus}
    assert len(entries) - len(plus) == 70
    archive = b''.join(record for record, _ in entries.values()) + plus_archive[end:]
    scene = []
    first = min(replace_at)
    for i, line in enumerate(plus_lines):
        if i == first:
            scene.extend(decl.rstrip(b'\r') + b'\r' for _, decl in entries.values())
        if i not in replace_at:
            scene.append(line)
    return archive, invert(b'\n'.join(scene))
