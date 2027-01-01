"""Slow eclipses asked for on Gaia's own dates: in every sector that should hold one, the best trapezoid near the date against the star's own spread of such dips at all other dates; and the same with the dates moved by parts of a turn, which shows what chance gives.
MINE=the cache WIN=8,12,16,24,36,54,80,120 python3 ondates.py lc|lc1 out.csv   (5 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,numpy as np,pandas as pd,longfit as L
from multiprocessing import Pool
q=pd.read_csv(L.C+'rows.csv').drop_duplicates('row_id').set_index('row_id');SH=(0.,.13,.21,.29,.37,-.13,-.21,-.29)
def phase(e,w,k): nu=(np.pi/2 if k=='A' else 1.5*np.pi)-np.radians(w);E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return ((E-e*np.sin(E))/2/np.pi)%1
def one(fn):
    S=L.sets(fn);t=S[0][1]['t'];Cv={};mine=[]
    for m,Z in S:
        c=L.curves(Z)
        if m: mine=list(c)
        Cv.update({(k if m else 'c'+k):v for k,v in c.items()})
    P,_,ok=L.drifts(t,Cv);B=L.basis(t,P,ok);T,Q,w,c,cov,v,XX=B;O=[];f=os.path.basename(fn)[:-4]
    for r in mine:
        a=q.loc[r];J=[]
        for k in'AB':
            T0=a.t_periastron+936.875+phase(a.eccentricity,a.arg_periastron,k)*a.period
            for s in SH:
                for n in range(int(np.floor((T[0]-30-T0)/a.period-s)),int(np.ceil((T[-1]+30-T0)/a.period-s))+1):
                    x=T0+(n+s)*a.period;win=min(max(2.5*np.hypot(n*a.period_error,np.hypot(.25*min(a.t_periastron_error,.1*a.period),.008*a.period)),.4),.05*a.period+.2)
                    if T[0]-win<x<T[-1]+win: J.append((k,s,n,x,win))
        if not J: continue
        y,y2=L.mend(Cv[r][0])[ok],L.mend(Cv[r][1])[ok];bg=L.mend(Cv[r][2])[ok];g=lambda z:-(XX@(z-Q@(Q.T@z)))/v*1e3
        d,d2,db=g(y),g(y2),g(bg);sd={u:max(1.4826*np.median(abs(d[w==u]-np.median(d[w==u]))),.05) if (w==u).sum()>15 else np.inf for u in L.W};z=d/np.array([sd[u] for u in w])
        for k,s,n,x,win in J:
            i=(abs(c-x)<win)&(w>.3*a.durA_h)&(w<1.6*a.durA_h+4)&(cov>.55)
            if not i.any(): continue
            j=np.flatnonzero(i)[z[i].argmax()];O.append((r,f,k,s,n,x,win,c[j],w[j],z[j],d[j],d2[j],db[j],cov[j]))
    return O
if __name__=='__main__':
    F=sorted(glob.glob(L.C+sys.argv[1]+'/*.npz'),key=os.path.getsize)[::-1]
    with Pool(4) as p: X=p.map(one,[f for f in F if 'tmp' not in f],chunksize=1)
    d=pd.DataFrame([o for x in X for o in x],columns='row f side shift lap due win t w z ppt ppt2 bg cov'.split()).round(4);d.to_csv(sys.argv[2],index=False);print(len(d),d.groupby('shift').z.describe(percentiles=[.5,.9,.99]).round(2).to_string())
