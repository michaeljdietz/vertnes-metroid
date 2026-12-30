import dec,gfx,numpy as np
from PIL import Image,ImageDraw
TOP,BOT=52,52
def macs(ram):
    M=[[None]*16 for _ in range(15)]
    for r in range(15):
        for c in range(16):
            a=r*64+c*2; at=ram[0x3C0+(r>>1)*8+(c>>1)]>>(((r&1)<<2)|((c&1)<<1))&3
            M[r][c]=(tuple(ram[a+o] for o in(0,1,32,33)),at)
    return M
def draw(m,T,P):
    im=np.zeros((16*len(m),16*len(m[0])),np.uint8)
    for r,row in enumerate(m):
        for c,(t,at) in enumerate(row):
            for i,x in enumerate(t):
                y0=r*16+(i>>1)*8;x0=c*16+(i&1)*8; v=T[x]; im[y0:y0+8,x0:x0+8]=np.where(v==0,P[0],np.array(P)[at*4+v])
    return im
BL=((255,)*4,0)
def fill(edge,n):
    out=[]
    blank=[all(t==255 for t in e[0]) for e in edge]
    for k in range(1,n+1):
        s=0 if any(blank) else (5*k)%16
        out.append([edge[(c+s)%16] for c in range(16)])
    return out
def hroom(b,n,mode,x,y):
    m=macs(dec.room(b,n)[0])
    if mode=='rock': return fill(m[0],4)[::-1]+m+fill(m[14],4)
    if mode=='map':
        def nb(yy): 
            v=dec.MAP[yy*32+x]; return None if v==255 or v>=dec.nrooms(b) else macs(dec.room(b,v)[0])
        a,c=nb(y-1),nb(y+1); return (a[11:] if a else [[BL]*16]*4)+m+(c[:4] if c else [[BL]*16]*4)
def corridor(b,x,y,sx,mode):
    T=gfx.tiles(b);P=gfx.pal_for(b); im=np.hstack([draw(hroom(b,dec.MAP[y*32+x+i],mode,x+i,y),T,P) for i in(0,1)])
    return im[64-TOP:64+240+BOT,sx:sx+256]
def shaft(b,x,y,sy):
    T=gfx.tiles(b);P=gfx.pal_for(b); im=np.vstack([draw(macs(dec.room(b,dec.MAP[(y+i)*32+x])[0]),T,P) for i in(-1,0,1,2)])
    return im[240+sy-TOP:240+sy+240+BOT]
def sheet(items,out,guide=False):
    s=Image.new('RGB',(len(items)*268-12,362),'#333');d=ImageDraw.Draw(s)
    for i,(t,im) in enumerate(items):
        s.paste(Image.fromarray(gfx.RGB[im]),(i*268,16)); d.text((i*268+2,2),t,fill='white')
        for yy in (TOP,TOP+240): 
            for xx in range(0,256,8): d.line((i*268+xx,16+yy,i*268+xx+3,16+yy),fill='#ff4040')
    s.save(out)
if __name__=='__main__':
    sheet([('start corridor: neighbor rooms',corridor(1,2,14,120,'map')),('start corridor: rock fill',corridor(1,2,14,120,'rock')),('Norfair: neighbor rooms',corridor(2,16,14,100,'map')),('Norfair: rock fill',corridor(2,16,14,100,'rock')),('Brinstar shaft, scroll 215',shaft(1,11,5,215))],__import__('cfg').OUT+'/mock.png')
