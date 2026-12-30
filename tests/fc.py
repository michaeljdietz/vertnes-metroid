"""Drives the test core (tests/core/nvtest.c, or the old stand-in in tests/standin) and reads its memory."""
import ctypes as C, os
L=C.CDLL(__import__('cfg').CORE)
ENV=C.CFUNCTYPE(C.c_bool,C.c_uint,C.c_void_p);VID=C.CFUNCTYPE(None,C.c_void_p,C.c_uint,C.c_uint,C.c_size_t)
AS=C.CFUNCTYPE(None,C.c_int16,C.c_int16);AB=C.CFUNCTYPE(C.c_size_t,C.c_void_p,C.c_size_t);IP=C.CFUNCTYPE(None);IS=C.CFUNCTYPE(C.c_int16,C.c_uint,C.c_uint,C.c_uint,C.c_uint)
class GI(C.Structure): _fields_=[('path',C.c_char_p),('data',C.c_void_p),('size',C.c_size_t),('meta',C.c_char_p)]
btn=set(); D=C.create_string_buffer(__import__('cfg').OUT.encode())
def _env(c,d):
    if c in(9,31): C.cast(d,C.POINTER(C.c_char_p))[0]=C.cast(D,C.c_char_p); return True
    if c==10: return True
    return False
frame=[None]
def _vid(d,w,h,p):
    if d: frame[0]=(C.string_at(d,p*h),w,h,p)
cb=[ENV(_env),VID(_vid),AS(lambda l,r:None),AB(lambda d,f:f),IP(lambda:None),IS(lambda p,d,i,b:1 if p==0 and b in btn else 0)]
for n,f in zip(('environment','video_refresh','audio_sample','audio_sample_batch','input_poll','input_state'),cb): getattr(L,'retro_set_'+n)(f)
L.retro_load_game.restype=C.c_bool
B=dict(B=0,SEL=2,START=3,U=4,D=5,L=6,R=7,A=8)
NV=hasattr(L,'nvt_core')
def load(path):
    L.retro_init(); global _d; _d=C.create_string_buffer(open(path,'rb').read()); g=GI(path.encode(),C.cast(_d,C.c_void_p),len(_d)-1,None)
    assert L.retro_load_game(C.byref(g)); global RAM,NT,PAL; 
    if NV:
        L.nvt_ready(); RAM=(C.c_uint8*2048).from_address(L.nvt_ptr(0)); return
    RAM=(C.c_uint8*2048).in_dll(L,'RAM')
    NT=(C.c_uint8*2048).in_dll(L,'NTARAM'); PAL=(C.c_uint8*32).in_dll(L,'PALRAM')
def run(n=1,*b):
    btn.clear(); btn.update(B[x] for x in b)
    for _ in range(n): L.retro_run()
def pg(a): return (C.c_void_p*32).in_dll(L,'Page')[a>>11]
def peek(a): return RAM[a&2047] if a<0x2000 else C.cast(pg(a)+a,C.POINTER(C.c_uint8))[0]
def poke(a,v):
    if a<0x2000: RAM[a&2047]=v
    else: C.cast(pg(a)+a,C.POINTER(C.c_uint8))[0]=v
def mem(a,n): return C.string_at(pg(a)+a,n)
def chr_(): 
    v=(C.c_void_p*8).in_dll(L,'VPage'); return b''.join(C.string_at(v[i]+i*1024,1024) for i in range(8))
def nvinit():
    if NV: return
    _nvinit()
def _nvinit():
    L.nv_install()
    if os.environ.get('NVWATCH'):
        import atexit; run(20); C.c_int.in_dll(L,'nv_watch').value=1
        def dump():
            b=bytes((C.c_uint8*0x1000).in_dll(L,'nv_seen')); open(os.environ['NVWATCH'],'wb').write(b)
        atexit.register(dump)
def view():
    import numpy as np
    L.nv_render(); return np.frombuffer((C.c_uint8*(344*256)).in_dll(L,'nv_ix'),np.uint8).reshape(344,256).copy()
def bg():
    import numpy as np
    return np.frombuffer((C.c_uint8*(344*256)).in_dll(L,'nv_bgix'),np.uint8).reshape(344,256)&63
def oam(): return bytes((C.c_uint8*256).in_dll(L,'nv_oam'))
def save():
    n=L.retro_serialize_size(); b=C.create_string_buffer(n); assert L.retro_serialize(b,n); return b
def restore(b): L.retro_unserialize(b,len(b))
L.retro_serialize_size.restype=C.c_size_t; L.retro_serialize.argtypes=[C.c_void_p,C.c_size_t]; L.retro_serialize.restype=C.c_bool; L.retro_unserialize.argtypes=[C.c_void_p,C.c_size_t]

CANON=None
if NV:
    L.nvt_ptr.restype=C.c_void_p
    CANON=bytes(L.nvt_canon(i)&255 for i in range(64))
    def peek(a): return L.nvt_peek(a)
    def poke(a,v): L.nvt_poke(a,int(v))
    def mem(a,n): return bytes(L.nvt_peek(a+i) for i in range(n))
    def oam(): return C.string_at(L.nvt_ptr(2),256)
    def save(): b=C.create_string_buffer(L.nvt_size()); L.nvt_save(b,0); return b
    def restore(b): L.nvt_save(b,1)
