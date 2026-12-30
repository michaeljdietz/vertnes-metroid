"""Fly shafts and watch every enemy: does any appear or vanish inside the 256x344 view?"""
import pilot as P,fc,area,dec,sys,collections,tour,time
from part import cell
CXA,CYA=P.RT['TallOn']+1,P.RT['TallOn']+2
def sprites():
    """all sprite parts on view: (x,y,tile) with y in tall lines"""
    o=fc.oam(); out=[(o[i+3],o[i]+1+52,o[i+1]) for i in range(0,256,4) if o[i]<0xEF]
    n=P.C.c_int.in_dll(fc.L,'nvl_n').value; q=((P.C.c_int*4)*128).in_dll(fc.L,'nvl_q')
    return out,[(q[i][0],q[i][1]+52,q[i][2]) for i in range(n)]
if __name__=='__main__':
    only=set(map(int,sys.argv[1:])) or set(area.A); P.boot(); R=P.R; SNAP=fc.save(); tot=collections.Counter(); ev=[]
    for (b,p,n,shaft) in tour.runs():
        if b not in only or not shaft: continue
        fc.restore(SNAP); fc.poke(P.RT['TallOn'],0); P.warp(b,p[0],p[1],True); fc.run(3); cells={(p[0],p[1]+i) for i in range(n)}
        for v,tag in ((3,'down'),(0xFD,'up')):
            old=None
            for k in P.fly(0,v,95*n+40,'A'):
                s=P.state()
                if (s['x'],s['y']) not in cells: break
                y0=s['y']-(1 if s['d']==1 and s['sy'] else 0); fc.L.nv_render(); a,q=sprites()
                vis=[(x,y) for x,y,t in a+q if 0<=y<344 and not(12<=y<=40 and x<72 and (t>=0x5C or t in(0x58,0x59)) and (t&0xF0 in(0xA0,0x50,0x60)))]
                cur={}
                for i in range(6):
                    if fc.peek(0x6AF4+i*16) in(0,): continue
                    ey,ex=R[0x400+i*16],R[0x401+i*16]
                    c=fc.peek(P.RT['TallOn']); cy=fc.peek(P.RT['EnCellX']+6+i); L=(cy-y0)*240+ey-s['sy']+52
                    near=any(abs(x+4-ex)<=20 and abs(y+4-L)<=20 for x,y in vis)
                    cur[i]=(L,ex,near,fc.peek(0x6B02+i*16),fc.peek(0x6AF4+i*16))
                if old is not None:
                    dy=0
                    for i,c in cur.items():
                        o=old.get(i)
                        if 24<=c[0]<320 and c[2] and (o is None or (not o[2] and hist.get(i,0)<1)): 
                            tot['pop in']+=1; ev.append(('in',b,p,tag,s['x'],s['y'],s['sy'],i,c))
                    for i,o in old.items():
                        c=cur.get(i)
                        if 24<=o[0]<320 and o[2] and c is None: tot['pop out']+=1; ev.append(('out',b,p,tag,s['x'],s['y'],s['sy'],i,o))
                hist={i:(1 if c[2] else max(0,(hist.get(i,0) if old is not None else 0)-0.2)) for i,c in cur.items()}
                tot['frames']+=1; tot['enemy frames']+=len(cur); tot['shown']+=sum(c[2] for c in cur.values()); old=cur
                tot['view enemy not shown']+=sum(1 for c in cur.values() if 30<c[0]<314 and not c[2] and hist.get(0,1)==0)
    print(dict(tot)); [print(e) for e in ev]
