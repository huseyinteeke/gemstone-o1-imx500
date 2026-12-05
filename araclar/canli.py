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

import threading,time,array
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
t=struct.pack('<i',1); fcntl.ioctl(v,io(1,18,4),t)
STEP=4; OW,OH=W//STEP,H//STEP; latest=[None,0]
ch=lambda n,d:struct.pack('>I',len(d))+n+d+struct.pack('>I',zlib.crc32(n+d))
def row16(m,y): return memoryview(m[y*bpl:y*bpl+W*2]).cast('H')
def lut(white,gain): return bytes(int(min(max((x-64)*gain/white,0),1)**(1/2.2)*255) for x in range(1024))
def render(m):
    rows=[(row16(m,y),row16(m,y+1)) for y in range(0,OH*STEP,STEP)]
    planes=[(a[0::STEP].tolist(),a[1::STEP].tolist(),b[1::STEP].tolist()) for a,b in rows]
    # gri dunya beyaz dengesi + otomatik parlaklik
    sm=[[v for p in planes[::8] for v in p[c][::4]] for c in range(3)]
    mean=[max(sum(s)/len(s)-64,1) for s in sm]
    white=max(sorted(sm[1])[int(len(sm[1])*.98)]-64,40)
    L=[lut(white,min(mean[1]/mean[c],4)) for c in range(3)]
    out=bytearray()
    for p in planes:
        line=bytearray(OW*3)
        for c in range(3): line[c::3]=bytes(map(L[c].__getitem__,p[c]))
        out.append(0); out+=line
    return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',OW,OH,8,2,0,0,0))+ch(b'IDAT',zlib.compress(bytes(out),1))+ch(b'IEND',b'')
def capture():
    while True:
        if not select.select([v],[],[],20)[0]: print('HATA: kare gelmiyor',flush=True); os._exit(1)
        # kuyruktaki eski kareleri atla, en yenisini isle
        b=buf(); fcntl.ioctl(v,io(3,17,88),b); i=struct.unpack_from('<I',b)[0]
        while select.select([v],[],[],0)[0]:
            fcntl.ioctl(v,io(3,15,88),buf(i)); b=buf(); fcntl.ioctl(v,io(3,17,88),b); i=struct.unpack_from('<I',b)[0]
        t0=time.time(); latest[0]=render(maps[i]); latest[1]+=1
        fcntl.ioctl(v,io(3,15,88),buf(i))
        if latest[1]%30==1: print('kare',latest[1],'isleme',round(time.time()-t0,2),'sn',flush=True)
PAGE=b"""<!doctype html><meta charset=utf-8><title>IMX500</title><body style="margin:0;background:#111"><img id=i style="width:100%;max-height:100vh;object-fit:contain"><script>
const i=document.getElementById('i');const n=()=>i.src='kare.png?'+Date.now();i.onload=n;i.onerror=()=>setTimeout(n,1000);n()</script>"""
class S(BaseHTTPRequestHandler):
    def do_GET(s):
        p=s.path.split('?')[0]
        if p=='/': data,ct=PAGE,'text/html'
        elif p=='/kare.png' and latest[0]: data,ct=latest[0],'image/png'
        else: s.send_error(404); return
        s.send_response(200); s.send_header('Content-Type',ct); s.send_header('Content-Length',str(len(data))); s.send_header('Cache-Control','no-store'); s.end_headers(); s.wfile.write(data)
    def log_message(*a): pass
srv=ThreadingHTTPServer((os.environ.get('BIND','127.0.0.1'),8000),S)
threading.Thread(target=capture,daemon=True).start()
print('yayin: http://%s:8000'%srv.server_address[0],flush=True)
srv.serve_forever()
