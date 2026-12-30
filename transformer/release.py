"""Builds the programs for every computer from one place:  python3 transformer/release.py   (needs: pip install ziglang)
Writes downloads/*.zip"""
import subprocess,sys,os,struct,zipfile,hashlib
D=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(D,'..','build','release'); os.makedirs(R,exist_ok=True); Z_OUT=os.path.join(D,'..','downloads')
def cc(target,out,*x):
    subprocess.check_call([sys.executable,'-m','ziglang','cc','-target',target,'-O2','-Wall',*x,'-o',os.path.join(R,out),os.path.join(D,'vertnes_metroid.c')])
def universal(out,parts):
    """one Mac program for Apple silicon and Intel"""
    d=[open(os.path.join(R,p),'rb').read() for p in parts]; off=16384; h=struct.pack('>II',0xCAFEBABE,len(d)); body=b''; pos=off
    for b in d:
        cpu,sub=struct.unpack('<II',b[4:12]); h+=struct.pack('>IIIII',cpu,sub,pos,len(b),14); pad=-len(b)%16384; body+=b+b'\0'*pad; pos+=len(b)+pad
    open(os.path.join(R,out),'wb').write(h.ljust(off,b'\0')+body)
    for p in parts: os.remove(os.path.join(R,p))
N='vertnes-metroid'
import ziglang
MUSL=open(os.path.join(os.path.dirname(ziglang.__file__),'lib','libc','musl','COPYRIGHT'),'rb').read()
cc('x86_64-windows-gnu',N+'.exe','-s','-Wl,--subsystem,console')
cc('aarch64-macos.11.0','m1'); cc('x86_64-macos.10.13','m2'); universal(N+'-mac',('m1','m2'))
cc('x86_64-linux-musl',N+'-linux','-s','-static')
cc('arm-linux-musleabihf',N+'-pi','-s','-static','-mcpu=arm1176jzf_s')      # every Raspberry Pi, 32 and 64 bit
START={'windows':'''1. Unpack this zip into a folder.
2. Copy your Metroid (USA) .nes file into the same folder.
3. Double-click vertnes-metroid.exe.
   If Windows shows "Windows protected your PC": More info, then Run anyway.
''','mac':'''1. Unpack this zip into a folder.
2. Copy your Metroid (USA) .nes file into the same folder.
3. Double-click vertnes-metroid. The first time, macOS refuses because the program is not
   signed by Apple: open System Settings > Privacy & Security, scroll down, Open Anyway.
''','linux':'''1. Unpack this zip into a folder.
2. Copy your Metroid (USA) .nes file into the same folder.
3. In a terminal in that folder: ./vertnes-metroid
''','retropie':'''1. Unpack this zip into a folder on the Raspberry Pi.
2. Copy your Metroid (USA) .nes file into the same folder.
3. In a terminal in that folder: ./vertnes-metroid
You can also do this on a Windows or Mac computer and copy only the new game file to the Pi.
'''}
END='''
The new game is "Metroid (Vertical).nes" in the same folder. Your file is not changed.
It only runs on the vertical NES core: https://github.com/michaeljdietz/vertnes-libretro
More: https://github.com/michaeljdietz/vertnes-metroid
'''
for k,f,n in (('windows',N+'.exe',N+'.exe'),('mac',N+'-mac',N),('linux',N+'-linux',N),('retropie',N+'-pi',N)):
    z=os.path.join(Z_OUT,'%s-%s.zip'%(N,k)); b=open(os.path.join(R,f),'rb').read(); t=(START[k]+END)
    if k=='windows': t=t.replace('\n','\r\n')
    with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as Z:
        files=[(n,b,0o755),('README.txt',t.encode(),0o644)]
        if k in ('linux','retropie'): files.append(('LICENSE-musl.txt',MUSL,0o644))      # the C library inside these two
        for name,data,mode in files:
            i=zipfile.ZipInfo(name,(2026,12,29,12,0,0)); i.external_attr=(0o100000|mode)<<16; i.create_system=3; i.compress_type=zipfile.ZIP_DEFLATED; Z.writestr(i,data)
    print(os.path.basename(z),len(open(z,'rb').read()),hashlib.sha256(open(z,'rb').read()).hexdigest()[:16])
