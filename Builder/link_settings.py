"""Link the x86 pause-menu extension into a generated game copy."""
import struct
def link(data,live_hud=False,loading_layout=False,window_mode=False,texture_clamp=False):
    b=bytearray(data)
    def pair(p):return struct.unpack_from('<II',b,p)
    def put(p,*v):struct.pack_into('<'+'I'*len(v),b,p,*v)
    def u(v):return struct.pack('<I',v)
    def write(p,s):b[p:p+len(s)]=s
    def branch(p,q,op=b'\xe9'):return op+struct.pack('<i',q-p-len(op)-4)
    hx=bytes.fromhex
    if pair(0x190)!=(0xc4848,180) or pair(0x260)!=(678792,0xc6000) or any(b[0xa8a00:0xa9000]):
        raise ValueError('Unexpected game image')
    # Existing import descriptors plus a new descriptor. Extend the existing
    # import address table backwards by two contiguous 32-bit slots.
    table=0xa8a00
    write(table,b[0xc4848:0xc4848+160])
    put(table+160,table+200,0,0,table+208,0xa8ff8)
    put(table+200,table+232,0)
    write(table+208,b'BowlSettings.dll\0')
    write(table+232,b'\0\0PauseSettings\0')
    put(0x190,table,200)
    if pair(0x1e8)!=(0xa9000,0x2e0):raise ValueError('Unexpected IAT')
    put(0xa8ff8,table+232,0)
    put(0x1e8,0xa8ff8,0x2e8)
    put(0x210,0xa8000)
    def redirect(p,expected,target):
        old=hx(expected)
        if b[p:p+len(old)]!=old:raise ValueError(hex(p))
        write(p,branch(p,target)+b'\x90'*(len(old)-5))
    call=hx('ff15')+u(0x4a8ff8)
    if window_mode:
        # Select the complete display profile before WinMain initializes
        # projection, HUD, and DirectDraw. Forward the original arguments.
        site,winmain,stub=0x9389f,0x2b90,0xa8980
        if b[site:site+5]!=branch(site,winmain,hx('e8')) or any(b[stub:stub+32]):
            raise ValueError('Unexpected startup call or helper area')
        write(site,branch(site,stub,hx('e8')))
        code=hx('6a00 6a92 6a00')+call  # PauseSettings(nullptr,-110,0)
        write(stub,code+branch(stub+len(code),winmain))
    if texture_clamp:
        if any(b[0xa8b20:0xa8b40]):raise ValueError('Texture hook area is occupied')
        # Preserve the original cdecl stack. The callback invokes the stock
        # texture creator, then associates the returned surface with its axis.
        create=0xa8b20
        for site in (0x401b8,0x63945,0x641e0,0x64215):
            if b[site:site+5]!=branch(site,0x3df50,b'\xe8'):
                raise ValueError('Unexpected texture creation call')
            write(site,branch(site,create,b'\xe8'))
        write(create,hx('8d442404 6a00 6a94 50')+call+hx('c3'))
        apply=0xa8b30
        redirect(0x3ef5c,'8b0dac7f4c0033c08a45053bc1741350a3ac7f4c008b166a0c6a0056ff9294000000',apply)
        code=hx('56 6a93 55')+call
        write(apply,code+branch(apply+len(code),0x3ef7e))
    # Draw the stock ball first. Reset the extension on frames outside pause.
    p=0xa8b00
    redirect(0x3b07,'85c0 0f84af010000',p)
    code=hx('85c0')
    code+=branch(p+len(code),0x3b0f,hx('0f85'))
    code+=hx('6a00 6a00 6a00')+call
    code+=branch(p+len(code),0x3cbe)
    write(p,code)
    # Share the ball with the settings page. For the added row, draw
    # existing entries with their unselected textures.
    p=0xa8c00
    redirect(0x3b6a,'8d4e20 e84e3c0000',p)
    code=hx('8d4e20')
    code+=branch(p+len(code),0x77c0,b'\xe8')
    code+=hx('50 50 6a00 ffb6a4000000')+call+hx('83f801 58')
    code+=branch(p+len(code),0x3cbe,hx('0f84'))
    # The first comparison's flags survive POP. A result below 1 means
    # the ordinary pause options retain the game's selected texture.
    code+=branch(p+len(code),0x3b72,hx('0f82'))
    for state,stub in [(3,0xa8c80),(5,0xa8cc0)]:
        code+=hx('83f8')+bytes([state])
        code+=branch(p+len(code),stub,hx('0f86'))
    code+=branch(p+len(code),0x3b72)
    write(p,code)
    for stub,source,ids in [(0xa8c80,0x3b87,(1,3,5)),(0xa8cc0,0x3bed,(8,5,0xffffffff))]:
        code=hx('c7442410')+u(pair(source)[0])
        for offset,value in zip((0x20,0x24,0x28),ids):
            code+=hx('c74424')+bytes([offset])+u(value)
        write(stub,code+branch(stub+len(code),0x3c23))
    # Route key releases at the registered window procedure, before virtual
    # dispatch or any of the engine's message filters.
    p=0xa8b50
    if pair(0x6680f)[0]!=0x466b20:raise ValueError('Unexpected window procedure')
    put(0x6680f,0x400000+p)
    fallback=p+96
    code=hx('817c240801010000')
    code+=branch(p+len(code),fallback,hx('0f85'))
    code+=hx('8b0da43d5600 85c9')
    code+=branch(p+len(code),fallback,hx('0f84'))
    code+=hx('83c120')
    code+=branch(p+len(code),0x77c0,b'\xe8')
    code+=hx('50 ff742410 6a00')+call+hx('85c0')
    code+=branch(p+len(code),fallback,hx('0f84'))
    code+=hx('83e801')
    done=p+86
    code+=branch(p+len(code),done,hx('0f84'))
    code+=hx('8b0da43d5600 83c120 50')
    code+=branch(p+len(code),0x7840,b'\xe8')
    code+=b'\x90'*(86-len(code))+hx('31c0 c21000')
    code+=b'\x90'*(fallback-p-len(code))
    code+=branch(p+len(code),0x66b20)
    write(p,code)
    if live_hud:
        # Remember the objects created at the four HUD placement sites.
        # Each shim preserves the original thiscall and its stack arguments.
        sites=(0xbda4,0x13211,0x12db0,0xfcdf)
        for role,site in enumerate(sites):
            stub=0xa8d00+role*0x30
            expected=b'\xe8'+struct.pack('<i',0x4c8c0-site-5)
            if b[site:site+5]!=expected:raise ValueError('Unexpected HUD placement call')
            write(site,branch(site,stub,b'\xe8'))
            code=hx('51 6a00 68')+u(0xffffff9c-role)+hx('51')+call+hx('59')
            write(stub,code+branch(stub+len(code),0x4c8c0))

        # Clear registrations whenever the scene graph removes a child.
        # Preserve both the original prologue and this pointer.
        stub=0xa8e00
        original=hx('56 8b7158 8bc6')
        redirect(0x42d30,original.hex(),stub)
        code=hx('51 6a00 68')+u(0xffffff98)+hx('ff742410')+call+hx('59')+original
        write(stub,code+branch(stub+len(code),0x42d30+len(original)))
        # Both queued and immediate objects use this camera-space matrix
        # before projection. EBX is the object, ESP+8C the fresh 4x4 matrix.
        stub=0xa8e40
        original=hx('b910000000')
        if any(b[stub:stub+64]):raise ValueError('HUD helper area in use')
        redirect(0x4ddda,original.hex(),stub)
        code=hx('60 8d8424ac000000 50 6a91 53')+call
        # A nonzero return skips the unused portrait only. POPAD preserves ZF.
        code+=hx('85c0 61')
        code+=branch(stub+len(code),0x4df22,hx('0f85'))+original
        write(stub,code+branch(stub+len(code),0x4dddf))
    if loading_layout:
        # Replace the two independent loading-screen blits with one shared
        # coordinate system. Existing HRESULT checks stay in the caller.
        stub=0xa8e80
        redirect(0x392b,'8b86a4000000',stub)
        code=hx('ffb650020000 68')+u(0xffffff96)+hx('ffb6a4000000')+call
        write(stub,code+branch(stub+len(code),0x3962))
        stub=0xa8ec0
        redirect(0x398d,'8b848654020000',stub)
        code=hx('ffb48654020000 68')+u(0xffffff95)+hx('ffb6a4000000')+call
        write(stub,code+branch(stub+len(code),0x39ca))
    if window_mode:
        # Forward title-bar and cursor lifecycle messages. Use the
        # ordinary keyboard gateway for unhandled messages.
        stub=0xa8f00
        put(0x6680f,0x400000+stub)
        handle=stub+144
        fallback=stub+192
        code=hx('8b442408')
        for message in (0x84,0x112,0x08,0x02,0x1c,0x05,0x20,0x46,0x8048,0x8049,0x804a,0x7c):
            code+=hx('3d')+u(message)
            code+=branch(stub+len(code),handle,hx('0f84'))
        code+=branch(stub+len(code),fallback)
        if stub+len(code)>handle:raise ValueError('Window message table exceeds reserved space')
        code+=b'\x90'*(handle-stub-len(code))
        code+=hx('f7d8 2d10270000 ff74240c 50 ff742418')+call+hx('85c0')
        code+=branch(stub+len(code),fallback,hx('0f84'))
        code+=hx('c21000')
        code+=b'\x90'*(fallback-stub-len(code))+branch(fallback,0xa8b50)
        write(stub,code)
    link_sensitivity(b)
    if window_mode: link_title_menu(b)
    return bytes(b)


def link_sensitivity(b):
    # Pass the simulation object to the DLL on its owning thread before each tick.
    site, stub, tick = 0x3428, 0xa8bc0, 0xa7c0
    def rel(src, dest):
        return struct.pack('<i', dest-src-5)
    if b[site:site+5] != b'\xe8'+rel(site,tick) or any(b[stub:stub+32]):
        raise ValueError('Unexpected simulation loop')
    code = bytes.fromhex('51 6a00 6a90 51 ff15f88f4a00 59')
    b[site:site+5] = b'\xe8'+rel(site,stub)
    b[stub:stub+len(code)+5] = code+b'\xe9'+rel(stub+len(code),tick)
    scale_mouse_input(b)


def scale_mouse_input(b):
    # EDX is the meter position + 1. Use twelfths of speed so the Normal
    # dot stays at 1x. Scale the vector limit too, preserving swipe direction.
    hx = bytes.fromhex
    original = hx('a158674c002bd0895424008b155c674c00db4424002bd089542400db442400'
                  'def9d825d4954a00d80500954a00d95c2400')
    if (b[0x14fe3:0x15014] != original or b[0x15040:0x15046] != hx('d81594954a00')
            or b[0x1504d:0x15053] != hx('d83d94954a00')):
        raise ValueError('Unexpected mouse input scaling')
    # Store gain in [esp] and the scaled cap in the unused Y slot [esp+8].
    code = hx('0fb69204504100 891424 db0424 d83510504100 d91424 '
              'd80d94954a00 d95c2408 eb0f 90')
    gains = bytes((6,8,10,12,15,18,21,24,30,36))
    block = code + gains + struct.pack('<f',12.0)
    assert len(block) == len(original)
    b[0x14fe3:0x15014] = block
    b[0x15040:0x15046] = hx('d8542408 9090')  # fcom
    b[0x1504d:0x15053] = hx('d87c2408 9090')  # fdivr


def link_title_menu(b):
    import hashlib
    if hashlib.sha256(b[0x128a0:0x12b38]).hexdigest() != "7267a9080f02d4ff99de66f8066597bbe01db7cea66e7f2cac8a769d4276f7c0":
        raise ValueError("Unexpected transition code")
    hx=bytes.fromhex
    def branch(p,q,op='e9'):
        return hx(op)+struct.pack('<i',q-p-4-len(hx(op)))
    def install(p,end,code):
        if p+len(code)>end or any(b[p:end]): raise ValueError("Title menu helper space occupied")
        b[p:p+len(code)]=code

    # Reuse the game's own wipe object allocation and attachment sequence.
    # Scene teardown destroys the old object. Attach a fresh one without
    # replaying the close sound, input changes, animation or waiting loop.
    def relocate(a,end,p,sites):
        code=b[a:end]
        for site in sites:
            assert b[site]==0xe8
            target=site+5+struct.unpack_from('<i',b,site+1)[0]
            code[site-a:site-a+5]=branch(p+site-a,target,'e8')
        return code
    p=0xa86c0
    code=b[0x128a0:0x128c0]
    code+=relocate(0x128dc,0x129d1,p+len(code),[0x128de,0x128f8,0x12914,0x12956,0x12999,0x129b7])
    for a,end in [(0x12924,0x12937),(0x129bc,0x129d1)]:
        i=32+a-0x128dc
        code[i:i+end-a]=b'\x90'*(end-a)
    code+=branch(p+len(code),0xa8880)
    install(p,0xa87e0,code)
    p=0xa8880
    code=relocate(0x129d1,0x12a40,p,[0x129eb,0x12a2e])
    install(p,0xa8900,code+branch(p+len(code),0x12b25))

    # The title disables effects. Temporarily enable them on mouse-start
    # only, retaining the original sound manager's device checks.
    p=0xa87e0
    code=hx('56 8bf1 8a86 540f0000 50 c686 540f0000 01')
    code+=branch(p+len(code),0x128a0,'e8')+hx('58 8886 540f0000 5e c3')
    install(p,0xa8800,code)
    assert b[0xaf5b:0xaf60]==branch(0xaf5b,0x128a0,'e8')
    b[0xaf5b:0xaf60]=branch(0xaf5b,p,'e8')

    # At the title's existing opening check, preserve both startup paths.
    p=0xa89a0
    assert b[0xaacf:0xaae0]==hx('8b45205e85c074098bcde862800000ddd8')
    code=hx('5e')
    for ret in (0x40a578,0x40a719):
        code+=hx('817c2464')+struct.pack('<I',ret)
        code+=branch(p+len(code),0xaae0,'0f84')
    code+=hx('837d2000 7507 8bcd')
    code+=branch(p+len(code),0xa86c0,'e8')
    # Demo playback returns here with effects muted. Skip only the
    # temporary sound enable, so the same opening animation still runs.
    assert b[0xb405:0xb40a]==branch(0xb405,0xa8c0,'e8')
    code+=hx('817c2464 0ab44000 7407')  # cmp [esp+64h], 0040b40ah
    code+=hx('c685540f000001 8bcd')
    code+=branch(p+len(code),0x12b40,'e8')
    code+=hx('ddd8 c685540f000000')
    install(p,0xa8a00,code+branch(p+len(code),0xaae0))
    b[0xaacf:0xaad4]=branch(0xaacf,p)
