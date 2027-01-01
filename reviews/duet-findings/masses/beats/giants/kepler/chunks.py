"""Kepler's light in pieces of 27 days, high-passed, with their spectra, in the form waves.py clock reads.  LIGHT=cache/ BAND='3.4 24.4' python3 chunks.py kepler-giants.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,glob
C=os.path.expanduser(os.environ['LIGHT']);m=pd.read_csv(sys.argv[1])
if not os.path.exists(C+'rows.csv') or 1: m.assign(row_id='G'+m.source_id.astype(str),ra_deg=m.ra,dec_deg=m.dec,m_g=m.m_g if 'm_g' in m else np.nan).to_csv(C+'rows.csv',index=False)
import waves as W
from multiprocessing import Pool
def go(s):
    z=np.load('light/%d.npz'%s);t=z['t'];y=z['y'];k=0;r='G%d'%s
    for a in np.arange(-2040,-570,27.):
        g=(t>=a)&(t<a+27)
        if g.sum()<400: continue
        T=t[g];qq=z['q'][g];Y=np.zeros(len(T));e=np.zeros(len(T),bool);b=np.r_[0,np.flatnonzero((np.diff(T)>.4)|(np.diff(qq)!=0))+1,len(T)]
        for i,j in zip(b[:-1],b[1:]):
            if j-i<40: e[i:j]=1;continue
            Y[i:j]=W.hp(T[i:j],y[g][i:j]);e[i:i+7]=1;e[j-7:j]=1
        T=T[~e];Y=Y[~e]
        if len(T)<400: continue
        sg=W.mad(Y);Y=np.clip(Y,-4*sg,4*sg);A=abs(np.exp(-2j*np.pi*np.outer(W.F,T-T[0])).astype('c8')@Y.astype('f4'))*2/len(T)
        w=100;md=np.array([np.median(A[max(0,i-w):i+w]) for i in range(0,len(A),10)]);n=np.interp(np.arange(len(A)),np.arange(0,len(A),10),md)/.8326*.7071
        np.savez(C+'wv/%d-%s.npz'%(round((a+2040)/27)+1,r),K=np.array([r]),T=T[None],Y=Y[None].astype('f4'),P=(A/n).astype('f4')[None],n=np.array([np.median(n)]));k+=1
    return k
if __name__=='__main__':
    with Pool(4) as p: print(sum(p.map(go,m.source_id,chunksize=4)))
