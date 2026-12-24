"""Eclipse-shape third light for the k1_test.py rows whose K1 is far too small, and for controls whose K1 is right: r3091_thirdlight.py's model and
stacking (200-s full-frame cubes, whole primaries centred one by one, 3x3 pixels, one flux scale per sector), third light of the least diluted
sector stepped 0-0.8;
limb darkening held near the value for Gaia's temperature (+-0.08 in each term); dchi2 divided by the best fit's reduced chi2 where that is over 1. Shape alone: no velocity and no star model goes in. Positions, periods and lengths from the additions' host-stars.csv.
Run from the repository root:  python3 reviews/duet-findings/triples/thirdlight_shape.py > reviews/duet-findings/triples/thirdlight-shape-output.txt   (network, about 8 min)"""
import os,sys,math,glob,warnings,numpy as np,pandas as pd
from scipy.optimize import least_squares
from multiprocessing import Pool
warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','timing'));_a,sys.argv=sys.argv,['x']
import cube_retime as CR
from r3091_thirdlight import tr
sys.argv=_a
ROWS='R3048 R3091 R3096 R3350 R3216 R2999 R3257 R3092 R2949 R3047 R3262 R3602 R3037 R3041 R3161 R3332 R3117'.split();CTRL='R2929 R2964 R3001 R3027 R3056 R3064 R3083 R3110 R3116 R3125 R3162 R3173 R3180 R3203'.split()
from glob import glob as G_
A=pd.concat([pd.read_csv(f) for f in sorted(G_(os.path.join(H,'..','..','2026-12-*','host-stars.csv')))]);A=A.drop_duplicates('review_id').set_index('review_id')
K=pd.read_csv(os.path.join(H,'k1-test.csv')).set_index('row_id')
def sectors(r):
    from tess_stars2px import tess_stars2px_function_entry as S
    return [int(s) for s in S(0,A.ra_deg[r],A.dec_deg[r])[3] if 55<s<112][:4]
def get(a):
    r,s=a
    try: z=CR.cube_lc(s,A.ra_deg[r],A.dec_deg[r]);return r,s,None if z is None else z[:2]
    except Exception: return r,s,None
def job(a):
    r,L=a;h=A.loc[r];P,T0,T=h.period_days,h.epoch_btjd,h.duration_h/24;pad=.12;D=[];ne=0
    for s,(t,f) in L:
        X=[];Y=[]
        for n in range(math.floor((t[0]-T0)/P),math.ceil((t[-1]-T0)/P)+1):
            c=T0+n*P;m=np.abs(t-c)<T/2+pad+.02
            if m.sum()<.9*(T+2*pad+.04)*432: continue
            x,y=t[m]-c,f[m]/np.median(f[m]);y=y/np.median(y[np.abs(x)>T/2+.01])
            def q_(p): q=np.clip((T*12*p[2]-np.abs((x-p[0])*24))/(p[3]*T*12),0,1);B=np.c_[1-p[1]*q,x*(1-p[1]*q)];co,*_=np.linalg.lstsq(B,y,rcond=None);return y-B@co
            z=min((least_squares(q_,[d,.05,1,.5],x_scale=[.002,.01,.05,.1],bounds=([-.06,0,.6,.05],[.06,.8,1.4,1.4])) for d in(-.01,.01)),key=lambda q:q.cost);x=x-z.x[0];o=(np.abs(x)>T/2*z.x[2]+.008)&(np.abs(x)<T/2+pad)
            if (o&(x<0)).sum()<15 or (o&(x>0)).sum()<15: continue
            co=np.polyfit(x[o],y[o],1);X.append(x*24);Y.append(y/np.polyval(co,x));ne+=1
        if not X: continue
        x,y=np.concatenate(X),np.concatenate(Y);b=np.floor(x*15).astype(int);u=np.unique(b);u=u[np.abs(u/15)<(T/2+pad)*24];w=np.abs(x)>T*12+.5;sd=1.4826*np.median(np.abs(y[w]-np.median(y[w])));e=np.array([(x[b==k].mean(),y[b==k].mean(),(b==k).sum()) for k in u if (b==k).any()]);D.append((e[:,0],e[:,1],sd/np.sqrt(e[:,2])))
    m=len(D);Te=K.Teff[r];U1=float(np.interp(Te,[4500,5000,6000,7000,8000],[.46,.40,.28,.20,.16]));U2=float(np.interp(Te,[4500,5000,6000,7000,8000],[.16,.20,.28,.32,.33]))
    if not m: return r,None
    N=sum(len(d[0]) for d in D)
    def res(p,L3):
        k,b,v,u1,u2=p[:5];q=p[5:5+m];sc=q/q.max()*(1-L3);o=[(y-1-p[5+m+3*i]-p[6+m+3*i]*x+sc[i]*tr(x-p[7+m+3*i],k,b,v,u1,u2))/e for i,(x,y,e) in enumerate(D)];return np.r_[np.concatenate(o),(u1-U1)/.08,(u2-U2)/.08,(q.max()-1)*10]
    dp=h.depth_ppt/1e3;out=[]
    for l in(0,.2,.4,.6,.8):
        best=None
        for b0 in(.3,.75):
            k0=min(.9,math.sqrt(dp/1.15/(1-l)));z=least_squares(res,np.r_[k0,b0,math.sqrt((1+k0)**2-b0**2)/(T*12),U1,U2,np.ones(m),np.zeros(3*m)],args=(l,),bounds=(np.r_[.03,0,.05,0,-.3,np.full(m,.05),np.full(3*m,-.5)],np.r_[1.3,2,3,1,1,np.full(m,1.5),np.full(3*m,.5)]),x_scale=np.r_[.01,.05,.02,.1,.1,np.full(m,.03),np.full(3*m,.002)],max_nfev=50)
            if best is None or z.cost<best.cost: best=z
        out.append((l,2*best.cost,best.x[0],best.x[1]))
    return r,(m,ne,N,out)
if __name__=='__main__':
    R=ROWS+CTRL;T_=[]
    with Pool(8) as p: Z=p.map(get,[(r,s) for r in R for s in sectors(r)],chunksize=1)
    with Pool(4) as p:
        for r,o in p.imap(job,[(r,[(s,z) for a,s,z in Z if a==r and z is not None]) for r in R],chunksize=1):
            if o is None: print(r,'no whole eclipses on the cubes');continue
            m,ne,N,g=o;c0=min(x[1] for x in g);w=max(1,c0/(N-4*m-3));l=np.array([x[0] for x in g]);c=np.array([x[1]-c0 for x in g])/w
            T_.append(dict(row_id=r,group='control' if r in CTRL else 'low K1',ratio=K.ratio[r],Teff=K.Teff[r],primaries=ne,sectors=m,red_chi2=c0/(N-4*m-3),best=l[c.argmin()],**{f'dchi2_{a:.1f}':b for a,b in zip(l,c)}))
            print(f'{r}{" (control)" if r in CTRL else ""}: M2/R2 {K.ratio[r]:.2f}, {K.Teff[r]:.0f} K, {ne} primaries in {m} sectors, chi2 {c0:.0f}/{N-4*m-3}; third light: '+', '.join(f'{a:.1f} +{d:.1f}' for a,d in zip(l,c))+f'; k {g[c.argmin()][2]:.2f} b {g[c.argmin()][3]:.2f} at the best',flush=True)
    d=pd.DataFrame(T_);d.round(4).to_csv(os.path.join(H,'thirdlight-shape.csv'),index=False,lineterminator='\n')
    for a,k in d.groupby('group'): print(f'{a}: {len(k)} stars; best third light 0.4 or more: {(k.best>=.4).sum()}; none excluded by 9 or more: {(k["dchi2_0.0"]>=9).sum()}; 0.6 excluded by 9 or more: {(k["dchi2_0.6"]>=9).sum()}; sum of dchi2 at 0: {k["dchi2_0.0"].sum():.0f}, median {k["dchi2_0.0"].median():.1f}')
