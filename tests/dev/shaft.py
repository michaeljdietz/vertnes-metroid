import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import dec
from world import edges,own
# vertical travel happens only in rooms with an opening at top or bottom that leads to a real room
seen={}
for (x,y),bs in own.items():
    for b in bs:
        n=dec.MAP[y*32+x]; t,bo=edges(b,n)
        if len(t)>=6 or len(bo)>=6: seen.setdefault((b,n),[]).append((x,y))
tot=near=0
for (b,n),c in sorted(seen.items()):
    e=[(t[0],t[1],t[2]&63,t[3]>>4) for t in dec.room(b,n)[2] if t[0]==1]; o=[t for t in dec.room(b,n)[2] if t[0]!=1]
    nr=[q for q in e if q[3]<=3 or q[3]>=11]; tot+=len(e); near+=len(nr)
    print(dec.AREAS[b][:4],'%02X'%n,'cells',len(c),'openT',len(edges(b,n)[0]),'openB',len(edges(b,n)[1]),'enemies(slot,type,row)',[q[1:] for q in e],'other',o)
print('enemies in shaft rooms',tot,'within 60 lines of a room border',near)
