"""Rows shown above and below every map screen (prototype of the C transformer)."""
import dec,gfx,numpy as np
from mock import macs,draw
from part import cell
from world import edges
from part2 import sides
from area import A
ELROOM=1
def isshaft(b,r):
    if b!=3 and r==ELROOM or (b==3 and r==1): return True
    t,bo=edges(b,r); ol,orr,_,_=sides(b,r); return not(ol or orr) and bool(t or bo)
def rock(b,r): return not any(all(t==255 for t in q[0]) for row in macs(dec.room(b,r)[0]) for q in row)
def climbs(b,r): o=sides(b,r); return r==ELROOM or not(o[0] or o[1]) and bool(o[2] or o[3] or edges(b,r)[0] or edges(b,r)[1] or rock(b,r))
T_={}
def T(b):
    if b not in T_: T_[b]=gfx.tiles(b)
    return T_[b]
blank=lambda m: all(t==255 for t in m[0])
import collections
LR={}
def learn(b):
    """which blocks sit on top of / next to each other in the area's real rooms"""
    if b in LR: return LR[b]
    V=collections.Counter(); H=collections.Counter(); N=collections.Counter(); B=collections.Counter()
    rs=sorted({cell(*p) for p in A[b]})
    for r in rs:
        m=macs(dec.room(b,r)[0])
        for y in range(15):
            for x in range(16):
                N[m[y][x]]+=1
                if y<14: V[m[y][x],m[y+1][x]]+=1
                if x<15: H[m[y][x],m[y][x+1]]+=1
        for q in set(m[14]):
            if sum(e==q for e in m[14])>=5: B[q]+=1
    def one(q):
        c=np.concatenate([T(b)[t] for t in q[0]]); v=np.bincount(c.ravel(),minlength=4); return 255 not in q[0] and v[1:].max()/v.sum()>.70 and v[0]/v.sum()<.12
    lava={q for q in B if one(q) and V[q,q]==0}
    door=set()
    for r in rs:
        m=macs(dec.room(b,r)[0])
        for t in dec.room(b,r)[2]:
            if t[0]==2: door|={m[y][15 if t[1]>>4==0xA else 0] for y in(5,6,7)}
    dens=lambda q: min((T(b)[t]!=0).mean() for t in q[0])
    ok=[q for q in N if 255 not in q[0] and q not in lava and q not in door and dens(q)>.12 and N[q]>=6]
    LR[b]=(V,H,N,lava,ok); return LR[b]
def fill(b,r,side):
    """4 block rows, nearest the room first"""
    V,H,N,lava,ok=learn(b); m=macs(dec.room(b,r)[0]); e=m[0] if side==0 else m[14]
    s=(r*37+side*11+b*5+1)&255; out=[]; prev=e
    near=[x for row in (m[:4] if side==0 else m[11:]) for x in row]; pool=[q for q in ok if q in near]
    wall=max(ok,key=lambda q:(V[q,q]>0)*(sum(x==q for row in m for x in row)*1000+V[q,q])) # the room's own plain wall
    for k in range(4):
        row=[]
        for c in range(16):
            p=prev[c]
            if blank(p) or p in lava: row.append(p); continue
            if any(blank(q) for q in e): row.append(p); continue
            w=[]
            for q in pool:
                v=V[q,p] if side==0 else V[p,q]
                if not v: continue
                h=H[row[-1],q] if row and row[-1] in ok else 1
                w.append((q,min(v,12)*min(h,12)))
            t=sum(x[1] for x in w)
            if not t:
                w=[]
                for u in(pool,ok):
                    w=w or [(q,v) for q in u for v in [min(V[q,p] if side==0 else V[p,q],12)] if v]; t=sum(x[1] for x in w)
            if not t: row.append(wall); continue
            s=(s*5+0x33)&255; n=(s*t)>>8
            for q,v in w:
                n-=v
                if n<0: break
            row.append(q)
        out.append(row); prev=row
    return out
def strip(b,x,y,side):
    r=cell(x,y); q=(x,y-1) if side==0 else (x,y+1); v=cell(*q)
    if v is not None and q in A[b] and (climbs(b,r) and climbs(b,v) and (edges(b,r)[side] or edges(b,v)[1-side]) or v==ELROOM or r==ELROOM):
        m=macs(dec.room(b,v)[0]); return ('real', m[14:10:-1] if side==0 else m[:4])
    return ('fill',fill(b,r,side))
if __name__=='__main__':
    from PIL import Image,ImageDraw
    import collections
    kinds=collections.Counter(); uniq=set()
    for b in A:
        for p in A[b]:
            for s in(0,1): k,m=strip(b,*p,s); kinds[k]+=1; uniq.add(str((k=='real',s,m)))
    print(kinds,'unique strips',len(uniq))
    for b in A:
        rs=sorted({cell(*p) for p in A[b]}); W=12; H=(len(rs)+W-1)//W; S=Image.new('RGB',(W*132,H*190),'#444'); d=ImageDraw.Draw(S); P=gfx.pal_for(b)
        for i,r in enumerate(rs):
            m=fill(b,r,0)[::-1]+macs(dec.room(b,r)[0])+fill(b,r,1); im=Image.fromarray(gfx.RGB[draw(m,T(b),P)]).resize((128,184)); S.paste(im,(i%W*132,i//W*190)); d.text((i%W*132+50,i//W*190+80),'%02X'%r,fill='white')
        S.save(__import__('cfg').OUT+'/fl%d.png'%b)
