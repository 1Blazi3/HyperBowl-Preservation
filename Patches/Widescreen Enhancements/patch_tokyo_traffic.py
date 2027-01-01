r"""Extend 34 Tokyo traffic routes while keeping the original city traffic density.

  py patch_tokyo_traffic.py "C:\path\to\Data"           (apply 2x by default)
  py patch_tokyo_traffic.py "C:\path\to\Data" 3         (apply 3x)
  py patch_tokyo_traffic.py "C:\path\to\Data" original  (restore original traffic)

The patch updates v5-tokyoscene6.enc and reuses the existing vehicle models.
  2x creates 68 animation files, hbt01a.gaf through hbt34b.gaf.
  3x creates 102 animation files, hb301a.gaf through hb334c.gaf.

Restoring removes the generated animations and restores the original traffic section.
The original animations and level6.dat stay untouched.
"""
import argparse
import base64
import hashlib
import math
from pathlib import Path
import re
import tempfile
import zlib

FLIP = bytes(range(255, -1, -1))
NUMBER = re.compile(r'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?')
ROOT = re.compile(r'(matrix\[\] <)([^>]+)(>\s*rst\[\] <)([^>]+)(>)')
RETURN_Y = -3.0  # Keep roofs below the street and close to its underside.
MODES = ('original', '2', '3')


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def position(frame):
    return tuple(map(float, NUMBER.findall(ROOT.search(frame)[2])[12:15]))


def move(frame, xyz):
    # The first transform is the car. Leave all child transforms alone.
    def replace(m):
        def edit(field, start):
            hits = list(NUMBER.finditer(field))
            for i in reversed(range(3)):
                hit = hits[start+i]
                field = field[:hit.start()] + f'{xyz[i]:.7f}' + field[hit.end():]
            return field
        return m[1] + edit(m[2], 12) + m[3] + edit(m[4], 6) + m[5]
    return ROOT.sub(replace, frame, count=1)


def extend(raw, phase, factor):
    head, *frames = re.split(r'(?=\(frame-number \d+;)', raw.decode('ascii'))
    cut = frames[-1].rindex('>)>)') + 4
    tail, frames[-1] = frames[-1][cut:], frames[-1][:cut]
    frames = [f.rstrip() for f in frames]
    pos = list(map(position, frames))
    jumps = [i for i, v in enumerate(pos) if math.dist(v, pos[i-1]) > 10]
    short = len(frames) == 30
    require((len(frames), len(jumps)) in ((30, 2), (210, 1)), 'Unexpected route')
    # The Plus controller uses duration / (frame count - 1). Short
    # tracks have two passes in 29 intervals. Keep their actual indices,
    # including the alternating 15/14 spacing. Long tracks have 209.
    if short:
        # At 3x each car takes every third crossing. Two crossings per
        # car over 87 intervals keep the alternating spacing exact.
        size = 29 if factor == 2 else 87
        flat = [i for i, v in enumerate(pos) if abs(v[0]) <= 15]
        if factor == 3:
            anchors = []
            for event in (phase, phase+3):
                start = flat[4*(event % 2)]
                anchors.append((start+29*(event//2), frames[start:start+4]))
            return short_three(head, tail, anchors)
        indices = flat[4*phase:4*phase+4]
        require(len(indices)==4 and indices[-1]-indices[0]==3, 'Unexpected crossing')
        anchor = indices[0]
    else:
        size = 209 * factor
        start = jumps[0]
        indices = [(start+i) % 209 for i in range(209)]
        anchor = start + phase * 209
    core = [frames[i] for i in indices]
    route = pad(core, size)
    offset = (size-len(core)) // 2 - anchor
    return encode(head, tail, [route[(i+offset) % size] for i in range(size)])


def short_three(head, tail, anchors):
    ordered = [None] * 87
    for i, (anchor, core) in enumerate(anchors):
        # Divide each gap at its midpoint, with one buried frame on
        # each side of the handover between the two passes.
        gap = (anchors[1-i][0] - anchor) % 87
        before = (87-gap-4) // 2
        after = gap-4-(gap-4)//2
        for j, frame in enumerate(pad(core, before+4+after, before)):
            ordered[(anchor-before+j) % 87] = frame
    return encode(head, tail, ordered)


def pad(core, size, before=None):
    if before is None:
        before = (size-len(core)) // 2
    after = size-len(core)-before

    def extra(end, adjacent, count):
        a, b = position(end), position(adjacent)
        # The distant end of each bridge runs along Z. Continue its grade.
        bridge = abs(a[2]-b[2]) > abs(a[0]-b[0])
        delta = (0, a[1]-b[1], a[2]-b[2]) if bridge else (a[0]-b[0], 0, 0)
        return [move(end, [x+k*d for x, d in zip(a, delta)]) for k in range(1, count+1)]

    route = extra(core[0], core[1], before)[::-1] + core + extra(core[-1], core[-2], after)
    # Hide both ends of the reset. The interpolated segment connecting
    # opposite sides of the map must never sweep across the road surface.
    for j in (0, -1):
        x, _, z = position(route[j])
        route[j] = move(route[j], (x, RETURN_Y, z))
    if position(core[0])[2] * position(core[-1])[2] < 0:
        # Bridge routes turn at the shore. Sink at the distant city end,
        # cross beneath the street, then follow the bridge centreline.
        # Using the existing keys keeps both directions in phase.
        city, inner = (0, 1) if position(route[0])[2] < 0 else (-1, -2)
        x, _, z = position(route[inner])
        route[inner] = move(route[inner], (x, RETURN_Y, z))
        route[city] = move(route[city], (0, RETURN_Y, z))
        far = -1 if city == 0 else 0
        route[far] = move(route[far], (0, RETURN_Y, position(route[far])[2]))
    return route


def encode(head, tail, ordered):
    size = len(ordered)
    ordered.append(ordered[0])
    head = re.sub(r'number-of-frames \d+;', f'number-of-frames {size+1};', head)
    body = '\n     '.join(re.sub(r'^\(frame-number \d+;', f'(frame-number {i};', f)
                            for i, f in enumerate(ordered))
    return (head + body + tail).encode('ascii')


def build(mode, data):
    files = {}
    block = ORIGINAL
    if mode == 'original':
        return block, files
    factor = int(mode)
    for n in range(1, 35):
        name = f'Tokyo_Car_{n}'
        source = str(550+n)
        clones = [str(700+n), str(800+n)][:factor-1]
        rows = [l for l in ORIGINAL.splitlines(True) if name in l.split()]
        anim = next(l for l in ORIGINAL.splitlines(True)
                    if l.startswith('anim_load') and l.split()[2] == source)
        _, stem, _, _, duration, _, _ = anim.split()
        raw = (data / (stem+'.gaf')).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == HASHES[stem], 'Unexpected original '+stem+'.gaf')
        short = raw.count(b'(frame-number ') == 30
        time = int(duration) * (1 if short and factor == 2 else factor)
        pair = ''.join(f'clone {source} {model}\n' for model in clones)
        # Separate filenames let 2x and 3x switch without overwriting active animations.
        prefix = 'hbt' if factor == 2 else 'hb3'
        for phase, model in enumerate([source]+clones):
            new = f'{prefix}{n:02d}{"abc"[phase]}'
            files[data / (new+'.gaf')] = extend(raw, phase, factor)
            pair += f'anim_load {new} {model} -1 {time} none -1\n'
        block = block.replace(anim, pair)
        copied = ''
        for index, model in enumerate(clones):
            car = f'Tokyo_Car_{40+n+34*index}'
            for row in sorted(rows, key=lambda l: not l.startswith('object')):
                copied += ' '.join(row.split()).replace(name, car).replace(source, model)+'\n'
        block = block.replace(rows[-1], rows[-1]+copied)
    if factor == 3:
        block = ''.join(' '.join(line.split())+'\n' for line in block.splitlines())
    return block, files


def atomic(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(content)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)



def install(scene,raw,text,active,wanted):
    encoded = text.encode('latin1').translate(FLIP)
    require(len(encoded)<65536,'Tokyo scene too large')
    writes = []
    for path,content in active.items():
        require(not path.exists() or path.read_bytes()==content,'Modified generated file: '+path.name)
    for path,content in wanted.items():
        require(not path.exists() or path in active,'File conflict: '+path.name)
        writes.append((path,active.get(path) if path.exists() else None,content))
    writes.append((scene,raw,encoded))
    writes.extend((p,active[p],None) for p in active.keys()-wanted.keys() if p.exists())
    done = []
    def write(path,value):
        if value is None:
            path.unlink(missing_ok=True)
        else:
            atomic(path,value)
    try:
        for path,old,new in writes:
            require((path.read_bytes() if path.exists() else None)==old,'Tokyo changed during patching')
            if old!=new:
                write(path,new)
                done.append((path,old))
    except (OSError,SystemExit):
        for path,old in reversed(done):
            write(path,old)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('data', type=Path)
    parser.add_argument('mode', choices=MODES+('1',), nargs='?', default='2')
    args = parser.parse_args()
    data = args.data
    target = args.mode if args.mode in MODES else 'original'
    scene = data / 'v5-tokyoscene6.enc'
    raw = scene.read_bytes()
    text = raw.translate(FLIP).decode('latin1')
    # Match only the traffic section, leaving unrelated scene edits intact.
    for current in MODES:
        if current == '3' and 'hb301a' not in text:
            continue
        if current == '2' and 'hbt01a' not in text:
            continue
        current_block, current_files = build(current, data)
        if text.count(current_block) == 1:
            break
    else:
        raise SystemExit('Unrecognised Tokyo traffic section. Nothing changed.')
    outside = text.replace(current_block, '')
    require(not re.search(r'(?im)^(?:load|clone|object|anim_load)\s+.*\b(?:[78](?:0[1-9]|[12]\d|3[0-4])|Tokyo_Car_(?:4[1-9]|[5-9]\d|10[0-8]))\b', outside),
            'Additional vehicle IDs already in use.')
    dat = (data/'level6.dat').read_bytes()
    if target != 'original':
        require(len(dat)==12000000 and all(dat.count(l.split()[1].encode()+b'\0')==1
                for l in ORIGINAL.splitlines() if l.startswith('load ')), 'Unexpected or duplicated models.')
    new, wanted = build(target, data)
    text = text.replace(current_block,new)
    install(scene,raw,text,current_files,wanted)
    print(f'{current} -> {target}, {34 if wanted else 0} extended routes')


# Original ENC traffic section and checksums of the untouched input animations.
ORIGINAL = zlib.decompress(base64.b64decode(
    b'eJzd3E1zmzoUBuC9fwXLpDPJmA9JeLrM4i7vXdw9g22SkNiQYjtN+us7WHEjDhI5liypwMpuJF5k5ymBd+xNna+Dj+0529fP'
    b'73W2ypts2ZTrhyIrsvj0U0LC08MgCG7EJ+LjdqvqqpCPnM/yqtxmG556Cjz+Wy+xGyjs5yaaiyk34aystvW+rKv26f/HXd7l'
    b'TQYPq93orF4+Fas9fzY09u6ffFv8KwwWjonOw9MhCcsT9jEXEsWd/hkSS8e2I9Jo9vL4vitXuy8PEey8nU3mkoe9wwuC26Tz'
    b's1uw8/nsezC0Xe1WRVVc88fL//Lq42FZrYu36yC4eq03h21xHVxV9brINvUqb9+f6+DqoRaeBcFVfdgXTdbk6/Kwu253UAlP'
    b'Z8eYLN8uy6LaZ7v6UK2VL4C4BHZ6chtLfiXVr2o87+981uTVut7W9/eyyXT2/ZvRFhx3wHca3OXN7AOH1OPq02N3IyRyobPN'
    b'70YNuhStgZeus48hcJEDcOL/H0PHSRU0I1cqv/QgHEIoOhAoqC1E51noTXRrYam2ELuw0OZ3o3QtxFgLsV8LMcZCPA0Lsa6F'
    b'2IeFXG0hcWGhze9G6VrovusDFhK/FhKMhWQaFhJdC4klCzfLw27QQyH5++K4EULcXMVEIErXQ2cfQx6OA+k88uSBYDyQv9VD'
    b'mHbjvjZBdE18THR93aD0QN1cN7Qe6AU8UKwH6vf8QDEe6HQ8UF0P1Nc5Yqk2wdxcP0QgStdEZx9DJpjfcwTDmGDTMcF0TTA/'
    b'1xBKD6mba4gIROl66OxjyEPq9xyRYjyk0/GQ6npIfXgopHfcj783CzfXECGI0vXQ2ceQh4VfDwuMh8Xf6yE908NC18PCzzWE'
    b'ygOdu7mGCEGUrodwjvPAw/x56B2nygQYOGYTYCkyFGoXwmTXXYTShpPWvM3vRmnbCJE2Qs82QqyNcDo2QhMbn5PdX2vnah9O'
    b'eus2vxul7SNC+oj8Xmv3jlPpI5qOj8jER3Q5H2a42mO8NNBVU+92wb7J7+/LVZfraRPZ/pK8LYRevFbv5B5/8AvmaDuNkU5j'
    b'z07jQafDo0eNNTbBGls8mQ1YEY28S14NQu3W7e8wQptHguSReOaRYE9jyXRkJCYyEteXQG+StRNqt2Z/gxGig/AcBwTpgHi+'
    b'3CFYB2Q6DoiJA+LawU/J2gm1W6//hBHaDijSgedavXecSgd0Og6oiQPq2sGrZO2E2q3UX2GEtgOGdMA8O2BYB2w6DpiJA+ba'
    b'wUGydkLtVukHGKHtIEU68Fyh945T6SCdjoPUxEHq2oH4C3baCLVboe9hhLaDBdKB5+q8d5xKB4vpOFiYOFj4qEOEm3p/NsLs'
    b'1uc7GKFrgd9f+toCD/N3z6h3nMqP7U2nNgdLOc+CMNnROaGRrJ2IH0qx4KCBEdoOkBU5D/P40VVsRQ4GjtqBSUUuTHbk4Idk'
    b'7YTZrcR/wAhtB8gqnId5dICtwsHAUTswqcKFyY4cvEjWTpjdj3G/wAhtB8iqmYd5dDBcNSsHjtqBScssTHbkoJasnTC7nXIN'
    b'I7QdIDtlHmbRAaGDDLCVMhg4agYmlbIw2RGDz7ftcyPMbqVcwQhtBshKmYd5PB1gK2UwcNQOTCplYbLDW0ZbyfoJs1srb2GE'
    b'tgVkrczDPN4ywtbKYOCoLZjUysJkR+eEjWTthNmtlTcwQtsBslbmYR7PCdhaGQwctQOTWlmY7MjBs2TthNmtlZ9hhLYDZK3M'
    b'wzw6wNbKYOCoHZjUysJkRw6eJGsnzG6t/AQjtB0ga2Ue5tEBtlYGA0ftwKRWFiY7clBK1k46X81weQcljNB10H1x1Q54mMdv'
    b'vsRWymDgmB2ApZznQBjtyMGjZO0ktVspP8II3Y/jxMhKmYd5dICtlMHAUTswqZSFyQ7vGT1I1k9Su7XyA4zQtoCslXmYv3tG'
    b'veNUWphOrQyWcqYFi7VywD+0uds3RbEP5CpO398vbiS1WzLfwwhtFciSmYd5PENgS2YwcNQqTEpmYbKjv5TERZw2ktotmQsY'
    b'oe0AWTLzMI8OsC0zGDhqByYtszCZzn4D3S2wvg=='
)).decode('latin1')
HASHES = {
    'k_tokyo_anim_bridge_e_3': 'b34c146b28c513a62ca2f5262b23d4ac8e535d186a89b3a6d6525e852f24c20a',
    'k_tokyo_anim_bridge_c_3': '4b55442328667592f309a8dd4cc23854f5d35a3e179bf8d525ac6516f8f42d96',
    'k_tokyo_anim_bridge_b_3': 'eb7e32f01690eac88acb4f35526cca10ef64152abcad3950d52121da69f282a6',
    'k_tokyo_anim_bridge_a_3': '1748c7aa088f45db6af7105f6a87899cd1502fb94181086699eb6eab9c03c6d8',
    'k_tokyo_anim_bridge_e_2': '29ca3ce4d36f19286d243c98aa2c1eeadde65265e37589e68aa6fa44b6c83851',
    'k_tokyo_anim_bridge_c_2': 'ea26e84c712569f41b0f8d37a4a5ea2b1c65c00d27432d27441cc48fd5290e88',
    'k_tokyo_anim_bridge_b_2': '640dc9b90fef5937812e7a546ad919ea52001731eef5cbcbe046540edc24ccca',
    'k_tokyo_anim_bridge_a_2': '792ce902f155f12d8791296d989fca5b361d9a179f78e5ec55f0874d89d85a8b',
    'k_tokyo_anim_bridge_e_1': 'fdf97cee77dfd01dc29c80fd69d7eef0afa72ea5a30cf8c1093ab27d44274e4e',
    'k_tokyo_anim_bridge_c_1': '84461a7c819be00c7a93ae21b7cd117bfad79de1464e9faf222fde0102458a29',
    'k_tokyo_anim_bridge_b_1': '382e43d8b1707b711567c9eb2f825ed02e34bc5777f8678752fd4ee4604b7d92',
    'k_tokyo_anim_bridge_a_1': '73646deee2e2201e22eaefd84d8ba812b04aa873994ac18a426571af375097be',
    'k_tokyo_anim_z': '795f50fa9f8129578f9f472e7bff83594489ab5a903acba45d48529f87f22602',
    'k_tokyo_anim_y': '4a4ec142cac2d9b8de35f564ac2eb8bddd3daa14954f10061fef5afe0c45e434',
    'k_tokyo_anim_x': '394e21023044975856648cf40607504c81b5e5b411cc2c42ae252353bd80649a',
    'k_tokyo_anim_w': '23c026338ba2e8aa7a711734f87aacfd606c0dc620df8e4e9b973cf6921386a6',
    'k_tokyo_anim_v': '54444ea29bb78ca91ef65d5a6f6f2ab11820c54b0fd08c14048396d68b729084',
    'k_tokyo_anim_u': '3d0ba78e23b21b9c080d57258a3c8e707018c104cb7b64b278cf310f960afe5b',
    'k_tokyo_anim_t': 'dbcbfa91daa7a1502e4c672bdbba93cfa65f6e883b045bcdc163ba6a435708c1',
    'k_tokyo_anim_s': '4977a0c6a47c9160cb40293a0fe6d0b1eb2110c819d81cede96efb40934f38c1',
    'k_tokyo_anim_r': '28c181d700381764051cda54794c7b216ffc2da90d1ea851f3548fa96aaec394',
    'k_tokyo_anim_q': 'bff1ef1d313094b49767be54af7437644940b8597beae56f1b28a4f7e301ab04',
    'k_tokyo_anim_p': '4ea1bd6ffe1b3ef1f518fb5ff23cd677dee0af8054db66f19c384ce6315c43df',
    'k_tokyo_anim_o': '50665f73ad2a44fa015e40483d684237233bc6ef19690cef82e2ea3dcd6493a1',
    'k_tokyo_anim_n': '23495ee04233638ae2148acae8a49e56e4de57f7f87104b7f4b3be296e9c57b6',
    'k_tokyo_anim_m': 'ed6b05f3f5411210ffd408dc7af84e6107656b997f156783eca28543d24602da',
    'k_tokyo_anim_l': '7715439f2d0dcf6c12977b961ade03350e041044e51aa208ef4e544edb7eab99',
    'k_tokyo_anim_k': '7adcbc134beaf2cece3a917f937a69e7014a962667e324459bdd4100a3c6657e',
    'k_tokyo_anim_j': 'b1a57a498ef7fd1330a28d2046ae6b93e7f709d1e378d6f234db32100b182434',
    'k_tokyo_anim_i': '73ec114ed7e285d9c0a73ded3482fd3b3c8405aaf26a7f47519d4ce508dcfd50',
    'k_tokyo_anim_h': '39e801db6f0ea2bc3583e9ad29a255f20911622c7737e6daafae6401f56c124d',
    'k_tokyo_anim_g': '2d86a849efbb5f05ada4ad1ced6ccd9f4e8416eebe6db2792e1f006a32337be5',
    'k_tokyo_anim_f': '4ed610e1bf7edf8a99578a354b31ca7b7d11ea01f6f95cc8cb54c533bd2baac3',
    'k_tokyo_anim_e': '810290ffc0ed0a1c8b09b5817a62d4d20a8a0a87e256b55ff53cb229edfe57c7',
}

if __name__ == '__main__':
    main()
