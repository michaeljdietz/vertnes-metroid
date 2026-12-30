"""Metroid room decoder straight from ROM."""
R=open(__import__('cfg').ORIG,'rb').read()[16:]
AREAS={1:'Brinstar',2:'Norfair',3:'Tourian',4:'Kraid',5:'Ridley'}
def rd(b,a): return R[(b*0x4000+a-0x8000) if a<0xC000 else (7*0x4000+a-0xC000)]
def w(b,a): return rd(b,a)|rd(b,a+1)<<8
MAP=R[0x253E:0x253E+0x400]
def ptrs(b): return [w(b,0x9598+2*i) for i in range(4)]
def room(b,n):
    _,rt,st,mc=ptrs(b); p=w(b,rt+2*n); ram=bytearray([255]*0x400); pal=rd(b,p); p+=1
    ram[0x3C0:]=bytes([(pal&3)*0x55]*64); ents=[]
    while True:
        v=rd(b,p)
        if v==0xFF: return ram,pal,ents
        if v==0xFD: break
        if v==0xFE: p+=1; continue
        s=w(b,st+2*rd(b,p+1)); op=rd(b,p+2); p+=3
        base=(v>>4)*0x40+(v&15)*2
        while rd(b,s)!=0xFF:
            h=rd(b,s); n_=h&15 or 16; a=base+(h>>4)*2; 
            for k in range(n_):
                if a>=0x3A0+0x20 or a+0>=0x3C0: break
                m=rd(b,s+1+k)*4
                for q,o in enumerate((0,1,0x20,0x21)): 
                    ram[a+o]=rd(b,(mc+((m+q)&255)))
                if op!=pal:
                    r,c=a>>5,a&31; i=0x3C0+(r>>2)*8+(c>>2); sh=((r&2)<<1)|(c&2); ram[i]=ram[i]&~(3<<sh)|((op&3)<<sh)
                a+=2
                if a&31==0: break
            s+=1+n_; base+=0x40
    p+=1
    while rd(b,p)!=0xFF:
        t=rd(b,p)&15
        if t in(1,7): ents.append((t,rd(b,p)>>4,rd(b,p+1),rd(b,p+2))); p+=3
        elif t in(2,4): ents.append((t,rd(b,p+1))); p+=2
        elif t==6: ents.append((6,)); p+=1
        else: ents.append((t,'?')); break
    return ram,pal,ents
def nrooms(b): _,rt,st,_=ptrs(b); return (st-rt)//2
if __name__=='__main__':
    for b in AREAS: 
        print(AREAS[b],[hex(x) for x in ptrs(b)],nrooms(b),'start',rd(b,0x95D7),rd(b,0x95D8), 'rooms ok',sum(1 for i in range(nrooms(b)) if room(b,i)))
    for y in range(32): print('%2d '%y+' '.join('..' if v==255 else '%02X'%v for v in MAP[y*32:y*32+32]))
