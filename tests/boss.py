import pilot as P,fc,gfx,sys,pickle,numpy as np
from PIL import Image
rom,which,out=sys.argv[1:4]; mv=__import__('os').path.realpath(rom)==__import__('os').path.realpath(__import__('cfg').VERT); P.boot(rom,noclip=(which=='mb')); P.LIVE=True; R=P.R
b,x,y,sx,sy,d={'kraid':(4,8,29,56,120,'R'),'ridley':(5,17,29,56,120,'R'),'mb':(3,5,11,60,120,'L')}[which]
P.warp(b,x,y,False); fc.poke(0x6878,0xFF); R[0x30E]=sx; R[0x30D]=sy; fc.C.c_int.in_dll(fc.L,'nv_fast').value=1; R[0x2E]=17; R[0x2F]=99; R[0x2D]=0; log=[]; bad=0; n=0; shots=[]; ev=[]; last=None; hp=[]
for k in range(4200 if which=='mb' else 2600):
    P.keep(); fc.poke(0x6879,200); fc.poke(0x687A,200); R[0x10E]=1
    if which=='mb':
        R[0x6C]=R[0x6D]=0; R[0x314]=0; R[0x308]=0; R[0x30D]=88 if k%700<350 else 120
        if R[0x50]==2 and R[0xFD]<8: R[0x30E]=150
        if R[0x300] not in(1,2) and R[0x300]<5: R[0x300]=1
        btn=['L'] if not(R[0x50]==2 and R[0xFD]<8) else (['L'] if k%30<2 else [])
        btn+=['B'] if k%10<5 else []
    else:
        btn=[d] if k%90<6 else []
        if k%64<22: btn.append('A')
        if k%8<4: btn.append('B')
        if R[0x30E]>90: btn=[c for c in btn if c!=d]+(['L'] if k%90<20 else [])
    fc.run(1,*btn)
    st=(R[0x50],R[0x4F],R[0xFD],R[0xFC],R[0x30E],R[0x30D],R[0x300],R[0x1E],R[0x1D],R[0x98],fc.peek(0x687B),fc.peek(0x687C),R[0x10B],R[0x10A],R[0x2E],tuple(R[0x400+i*16] for i in range(12)),tuple(fc.peek(0x6AF4+i*16) for i in range(12)))
    log.append(st); key=(R[0x98],fc.peek(0x687B),fc.peek(0x687C),R[0x1E],R[0x1D],R[0x10B]!=255)
    if key!=last: ev.append((k,)+key); last=key
    if mv:
        fc.L.nv_render()
        if P.tall():
            s=P.state(); g=fc.bg(); n+=1
            try: e=P.expect(s); q=g!=e; w=int(q[:52].sum()+q[292:].sum())
            except Exception: w=-1
            if w: bad+=1; (bad<3 and print('  picture',k,s,w))
        if k%(len(log) and 260)==130: shots.append(fc.view())
pickle.dump(log,open(out,'wb'))
if mv: print(which,'frames',n,'wrong pictures',bad,'events (frame, brain, kraid, ridley, routine, mode, timer on)',ev[:16]); Image.fromarray(gfx.RGB[np.hstack([np.pad(s,((0,0),(0,6))) for s in shots[:6]])]).save(__import__('cfg').OUT+'/boss_%s.png'%which)
