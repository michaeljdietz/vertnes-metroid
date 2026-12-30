import pilot as P,fc,gfx,sys,pickle,hashlib,numpy as np
from PIL import Image
rom,out=sys.argv[1:3]; mv=__import__('os').path.realpath(rom)==__import__('os').path.realpath(__import__('cfg').VERT); P.boot(rom); P.LIVE=True; R=P.R; fc.C.c_int.in_dll(fc.L,'nv_fast').value=1
log=[]; ev=[]; last=None; tot=dict(frames=0,bad=0,odd=0); shots=[]
def rec():
    global last
    t=P.tall()
    if mv: 
        fc.L.nv_render()
        if t:
            s=P.state(); g=fc.bg(); tot['frames']+=1
            try:
                w=int((g!=P.expect(s))[:52].sum()+(g!=P.expect(s))[292:].sum())
                if w: tot['bad']+=1; (tot['bad']<4 and print('  picture',len(log),s,w))
            except Exception as x: tot['odd']+=1
    v=fc.view()[52:292] if not t else None
    log.append((R[0x1D],R[0x1E],R[0x50],R[0x4F],R[0xFC],R[0xFD],R[0x98],R[0x10B],R[0x10A],R[0x30D],R[0x30E],R[0x300],R[0x1F], hashlib.md5(v.tobytes()).hexdigest()[:8] if R[0x1D] and v is not None else ''))
    key=(R[0x98],R[0x1D],R[0x1E],R[0x10B]!=255,(R[0x50],R[0x4F]) if not R[0x1D] else 0,R[0x1F] if R[0x1D] else 0)
    if key!=last: ev.append((len(log),)+key); last=key; (mv and shots.append((len(log),fc.view())))
# Ridley: last hit
P.warp(5,17,29,False); fc.poke(0x6878,0xFF); R[0x2E]=17; R[0x2F]=99; R[0x2D]=0; R[0x30E]=56; R[0x30D]=88
for k in range(900):
    P.keep(); fc.poke(0x6879,200); fc.poke(0x687A,200); R[0x10E]=1; R[0x314]=0; R[0x308]=0; R[0x30D]=90; R[0x40B]=min(R[0x40B],1) if k>200 else R[0x40B]
    fc.run(1,*(['B'] if k%8<4 else []),*(['R'] if k<3 else [])); rec()
    if fc.peek(0x687C) or fc.peek(0x687B): break
print('Ridley statue flag',fc.peek(0x687C),'kraid',fc.peek(0x687B),'after',k)
fc.run(300)
# Mother Brain: last hit, then run
P.warp(3,3,11,False); R[0x2E]=17; R[0x2F]=99; R[0x2D]=0; R[0x30E]=150
for k in range(1500):
    P.keep(); fc.poke(0x6879,200); R[0x10E]=1; R[0x6C]=R[0x6D]=0; R[0x314]=0; R[0x308]=0; R[0x30D]=104 if k%60<30 else 120
    if R[0x99]<31 and R[0x98]==1 and R[0x50]==2: R[0x99]=31
    at=R[0x50]==2 and R[0xFD]<8
    if at: R[0x30E]=150
    if R[0x300] not in(1,2) and R[0x300]<5: R[0x300]=1
    fc.run(1,*(['L'] if not at or k%30<2 else []),*(['B'] if k%10<5 else [])); rec()
    if R[0x98]>=10 and R[0x10B]!=255: break
print('brain state',R[0x98],'timer',hex(R[0x10B]),hex(R[0x10A]),'after',k)
for _ in P.walk('L',700,y=112): 
    rec()
    if R[0x50]==1 and R[0xFD]==0: break
print('at',R[0x50],R[0x4F],'dir',R[0x49])
R[0x49]=0; R[0xFA]=0x2F; R[0x30E]=128
for _ in P.fly(0,0xFC,900,'A'):
    rec()
    if R[0x4F]==3 and R[0xFC]==0: break
print('top',R[0x50],R[0x4F],'lift',R[0x320],hex(R[0x32F]),R[0x32D],'timer',hex(R[0x10B]))
R[0x308]=0; R[0x30D]=R[0x32D]-20; R[0x30E]=128; R[0x300]=0; R[0x314]=0; R[0x30C]=R[0x32C]
for a,v in ((0xE7A2,0xA6),(0xE7A3,0x4B),(0xE7AD,0xA6),(0xE7AE,0x4B)): fc.poke(a,v)
for k in range(9000):
    P.keep() if not R[0x1D] else None; fc.run(1,*(['U'] if k>20 and not R[0x1D] else [])); rec()
print('end mode',R[0x1D],R[0x1E],'title routine',R[0x1F]); print(tot,len(log)); print([e for e in ev][-40:])
pickle.dump(log,open(out,'wb'))
if mv:
    pick=[s for s in shots][-16:]; Image.fromarray(gfx.RGB[np.hstack([np.pad(s[::2,::2],((0,0),(0,4))) for _,s in pick])]).save(__import__('cfg').OUT+'/a.png')
