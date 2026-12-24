"""Second eclipses of the long-orbit additions. Every QLP sector to 98 (sectors from tess-point) in 30-min bins is folded at the eclipse
period; a box search over phase (widths 0.6-2.4 T14) finds the second eclipse (stacked S/N >= 7, most events seen); one trapezoid
shared by its events then times each. The A-B interval is tested for drift against the reference eclipses' line, QLP clocks
corrected. Writes secondaries-events.csv.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/secondaries.py > reviews/duet-findings/long-orbits/secondaries-output.txt
Needs numpy, pandas, scipy, astropy, tess-point. About 5 min (downloads 1,800 light curves to ~/.cache/long-orbits-qlp)."""
import sys,json,numpy as np,pandas as pd
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,"..","..",".."); LA=os.path.join(ROOT,"reviews","2026-12-23-long-appointments")
sys.path[:0]=[HERE,os.path.join(HERE,'..','timing')]
import qlp as full, time_offsets as TO
from multiprocessing import Pool
from scipy.optimize import least_squares
import retime as RT
h=pd.read_csv(LA+'/host-stars.csv').set_index('tic');tm=pd.read_csv(os.path.join(HERE,'times.csv'));S={}
def prep(tic):
    o=[]
    for s in S.get(tic,[]):
        try:t,f=full.lc(tic,s)
        except Exception: continue
        if len(t)<200: continue
        f=f/np.median(f);b=np.floor(t*48).astype(int);u,ix=np.unique(b,return_inverse=True)
        n=np.bincount(ix);x=np.bincount(ix,t)/n;y=pd.Series(f).groupby(ix).median().values
        k=n>=max(1,.4*np.median(n));o.append((s,x[k],y[k]))
    return o
def job(tic):
    r=h.loc[tic];P=r.period_days;T=(r.duration_h if np.isfinite(r.duration_h) else 10.)/24
    x=tm[(tm.tic==tic)&(tm.kind=='reference')&(tm.err_min<60)]
    if len(x)>1: q=np.polyfit(x.cycle,x.btjd,1,w=1/np.hypot(x.err_min,3)); P,T0=q
    else: T0=r.epoch_btjd
    if abs(P-r.period_days)/r.period_days>1e-3: P,T0=r.period_days,r.epoch_btjd
    L=prep(tic)
    if not L or T>P/8: return []
    best=[]
    for D in (.6*T,1.*T,1.6*T,2.4*T):
        if D>2.5: continue
        for ph in np.arange(1.2*T/P,1-1.2*T/P,D/4/P):
            num=den=0;ds=[]
            for s,t,f in L:
                k=np.round((np.median(t)-T0)/P-ph)
                for kk in(k-1,k,k+1):
                    c=T0+P*(kk+ph)
                    if not(t[0]+.5*D<c<t[-1]-.5*D): continue
                    m=np.abs(t-c)<1.2*D;a=np.abs(t[m]-c)<.4*D;b=np.abs(t[m]-c)>.55*D
                    if a.sum()<3 or (t[m][b]<c).sum()<3 or (t[m][b]>c).sum()<3: continue
                    if a.sum()<.6*.8*D*48: continue
                    y=f[m];p=np.polyfit(t[m][b]-c,y[b],1);z=y-np.polyval(p,t[m]-c);sg=max(1.4826*np.median(np.abs(z[b]-np.median(z[b]))),1e-5)
                    d=-z[a].mean();e=sg*np.sqrt(1/a.sum()+1/b.sum()*2);ds.append((d,e))
            if len(ds)<2: continue
            ds=np.array(ds);e=np.hypot(ds[:,1],4e-4);w=1/e**2;d=(w*ds[:,0]).sum()/w.sum();best.append((d*np.sqrt(w.sum()),ph,D,d,len(ds),(ds[:,0]>2*e).mean()))
    if not best: return []
    best.sort(reverse=True);sn,ph,D,dep,n,fr=best[0]
    if sn<7 or fr<.6: return [dict(review_id=r.review_id,tic=tic,sn=sn,ph=ph,D_h=D*24,dep=dep*1e3,n=n,good=0)]
    ev=[]
    for s,t,f in L:
        k=np.round((np.median(t)-T0)/P-ph)
        for kk in(k-1,k,k+1):
            c=T0+P*(kk+ph)
            if t[0]+.3*D<c<t[-1]-.3*D:
                m=np.abs(t-c)<1.5*D+.15
                if m.sum()>20 and (np.abs(t[m]-c)<D/2).sum()>.6*D*48: ev.append((s,int(kk),c,t[m],f[m]))
    if len(ev)<2: return []
    sg=[max(1.4826*np.median(np.abs(np.diff(e[4])))/2**.5,1e-5) for e in ev]
    def res(p): return np.concatenate([RT.fit1(t,f,1,np.exp(p[0]),1/(1+np.exp(-p[1])),c+p[2+i],1)[1]/sg[i] for i,(s,k,c,t,f) in enumerate(ev)])
    n=len(ev)
    try:q=least_squares(res,np.r_[np.log(D*1.05),0.5,np.zeros(n)],loss='soft_l1',x_scale=np.r_[.05,.5,np.full(n,.02)],bounds=(np.r_[np.log(D*.4),-5,np.full(n,-.7*D)],np.r_[np.log(D*2.),5,np.full(n,.7*D)]),max_nfev=40)
    except Exception: return []
    T2=np.exp(q.x[0]);fl=1/(1+np.exp(-q.x[1]));out=[]
    for i,(s,k,c,t,f) in enumerate(ev):
        g=lambda p:RT.fit1(t,f,1,T2,fl,c+p[0],1)[1]/sg[i]
        z=least_squares(g,[q.x[2+i]],loss='soft_l1',x_scale=.02);rr=z.fun;kk=len(rr)//4;sc=max(1,rr.std())*max(1,rr[:kk*4].reshape(kk,4).mean(1).std()*2/rr.std());J=(z.jac.T@z.jac)[0,0]
        tc=c+z.x[0];cov=((t>tc-T2/2)&(t<tc+T2/2)).sum()/(T2*48);side=min((t<tc-T2/2).sum(),(t>tc+T2/2).sum())
        out.append(dict(review_id=r.review_id,tic=tic,sn=sn,ph=ph,D_h=T2*24,dep=RT.fit1(t,f,1,T2,fl,tc,1)[0][0]*1e3,n=len(ev),good=int(cov>.85 and side>3 and abs(z.x[0])<.6*D),sector=s,cycle=k,btjd=tc,err_min=sc/np.sqrt(max(J,1e-9))*1440,oc_min=(tc-T0-P*(k+ph))*1440,P=P,T0=T0))
    return out
def report(d):
    print('stars with a second eclipse candidate (S/N >= 7):',d[d.sector.notna()].tic.nunique())
    d=d[(d.sector.notna())&(d.good==1)&(d.err_min<90)].copy()
    o=[]
    for t,g in d.groupby('tic'):
        if t not in h.index or len(g)<2: continue
        r=h.loc[t];cor=np.array([TO.correction_min(int(s),b,r.ra_deg,r.dec_deg,tic=t)[0] for s,b in zip(g.sector,g.btjd)])
        e=np.hypot(g.err_min,2+.004*g.D_h*60);y=g.oc_min-cor;w=1/e**2;m=(w*y).sum()/w.sum();chi=(w*(y-m)**2).sum()/(len(g)-1)
        x=(g.btjd-g.btjd.mean())/365.25
        if np.ptp(x)>1: A=np.vstack([np.ones(len(x)),x]).T;C=np.linalg.inv((A/e.values[:,None]**2).T@A);s=C@(A.T@(y/e**2));sl,es=s[1],C[1,1]**.5
        else: sl=es=np.nan
        o.append((r.review_id,t,len(g),r.period_days,r.dr4_e,g.sn.iloc[0],g.ph.iloc[0],g.D_h.iloc[0],r.duration_h,g.dep.median(),chi,sl,es,' '.join(f'{int(b)}:{v:+.0f}({q:.0f})' for b,v,q in zip(g.btjd,y-m,e))))
    o=pd.DataFrame(o,columns='rid tic n P e sn ph T2 T1 dep chi slope es l'.split()).sort_values('chi',ascending=False)
    print(len(o),'stars with two or more second eclipses timed; chi = reduced chi2 of the B-minus-A-line times about a constant, slope in min/yr, then BTJD:residual(error) min')
    w=o[o.es.notna()];print(len(w),'of them span more than a year')
    for r in o.itertuples(): print(f'  {r.rid} TIC {r.tic} P {r.P:.2f} e {r.e:.2f} sn {r.sn:.0f} phase {r.ph:.3f} T14 B/A {r.T2:.1f}/{r.T1:.1f} h depth {r.dep:.1f} ppt chi {r.chi:.1f} slope {r.slope:+.1f}+-{r.es:.1f}  {r.l}')
def safe(t):
    try: return job(t)
    except Exception as e: print(t,repr(e)[:100],flush=True);return []
if __name__=='__main__':
    from tess_stars2px import tess_stars2px_function_entry as tp
    from concurrent.futures import ThreadPoolExecutor
    ids=list(h.index);q=tp(h.index.values,h.ra_deg.values,h.dec_deg.values)
    for t,s in zip(q[0],q[3]):
        if 1<=s<=98: S.setdefault(int(t),[]).append(int(s))
    S.update({t:sorted(set(v)) for t,v in S.items()})
    with ThreadPoolExecutor(32) as p: list(p.map(lambda a:full.get(*a),[(t,s) for t,v in S.items() for s in v]))
    o=[]
    with Pool(4) as p:
        for i,r in enumerate(p.imap_unordered(safe,ids)):
            o+=r
    d=pd.DataFrame(o).sort_values(['tic','btjd']);d.round(6).to_csv(os.path.join(HERE,'secondaries-events.csv'),index=False);report(d)
