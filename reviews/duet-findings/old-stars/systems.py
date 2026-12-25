"""Fits every row of systems.csv with isofit.py and writes ages.csv (medians and 68% ranges) and folds.npz (the stacked eclipses and the best models).
Run from the repository root:  python3 reviews/duet-findings/old-stars/systems.py [published] > reviews/duet-findings/old-stars/systems-output.txt [published-output.txt]   (network; 7 min on 4 cores). With the argument published it fits the pairs of published.csv,
measured from velocities by arXiv 2609.19248, into published-ages.csv"""
import os,sys,time,hashlib,pickle,isofit as S,numpy as np,pandas as pd
from multiprocessing import Pool
H=S.H
def one(r):
    c=os.path.join(S.tracks.C,'fit-'+hashlib.md5((repr(r.to_dict())+''.join(open(os.path.join(H,f)).read() for f in('isofit.py','tracks.py','systems.py'))).encode()).hexdigest()+'.pkl')      # a finished fit is kept
    if not os.path.exists(c): x=fit(r);pickle.dump(x,open(c,'wb'))
    return pickle.load(open(c,'rb'))
def fit(r):
    P=r.period_d;h1,h2=r.primary_hours/48*1.08,r.secondary_hours/48*1.08;D=S.folds(int(r.tic),P,r.epoch_btjd,range(27,99),h1,h2,r.secondary_phase)
    MG=r.G+5*np.log10(r.parallax_mas/100);eM=np.hypot(2.17*r.parallax_err/r.parallax_mas,.04);fe=np.nanmean([r.template_feh,r.gspphot_mh]);mh=fe+.2*min(1,-fe/1.) if fe<0 else fe
    circ=abs(r.secondary_phase-.5)<.002 and P<12;F=S.Fit(D,P,MG,eM,r.bp_rp,r.A_G,mh,ses=.01 if circ else .15,smh=.35,s3=r.L3_sigma)
    d1,d2=[max(1-np.sort(v[1])[:3].mean() for k,v in D.items() if k[0]==w) for w in(0,1)];st=[]
    for a in(6.,11.):
        for m1 in(.82,.95):
            for m2 in((.45,.6) if d2<.02 else (m1-.12,m1-.02) if d2>.35*d1 else (.6,.7)): st.append([m1,m2,a,mh,.012 if d2<.02 or r.row_id in('R2163','R1965') else .035,0.,0,0,0,0,0,0,0,0])
    st=sorted(st,key=lambda p:-F.lnp(p))[:4];B=F.best(st,1800);O,f=S.predict(B[1],P,D);res=np.concatenate([(D[k][1]-f[k])/D[k][2] for k in D]);F.infl=max(1.,np.sqrt(np.sum(res**2)/(len(res)-8)))*1.3        # 1.3: neighbouring bins share noise
    X=F.sample(B[1]);g=np.random.default_rng(1).choice(len(X),400,replace=False);Y=[S.predict(p,P) for p in X[g]];w=lambda v:(np.median(v),*np.percentile(v,[16,84]))
    o=dict(row_id=r.row_id,period_d=P,eclipses=sum(v[3] for v in D.values()),chi2_bin=round(np.mean(res**2),2))
    for n,v in(('M1',X[:,0]),('M2',X[:,1]),('age',X[:,2]),('mh',X[:,3]),('cosi',X[:,4]),('esinw',X[:,5]),('L3',X[:,6]),('lnRscale',X[:,9]),('lnR2extra',X[:,10]),('lnJextra',X[:,11]),('A_G',r.A_G*np.exp(X[:,13])),*((n,np.array([y[n] for y in Y])) for n in('R1','R2','T1','T2','K1','K2','l','MG'))): a=w(v);o.update({n:round(a[0],4),n+'_lo':round(a[1],4),n+'_hi':round(a[2],4)})
    print(r.row_id,'done',file=sys.stderr,flush=True);o.update(P_older_10=round((X[:,2]>10).mean(),3),MG_obs=round(MG,3),MG_err=round(eM,3),K1_gaia=r.K1_gaia);return o,{f'{r.row_id}|{k[0]}|{k[1]}':np.array([D[k][0],D[k][1],D[k][2],f[k]]) for k in D}
if __name__=='__main__':
    PUB='published' in sys.argv;C=pd.read_csv(os.path.join(H,'published.csv' if PUB else 'systems.csv'));S.tracks.load();t=time.time()
    with Pool(4) as p: R=list(p.imap(one,[r for _,r in C.iterrows()],chunksize=1))
    T=pd.DataFrame([r[0] for r in R])
    for r in T.itertuples(): print(f'{r.row_id}: M1 {r.M1:.3f} (+{r.M1_hi-r.M1:.3f} -{r.M1-r.M1_lo:.3f}) M2 {r.M2:.3f} (+{r.M2_hi-r.M2:.3f} -{r.M2-r.M2_lo:.3f}) age {r.age:.1f} (+{r.age_hi-r.age:.1f} -{r.age-r.age_lo:.1f}) Gyr, over 10 Gyr {r.P_older_10:.2f}; [M/H] {r.mh:+.2f}, R {r.R1:.3f} {r.R2:.3f}, T {r.T1:.0f} {r.T2:.0f}, cos i {r.cosi:.4f}, e sin w {r.esinw:+.3f}, K1 {r.K1:.1f} (+{r.K1_hi-r.K1:.1f} -{r.K1-r.K1_lo:.1f}) K2 {r.K2:.1f}; Gaia K1 {r.K1_gaia}; A_G {r.A_G:.2f}, M_G {r.MG:.2f} seen {r.MG_obs-r.A_G:.2f}+-{r.MG_err:.2f}; chi2 a bin {r.chi2_bin}, {r.eclipses} eclipses')
    if PUB: T=T.merge(C[['row_id','M1_pub','M2_pub','R1_pub','R2_pub','age_pub','mh_pub']],on='row_id')
    if PUB: T.to_csv(os.path.join(H,'published-ages.csv'),index=False,lineterminator='\n')
    else: T.to_csv(os.path.join(H,'ages.csv'),index=False,lineterminator='\n');np.savez_compressed(os.path.join(H,'folds.npz'),**{k:v for r in R for k,v in r[1].items()})
    print('%.0f s'%(time.time()-t),file=sys.stderr)
