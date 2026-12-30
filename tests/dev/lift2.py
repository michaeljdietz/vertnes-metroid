import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import pilot as P,fc,gfx,numpy as np
from PIL import Image
P.boot(noclip=False); R=P.R; P.warp(1,7,18,False); fc.run(2); R[0x30E]=128; R[0x30D]=111; S=[]; last=None; run=0; info=[]
for k in range(520):
    P.keep(); fc.run(1,'D' if k>30 else 'SEL'); v=fc.view()
    key=(R[0x74],R[0x320],fc.L.nv_bg_on(),P.tall(),bytes(v[52:292].tobytes())==bytes(1),R[0x1E],R[0x23],int(v[60:280].max()),fc.L.nv_bg_on())
    if key!=last: info.append((k,)+key+(R[0xFC],R[0x4F])); last=key; S.append(v)
print(len(S)); [print(i) for i in info]
Image.fromarray(gfx.RGB[np.hstack([np.pad(s[::2,::2],((0,0),(0,4))) for s in S[-14:]])]).save(__import__('cfg').OUT+'/a.png')
