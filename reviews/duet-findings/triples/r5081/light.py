"""R5081's light in six sectors of TESS's full-frame cubes, 30-min steps, 1.6-pixel aperture -> light.npz.   python3 light.py (1 min, network)"""
import os,sys,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../tipping',H+'../../ffi-pixels',H+'../../novelty'];import cut as lk
ra,de=11.709874,-30.743448;Z={}
for s in(2,3,29,69,106,107):
    print(lk.fetch1((616596998,ra,de,s)));t,y,c,bg,*_=lk.lc(os.path.expanduser(f'~/.cache/duet-tipping/616596998-{s}.npz'),ra,de,cad=30.);ok=bg<np.median(bg)+20*1.48*np.median(abs(bg-np.median(bg)));Z[f'{s}t'],Z[f'{s}y'],Z[f'{s}ok']=t,(y/np.median(y)).astype('f4'),ok
np.savez_compressed(H+'light.npz',**Z)
