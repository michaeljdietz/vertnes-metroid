import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import sys,fc,dec,gfx,collections
base=bytearray(open(__import__('cfg').ORIG,'rb').read())
pat=bytes([0xA9,0x10,0x20,0x18,0xCA]); f=16+7*0x4000; i=base.index(pat,f); assert base.count(pat)==1
import re
bt=[m.start() for m in re.finditer(bytes([2,3,5,4,6]),bytes(base)) if m.start()>=f]; print('bank table at',[hex(q-f+0xC000) for q in bt]); assert len(bt)==1; bt=bt[0]
ids={1:0x10,2:0x11,4:0x12,3:0x13,5:0x14}
bad=[];n=0;chrbad=collections.Counter();first=True;st=collections.Counter()
for b,idv in ids.items():
    x,y=dec.rd(b,0x95D7),dec.rd(b,0x95D8)
    for r in range(dec.nrooms(b)):
        d=bytearray(base); d[bt]=b+1; d[16+0x253E+y*32+x]=r
        open(__import__('cfg').OUT+'/v.nes','wb').write(d)
        if not first: fc.L.retro_unload_game()
        first=False; fc.load(__import__('cfg').OUT+'/v.nes'); fc.run(100)
        ok=False
        for k in range(14):
            fc.run(4,'START'); fc.run(26)
            if fc.RAM[0x1E]==3 and fc.RAM[0x1D]==0: ok=True;break
        fc.run(2); live=fc.mem(0x6000,0x400); mine=dec.room(b,r)[0]; df=[j for j in range(0x400) if live[j]!=mine[j]]
        n+=1; st[(fc.RAM[0x1E],fc.RAM[0x1D])]+=1
        if df: bad.append((b,'%02X'%r,ok,len(df),[hex(j) for j in df[:4]]))
        if r==0:
            c=fc.chr_(); m=gfx.chr_for(b); print(dec.AREAS[b],'background graphics bytes differing',sorted({'%02X'%(j>>4) for j in range(4096) if c[0x1000+j]!=m[0x1000+j]})[:40], 'used by rooms:',len({t for q in range(dec.nrooms(b)) for t in dec.room(b,q)[0][:0x3C0]}&{j>>4 for j in range(4096) if c[0x1000+j]!=m[0x1000+j]}))
print('states',st); print('rooms checked',n,'mismatched',len(bad),bad[:12])
