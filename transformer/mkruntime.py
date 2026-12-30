"""Assemble runtime.s and write runtime_bin.h (only needed after changing runtime.s; needs cc65)."""
import subprocess,struct,os,tempfile
os.chdir(os.path.dirname(os.path.abspath(__file__))); T=tempfile.mkdtemp()
subprocess.check_call(['ca65','runtime.s','-o',T+'/rt.o','-l',T+'/rt.lst']); subprocess.check_call(['ld65','-C','runtime.cfg',T+'/rt.o','-Ln',T+'/rt.lbl'])
names='NmiHook WorldHook ShotHook HudHook PartHook VisHook EnHook RoomHook SlotHook NmiMain TallOn SQN SQX SQY SQYH SQT SQA EnCellX DmaHook VARSEND'.split()
v=struct.unpack('<%dH'%len(names),open('runtime.info','rb').read())
def arr(n,d): return 'static const unsigned char %s[%d] = {\n%s\n};\n'%(n,len(d),'\n'.join('  '+','.join('0x%02X'%x for x in d[i:i+24])+',' for i in range(0,len(d),24)))
o='/* made by mkruntime.py from runtime.s - do not edit */\n'+''.join('#define RT_%s 0x%04Xu\n'%x for x in zip(names,v))
lo,hi,b7=[open('runtime.'+x,'rb').read() for x in('low','high','b7')]
ram=lo.ljust(0x400,b'\0')+hi
open('runtime_bin.h','w').write(o+arr('rt_ram',ram)+arr('rt_b7',b7))
for f in('runtime.low','runtime.high','runtime.b7','runtime.info'): os.remove(f)
print('RAM code',len(lo),'of 1008 +',len(hi),'of 1536, bank 7 code',len(b7),'of 1536, variables end at %04X'%v[-1])
