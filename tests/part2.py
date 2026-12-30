import dec,collections
from part import cell,items
from world import edges
EL={}
ELEV={1:1,2:1,3:None,4:1,5:1}   # rails-only elevator rooms
from mock import macs
SD={}
def sides(b,n):
    if (b,n) not in SD:
        r,_,e=dec.room(b,n); m=macs(r); op=lambda c:sum(all(t==255 for t in m[k][c][0]) for k in range(2,13))
        d=[x[1]>>4 for x in e if x[0]==2]
        SD[b,n]=(op(0)>0,op(15)>0,0xB in d,0xA in d)     # open left/right, door left/right
    return SD[b,n]
def flood(b,seeds):
    seen=set(); q=list(seeds)
    while q:
        p=q.pop(); n=cell(*p)
        if p in seen or n is None or n>=dec.nrooms(b): continue
        seen.add(p); x,y=p
        if n==ELEV[b]: 
            continue
        t,bo=edges(b,n); ol,orr,dl,dr=sides(b,n)
        for dx in(-1,1):
            v=cell(x+dx,y)
            if v is None or v>=dec.nrooms(b): continue
            o=sides(b,v)
            if (dx<0 and (ol or dl) and (o[1] or o[3])) or (dx>0 and (orr or dr) and (o[0] or o[2])): q.append((x+dx,y))
        if not(ol or orr) or n in EL.get(b,()):
            if t and cell(x,y-1) is not None: q.append((x,y-1))
            if bo and cell(x,y+1) is not None: q.append((x,y+1))
    return seen
A={}
for b in dec.AREAS: A[b]=flood(b,[(dec.rd(b,0x95D7),dec.rd(b,0x95D8))])
if __name__=='__main__':
    own=collections.defaultdict(set)
    for b in A:
        for p in A[b]: own[p].add(b)
    for y in range(1,31): print('%2d '%y+' '.join(('..' if cell(x,y) is None else ''.join(str(b) for b in sorted(own[x,y])) or '??').ljust(2) for x in range(32)))
    print({b:len(A[b]) for b in A})
    for b in dec.AREAS:
        try: I=[(x,y) for x,y,_ in items(b)]
        except Exception: continue
        print(dec.AREAS[b],'item cells not in partition',[p for p in I if p not in A[b]])
