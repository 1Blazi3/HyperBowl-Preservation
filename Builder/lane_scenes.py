"""Route converted scenes and preserve their source camera and physics data."""
import re

from sounds import invert


def high_seas_scene(encoded):
    # Change just scene-slot operands and the fly-through camera number.
    # Object physics, placement and the animation ID stay Arcade-authored.
    fields = {name: 1 for name in b'declare_scene keep_light scene_physics roll_material auto_stop snd_event parameter snd_grp_event scene_ambient_sound'.split()}
    fields.update({b'load': 3, b'load_light': 2, b'object': 9, b'physics': 2,
                   b'placement': 2, b'anim_load': 3})
    result = bytearray()
    mapped = 0
    for line in invert(encoded).splitlines(keepends=True):
        tokens = list(re.finditer(rb'\S+', line))
        if tokens and (command := tokens[0].group()) in fields:
            if command == b'anim_load':
                camera = tokens[6]
                assert camera.group() == b'253'
                line = line[:camera.start()] + b'251' + line[camera.end():]
            slot = tokens[fields[command]]
            if slot.group() == b'3':
                line = line[:slot.start()] + b'1' + line[slot.end():]
                mapped += 1
            else:
                assert command == b'load' and slot.group() == b'-1'
        result.extend(line)
    assert mapped == 221
    return invert(result)


def plus_flythrough(data, frames):
    # Keep every camera frame. The named ball track is redundant in Plus
    # and prevents playback, so redirect it to the tested unused target.
    ball, unused = b'name "real_ball"', b'name "kill"'
    assert data.count(ball) == frames and data.count(b'camera (') == frames
    assert unused not in data
    return data.replace(ball, unused)


def yosemite_scene(image, arcade_data, common_scene):
    """Map Yosemite scene operands from Arcade lane 5 to Plus door 2."""
    fields = {key:1 for key in b'declare_scene keep_light scene_physics static_octree parameter auto_stop roll_material snd_event snd_grp_event scene_ambient_sound'.split()}
    fields.update({b'load':3,b'anim_load':3,b'anim_start_delay':2,b'load_light':2,
                   b'physics':2,b'placement':2,b'object':9})
    common=invert(common_scene)
    sounds=set(re.findall(rb'(?im)^\s*sound\s+(\d+)\s',common))
    ids=set()
    out=bytearray()
    count=0
    binary=image.lower()
    for line in invert((arcade_data/'v5-forestscene3.enc').read_bytes()).splitlines(True):
        words=line.split()
        if words and not words[0].startswith((b';',b'\xff')):
            cmd=words[0]
            assert cmd in binary,cmd
            if cmd==b'anim_load':
                assert words[6]==b'255'
                line=line.replace(b'255',b'252',1)
            if cmd in fields:
                i=fields[cmd]
                assert words[i]==b'5',words
                token=list(re.finditer(rb'\S+',line))[i]
                line=line[:token.start()]+b'2'+line[token.end():]
                count+=1
            else:
                assert cmd in (b'message',b'material_event_index',b'animate_uvs')
            if cmd in (b'snd_event',b'snd_grp_event'):
                ids.update(words[words.index(b'[')+1:words.index(b']')])
            if cmd==b'roll_material' or (cmd==b'parameter' and b'_sound_' in words[2]):
                ids.add(words[-1])
            if cmd==b'scene_ambient_sound':
                ids.add(words[3])
        out.extend(line)
    assert ids<=sounds,ids-sounds
    print(count,'lane fields,',len(ids),'sound IDs present')
    return invert(out)

def san_francisco_scene(arcade_data, common_scene):
    """Map the San Francisco scene to door 5 and omit unavailable cable car 10."""
    fields={key:1 for key in b'declare_scene keep_light object_is_not_solid flipper_parameters flipper_sound scene_physics static_octree parameter auto_stop snd_event snd_grp_event flip_event force_event roll_material scene_ambient_sound'.split()}
    fields.update({k:2 for k in b'load_light inmotion physics placement'.split()})
    fields.update({b'load':3,b'anim_load':3,b'object':9})
    common=invert(common_scene)
    sounds=set(re.findall(rb'(?im)^\s*sound\s+(\d+)\s',common))
    assert re.search(rb'(?im)^door\s+5\s+\S+\s+sanfrancisco_2099',common)
    ids=set()
    out=bytearray()
    removed=[]
    changed=0
    for line in invert((arcade_data/'v5-sanfranciscoscene5.enc').read_bytes()).splitlines(True):
        words=line.split(b';',1)[0].split()
        if not words or words[0]==b'\xff':
            out.extend(line)
            continue
        cmd=words[0]
        if {b'460',b'cable_10',b'Cable_Car_10'}.intersection(words):
            removed.append(cmd)
            continue
        if cmd in fields:
            index=fields[cmd]
            if words[index]==b'4':
                token=list(re.finditer(rb'\S+',line))[index]
                line=line[:token.start()]+b'5'+line[token.end():]
                changed+=1
            else:
                assert cmd in (b'load',b'anim_load') and words[index]==b'-1'
        else:
            assert cmd in b'message clone octree flipper_octree collision_flags material_event_index animate_uvs'.split(),words
        if cmd==b'anim_load' and words[1]==b's_f_start':
            assert words[6]==b'254'
            line=line.replace(b'254',b'255',1)
        if cmd in (b'snd_event',b'snd_grp_event'):
            ids.update(words[words.index(b'[')+1:words.index(b']')])
        if cmd in (b'roll_material',b'flipper_sound') or (cmd==b'parameter' and b'_sound_' in words[2]):
            ids.add(words[-1])
        if cmd==b'scene_ambient_sound':
            ids.add(words[3])
        out.extend(line)
    assert removed==b'clone anim_load object inmotion physics scene_ambient_sound'.split()
    assert ids<=sounds,ids-sounds
    print('Scene fields',changed,'sound IDs',len(ids))
    return invert(out)
