"""Every strip of rock the ROM shows above and below a room, judged by rule."""
import pilot as P,area,strips,dec,collections
from mock import macs
from part import cell
def blocks(t,a): return [[((int(t[r*2,c*2]),int(t[r*2,c*2+1]),int(t[r*2+1,c*2]),int(t[r*2+1,c*2+1])),int(a[r*2,c*2])) for c in range(16)] for r in range(4)]
bad=collections.Counter(); ex=[]; n=0; seen=set(); blank=strips.blank
for b in area.A:
    own={q for r in {cell(*p) for p in area.A[b]} for row in macs(dec.room(b,r)[0]) for q in row}; lava=strips.learn(b)[3]
    for p in sorted(area.A[b]):
        r=cell(*p); m=macs(dec.room(b,r)[0])
        for side in(0,1):
            t,a,kind=P.romstrip(b,*p,side); g=blocks(t,a); g=g[::-1] if side==0 else g; n+=1        # g[0] = next to the room
            v=p[0],p[1]+2*side-1
            if kind=='real':
                w=macs(dec.room(b,cell(*v))[0]); w=w[:4] if side else w[14:10:-1]
                if g!=w: bad['not the real room']+=1; ex.append(('real',b,p,side))
                continue
            e=m[14 if side else 0]; hole=any(blank(q) for q in e)
            for c in range(16):
                col=[g[k][c] for k in range(4)]
                if not blank(e[c]) and any(blank(q) for q in col): bad['black hole in rock']+=1; ex.append(('black',b,'%02X'%r,side,c))
                if blank(e[c]) and any(not blank(q) for q in col): bad['opening closed']+=1; ex.append(('closed',b,'%02X'%r,side,c))
                if e[c] in lava and any(q!=e[c] for q in col): bad['lava broken']+=1; ex.append(('lava',b,'%02X'%r,side,c))
                if e[c] not in lava and any(q in lava for q in col): bad['lava in rock']+=1; ex.append(('lava in',b,'%02X'%r,side,c))
            if any(q not in own for row in g for q in row): bad['block from elsewhere']+=1; ex.append(('foreign',b,'%02X'%r,side))
            kinds={q for q in e if q not in lava and not blank(q)}
            if not hole and len(kinds)>3 and g[0]==g[1]==g[2]==g[3]: bad['same row repeated']+=1; ex.append(('repeat',b,'%02X'%r,side))
print('strips checked',n,'problems',dict(bad)); [print('  ',x) for x in ex[:12]]
