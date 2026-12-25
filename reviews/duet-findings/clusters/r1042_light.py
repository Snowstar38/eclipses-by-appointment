"""R1042 (TIC 388850827) in NGC 1980: light curves of its three TESS sectors (QLP 6 and 98; 3 x 3 px on the full-frame cubes of 98 and 110), kept in r1042-light.npz.  Run: python3 r1042_light.py"""
import os,sys,re,numpy as np
H=os.path.dirname(os.path.abspath(__file__));B=os.path.join(H,'..');sys.path[:0]=[os.path.join(B,'long-orbits'),os.path.join(B,'timing')];import qlp
src=open(os.path.join(B,'timing','cube_retime.py')).read().split('rows = []')[0].replace("os.path.dirname(os.path.abspath(__file__))","'"+os.path.join(B,'timing')+"'");exec(src)
O={}
for s,(t,f) in qlp.allsec(388850827,[6,98]).items(): O[f'q{s}']=np.array([t,f/np.median(f)])
for s in (98,110):
    x=cube_lc(s,83.617885,-6.173548)
    if x: O[f'c{s}']=np.array(x[:2]);print(s,x[2:],len(x[0]),x[0][0],x[0][-1])
np.savez_compressed(os.path.join(H,'r1042-light.npz'),**O)
