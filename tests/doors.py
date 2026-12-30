"""Shoot open and walk through every door; check picture and enemies all the way."""
import pilot as P,fc,area,strips,dec,sys,collections,pop,numpy as np
from part import cell
def doorlist():
    out=[]
    for b in area.A:
        for (x,y) in sorted(area.A[b]):
            for t in dec.room(b,cell(x,y))[2]:
                if t[0]!=2: continue
                side=1 if t[1]>>4==0xA else -1
                if (x+side,y) in area.A[b]: out.append((b,x,y,side,t[1]&15))
    return out
if __name__=='__main__':
    only=set(map(int,sys.argv[1:])) or set(area.A); P.boot(noclip=False); P.LIVE=True; R=P.R; SNAP=fc.save(); tot=collections.Counter(); ev=[]; shots=[]
    for (b,x,y,side,kind) in doorlist():
        if b not in only: continue
        fc.restore(SNAP); fc.poke(P.RT['TallOn'],0); sh=strips.isshaft(b,cell(x,y)); P.warp(b,x,y,sh); 
        fc.poke(0x6878,0xFF if 0 else 0x04); fc.poke(0x6879,99); fc.poke(0x687A,99); R[0x10E]=1 if kind!=1 else 0
        for a in range(0x100): 
            pass
        R[0x30D]=112; R[0x30E]=(208 if side>0 else 48); d='R' if side>0 else 'L'; fc.run(2)
        tot['doors']+=1; ok=False; old=None; k0=0; bad=0
        for k in range(900):
            P.keep(); R[0x10E]=1 if kind!=1 else 0; fc.poke(0x6879,99)
            fc.run(1,d,*(['B'] if k%12<6 and R[0x56]==0 else [])); fc.L.nv_render()
            if not P.tall(): old=None; continue
            s=P.state(); g=fc.bg(); tot['frames']+=1
            try: e=P.expect(s)
            except Exception: tot['odd place']+=1; continue
            q=(g!=e); 
            if q[:52].any() or q[292:].any(): 
                bad+=1; tot['bad picture']+=1
                if bad==1: ev.append(('picture',b,x,y,side,k,s,int(q[:52].sum()),int(q[292:].sum())))
            a,z=pop.sprites(); vis=[(u,v) for u,v,t in a+z if 0<=v<344]; cur={}
            x0=s['x']-(1 if s['d']==3 and s['sx'] else 0); y0=s['y']-(1 if s['d']==1 and s['sy'] else 0)
            for i in range(6):
                if fc.peek(0x6AF4+i*16)==0: continue
                cx,cy=fc.peek(P.RT['EnCellX']+i),fc.peek(P.RT['EnCellX']+6+i); ex=R[0x401+i*16]+(cx-x0)*256-s['sx']; ey=R[0x400+i*16]+(cy-y0)*240-s['sy']+52
                near=any(abs(u+4-ex)<=22 and abs(v+4-ey)<=22 for u,v in vis); cur[i]=(ex,ey,near,fc.peek(0x6B02+i*16),fc.peek(0x6AF4+i*16),cy-y0)
            if old is not None:
                for i,c in cur.items():
                    o=old.get(i)
                    if 28<c[0]<228 and 28<=c[1]<316 and c[2] and o is None: tot['pop in']+=1; ev.append(('in',b,x,y,side,k,s['d'],s['sx'],s['sy'],i,c))
                for i,o in old.items():
                    if 28<o[0]<228 and 28<=o[1]<316 and o[2] and i not in cur and o[5]!=0: tot['pop out']+=1; ev.append(('out',b,x,y,side,k,s['d'],s['sx'],s['sy'],i,o))
            old=cur
            if R[0x56]: ok=True
            if ok and R[0x56]==0:
                k0+=1
                if k0>60: break
        tot['went through']+=ok
        if not ok: ev.append(('stuck',b,x,y,side,kind,'%02X'%cell(x,y),R[0x30D],R[0x30E]))
    print(dict(tot)); [print(e) for e in ev[:60]]
