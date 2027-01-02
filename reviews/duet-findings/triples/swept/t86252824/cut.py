"""The star's light in TESS's five sectors, 30-min steps, from the cubes -> light.npz (network, 10 s)"""
import os,sys,glob,re,numpy as np
T='../../tipping/';sys.path[:0]=[T];import importlib.util as U;_s=U.spec_from_file_location('tc',T+'cut.py');C=U.module_from_spec(_s);_s.loader.exec_module(C)
from concurrent.futures import ThreadPoolExecutor
ra,de=271.8274255437677,-46.27364295410705
with ThreadPoolExecutor(24) as p:
    for s,r in p.map(C.fetch1,[(86252824,ra,de,s) for s in range(1,112)]):
        if r: print(s,r)
L={}
for fn in sorted(glob.glob(C.O+'86252824-*.npz')):
    s=int(re.findall(r'-(\d+)\.',fn)[0]);t,f,c,bg,xy,R=C.lc(fn,ra,de,cad=30.);L[str(s)]=np.array([t,f/np.median(f),bg])
    d=f/np.median(f);print(s,len(t),t[0].round(2),t[-1].round(2),'sd %.2f ppt'%(1e3*1.48*np.median(abs(d-np.median(d)))),'low',[(round(a,2),round(1e3*(1-b),1)) for a,b in zip(t,d) if b<1-.008][:12])
np.savez('light.npz',**L)
