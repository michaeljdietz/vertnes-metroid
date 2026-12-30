import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import dec,gfx,numpy as np
from PIL import Image,ImageDraw
for b in dec.AREAS:
    T=gfx.tiles(b);P=gfx.pal_for(b); n=dec.nrooms(b); W=12; H=(n+W-1)//W
    s=Image.new('RGB',(W*132,H*134),'#444');d=ImageDraw.Draw(s)
    for i in range(n):
        im=Image.fromarray(gfx.RGB[gfx.draw(dec.room(b,i)[0],T,P)]).resize((128,120)); x,y=i%W*132,i//W*134; s.paste(im,(x,y+12)); d.text((x,y),'%02X'%i,fill='white')
    s.save(__import__('cfg').OUT+'/at%d.png'%b); print(b,s.size)
# full map for every area interpretation of a cell is ambiguous: print doors too
