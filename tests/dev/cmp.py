import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import pickle,sys
for w in sys.argv[1:]:
    a,b=[pickle.load(open(__import__('cfg').OUT+'/b_%s_%s.pkl'%(r,w),'rb')) for r in('metroid','mv')]
    n=next((i for i in range(min(len(a),len(b))) if a[i]!=b[i]),None); print(w,'same as the original for',len(a) if n is None else n,'of',len(a),'frames'); 
    if n is not None: print('   ',a[n],'\n   ',b[n])
