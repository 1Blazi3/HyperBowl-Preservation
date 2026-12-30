"""Apply the verified Plus changes and link the settings extension."""
import hashlib
from link_settings import link

def verify(data,digest,name):
    if hashlib.sha256(data).hexdigest()!=digest:
        raise SystemExit('Wrong file version or failed verification for '+str(name))
    return data

def patch_image(plus,record,stage_count):
    source=plus/'Hyperbowl.exe'
    image=bytearray(verify(source.read_bytes(),record['stock'],source))

    # The historical stages are verified in order. The archive-size operand
    # comes from the recorded expanded common.dat, verified before copying.
    for i,stage in enumerate(record['stages'][:stage_count],1):
        for offset,old,new in stage['edits']:
            pos=int(offset,16)
            if image[pos]!=old:raise SystemExit('Unexpected byte at '+offset)
            image[pos]=new
        verify(image,stage['result'],stage['label'])

    return link(image,live_hud=True,loading_layout=True,window_mode=True,texture_clamp=True)
