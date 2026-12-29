"""Does the third star of these eclipsing pairs pass in front of them, or they of it?  Lone dips in QLP light with the pairs' own eclipses cut out, set against the two dates each turn on which Gaia's outer orbit lines them up.
python3 reviews/duet-findings/triples/two-orbits/crossings.py   (1 min; -> crossings.csv; $EDGE as for clocks.py)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,clocks as C;sys.path.insert(0,C.H+'../../edge-on/unseen');import common as K,search as S
from multiprocessing import Pool
def conj(P,T,e,w):
    """days after periastron: a - the pair in front of the third star, b - the third star in front"""
    o=[]
    for th in(-np.pi/2,np.pi/2):
        nu=th-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));o.append((T+(E-e*np.sin(E))*P/2/np.pi))
    return o[0],o[1]      # v+w=-90: the pair nearest to us
def one(a):
    r,L,kn=a;O=[];P=r['period2'];T=r['t_periastron2']+C.J0;c=conj(P,T,r['eccentricity2'],np.radians(r['arg_periastron2']));f=lambda n,d:float(np.nan_to_num(r[n],nan=d))
    sc=np.hypot(f('arg_periastron2_error',90)/360*P*.45,.25*f('t_periastron2_error',.2*P))
    for s,t,X in L:
        y=X[0].astype(float)
        T_,g=K.clean(t.astype(float),y,14.);k=np.isfinite(g)
        for P1,T0,h in kn: k&=abs((T_-T0)/P1-np.round((T_-T0)/P1))*P1>h*1.15
        if k.sum()<200: continue
        for h in(3.,7.,14.):
            for x,d,q in K.dips(T_[k],g[k],h)[:3]:
                if q<4: continue
                b=[(abs((x-c0)/P-np.round((x-c0)/P))*P,np.round((x-c0)/P),nm) for c0,nm in zip(c,'ab')];z=min(b);O.append((r['tic'],s,h,x,d,q,z[2],z[0],np.hypot(sc,abs(z[1])*f('period2_error',.02*P)),P,r['P1'],z[0]/P))
    return O
if __name__=='__main__':
    x=C.rows();D=S.load();k=pd.read_csv(C.W+'known.csv');G={t:g[['P','T0','h']].values for t,g in k.groupby('tic')}
    with Pool(4) as p: O=[y for z in p.map(one,[(r,D[r['tic']],G[r['tic']]) for r in x.to_dict('records')],chunksize=4) for y in z]
    d=pd.DataFrame(O,columns='tic sector hours btjd depth snr kind days_off sig_days P2 P1 turn_off'.split());d['z']=d.days_off/np.hypot(d.sig_days,2);d.round(4).to_csv(C.W+'lone.csv',index=False);print(len(x),len(d),d.tic.nunique())
