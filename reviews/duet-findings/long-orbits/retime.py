"""Every eclipse of the 355 long-orbit additions (R3504-R3858) timed again from the photometry kept in
reviews/2026-12-23-long-appointments/events/windows.csv.gz: per star and eclipse kind one trapezoid (T14, flat fraction)
shared by all its eclipses, each with its own centre, depth and linear baseline; errors from the chi2 curve scaled by the
residual scatter and its red noise; QLP times then corrected with timing/time_offsets.py (sectors 14-15, 80 and 100 on).
Prints the rows whose times leave a line. Writes long-orbits/times.csv.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/retime.py > reviews/duet-findings/long-orbits/retime-output.txt
Needs numpy, pandas, scipy."""
import sys,numpy as np,pandas as pd
from multiprocessing import Pool
from scipy.optimize import least_squares
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,"..","..",".."); LA=os.path.join(ROOT,"reviews","2026-12-23-long-appointments")
D=LA+'/'
sys.path.insert(0,os.path.join(HERE,'..','timing'))
import time_offsets as TO
h=pd.read_csv(D+'host-stars.csv').set_index('tic')
e=pd.read_csv(D+'events/events.csv');w=pd.read_csv(D+'events/windows.csv.gz')
def trap(t,T,fr):   # unit depth, T total width (d), fr = flat fraction
    x=np.abs(t)/(T/2); return np.clip((1-x)/max(1-fr,1e-3),0,1)
def basis(t,s,T,fr,tc,deg):
    u=(t-tc)/2; return np.stack([-trap(t-tc,T,fr)]+[u**k for k in range(deg+1)],1)
def fit1(t,f,s,T,fr,tc,deg):
    A=basis(t,s,T,fr,tc,deg);p,*_=np.linalg.lstsq(A,f,rcond=None);r=f-A@p
    return p,r
def job(key):
    tic,kind=key
    g=e[(e.tic==tic)&(e.kind==kind)];ev=[]
    T0=h.duration_h[tic]/24
    for _,r in g.iterrows():
        q=w[(w.tic==tic)&(w.kind==kind)&(w.sector==r.sector)&(w.cycle==r.cycle)&(w.source==r.source)]
        t=q.btjd.values;f=q.flux.values;ok=np.isfinite(f)
        t=t[ok];f=f[ok]
        t0=r.btjd if np.isfinite(r.btjd) else r.predicted_btjd
        m=np.abs(t-t0)<max(1.6*T0,T0/2+0.6);t=t[m];f=f[m]
        n=(np.abs(t-t0)<T0/2).sum()
        if n<4 or len(t)<15: continue
        dt=np.median(np.diff(t));s=1.4826*np.median(np.abs(np.diff(f)))/2**.5
        ev.append(dict(r=r,t=t,f=f,s=max(s,1e-5),t0=t0,cov=n*dt/T0))
    if not ev: return []
    deg=1
    def res(p,full=False):
        T=np.exp(p[0]);fr=1/(1+np.exp(-p[1]));o=[]
        for i,v in enumerate(ev):
            _,r=fit1(v['t'],v['f'],v['s'],T,fr,v['t0']+p[2+i],deg);o.append(r/v['s']/np.sqrt(len(ev)))
        return np.concatenate(o)
    best=None
    for lT in (0,.3,-.3):
        try: q=least_squares(res,np.r_[np.log(T0)+lT,0.,np.zeros(len(ev))],loss='soft_l1',x_scale=np.r_[.1,1,np.full(len(ev),.02)],bounds=(np.r_[np.log(T0/3),-6,np.full(len(ev),-T0/2)],np.r_[np.log(T0*2.5),6,np.full(len(ev),T0/2)]),max_nfev=60)
        except Exception: continue
        if best is None or q.cost<best.cost: best=q
    if best is None: return []
    T=np.exp(best.x[0]);fr=1/(1+np.exp(-best.x[1]));out=[]
    for i,v in enumerate(ev):
        tc=v['t0']+best.x[2+i];p,r=fit1(v['t'],v['f'],v['s'],T,fr,tc,deg)
        sr=1.4826*np.median(np.abs(r-np.median(r)));sr=max(sr,r.std())
        # red noise: 1-h... use lag factor
        nb=max(3,int(round(T/6/np.median(np.diff(v['t'])))));k=len(r)//nb
        beta=max(1,r[:k*nb].reshape(k,nb).mean(1).std()*nb**.5/sr) if k>3 else 1.5
        grid=np.linspace(-T/3,T/3,121);c=np.array([(fit1(v['t'],v['f'],v['s'],T,fr,tc+x,deg)[1]**2).sum() for x in grid])/(sr*beta)**2
        j=c.argmin();ok=c-c.min()<1;lo,hi=grid[ok].min(),grid[ok].max();st=grid[1]-grid[0]
        # curvature error
        a=np.polyfit(grid[max(0,j-6):j+7],c[max(0,j-6):j+7],2)[0] if 3<j<117 else np.nan
        err=1/np.sqrt(a) if a>0 else np.nan
        # half coverage
        ti=v['t'];ing=((ti>tc-T/2)&(ti<tc-T*fr/2-0)).sum();eg=((ti<tc+T/2)&(ti>tc+T*fr/2)).sum();dtt=np.median(np.diff(ti));need=max(1,.6*T*(1-fr)/2/dtt)
        out.append(dict(review_id=h.review_id[tic],tic=tic,kind=kind,sector=v['r'].sector,cycle=v['r'].cycle,source=v['r'].source,btjd=tc,err_min=err*1440,depth_ppt=p[0]*1e3,beta=beta,T_h=T*24,flat=fr,whole=int(ing>=need and eg>=need and ((ti<tc-T/2).sum()>5) and ((ti>tc+T/2).sum()>5)),box_btjd=v['r'].btjd))
    return out
if __name__=='__main__':
    keys=[k for k in e.groupby(['tic','kind']).groups if k[0] in h.index]
    with Pool(4) as p: o=sum(p.map(job,keys,chunksize=2),[])
    d=pd.DataFrame(o)
    q=d.source=='QLP'
    d['clock_min']=[float(TO.correction_min(r.sector,r.btjd,h.ra_deg[r.tic],h.dec_deg[r.tic],tic=r.tic)[0]) if r.source=='QLP' else 0. for r in d.itertuples()]
    xe=[float(TO.extra_err_min(r.sector,tic=r.tic)[0]) if r.source=='QLP' else 0. for r in d.itertuples()]
    raw=d.btjd.copy();d['btjd']=raw-d.clock_min/1440;d['err_min']=np.hypot(d.err_min.astype(float),xe)
    d.drop(columns='box_btjd').round(6).to_csv(os.path.join(HERE,'times.csv'),index=False)
    print(len(d),'eclipse windows;',int(((d.sector>=100)&q).sum()),'QLP ones from sector 100 on, whose clock is',d.clock_min[(d.sector>=100)&q].min().round(1),'to',d.clock_min[(d.sector>=100)&q].max().round(1),'min off')
    for lab,col in(('before',raw),('after',d.btjd)):
        x=d.assign(y=col);x=x[(x.whole==1)&(x.err_min<200)];rows=[]
        for (t,k),g in x.groupby(['tic','kind']):
            g=g.sort_values('err_min').drop_duplicates('cycle').sort_values('cycle')
            if len(g)<3: continue
            c=g.cycle.values.astype(float);s_=np.hypot(g.err_min.values,.5)/1440;A=np.vstack([np.ones(len(c)),c]).T
            p,*_=np.linalg.lstsq(A/s_[:,None],g.y.values/s_,rcond=None);r=g.y.values-A@p
            rows.append((((r/s_)**2).sum()/(len(c)-2),g.T_h.iloc[0],h.review_id[t],t,len(c),' '.join(f'{int(a)}:{b*1440:+.1f}({z*1440:.1f})' for a,b,z in zip(c,r,s_))))
        rows.sort(reverse=True);n=[r for r in rows if r[1]<8]
        print(f'\n{lab} the clock correction: {len(rows)} star-kinds with 3+ whole eclipses, reduced chi2 above 4 in {sum(r[0]>4 for r in rows)}; eclipses under 8 h: {len(n)}, above 4 in {sum(r[0]>4 for r in n)}, median {np.median([r[0] for r in n]):.2f}')
        for r in rows[:16]: print(f'  {r[2]} TIC {r[3]} n {r[4]} T14 {r[1]:.1f} h  chi2r {r[0]:.1f}  O-C min  {r[5]}')
