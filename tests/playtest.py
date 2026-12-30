"""One command for everything:  python3 playtest.py [quick]
Usually started by `make test`. cfg.py says which files it uses.
Runs far faster than real time. Exit code 0 only if every line says PASS."""
import subprocess,sys,os,re,time,concurrent.futures as F,cfg,pickle
E=dict(os.environ,METROID_ROM=cfg.ORIG,METROID_VERT=cfg.VERT,TEST_CORE=cfg.CORE,RUNTIME_H=cfg.RTH,TEST_OUT=cfg.OUT); T=cfg.OUT
def run(*a,limit=1500):
    p=subprocess.run([sys.executable,'-W','ignore',*a],cwd=cfg.HERE,env=E,capture_output=True,text=True,timeout=limit); return '\n'.join(l for l in (p.stdout+p.stderr).split('\n') if not l.startswith(('cells','not reached')))
def num(s,k): m=re.search("'%s': (\\d+)"%k,s); return int(m[1]) if m else 0
def fill(): o=run('fillcheck.py'); return 'problems {}' in o,o.split('\n')[0]
def tour(*a): o=run('tour.py',*a); return num(o,'frames')>20000 and not num(o,'bad') and not num(o,'odd place'),'%d frames, %d wrong pictures'%(num(o,'frames'),num(o,'bad'))
def doors(*a): o=run('doors.py',*a); d,w=num(o,'doors'),num(o,'went through'); return w>=.9*d>0 and not num(o,'bad picture'),'%d of %d doors walked through, %d wrong pictures'%(w,d,num(o,'bad picture'))
def pops(): o=run('pop.py','1','2','4'); return num(o,'frames')>5000 and not num(o,'pop in') and not num(o,'pop out'),'%d frames, %d in, %d out'%(num(o,'frames'),num(o,'pop in'),num(o,'pop out'))
def lift(): o=run('lift.py'); return o.count('bad 0 ')==8,'%d of 8 rides right'%o.count('bad 0 ')
def text():
    for n,r in (('a',cfg.ORIG),('b',cfg.VERT)): run('lock.py',r,T+'/lock_'+n)
    a,b=[[l.split()[0] for l in open(T+'/lock_'+n)] for n in 'ab']; d=sum(x!=y for x,y in zip(a,b)); return len(a)==len(b)>10000 and not d,'%d pictures of title, story, menu and password, %d different from the original'%(len(a),d)
def boss(w):
    for n,r in (('a',cfg.ORIG),('b',cfg.VERT)): o=run('boss.py',r,w,'%s/boss_%s_%s'%(T,w,n))
    a,b=[pickle.load(open('%s/boss_%s_%s'%(T,w,n),'rb')) for n in 'ab']; return a==b and 'wrong pictures 0' in o,'%d frames, game state %s'%(len(a),'identical' if a==b else 'DIFFERS')
def final():
    for n,r in (('a',cfg.ORIG),('b',cfg.VERT)): o=run('final.py',r,T+'/final_'+n)
    a,b=[pickle.load(open(T+'/final_'+n,'rb')) for n in 'ab']; c=[(x[13],y[13]) for x,y in zip(a,b) if x[13] and y[13]]; return [x[:13] for x in a]==[x[:13] for x in b] and len(c)>5000 and all(x==y for x,y in c),'escape and ending, %d frames, %d ending pictures, %d different'%(len(a),len(c),sum(x!=y for x,y in c))
def speed():
    v=[int(re.search(r'TOTAL (\d+)',run('lag.py',r))[1]) for r in(cfg.ORIG,cfg.VERT)]; return v[1]>=.98*v[0],'%d game steps, original %d'%(v[1],v[0])
def quest():
    o=run('quest.py',limit=3000); return num(o,'bosses')==3 and num(o,'ending frames')>10000 and num(o,'items')>=37 and not num(o,'wrong picture') and not num(o,'odd place'),'title to credits: %d frames, %d items, %d bosses, %d doors, %d wrong pictures'%(num(o,'frames'),num(o,'items'),num(o,'bosses'),num(o,'doors'),num(o,'wrong picture'))
L=[('rock fill by rule',fill,()),('flights Brinstar, Tourian',tour,('1','3')),('flights Norfair, Kraid, Ridley',tour,('2','4','5')),('text screens',text,()),('lifts',lift,()),('pop-in, shafts',pops,()),('speed',speed,())]+[('boss '+w,boss,(w,)) for w in('kraid','ridley','mb')]+[('escape and ending',final,())]
if 'quick' not in sys.argv: L+=[('doors 1-3',doors,('1','2','3')),('doors 4-5',doors,('4','5')),('guided playthrough',quest,())]
if __name__=='__main__':
    t=time.time(); ok=True
    with F.ThreadPoolExecutor(os.cpu_count() or 2) as X:
        J=[(n,X.submit(f,*a)) for n,f,a in L]
        for n,j in J:
            try: p,m=j.result()
            except Exception as e: p,m=False,'%s: %s'%(type(e).__name__,str(e)[:120])
            ok&=p; print('PASS' if p else 'FAIL',n.ljust(32),m,flush=True)
    print('ALL PASS' if ok else 'FAILED','in %.0f s'%(time.time()-t)); sys.exit(not ok)
