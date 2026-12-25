"""Bolometric albedo of each lit companion: the A at which the lit companion, less the lit host, makes the observed cosine term c1, with the companion's own temperature
solved so that its day side keeps the brightness of the second eclipse. The tide's own cosine at the orbit is 0.6 of its cosine at the third (edge-on; Morris & Naftilan 1993)
and is taken off. Writes albedo.csv.   Run from the repository root:  python3 reviews/duet-findings/masses/albedo/solve.py   (seconds; after geometry.py)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,glob,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));import refl
z=pd.read_csv(os.path.join(H,'geometry.csv'))
don=set(pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(H,'..','donors','*.csv'))]).row_id)
def amp(A,r):
    T14=r['T2']**4-A*r['T1']**4*r['r1']**2*.667
    if A>0 and T14<2000**4: T14=2000**4
    T2=max(T14,2000**4)**.25;aR=1/r['r1'];k=r['k'];l=k*k*r['J']
    # normalise to measured J so table colour errors cancel
    y=refl.curve(r['T1'],aR,T2,k,A);n=len(y);f=np.arange(n)/n;h=2*np.mean(y*np.cos(2*np.pi*f));h*=l/y[n//2]
    w=refl.curve(r['T2'],aR/k,r['T1'],1/k,A)*l;h-=2*np.mean(w*np.cos(2*np.pi*f))
    return h/(1+l)/(1+r['L3'])*1e6,T2
def one(r):
    y=r['c1']-r['ell'];gd=np.array([-.4,0,.1,.2,.3,.45,.6,.8,1.,1.3,1.6]);v=np.array([amp(q,r)[0] for q in gd]);o=np.argsort(v);A=np.interp(y,v[o],gd[o])
    s=np.hypot(50,.45*r['rms']/np.sqrt(r['n']));s=np.hypot(s,.25*abs(r['ell']));s=max(s,r['c1_e'] if r['c1_e']==r['c1_e'] else 0);Ae=s/max(abs(amp(.6,r)[0]-amp(.2,r)[0])/.4,1e-3)
    _,T2=amp(max(min(A,1),0),r);return dict(row_id=r['row_id'],A=A,Ae=Ae,T2i=T2,x=r['T1']**4*r['r1']**2/4/max(T2,2500)**4,p5=amp(.5,r)[0],**{f'v{i}':q for i,q in enumerate(v)})
if __name__=='__main__':
    with Pool(4) as p: o=pd.DataFrame(p.map(one,z.to_dict('records'),chunksize=4))
    z=z.merge(o,on='row_id');z['don']=z.row_id.isin(don);z['a']=4.2083*((np.interp(z['T1'],[6000,7000,8000,9500,12000],[1.15,1.45,1.85,2.3,3.4])*1.4)*z.P**2)**(1/3);z['R1']=z.r1*z.a;z['R2']=z.R1*z.k;z.round(5).to_csv(os.path.join(H,'albedo.csv'),index=False,lineterminator='\n');print(len(z))
