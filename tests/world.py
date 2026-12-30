import dec,collections
from mock import macs
M=dec.MAP
ED={}
def edges(b,n):
    if (b,n) not in ED:
        m=macs(dec.room(b,n)[0]); o=lambda row:[c for c in range(16) if all(t==255 for t in row[c][0])]
        ED[b,n]=(o(m[0]),o(m[14]))
    return ED[b,n]
def cell(x,y): v=M[y*32+x] if 0<=x<32 and 0<=y<32 else 255; return None if v==255 else v
own={}
def flood(b):
    q=[(dec.rd(b,0x95D7),dec.rd(b,0x95D8))]; seen=set(q)
    while q:
        x,y=q.pop(); n=cell(x,y)
        if n is None or n>=dec.nrooms(b): own.setdefault('bad',[]).append((b,x,y,n)); continue
        own.setdefault((x,y),set()).add(b); t,bo=edges(b,n)
        for dx,dy in((1,0),(-1,0),(0,1),(0,-1)):
            p=(x+dx,y+dy); v=cell(*p)
            if v is None or p in seen or v>=dec.nrooms(b): continue
            if dy==1 and not bo: continue
            if dy==-1 and not t: continue
            seen.add(p); q.append(p)
for b in dec.AREAS: flood(b)
bad=own.pop('bad',[])
print('cells on map',sum(v!=255 for v in M),'reached',len(own),'claimed by 2+ areas',[(k,sorted(v)) for k,v in own.items() if len(v)>1][:20],'bad',bad)
print('not reached',[(x,y,'%02X'%cell(x,y)) for y in range(32) for x in range(32) if cell(x,y) is not None and (x,y) not in own])
if __name__=='__main__':
    st=collections.Counter(); ex=collections.defaultdict(list)
    for (x,y),bs in own.items():
        b=min(bs); n=cell(x,y)
        for side,dy in((0,-1),(1,1)):
            op=edges(b,n)[side]; v=cell(x,y+dy); same=(x,y+dy) in own and b in own[(x,y+dy)]
            if not op: k='solid edge: rock fill'
            elif v is not None and same and edges(b,v)[1-side]: k='open, opens into real room'
            elif v is not None and same: k='open, real room there but solid edge'
            else: k='open but nothing there'
            st[k]+=1
            if k.startswith('open') and 'opens into' not in k: ex[k].append('%s%02X@%d,%d%s'%(dec.AREAS[b][0]+dec.AREAS[b][2],n,x,y,'^v'[side]))
    for k,v in st.items(): print(v,k)
    for k,v in ex.items(): print(k,len(v),v[:60])
