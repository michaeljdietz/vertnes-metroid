"""real play from the start of the game, original and tall ROM, same buttons: does the game itself run the same?"""
import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import sys,fc,random,pilot as P
rom,seed=sys.argv[1],int(sys.argv[2]); P.boot(rom,noclip=False); R=fc.RAM; random.seed(seed); log=[]; d='R'
f0=R[0x2D]
for k in range(2400):
    if k%60==0: d=random.choice(['R','R','R','L'])
    b=[d]+(['A'] if k%50<18 else [])+(['B'] if k%20<6 else [])
    R[0x107]=9; fc.run(1,*b)
    log.append((R[0x2D],R[0x50],R[0x4F],R[0xFD],R[0xFC],R[0x30E],R[0x30D],tuple(R[0x400+i*16] for i in range(6)),tuple(R[0x401+i*16] for i in range(6)),R[0x2E]))
import pickle; pickle.dump(log,open(sys.argv[3],'wb'))
