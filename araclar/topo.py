import fcntl,os,struct,ctypes as c
IOWR=lambda t,n,s:(3<<30)|(s<<16)|(ord(t)<<8)|n
fd=os.open('/dev/media0',os.O_RDWR)
top=bytearray(72); G=IOWR('|',4,72); fcntl.ioctl(fd,G,top)
ne,ni,np_,nl=[struct.unpack_from('<I',top,o)[0] for o in (8,24,40,56)]
E,P,L=(c.create_string_buffer(n*s) for n,s in ((ne,96),(np_,32),(nl,40)))
for o,b in ((16,E),(48,P),(64,L)): struct.pack_into('<Q',top,o,c.addressof(b))
fcntl.ioctl(fd,G,top)
ent={struct.unpack_from('<I',E,i*96)[0]:E.raw[i*96+4:i*96+68].split(b'\0')[0].decode() for i in range(ne)}
pads={}
for i in range(np_):
    pid,eid,fl,idx=struct.unpack_from('<4I',P,i*32); pads[pid]=f'{ent[eid]}:{idx}'
for i in range(nl):
    _,s,d,fl=struct.unpack_from('<4I',L,i*40)
    if s in pads: print(pads[s],'->',pads[d],'flags',fl&7)
for n,k in ((2,2),(1,2),(0,2)):
    f=os.open(f'/dev/v4l-subdev{n}',os.O_RDWR)
    for pad in range(k):
        b=bytearray(88); struct.pack_into('<II',b,0,1,pad)
        try: fcntl.ioctl(f,IOWR('V',4,88),b); w,h,code=struct.unpack_from('<3I',b,8); print(f'subdev{n} pad{pad}: {w}x{h} code={code:#x}')
        except OSError as e: print(f'subdev{n} pad{pad}: {e}')
