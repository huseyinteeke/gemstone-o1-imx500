import fcntl,os,struct,mmap,select,zlib,sys
def io(d,n,s): return (d<<30)|(s<<16)|(ord('V')<<8)|n
W,H=4056,3040
def sub(n): return os.open(f'/dev/v4l-subdev{n}',os.O_RDWR)
f=bytearray(88); struct.pack_into('<II',f,0,1,0); fcntl.ioctl(sub(2),io(3,4,88),f)
for n in (1,0):
    b=bytearray(f); struct.pack_into('<II',b,0,1,0); fcntl.ioctl(sub(n),io(3,5,88),b)
    print('subdev',n,struct.unpack_from('<3I',b,8))
v=os.open('/dev/video2',os.O_RDWR)
fm=bytearray(208); struct.pack_into('<I',fm,0,1); struct.pack_into('<4I',fm,8,W,H,int.from_bytes(b'RG10','little'),1)
fcntl.ioctl(v,io(3,5,208),fm)
w,h,_,_,bpl,size=struct.unpack_from('<6I',fm,8); print('video',w,h,bpl,size)
rq=bytearray(struct.pack('<5I',3,1,1,0,0)); fcntl.ioctl(v,io(3,8,20),rq)
maps=[]
def buf(i=0):
    b=bytearray(88); struct.pack_into('<II',b,0,i,1); struct.pack_into('<I',b,60,1); return b
for i in range(struct.unpack_from('<I',rq)[0]):
    b=buf(i); fcntl.ioctl(v,io(3,9,88),b)
    maps.append(mmap.mmap(v,struct.unpack_from('<I',b,72)[0],offset=struct.unpack_from('<I',b,64)[0]))
    fcntl.ioctl(v,io(3,15,88),b)
t=struct.pack('<i',1); print('STREAMON...',flush=True); fcntl.ioctl(v,io(1,18,4),t)
try:
    for k in range(10):
        if not select.select([v],[],[],20)[0]: sys.exit('HATA: kare gelmedi (zaman asimi)')
        b=buf(); fcntl.ioctl(v,io(3,17,88),b)
        i,_,used,fl=struct.unpack_from('<4I',b,0); print('kare',k,used,'hata' if fl&0x40 else 'ok',flush=True)
        if k==9: raw=maps[i][:size]
        else: fcntl.ioctl(v,io(3,15,88),b)
finally: fcntl.ioctl(v,io(1,19,4),t)
# 8x kucultulmus kaba renkli onizleme (RGGB)
px=memoryview(raw).cast('H'); s=bpl//2
sample=px[::997].tolist(); print('min',min(sample),'max',max(sample),'ort',sum(sample)//len(sample))
top=sorted(sample)[int(len(sample)*.99)] or 1
g=lambda x:min(255,int((min(x/top,1))**(1/2.2)*255))
rows=b''
for y in range(0,H-7,8):
    r=bytearray([0])
    for x in range(0,W-7,8):
        o=y*s+x; r+=bytes((g(px[o]),g(px[o+1]),g(px[o+s+1])))
    rows+=r
ch=lambda n,d:struct.pack('>I',len(d))+n+d+struct.pack('>I',zlib.crc32(n+d))
p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'onizleme.png')
open(p,'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',W//8,H//8,8,2,0,0,0))+ch(b'IDAT',zlib.compress(rows))+ch(b'IEND',b''))
print('kaydedildi',p)
