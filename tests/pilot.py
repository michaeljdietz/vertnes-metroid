import fc,dec,gfx,strips,area,re,numpy as np
from mock import macs
H=open(__import__('cfg').RTH).read(); RT={k:int(v,16) for k,v in re.findall(r'#define RT_(\w+) 0x(\w+)u',H)}
GA={0:1,1:2,2:4,3:3,4:5}; INA={1:0,2:1,4:2,3:3,5:4}     # InArea nibble <-> bank
R=None; LIVE=False
import os
def boot(path=os.environ.get('NVROM',__import__('cfg').VERT),noclip=True):
    global R
    fc.load(path); fc.nvinit(); R=fc.RAM; fc.run(120)
    for i in range(30):
        fc.run(4,'START'); fc.run(30)
        if R[0x1D]==0 and R[0x1E]==3: break
    fc.run(200)
    if noclip:
        for a in(0xE7A2,0xE7AD,0xE880,0xE88B): fc.poke(a,0x38); fc.poke(a+1,0x60)
def warp(b,x,y,shaft,dir=1):
    """start in area b at map screen x,y"""
    R[0x74]=0x10|INA[b]; R[0x24]=b+1
    for _ in range(60):
        fc.run(1)
        if R[0x24]==0 and R[0x23]==b: break
    else: raise SystemExit('bank switch failed')
    fc.run(12)
    old=(fc.peek(0x95D7),fc.peek(0x95D8)); fc.poke(0x95D7,x); fc.poke(0x95D8,y)
    R[0x1D]=0; R[0x1E]=1; fc.run(12)
    fc.poke(0x95D7,old[0]); fc.poke(0x95D8,old[1])
    R[0x1E]=3; R[0x300]=0; R[0x28]=0
    if shaft: R[0x49]=dir; R[0xFA]=0x2F
    else: R[0x49]=2; R[0xFA]=0x27
    R[0x30D]=120; R[0x30E]=128; keep(); fc.run(2)
def keep():
    R[0x107]=0x09; R[0x106]=0x90; R[0x70]=0; R[0x30A]=0; R[0x6E]=0; R[0x6F]=0
def fly(vx,vy,n=1,*btn):
    for _ in range(n):
        keep(); R[0x314]=0; R[0x315]=0; R[0x300]=2; R[0x308]=vy&255; R[0x309]=vx&255; R[0x312]=0; R[0x313]=0
        fc.run(1,*btn)
        yield
_c={}
def roomcols(b,x,y):
    """decoded room as (tiles 30x32, palettes 30x32)"""
    r=dec.MAP[y*32+x]
    if (b,r) not in _c:
        ram=dec.room(b,r)[0]; t=np.frombuffer(bytes(ram[:0x3C0]),np.uint8).reshape(30,32); a=np.zeros((30,32),np.uint8)
        for yy in range(30):
            for xx in range(32): a[yy,xx]=ram[0x3C0+(yy>>2)*8+(xx>>2)]>>(((yy&2)<<1)|(xx&2))&3
        _c[b,r]=(t,a)
    return _c[b,r]
_s={}
V=open(__import__('cfg').VERT,'rb').read()[16:]
def romstrip(b,x,y,side):
    t7=V[7*0x4000:8*0x4000]; a=INA[b]; n=t7[0x1000+a*1024+y*32+x]; bk=t7[0x2400+a*1024+side*512+n]; pg=t7[0x2400+a*1024+side*512+256+n]
    B=V[(bk&127)*0x4000:][:0x4000]; t=np.frombuffer(B[pg*256:pg*256+256],np.uint8).reshape(8,32); p=np.frombuffer(B[0x3300+pg*64:][:64],np.uint8).reshape(4,16)
    return t,np.repeat(np.repeat(p,2,0),2,1),'fill' if bk&128 else 'real'
def stripcols(b,x,y,side):
    k=(b,x,y,side)
    if k not in _s:
        kind,m=strips.strip(b,x,y,side)
        if side==0: m=m[::-1]
        z=romstrip(b,x,y,side); assert z[2]==kind,(k,kind,z[2])
        if kind=='fill': _s[k]=z; return z      # rock is judged by static.py; here only: is it shown where it belongs
        t=np.zeros((8,32),np.uint8); a=np.zeros((8,32),np.uint8)
        for r in range(4):
            for c in range(16):
                q=m[r][c]; t[r*2,c*2],t[r*2,c*2+1],t[r*2+1,c*2],t[r*2+1,c*2+1]=q[0]; a[r*2:r*2+2,c*2:c*2+2]=q[1]
        _s[k]=(t,a,kind)
    return _s[k]
import ctypes as C
def latched():
    L=fc.L; ch=bytes((C.c_uint8*8192).in_dll(L,'nv_chr')); pal=np.frombuffer(bytes((C.c_uint8*32).in_dll(L,'nv_pal')),np.uint8)&63
    nt=[bytes(x) for x in ((C.c_uint8*1024)*4).in_dll(L,'nv_nt')]; return ch,pal,nt
def pixels(t,a,ch,pal):
    c=np.frombuffer(ch[0x1000:],np.uint8).reshape(256,2,8); bits=np.unpackbits(c,axis=2).reshape(256,2,8,8); T=bits[:,0]+2*bits[:,1]
    p=T[t]; h,w=t.shape; lut=pal[:16].copy(); lut[4]=lut[8]=lut[12]=lut[0]; v=(np.frombuffer(fc.CANON,np.uint8)[lut] if fc.CANON else lut)[(a[:,:,None,None]*4+p)]
    return v.transpose(0,2,1,3).reshape(h*8,w*8)
def ntarr(n): 
    t=np.frombuffer(n[:0x3C0],np.uint8).reshape(30,32); at=np.frombuffer(n[0x3C0:],np.uint8).reshape(8,8); a=np.zeros((30,32),np.uint8)
    yy,xx=np.mgrid[0:30,0:32]; a=at[yy>>2,xx>>2]>>(((yy&2)<<1)|(xx&2))&3; return t,a
def state():
    z=(C.c_uint8*256).in_dll(fc.L,'nv_zp'); return dict(b=GA[z[0x74]&15],x=z[0x50],y=z[0x4F],d=z[0x49],sx=z[0xFD],sy=z[0xFC],nt=z[0xFF]&1)
def tall(): return bool(fc.L.nv_is_on())
def expect(s):
    """the 344 lines that should be on view, from the ROM's rooms (added parts) and the live picture (middle)"""
    ch,pal,nt=latched(); b=s['b']; L=ntarr(nt[0]); Rr=ntarr(nt[3]); cur,oth=(L,Rr) if s['nt']==0 else (Rr,L)
    vert=not s['d']&2
    def stk(l): return np.vstack([q[0] for q in l]),np.vstack([q[1] for q in l])
    rr=bytes((C.c_uint8*0x800).in_dll(fc.L,'nv_rooms')); live=lambda n: ntarr(rr[n*0x400:n*0x400+0x400])   # as loaded, with doors and shot blocks
    if vert:
        y0=s['y']-(1 if s['d']==1 and s['sy'] else 0); up=stripcols(b,s['x'],y0,0)
        rows=[up,live(s['nt']) if LIVE else roomcols(b,s['x'],y0)]
        if s['sy']: rows+=[live(s['nt']^1) if LIVE else roomcols(b,s['x'],y0+1),stripcols(b,s['x'],y0+1,1)]
        else: rows+=[stripcols(b,s['x'],y0,1)]
        im=pixels(*stk(rows),ch,pal); o=64+s['sy']; return im[o-52:o+292]
    x0=s['x']-(1 if s['d']==3 and s['sx'] else 0); cols=[]
    for i in ((0,1) if s['sx'] else (0,)):
        cols.append(pixels(*stk([stripcols(b,x0+i,s['y'],0),roomcols(b,x0+i,s['y']),stripcols(b,x0+i,s['y'],1)]),ch,pal))
    im=np.hstack(cols+([cols[0]] if len(cols)==1 else [])); return im[12:356,s['sx']:s['sx']+256]
def walk(btn,n,y=120):
    """run sideways at a fixed height, through walls and doors"""
    for _ in range(n):
        keep(); R[0x6C]=R[0x6D]=0; R[0x314]=0; R[0x308]=0; R[0x312]=0; R[0x30D]=y; R[0x56]=0
        if R[0x300] not in(1,2): R[0x300]=1
        fc.run(1,btn); yield
