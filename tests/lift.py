"""ride every lift both ways"""
import pilot as P,fc,gfx,numpy as np,collections,sys
from PIL import Image
P.boot(noclip=False); P.LIVE=True; R=P.R; SNAP=fc.save(); S=[]; tot=collections.Counter()
for name,b,x,y,btn in (('Brinstar>Tourian',1,3,2,'D'),('Brinstar>Norfair',1,22,11,'D'),('Brinstar>Kraid',1,7,18,'D'),('Norfair>Ridley',2,25,22,'D'),('Tourian>Brinstar',3,3,4,'U'),('Norfair>Brinstar',2,22,13,'U'),('Kraid>Brinstar',4,7,20,'U'),('Ridley>Norfair',5,25,24,'U')):
    fc.restore(SNAP); fc.poke(P.RT['TallOn'],0); P.warp(b,x,y,btn=='U'); fc.run(2)
    lift=[(R[0x320],R[0x32D],R[0x32E],R[0x32C],hex(R[0x32F]))]
    R[0x30E]=128; R[0x30D]=max(20,R[0x32D]-20); bad=0; seq=[]; n=0; shots=[]
    for k in range(900):
        P.keep(); fc.run(1,btn if k>30 else 'SEL'); fc.L.nv_render()
        if k>30 and R[0x300]!=9 and R[0x320] in(1,) and k<80: R[0x30E]=128
        st=(R[0x74],R[0x50],R[0x4F])
        if not seq or seq[-1]!=st: seq.append(st)
        if P.tall():
            s=P.state(); g=fc.bg(); n+=1
            if P.tall():
                try: e=P.expect(s); q=g!=e
                except Exception as x_: tot['odd']+=1; continue
                if q[:52].any() or q[292:].any():
                    bad+=1
                    if bad<=2: print('   ',name,k,s,'area',hex(R[0x74]),int(q[:52].sum()),int(q[292:].sum()),'act',R[0x300],R[0x320])
        if k in(60,150,230,300,380): shots.append(fc.view())
    print(name,'lift',lift,'path',[(hex(a),x_,y_) for a,x_,y_ in seq],'frames',n,'bad',bad,'end act',R[0x300],'dir',R[0x49])
    S.append(np.hstack(shots))
Image.fromarray(gfx.RGB[np.vstack([s[::2,::2] for s in S])]).save(__import__('cfg').OUT+'/a.png')
