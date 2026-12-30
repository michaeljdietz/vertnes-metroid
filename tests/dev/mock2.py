import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import mock,numpy as np,gfx
from PIL import Image,ImageDraw,ImageFont
def fill(edge,n):
    blank=[all(t==255 for t in e[0]) for e in edge]; out=[]
    T=mock.CT; solid=lambda e:255 not in e[0] and min((T[t]!=0).mean() for t in e[0])>.12
    runs=lambda c:edge[c]==edge[c-1] if c else edge[0]==edge[1]
    same=max(sum(e==q for e in edge) for q in edge); lava=[q for q in edge if sum(e==q for e in edge)==same][0] if same>=8 else None
    good=[e for e in edge if solid(e) and e!=lava] or edge
    for k in range(1,n+1):
        out.append([e if blank[c] or e==lava else good[(c*1+5*k)%len(good)] if len(good)>1 else good[0] for c,e in enumerate(edge)])
    return out
mock.fill=fill
def cor(b,x,y,sx): mock.CT=gfx.tiles(b); return mock.corridor(b,x,y,sx,'rock')
P=[('Start of the game',cor(1,2,14,120)),('Norfair, over lava',cor(2,14,11,60)),('Vertical shaft',mock.shaft(1,11,5,215))]
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
s=Image.new('RGB',(3*532+4,344*2+44),'#222');d=ImageDraw.Draw(s)
for i,(t,im) in enumerate(P):
    s.paste(Image.fromarray(gfx.RGB[im]).resize((512,688),0),(i*532+14,40)); d.text((i*532+16,8),t,fill='white',font=f)
    for yy in(52,292):
        for xx in range(0,512,24): d.line((i*532+14+xx,40+yy*2,i*532+26+xx,40+yy*2),fill='#ff4040',width=3)
s.save(__import__('cfg').OUT+'/metroid-tall-view-mockup.png')
