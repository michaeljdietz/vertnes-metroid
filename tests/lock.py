"""menus and text: run one ROM with fixed inputs, write a hash of each picture (game's own 256x240 part) and some state"""
import sys,fc,hashlib,numpy as np
rom,out=sys.argv[1:3]; fc.load(rom); fc.nvinit(); R=fc.RAM; f=open(out,'w')
def step(n,*b):
    for _ in range(n):
        fc.run(1,*b); v=fc.view()[52:292]; f.write('%s %d %d %d\n'%(hashlib.md5(v.tobytes()).hexdigest()[:12],fc.L.nv_is_on(),R[0x1D],R[0x1E]))
step(9000)                                   # title, story text and the attract loop
step(4,'START'); step(60); step(4,'D'); step(20); step(4,'SEL'); step(20); step(4,'START'); step(120)     # continue -> password page
import random; random.seed(3)
for i in range(60): step(4,random.choice(['L','R','U','D'])); step(6); step(4,random.choice(['A','A','B'])); step(6)
step(4,'START'); step(200)                   # wrong password message
step(400)
