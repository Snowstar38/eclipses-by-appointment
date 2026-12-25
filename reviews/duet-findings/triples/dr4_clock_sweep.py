"""Every Gaia DR4 astrometric outer orbit in the catalogue (substellar/census.csv) whose pair the timing sweeps measured in four or more stretches of TESS sectors, against those sector-mean eclipse times: a line, then DR4's light travel with
its size k free (|k| 1 for a dark third body; the sign is the omega branch, which astrometry leaves open) and P, e, omega, T_p free within DR4's errors.  Rows whose third body pulls on the pair harder than its light travel (dyn over A) need a three-body fit instead.
QLP sectors with clock faults (14, 15, 80, 85, 100-103) are left out; each time carries 0.2 min more.  Then, for the rows in DEEP, P2, a12 and the third mass (chi2 within 1 of the best, DR4 terms in).  Writes dr4-clock-sweep.csv.
Run from the repository root:  python3 reviews/duet-findings/triples/dr4_clock_sweep.py > reviews/duet-findings/triples/dr4-clock-sweep-output.txt   (under a minute, offline)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import glob,numpy as np,pandas as pd;NEP=4
from scipy.optimize import minimize,brentq
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..')+'/';DEEP={'R1677':[2.0],'R1493':[1.85,1.0],'R1338':[1.7,1.0]}      # pair masses assumed (Msun): the bright star eclipses, or a small pair beside it
C='row_id solution_type t_periastron t_periastron_error arg_periastron arg_periastron_error eccentricity_error'.split()
o=pd.concat([pd.read_csv(D+f,low_memory=False).rename(columns={'rid':'row_id'}).reindex(columns=C) for f in('triples/dr4-older-outer-orbits.csv','triples/dr4-additions-outer-orbits.csv','long-orbits/dr4-nss-rows.csv','long-orbits/stacked/dr4-nss-rows.csv')])
c=pd.read_csv(D+'triples/substellar/census.csv').drop_duplicates('row_id').merge(o.drop_duplicates(['row_id','solution_type']),on=['row_id','solution_type'],how='left').set_index('row_id')
T=[]
for f in sorted(glob.glob(D+'timing/*sectors*.csv')):
    d=pd.read_csv(f,low_memory=False);r=next((x for x in('row_id','review_id') if x in d),None)
    if r is None or 'events' in f or not {'btjd','oc_min','err_min','sector'}<=set(d.columns): continue
    d=d[d[r].isin(c.index)];T.append(pd.DataFrame(dict(row_id=d[r],kind=d.kind.astype(str).str[:1] if 'kind' in d else 'p',sector=d.sector,btjd=d.btjd,oc=d.oc_min,err=d.err_min,src=os.path.basename(f))))
T=pd.concat(T);T=T[np.isfinite(T.oc)&np.isfinite(T.err)&(T.err<5)&~T.sector.isin([14,15,80,85,100,101,102,103])]
def shape(t,p):
    P,e,w,Tp=p;M=2*np.pi*((t-Tp)/P%1);x=M.copy()
    for _ in range(50): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    return (1-e*np.cos(x))*np.sin(2*np.arctan2(np.sqrt(1+e)*np.sin(x/2),np.sqrt(1-e)*np.cos(x/2))+w)
def data(r):
    x=c.loc[r];g=T[T.row_id==r]
    if not len(g) or not np.isfinite(x.t_periastron): return
    n={s:(q.btjd.round(-1).nunique(),len(q),s) for s,q in g.groupby('src')};g=g[g.src==max(n,key=n.get)].drop_duplicates(['kind','sector']);ep=(np.diff(np.sort(g.btjd.unique()))>60).sum()+1
    if ep<NEP: return
    k=[q for q in sorted(g.kind.unique()) if (g.kind==q).sum()>1];g=g[g.kind.isin(k)];W=1/np.hypot(g.err.values,.2);B=np.column_stack([g.kind==q for q in k]+[(g.btjd.values-2500)/1000]).astype(float)*W[:,None]
    c0=np.array([x.period,x.eccentricity,np.radians(x.arg_periastron),936.875+x.t_periastron]);se=np.maximum([x.period_error,x.eccentricity_error,np.radians(x.arg_periastron_error),x.t_periastron_error],1e-4)
    return x,g,ep,W,B,c0,se,x.semi_major_axis/x.parallax*np.sin(np.radians(x.inclination))*8.3168
def cost(p,z,k=None,full=0):
    x,g,ep,W,B,c0,se,A=z
    if not 0<=p[1]<.95 or p[0]<20: return 1e7
    s=A*shape(g.btjd.values,p)*W;y=g.oc.values*W;M=np.c_[B,s] if k is None else B;v=y if k is None else y-k*s;q=np.linalg.lstsq(M,v,rcond=None)[0];l=((v-M@q)**2).sum()
    return (l,q[-1],np.linalg.pinv(M.T@M)[-1,-1]**.5) if full else l+(((p-c0)/se)**2).sum()
def best(z,k=None,n=6): r=np.random.default_rng(0);return min((minimize(cost,z[5]+z[6]*r.normal(size=4)*(i>0),args=(z,k),method='Nelder-Mead',options=dict(maxiter=600)) for i in range(n)),key=lambda q:q.fun)
def go(r):
    z=data(r)
    if z is None: return
    x,g,ep,W,B,c0,se,A=z;y=g.oc.values*W;l=((y-B@np.linalg.lstsq(B,y,rcond=None)[0])**2).sum();f=cost(c0,z,full=1);b=best(z);k=cost(b.x,z,full=1)[1]
    return dict(row_id=r,tic=x.tic,P_pair=x.P_pair,P2=x.period,significance=x.significance,light_travel_min=A,dyn_min=x.P_pair**2/x.period*x.m3_dark/x.M12/2/np.pi*1440/(1-x.eccentricity**2)**1.5,times=len(y),stretches=ep,chi2_line=l,dof=len(y)-B.shape[1],chi2_dr4=f[0],k_dr4=f[1],k_err=f[2],chi2_free=b.fun,k_free=k,source=g.src.iloc[0])
def prof(a): r,k=a;b=best(data(r),k,4);return r,k,b.fun,b.x
if __name__=='__main__':
    with Pool(4) as p:
        d=pd.DataFrame([q for q in p.map(go,list(c.index),chunksize=2) if q]);d['gain']=d.chi2_line-d.chi2_free;d=d.sort_values('gain',ascending=False);d.round(4).to_csv(os.path.join(H,'dr4-clock-sweep.csv'),index=False,lineterminator='\n')
        q=d[(d.chi2_line>4*d.dof)&(d.gain>12)];l=q[q.dyn_min<q.light_travel_min/3];s=l[l.chi2_free<3*l.dof+4]
        print(f'{len(d)} outer orbits timed in four or more stretches; {len(q)} leave a line and take DR4\'s orbit by 12 or more in chi2; light travel dominates in {len(l)}, and in {len(s)} DR4\'s orbit leaves reduced chi2 under about 3');print(q.drop(columns=['tic','source']).round(2).to_string(index=False))
        for r,Ms in DEEP.items():
            z=data(r);x=z[0];a0=x.semi_major_axis/x.parallax;k0=d.set_index('row_id').k_free[r];K=k0*np.geomspace(.45,2.6,40);V=p.map(prof,[(r,k) for k in K],chunksize=1);v=np.array([w[2] for w in V]);i=v.argmin();ok=np.flatnonzero(v<v[i]+1)
            m=lambda j,M:brentq(lambda m:m**3/(M+m)**2-(abs(K[j])*a0)**3/(V[j][3][0]/365.25)**2,1e-4,500);rel=x.semi_major_axis_error/x.semi_major_axis;dark=(v+((np.abs(K)-1)/rel)**2).min()-v[i]
            print(f'{r} (TIC {x.tic}): chi2 {v[i]:.1f} for {len(z[1])-z[4].shape[1]-1} dof; a12 {abs(K[i])*a0:.2f} au ({np.abs(K[ok]).min()*a0:.2f}-{np.abs(K[ok]).max()*a0:.2f}; DR4 photocentre {a0:.2f} +- {rel*a0:.2f}), P2 {V[i][3][0]:.0f} d ({min(V[j][3][0] for j in ok):.0f}-{max(V[j][3][0] for j in ok):.0f}), e2 {V[i][3][1]:.2f}; pulls {((V[i][3]-z[5])/z[6]).round(1)}; a dark third body, whose photocentre orbit is the pair\'s own, costs {dark:.1f}')
            for M in Ms:
                w=np.array([m(j,M) for j in range(len(K))]);q=1/np.abs(K);f=np.array([(1+q)*w/(M+w),(1-q)*w/(M+w)])
                print(f'   pair {M} Msun: m3 {w[i]:.2f} ({w[ok].min():.2f}-{w[ok].max():.2f}) Msun; for DR4\'s photocentre the third star gives {f[0,i]:.2f} ({f[0,ok].min():.2f}-{f[0,ok].max():.2f}) or {f[1,i]:.2f} ({f[1,ok].min():.2f}-{f[1,ok].max():.2f}) of the light')
