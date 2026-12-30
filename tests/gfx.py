import re,dec
tab={i:(dec.rd(7,0xC6E0+7*i),)+tuple(dec.w(7,0xC6E1+7*i+2*k) for k in range(3)) for i in range(29)}
def chr_for(b):
    """the area's own loader: a run of LDY #n / JSR LoadGFX that ends in a JMP, reached from the bank's start code"""
    st={1:0xC552,2:0xC583,3:0xC590,4:0xC5B6,5:0xC5C3}[b]
    a=next(t for p in range(st,st+0x30) for t in [dec.w(7,p+1)] if dec.rd(7,p) in(0x4C,0x20) and 0xC604<=t<0xC6D6 and dec.rd(7,t)==0xA0 and dec.rd(7,t+2)==0x20)
    ch=bytearray(0x2000)
    while True:
        k,src,dst,n=tab[dec.rd(7,a+1)]
        for i in range(n): ch[dst+i]=dec.rd(k,src+i)
        if dec.rd(7,a+2)==0x4C: return ch
        a+=5
def pal_for(b,n=0):
    p=dec.w(b,0x9560+2*n); assert dec.rd(b,p)==0x3F
    return [dec.rd(b,p+3+i)&63 for i in range(16)]
NES=[0x626262,0x001fb2,0x2404c8,0x5200b2,0x730076,0x800024,0x730b00,0x522800,0x244400,0x005700,0x005c00,0x005324,0x003c76,0,0,0,0xababab,0x0d57ff,0x4b30ff,0x8a13ff,0xbc08d6,0xd21269,0xc72e00,0x9d5400,0x607b00,0x209800,0x00a300,0x009942,0x007db4,0,0,0,0xffffff,0x53aeff,0x9085ff,0xd365ff,0xff57ff,0xff5dcf,0xff7757,0xfa9e00,0xbdc700,0x7ae700,0x43f611,0x26ef7e,0x2cd5f6,0x4e4e4e,0,0,0xffffff,0xb6e1ff,0xced1ff,0xe9c3ff,0xffbcff,0xffbdf4,0xffc6c3,0xffd59a,0xe9e681,0xcef481,0xb6fb9a,0xa9fac3,0xa9f0f4,0xb8b8b8,0,0]
import numpy as np
def tiles(b):
    c=np.frombuffer(bytes(chr_for(b)[0x1000:]),np.uint8).reshape(256,2,8); bits=np.unpackbits(c,axis=2).reshape(256,2,8,8); return bits[:,0]+2*bits[:,1]
def draw(ram,T,pal):
    im=np.zeros((240,256),np.uint8)
    for r in range(30):
        for c in range(32):
            a=ram[0x3C0+(r>>2)*8+(c>>2)]>>(((r&2)<<1)|(c&2))&3
            t=T[ram[r*32+c]]; im[r*8:r*8+8,c*8:c*8+8]=np.where(t==0,pal[0],np.array(pal)[a*4+t])
    return im
RGB=np.array([[v>>16,v>>8&255,v&255] for v in NES],np.uint8)
