"""Guided playthrough from the title screen to the credits.
Helped: health and missiles topped up, Metroids that grab Samus pulled off, Samus steered (through walls where that is shorter). Everything else happens
because the game does it: doors shot open, items shown and picked up, lifts, bosses, statues, escape, ending."""
import pilot as P,fc,pop,area,strips,dec,sys,collections,heapq,time,gfx,numpy as np
from part import cell,items
from part2 import sides
from world import edges
R=None; T=collections.Counter(); ev=[]; LOG=open(__import__('cfg').OUT+'/quest.log','w'); shots=[]; FR=[0]; old=[None]
NC={0xE7A2:0xA6,0xE7A3:0x4B,0xE7AD:0xA6,0xE7AE:0x4B,0xE880:0xA6,0xE881:0x4B,0xE88B:0xA6,0xE88C:0x4B}
def noclip(on):
    for a,v in NC.items(): fc.poke(a,(0x38 if a in(0xE7A2,0xE7AD,0xE880,0xE88B) else 0x60) if on else v)
def say(*a): print(FR[0],*a,file=LOG,flush=True)
def check():
    FR[0]+=1; T['frames']+=1
    if not P.tall(): old[0]=None; return
    fc.L.nv_render(); s=P.state(); g=fc.bg(); T['play']+=1
    try: q=g!=P.expect(s)
    except Exception as x: T['odd place']+=1; T['odd']<3 and say('odd',s,x); return
    if q[:52].any() or q[292:].any():
        T['wrong picture']+=1
        if T['wrong picture']<12: say('PICTURE',s,int(q[:52].sum()),int(q[292:].sum()))
    a,z=pop.sprites(); vis=[(u,v) for u,v,t in a+z if 0<=v<344]; cur={}
    x0=s['x']-(1 if s['d']==3 and s['sx'] else 0); y0=s['y']-(1 if s['d']==1 and s['sy'] else 0)
    for i in range(6):
        if fc.peek(0x6AF4+i*16)==0: continue
        cx,cy=fc.peek(P.RT['EnCellX']+i),fc.peek(P.RT['EnCellX']+6+i); ex=R[0x401+i*16]+(cx-x0)*256-s['sx']; ey=R[0x400+i*16]+(cy-y0)*240-s['sy']+52
        cur[i]=(ex,ey,any(abs(u+4-ex)<=22 and abs(v+4-ey)<=22 for u,v in vis),fc.peek(0x6B02+i*16),fc.peek(0x6AF4+i*16))
    if old[0] is not None:
        for i,c in cur.items():
            if 28<c[0]<228 and 28<=c[1]<316 and c[2] and i not in old[0]: ev.append(('in',s['b'],'%02X'%(cell(s['x'],s['y']) or 0),c[3])); say('in',s,c)
        for i,o in old[0].items():
            if 28<o[0]<228 and 28<=o[1]<316 and o[2] and i not in cur and o[4] in(1,): ev.append(('out',s['b'],'%02X'%(cell(s['x'],s['y']) or 0),o[3])); say('out',s,o)
    old[0]=cur
def tick(*b):
    P.keep() if R[0x1D]==0 else None
    if R[0x1D]==0 and fc.peek(0x687A): fc.poke(0x6879,fc.peek(0x687A))
    if R[0x1D]==0 and (R[0x74]&15)==3:                        # help: Metroids that grab Samus are pulled off
        for i in range(6):
            if fc.peek(0x6AF4+i*16) and fc.peek(0x6B02+i*16)<2 and abs(R[0x401+i*16]-R[0x30E])<20 and abs(R[0x400+i*16]-R[0x30D])<28: fc.poke(0x6AF4+i*16,0); T['metroids pulled off']+=1
    fc.run(1,*b); check()
def here():
    x,y=R[0x50],R[0x4F]; d=R[0x49]; other=(R[0x30C]^R[0xFF])&1
    if d&2: x-=(d==3 and R[0xFD]!=0); return x+other,y
    y-=(d==1 and R[0xFC]!=0); return x,y+other
def b_(): return P.GA[R[0x74]&15]
def hold(y=None): 
    R[0x314]=0; R[0x308]=0; R[0x312]=0
    if y is not None: R[0x30D]=y
    if R[0x300] not in(1,2,3,5): R[0x300]=1
def busy():
    """fanfare, door or lift in progress"""
    n=0
    while (R[0x1E]!=3 or R[0x56] or R[0x59]) and n<900 and R[0x1D]==0: tick(); n+=1
    return n
def side_to(tx,y=112,limit=700,fire=False,x=None):
    """run sideways until Samus is in map column tx (and at pixel x)"""
    noclip(True); n=0; st=None; same=0
    while n<limit:
        c=here()[0]; X=R[0x30E]
        if c==tx and (x is None or abs(X-x)<=2): noclip(False) if False else None; return True
        d='R' if (c<tx or c==tx and X<(x or 0)) else 'L'
        hold(y); tick(d,*(['B'] if fire and n%10<5 else [])); n+=1
        k=(c,R[0x30E]); same=same+1 if k==st else 0; st=k
        if same>25: return False
    return False
def up_down(ty,y=112,limit=900):
    noclip(True); n=0
    while n<limit:
        c=here()[1]; Y=R[0x30D]
        if c==ty and abs(Y-y)<=4: return True
        down=c<ty or c==ty and Y<y; far=abs(c-ty)>0 or abs(Y-y)>12
        R[0x314]=0; R[0x315]=0; R[0x300]=2; R[0x308]=((4 if far else 1) if down else (0xFC if far else 0xFF)); R[0x309]=0; R[0x312]=R[0x313]=0; R[0x30E]=88 if R[0x320] else 128
        tick('A'); n+=1
    return False
def door(s):
    """shoot the door on this side open and walk through"""
    c=here(); d='R' if s>0 else 'L'; vert=not R[0x49]&2
    if not vert: side_to(c[0],112,300,x=200 if s>0 else 56)
    for n in range(700):
        noclip(R[0x56]!=0 and False); R[0x10E]=1 if fc.peek(0x687A) and n>70 else 0
        if R[0x56]==0:
            if R[0x59]: tick(d); continue
            hold(112); 
            if n<3: R[0x30E]=200 if s>0 else 56
        tick(d,*(['B'] if n%12<6 and R[0x56]==0 else []))
        if here()!=c and R[0x56]==0 and R[0x59]==0 and R[0xFD]==0: 
            T['doors']+=1; busy(); return True
    return False
SDOOR={}
def sdoor(b,p):
    if b not in SDOOR: SDOOR[b]={(x,y):{(1 if i[1]>>4==0xA else -1) for i in I if i[0]==9 and len(i)>1 and i[1]>>4 in(0xA,0xB)} for x,y,I in items(b)}
    return SDOOR[b].get(p,())
def links(b,p):
    x,y=p; n=cell(*p); sh=strips.climbs(b,n); ol,orr,dl,dr=sides(b,n)
    for s in(-1,1):
        q=(x+s,y)
        if q not in area.A[b]: continue
        m=cell(*q); o=sides(b,m)
        if ((dr or o[2]) if s>0 else (dl or o[3])) or s in sdoor(b,p) or -s in sdoor(b,q): yield q,'door',3
        elif (not sh or strips.rock(b,n)) and (not strips.climbs(b,m) or strips.rock(b,m)): yield q,'side',2+(strips.rock(b,m) and 6)   # some rock can be shot or bombed away
    if sh and not strips.rock(b,n):
        for s in(-1,1):
            q=(x,y+s)
            if q in area.A[b] and not strips.rock(b,cell(*q)) and strips.climbs(b,cell(*q)) and (edges(b,n)[0 if s<0 else 1] or edges(b,cell(*q))[1 if s<0 else 0]): yield q,'vert',1
def route(b,a,z):
    Q=[(0,a,None,None)]; seen={}
    while Q:
        c,p,fr,how=heapq.heappop(Q)
        if p in seen: continue
        seen[p]=(fr,how)
        if p==z:
            out=[]
            while p!=a: out.append((p,seen[p][1])); p=seen[p][0]
            return out[::-1]
        for q,h,w in links(b,p):
            if q not in seen: heapq.heappush(Q,(c+w,q,p,h))
    return None
def go(z):
    for tries in range(2):
        b=b_(); a=here()
        if a==z: return True
        r=route(b,a,z)
        if r is None: say('NO WAY',b,a,z); return False
        ok=True
        for p,h in r:
            c=here()
            if h=='side': ok=side_to(p[0]) and here()[1]==p[1]
            elif h=='vert': ok=up_down(p[1])
            else: ok=door(p[0]-c[0])
            if not ok or here()!=p: say('stuck',h,c,'to',p,'at',here(),'mode',R[0x49],R[0x1E]); ok=False; break
        if ok: return True
    return False
def gear(): return fc.peek(0x6878),fc.peek(0x687A),fc.peek(0x6877)
def take(p,yx,name):
    """stand at the item, shoot what covers it, touch it"""
    if not go(p): return False
    y,x=(yx>>4)*16+8,(yx&15)*16+8; g=gear(); h0=fc.peek(0x6887)
    n0=fc.peek(0x6886)
    for k in range(5):
        shaft=not R[0x49]&2; yy=min(max(y,24),215)
        if shaft: up_down(p[1],yy)
        else: side_to(p[0],yy,400,x=min(max(x-40,20),236) if k%2==0 else min(x+40,236))
        for n in range(120):
            hold(yy); R[0x10E]=1 if fc.peek(0x687A) and n>60 else 0
            tick(*(['B'] if n%10<5 else []),*(['R'] if n==0 and k%2==0 else ['L'] if n==0 else []))
        if shaft:
            noclip(True)
            for n in range(140): 
                hold(yy); 
                if abs(R[0x30E]-x)<3: break
                tick('R' if R[0x30E]<x else 'L')
        else: side_to(p[0],yy,300,x=x)
        for n in range(12): hold(yy); tick()
        busy()
        if gear()!=g or fc.peek(0x6886)!=n0 or (name=='ice beam' and g[0]&0x80 and fc.peek(0x748)==255 and k): T['items']+=1; say('got',name,p,gear()); return True
    T['items missed']+=1; say('ITEM missed',p,name,hex(yx),'screen',R[0x49],here(),R[0x30E],R[0x30D]); return True
def lift(p,btn):
    if not go(p): say('lift not reached',p); return False
    a=R[0x74]
    if R[0x49]&2: side_to(p[0],110,300,x=128)
    else: up_down(p[1],110)
    noclip(False)
    for n in range(1500):
        if R[0x300]!=9 and n<40 and R[0x320]==1: R[0x30E]=128; R[0x30D]=max(20,R[0x32D]-20); hold()
        if n==40 and R[0x300]!=9: R[0x30E]=128
        tick(*([btn] if n>20 and R[0x300]!=9 and (R[0x74]&15)==(a&15) else []))
        if R[0x1D] or ((R[0x74]&15)!=(a&15) and R[0x300]!=9 and R[0x1E]==3): break
    T['lifts']+=1; say('lift from',hex(a),'to',hex(R[0x74]),here(),'mode',R[0x1D]); return True
NAMES='bomb,high jump,long beam,screw attack,morph ball,varia,wave beam,ice beam,energy tank,missiles'.split(',')
def allitems(b,skip=()):
    L=[((x,y),i[2],NAMES[i[1]&15] if (i[1]&15)<10 else hex(i[1])) for x,y,I in items(b) for i in I if i[0]==2 and (x,y) in area.A[b]]
    again=[]; first=[l for l in L if l[2]=='morph ball']; L=[l for l in L if l not in first]
    while first or L:
        if first: t=first.pop()
        else:
            t=min(L,key=lambda l:(l in again)*500+len(route(b_(),here(),l[0]) or [0]*999)); L.remove(t)
        if t[0] in skip: continue
        if not take(*t):
            if t in again: T['items not reached']+=1; say('ITEM not reached',t)
            else: again.append(t); L.append(t)
            continue
        shots.append((t[2],fc.view()))
def boss(p,flag,x=60,d='R',jump=False):
    if not go(p): say('boss room not reached',p); return
    for k in range(9000):
        if fc.peek(flag): T['bosses']+=1; say('boss dead',p,'frame',k); break
        if jump:                                              # Kraid: from the floor, jumping, the way it is meant to be done
            if k==0: noclip(False); R[0x30E]=56; R[0x30D]=120; R[0x300]=2
            noclip(False); R[0x10E]=1; b=['B'] if k%8<4 else []
            if k%64<22: b.append('A')
            if R[0x30E]>90: b+=['L'] if k%90<20 else []
            elif k%90<6: b.append('R')
            tick(*b); continue
        noclip(True); R[0x10E]=1; by=R[0x400] if fc.peek(0x6AF4) else 120
        hold(min(max(by+(k//40%9-4)*6,40),190)); X=R[0x30E]
        tick(*(['B'] if k%8<4 else []),*(['R'] if X<x or k%90<2 else ['L'] if X>x+12 else []))
    else: say('BOSS not killed',p,'hits left',R[0x40B])
    for _ in range(300): hold(120); tick()
    busy(); shots.append(('boss',fc.view()))
def tourian():
    go((4,2))
    for n in range(1500):                                     # shoot both statues, the bridge appears
        hold(100 if n%300<150 else 130); R[0x10E]=n//100%2; side=n%600<300
        if R[0x30E]>120: tick('L',*(['B'] if n%10<5 else []))
        else: tick(*(['L'] if n%50<2 else []),*(['B'] if n%10<5 else []))
    say('statue room',here(),[hex(R[0x360+i]) for i in range(2)]); ok=go((3,2)); say('past the statues',ok,here()); lift((3,2),'D'); shots.append(('tourian',fc.view()))
    say('to Mother Brain',go((5,11)),here())
    say('brain room',go((2,11)),here())
    for n in range(12000):
        noclip(True); R[0x10E]=1
        if R[0x98]>=10 or R[0x10B]!=255 and R[0x98]==0: break
        at=here()[0]==2 and R[0xFD]<12
        hold(92 if n%700<350 else 104 if n%140<70 else 120); 
        if at: R[0x30E]=min(R[0x30E],160)
        tick(*(['L'] if not at or n%30<2 else []),*(['B'] if n%8<4 else []))
    say('brain',R[0x98],'hits',R[0x99],'timer',hex(R[0x10B]),hex(R[0x10A]),'at',here(),'frames',n); T['bosses']+=R[0x10B]!=255; shots.append(('brain dead',fc.view()))
    for n in range(400): hold(112); tick()
    say('out',door(-1),here()); say('shaft',go((1,3)),here(),'timer',hex(R[0x10B])); shots.append(('escape',fc.view())); lift((1,3),'U'); say('ending?',R[0x1D],R[0x1E],R[0x1F])
    last=None
    for n in range(12000):
        fc.run(1); FR[0]+=1; T['ending frames']+=1
        if n%1500==700: fc.L.nv_render(); shots.append(('ending',fc.view()))
if __name__=='__main__':
    t0=time.time(); fc.load(P.os.environ.get('NVROM',__import__('cfg').VERT)); fc.nvinit(); R=P.R=fc.RAM; P.LIVE=True; fc.run(200)
    for i in range(30):
        fc.run(4,'START'); fc.run(30)
        if R[0x1D]==0: break
    while R[0x1E]!=3: fc.run(1)
    say('start',here())
    if len(sys.argv)>1:                                       # practice: straight to the last part (same ROM as the saved run only)
        fc.restore(fc.C.create_string_buffer(open(__import__('cfg').OUT+'/quest_mid.sav','rb').read())); fc.poke(P.RT['TallOn'],0); fc.poke(0x687B,1); fc.poke(0x687C,2); tourian(); print(dict(T)); sys.exit()
    allitems(1,skip=[]); say('Brinstar items done',dict(T))
    lift((22,11),'D'); allitems(2); say('Norfair done',dict(T))
    lift((25,22),'D'); allitems(5,skip=[(15,29)]); boss((17,29),0x687C); take((15,29),0x66,'energy tank'); say('Ridley done',dict(T))
    lift((25,24),'U'); lift((22,13),'U'); lift((7,18),'D'); allitems(4); boss((8,29),0x687B,jump=True); say('Kraid done',dict(T)); lift((7,20),'U')
    SN=fc.save(); open(__import__('cfg').OUT+'/quest_mid.sav','wb').write(bytes(SN))
    tourian()
    print(dict(T),collections.Counter(ev),'%.0f s'%(time.time()-t0))
    from PIL import Image,ImageDraw
    S=shots[-24:]; im=Image.new('RGB',(12*132,((len(S)+11)//12)*190),'#333'); dr=ImageDraw.Draw(im)
    for i,(n,v) in enumerate(S): im.paste(Image.fromarray(gfx.RGB[v[::2,::2]]),(i%12*132,i//12*190+14)); dr.text((i%12*132,i//12*190),n,fill='white')
    im.save(__import__('cfg').OUT+'/quest.png')
