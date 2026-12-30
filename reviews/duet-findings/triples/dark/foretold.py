"""Do Gaia DR4's wide orbits foretell the eclipses of 2026?  Each hidden pair's clock is set on its times to sector 98 alone, straight and with the light travel and pull of DR4's orbit (sizes free, as in clock.py), and asked for the eclipses of sectors 99-111 (times-new.csv.gz), a sector at a time.
Control: the same with DR4's orbit a quarter, half and three quarters of a turn off its date.   python3 foretold.py  (2 min) -> foretold.csv, foretold-output.txt"""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H];import photometry as F
from clock import cols,fit,U
from concurrent.futures import ProcessPoolExecutor
C='sector cycle btjd err_d depth chi2'.split()
def times(files):
    T=pd.concat([pd.read_csv(f) for f in files]);return {t:U.prep(*(g[g.second==i][C].values for i in(0,1))) for t,g in T.groupby('tic')}
def one(a):
    r,(R,two)=a;k=np.isfinite(R[:,1:4]).all(1);R,two=R[k],two[k];new=R[:,0]>=99;old=~new
    if old.sum()<6 or new.sum()<1 or not np.isfinite([r.arg_periastron,r.arg_periastron_error,r.t_periastron_error,r.inclination,r.period_error,r.eccentricity_error]).all(): return
    n,t,e=R[:,1],R[:,2],np.maximum(np.hypot(R[:,3],.4/1440),1e-4);T0=t[old][old.sum()//2];n=n-np.round(np.median(n[old]));c=np.polyfit(n[old],(t-T0)[old],1,w=1/e[old]);y=t-T0-np.polyval(c,n);Z=np.c_[np.ones(len(n)),n]
    if two[old].std()>0: Z=np.c_[Z,two]
    elif two[new].std()>0 or two[new].mean()!=two[old].mean(): return
    c0,co,_,rr=fit(Z[old],y[old],e[old]);s0=max(1,1.05*np.median(abs(np.diff(rr))));e=e*s0;c0,co,_,_=fit(Z[old],y[old],e[old]);ep=len(np.unique(np.round(t[old]/60)));m=Z.shape[1]
    if ep<m+1: return
    def sec(p):   # mean miss of each new sector, minutes, and its error
        return [(s,np.average((y-p)[q],weights=e[q]**-2)*1440,(e[q]**-2).sum()**-.5*1440) for s in np.unique(R[new,0]) for q in [new&(R[:,0]==s)]]
    O=dict(review_id=r.name,tic=int(r.tic),epochs=ep,times=int(old.sum()),chi2_straight=c0);S=sec(Z@co);g=np.random.default_rng(1);pc=.1592*r.period_days**2/r.period*(1-r.eccentricity**2)**-1.5*1440
    for nm,sh in(('orbit',0),('quarter',.25),('half',.5),('three',.75)):
        B=[]
        for i in range(60):
            z=g.normal(size=5)*(i>0);w=np.radians(r.arg_periastron+z[0]*r.arg_periastron_error);Tp=r.t_periastron_btjd+sh*r.period+(.9*z[0]+.44*z[1])*r.t_periastron_error;P=r.period+z[2]*r.period_error;ec=float(np.clip(r.eccentricity+z[3]*r.eccentricity_error,0,.95));L,Q=cols(t,P,Tp,ec,w,r.inclination);pull=pc*.45*3*max(ec,.1)>.3
            for sg in(1,-1):
                X=np.c_[Z,sg*L];q=fit(X[old],y[old],e[old]);ap=np.clip(q[1][m],0,None);f=0
                if pull:
                    v=fit(np.c_[X,Q][old],y[old],e[old]);f=np.clip(v[1][m+1]*1440/pc,0,.75);q=fit(X[old],(y-Q*f*pc/1440)[old],e[old])
                if q[1][m]<=0: continue
                B.append((q[0],X@q[1]+Q*f*pc/1440,q[1][m]))
        if not B: O['chi2_'+nm]=np.nan;continue
        ch=np.array([b[0] for b in B]);w=np.exp(-.5*(ch-ch.min()));w/=w.sum();p=(w[:,None]*np.array([b[1] for b in B])).sum(0);O['chi2_'+nm]=ch.min();O['miss_'+nm]=sec(p)
        if nm=='orbit': O['swing_min']=float((w*[b[2] for b in B]).sum()*np.ptp(cols(np.linspace(1300,4400,400),r.period,r.t_periastron_btjd,r.eccentricity,np.radians(r.arg_periastron),r.inclination)[0])*1440);O['spread']=float(np.sqrt((w[:,None]*(np.array([b[1] for b in B])[:,new]-p[new])**2).sum(0)).mean()*1440)
    O['miss_straight']=S;return O
if __name__=='__main__':
    Z=times([H+'../pull/times.csv.gz',H+'times-fainter.csv.gz',H+'times-new.csv.gz']);new=set(pd.read_csv(H+'times-new.csv.gz').tic);d=F.hosts();d=d.sort_values('significance',ascending=False);d=d[~d.index.duplicated()&(d.solution_type!='SB1')&d.tic.isin(new)]
    with ProcessPoolExecutor(4) as p: X=[x for x in p.map(one,[(r,Z[int(r.tic)]) for _,r in d.iterrows() if Z.get(int(r.tic)) is not None and len(Z[int(r.tic)][0])>6],chunksize=3) if x]
    O=[]
    for x in X:
        for i,(s,m,e) in enumerate(x['miss_straight']): O.append({**{k:v for k,v in x.items() if not k.startswith('miss')},'sector':int(s),'err':e,'straight':m,**{k:x['miss_'+k][i][1] for k in('orbit','quarter','half','three') if 'miss_'+k in x}})
    x=pd.DataFrame(O);x.round(3).to_csv(H+'foretold.csv',index=False,lineterminator='\n');x['gain']=x.chi2_straight-x.chi2_orbit;out=[f'{x.tic.nunique()} pairs, {len(x)} sectors of 2026']
    for nm,k in(('every pair',x.gain>-1e9),('the orbit betters a straight clock by 20 to sector 98',x.gain>20),('and Gaia\'s own date betters a quarter turn either way by 8',(x.gain>20)&(np.minimum(x.chi2_quarter,x.chi2_three)-x.chi2_orbit>8))):
        z=x[k&x.orbit.notna()&(x.err<6)];b=(z.orbit.abs()<z.straight.abs());out.append(f'{nm}: {z.tic.nunique()} pairs, {len(z)} sectors; middle miss, min: straight {z.straight.abs().median():.2f}, Gaia\'s orbit {z.orbit.abs().median():.2f}, a quarter turn off {z.quarter.abs().median():.2f}, half {z.half.abs().median():.2f}, three quarters {z.three.abs().median():.2f}; nearer than the straight clock in {b.sum()} ({b.mean():.0%})')
    print('\n'.join(out));open(H+'foretold-output.txt','w').write('\n'.join(out)+'\n')
