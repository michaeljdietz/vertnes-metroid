import dec
from part import cell
def own(x,y):
    """areas that can be active while screen (x,y) is on view"""
    s=set()
    if (x,y) in((3,3),): return {1,3}
    if (x,y)==(22,12): return {1,2}
    if (x,y)==(7,19): return {1,4}
    if (x,y)==(25,23): return {2,5}
    if y<=2: return {1}
    if (x==1 and 3<=y<=11) or (x==3 and 4<=y<=7) or (4<=x<=10 and y==7) or (x==10 and 8<=y<=11) or (2<=x<=9 and y==11): return {3}
    if y<=8: return {1}
    if x<=12:
        if y<=15 or (x==6 and y<=19) or (x,y)==(7,18): return {1}
        return {4}
    if (x==13 and y<=12) or (18<=x<=22 and y in(9,10)) or (14<=x<=22 and y==11): return {1}
    if y<=22 or (x,y) in((17,23),(24,23),(30,23)): return {2}
    return {5}
A={b:{(x,y) for y in range(32) for x in range(32) if cell(x,y) is not None and b in own(x,y)} for b in dec.AREAS}
if __name__=='__main__':
    from world import edges
    from part2 import sides
    import collections
    print({dec.AREAS[b]:len(A[b]) for b in A}, 'room number too high:',[(b,p) for b in A for p in A[b] if cell(*p)>=dec.nrooms(b)])
    ex=collections.defaultdict(list); n=collections.Counter()
    for b in A:
        for (x,y) in sorted(A[b]):
            r=cell(x,y); t,bo=edges(b,r); ol,orr,dl,dr=sides(b,r); sh=not(ol or orr) and bool(t or bo)
            for up,op in((1,t),(0,bo)):
                q=(x,y-1 if up else y+1); 
                k='shaft' if sh else 'corr'
                if sh and op:
                    if cell(*q) is None: k+=' open->empty'
                    elif q not in A[b]: k+=' open->other area'
                    elif not edges(b,cell(*q))[1 if up else 0]: k+=' open->solid (cap)'
                    else: k+=' open->open'
                elif op: k+=' partly open -> fill'
                else: k+=' solid -> fill'
                n[k]+=1
                if 'empty' in k or 'other' in k or 'cap' in k or 'partly' in k: ex[k].append('%s%02X@%d,%d%s'%(dec.AREAS[b][:2],r,x,y,'^' if up else 'v'))
    for k,v in n.items(): print(v,k)
    for k,v in ex.items(): print('  ',k,v)
