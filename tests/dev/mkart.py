import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import pilot as P,fc,gfx,numpy as np,os
from PIL import Image
O=os.path.join(__import__('cfg').UP,'art',''); os.makedirs(O,exist_ok=True)
fc.load(P.fc and __import__('cfg').VERT); fc.nvinit(); P.R=R=fc.RAM; best=None
fc.run(60)
for i in range(900):
    fc.run(1); v=fc.view(); v[v==13]=15
    s=int((v[95:170]!=15).sum())
    if best is None or s>best[0]+200: best=(s,i,v)
v=best[2]; im=Image.fromarray(gfx.RGB[v]); im.save(O+'title_256x344.png'); print('title frame',best[1])
rows=np.where((v[90:172]==v[140,60]).any(1))[0]; c=v[112:168]; cols=np.bincount(c.ravel(),minlength=64); cols[15]=0; k=int(cols.argmax()); ys,xs=np.where(v[90:175]==k); box=(xs.min()-1,ys.min()+89,xs.max()+2,ys.max()+92); print('logo colour',k,box)
x0,y0,x1,y1=box; M=(v==k); lum=lambda n:int(gfx.RGB[n].sum()); top=(lum(k),k)
for i in range(1500):
    fc.run(1); w=fc.view(); w[w==13]=15; c=w[y0:y1,x0:x1][M[y0:y1,x0:x1]]
    if len(np.unique(c))==1 and lum(c[0])>top[0] and c[0]!=15 and c[0]&15 not in(0,): top=(lum(c[0]),int(c[0]))
print('brightest',top); v=v.copy(); v[y0:y1,x0:x1][M[y0:y1,x0:x1]]=top[1]; k2=top[1]
a=np.zeros((344,256,4),np.uint8); a[...,:3]=gfx.RGB[v]; a[...,3]=np.where(M,255,0); L=Image.fromarray(a).crop(box); s=min(196/L.width,68/L.height); L=L.resize((round(L.width*s),round(L.height*s)),Image.LANCZOS); C=Image.new('RGBA',(200,72)); C.paste(L,((200-L.width)//2,(72-L.height)//2)); C.save(O+'logo_200x72.png')
P.boot(noclip=False); P.R=R=fc.RAM; P.warp(1,11,2,True); 
for _ in P.fly(0,3,95,'A'): pass
fc.run(8,'R'); g=Image.fromarray(gfx.RGB[fc.view()]); g.save(O+'gameplay_256x344.png'); g.crop((0,60,256,316)).resize((204,204),Image.LANCZOS).save(O+'screenshot_204x204.png')
S=Image.new('RGB',(800,360),'#345'); x=8
for n in('title_256x344','gameplay_256x344','screenshot_204x204'): i=Image.open(O+n+'.png'); S.paste(i,(x,8)); x+=i.width+8
S.paste(C,(570,240),C); S.save(__import__('cfg').OUT+'/a.png')
