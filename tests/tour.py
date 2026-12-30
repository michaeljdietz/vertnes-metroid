"""Fly through every corridor and every shaft of all five areas; compare the added area with the map each frame."""
import pilot as P,fc,area,strips,dec,sys,numpy as np,collections,time
from part import cell
from world import edges
from part2 import sides
def runs():
    """corridor runs and shaft runs (area, start, length, shaft)"""
    out=[]
    for b in area.A:
        A=area.A[b]; sh={p for p in A if strips.isshaft(b,cell(*p))}
        solid=lambda p: not edges(b,cell(*p))[0] and not edges(b,cell(*p))[1] and not any(sides(b,cell(*p)))
        done=set()
        for p in sorted(sh,key=lambda q:(q[0],q[1])):
            if p in done: continue
            l=[p]
            while True:
                q=(l[-1][0],l[-1][1]+1)
                if q in sh and edges(b,cell(*l[-1]))[1] and edges(b,cell(*q))[0]: l.append(q)
                else: break
            done|=set(l); out.append((b,l[0],len(l),True))
        done=set()
        for p in sorted(A-sh,key=lambda q:(q[1],q[0])):
            if p in done or solid(p): continue
            l=[p]
            while (l[-1][0]+1,p[1]) in A-sh and not solid((l[-1][0]+1,p[1])): l.append((l[-1][0]+1,p[1]))
            done|=set(l); out.append((b,l[0],len(l),False))
    return out
if __name__=='__main__':
    only=set(map(int,sys.argv[1:])) or set(area.A); P.boot(); R=P.R; SNAP=fc.save(); tot=collections.Counter(); t=time.time(); seen=collections.defaultdict(set); fails=[]
    for (b,p,n,shaft) in runs():
        if b not in only: continue
        fc.restore(SNAP); fc.poke(P.RT['TallOn'],0); P.warp(b,p[0],p[1],shaft); fc.run(3)
        cells={(p[0],p[1]+i) for i in range(n)} if shaft else {(p[0]+i,p[1]) for i in range(n)}
        def check(it,tag,fr):
            f=0
            for _ in it:
                fc.L.nv_render(); 
                if not P.tall(): tot['not tall']+=1; continue
                s=P.state(); g=fc.bg()
                if (s['x'],s['y']) not in cells: tot['left the run']+=1; (fr[0]==0 and print('LEFT',b,p,s)); break
                try: e=P.expect(s)
                except Exception as x:
                    tot['odd place']+=1
                    if tot['odd place']<6: fails.append((b,p,tag,fr[0],s,'no such screen'))
                    continue
                d=(g!=e); tot['frames']+=1; seen[b].add((s['x'],s['y']))
                u,l=int(d[:52].sum()),int(d[292:].sum())
                if u or l:
                    f+=1; tot['bad']+=1
                    if f<=2: fails.append((b,p,tag,fr[0],{k:s[k] for k in('x','y','d','sx','sy')},u,l))
                fr[0]+=1
        fr=[0]
        if shaft: check(P.fly(0,4,75*n+40),'down',fr); check(P.fly(0,0xFC,75*n+40,'A'),'up',fr)
        else:
            check(P.walk('R',185*n+20),'right',fr); check(P.walk('L',185*n+20),'left',fr)
    print(dict(tot),'fps %.0f'%(tot['frames']/(time.time()-t)))
    for b in only: 
        miss=[q for q in area.A[b] if q not in seen[b]]; print(dec.AREAS[b],'screens seen',len(seen[b]&area.A[b]),'of',len(area.A[b]),'missed',[(q,'%02X'%cell(*q)) for q in miss][:40])
    print(len(fails)); [print(f) for f in fails[:14]]
