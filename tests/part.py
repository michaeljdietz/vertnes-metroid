import dec
M=dec.MAP
def cell(x,y): v=M[y*32+x] if 0<=x<32 and 0<=y<32 else 255; return None if v==255 else v
def items(b):
    """special items table: [(x,y,[raw types])]"""
    p=dec.ptrs(b)[0]; out=[]
    while p>=0x8000 and p!=0xFFFF:
        y=dec.rd(b,p); nx=dec.w(b,p+1); q=p+3
        while True:
            x=dec.rd(b,q); sz=dec.rd(b,q+1); its=[]; k=q+2
            while dec.rd(b,k)&15:
                t=dec.rd(b,k)&15
                n={1:3,2:3,3:1,4:2,5:1,6:1,7:1,8:2,9:2,10:1,11:1}.get(t,1); its.append((t,)+tuple(dec.rd(b,k+i) for i in range(1,n))); k+=n
            out.append((x,y,its))
            if sz==255: break
            q+=sz
        if nx==0xFFFF: break
        p=nx
    return out
if __name__=='__main__':
    for b in dec.AREAS:
        L=items(b); print(dec.AREAS[b],len(L),'elevators',[(x,y,'%02X'%i[1],'room %02X'%(cell(x,y) or 0)) for x,y,I in L for i in I if i[0]==4],'\n   powerups',[(x,y,'%02X'%i[1],'%02X'%i[2]) for x,y,I in L for i in I if i[0]==2], '\n  other', sorted({i[0] for x,y,I in L for i in I}),'range x',min(l[0] for l in L),max(l[0] for l in L),'y',min(l[1] for l in L),max(l[1] for l in L))
