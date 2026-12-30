import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import sys,pilot as P,fc,ctypes as C,numpy as np
N='UpdateEnemies Projectiles Samus AreaRoutine Elevator Statues FA9D FC65 F93B(shots) FBDD EnterDoor DoorDisplay Tiles F034(crash) DisplayBar FAF2 MissileTgl Items FDE3+wait'.split()
P.boot(sys.argv[1]); R=P.R; S=fc.save(); T=np.zeros(64); steps=0; pr=(C.c_uint32*64).in_dll(fc.L,'nv_prof')
for (b,x,y) in ((4,8,17),(3,3,4),(1,30,3),(1,11,2),(4,7,20)):
    fc.restore(S)
    if 'mv.nes' in sys.argv[1]: fc.poke(P.RT['TallOn'],0)
    P.warp(b,x,y,True); fc.run(3); a=np.array(pr[:]); f0=R[0x2D]
    for _ in P.fly(0,3,240,'A'): steps+=(R[0x2D]-f0)&255; f0=R[0x2D]
    T+=np.array(pr[:]).astype(float)-a
print('steps',steps,' '.join('%s=%d'%(N[i] if i<len(N) else i,T[i]/steps) for i in range(20) if T[i]))
