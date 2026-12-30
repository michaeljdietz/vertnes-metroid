import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import fc,dec,gfx,collections
fc.load(__import__('cfg').ORIG); fc.run(120)
for i in range(12): fc.run(4,'START'); fc.run(40)
R=fc.RAM; SW,MR,GM,AR=[int(x,16) for x in __import__('sys').argv[1:5]]
print('engine state',R[MR],R[GM],'area %02X'%R[AR]); bad=[];n=0
for b,idv in {1:0x10,2:0x11,4:0x12,3:0x13,5:0x14}.items():
    R[AR]=idv; R[SW]=b+1; fc.run(30); x,y=dec.rd(b,0x95D7),dec.rd(b,0x95D8)
    for r in range(dec.nrooms(b)):
        fc.poke(0x7000+y*32+x,r); R[GM]=0; R[MR]=1; fc.run(12)
        live=fc.mem(0x6000,0x400); mine=dec.room(b,r)[0]; df=[j for j in range(0x400) if live[j]!=mine[j]]; n+=1
        if df: bad.append((b,'%02X'%r,len(df),[hex(j) for j in df[:3]]))
    c=fc.chr_(); m=gfx.chr_for(b); used={t for q in range(dec.nrooms(b)) for t in dec.room(b,q)[0][:0x3C0]}
    print(dec.AREAS[b],'live area %02X'%R[AR],'x,y',R[0x50],R[0x4F],'tiles used by rooms',len(used),'graphics wrong',len({t for t in used if c[0x1000+t*16:0x1010+t*16]!=m[0x1000+t*16:0x1010+t*16]}), 'palette ok',list(fc.PAL[1:4])==gfx.pal_for(b)[1:4])
print('rooms checked',n,'mismatched',len(bad),bad[:10])
