import sys,pilot as P,fc,tour,collections
P.boot(sys.argv[1]); R=P.R; S=fc.save(); T=P.RT['TallOn']; mv=__import__('os').path.realpath(sys.argv[1])==__import__('os').path.realpath(__import__('cfg').VERT); o={}
for (b,p,n,shaft) in tour.runs():
    if not shaft or n<3: continue
    fc.restore(S); 
    if mv: fc.poke(T,0)
    P.warp(b,p[0],p[1],True); fc.run(3); f0=R[0x2D]; c=0; k=0
    for _ in P.fly(0,3,240,'A'): c+=(R[0x2D]-f0)&255; f0=R[0x2D]
    o[(b,p)]=c
print(' '.join('%d:%s=%d'%(k[0],'%d,%d'%k[1],v) for k,v in o.items()), 'TOTAL',sum(o.values()),'of',240*len(o))
