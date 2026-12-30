import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import fc,random,sys
# which cartridge RAM does the original game ever touch in $7400-$7FFF?
fc.load(__import__('cfg').ORIG); fc.nvinit(); fc.run(1)
base=fc.mem(0x7400,0xC00); random.seed(1)
for i in range(0xC00): pass
fc.run(120)
for i in range(12): fc.run(4,'START'); fc.run(40)
for i in range(0xC00): fc.poke(0x7400+i,0xA5)
for i in range(4000): fc.run(random.randint(5,60),*random.sample(['L','R','R','A','B','U','D'],2))
m=fc.mem(0x7400,0xC00); print('changed bytes after ~2 hours of play:',[hex(0x7400+i) for i in range(0xC00) if m[i]!=0xA5][:20], 'map pos',fc.RAM[0x50],fc.RAM[0x4F])
