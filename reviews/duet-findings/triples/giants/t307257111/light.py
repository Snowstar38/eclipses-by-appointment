"""TIC 307257111 (Gaia DR4 5335226727540945536): its light in seven TESS sectors, 10- to 30-min steps, sky taken off -> light.csv (network, 1 min)"""
import sys,os,glob,re,importlib.util as U,numpy as np
T='../../tipping/';s_=U.spec_from_file_location('tc',T+'cut.py');C=U.module_from_spec(s_);s_.loader.exec_module(C)
ra,de=179.8862,-60.9359
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(7) as p: print(list(p.map(C.fetch1,[(307257111,ra,de,s) for s in(10,11,37,38,64,99,100)])))
o=open('light.csv','w');o.write('sector,btjd,light,sky\n')
for fn in sorted(glob.glob(C.O+'307257111-*.npz')):
    s=int(re.findall(r'-(\d+)\.',fn)[0]);t,f,c,bg,xy,R=C.lc(fn,ra,de,cad=10.);f=f/np.median(f);b=(bg-np.median(bg))
    for a in zip(t,f,b): o.write('%d,%.5f,%.5f,%.1f\n'%((s,)+a))
