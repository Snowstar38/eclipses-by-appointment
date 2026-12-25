"""Where on the orbit eclipsing stars flare. Joins detect.py and detect_spoc.py, keeps flare-shaped events (decay at least twice the rise, image centre still to 0.05 px) further than 0.08 of an orbit
from either conjunction in stars that eclipse (catalogue rows, or a fold over 20 ppt deep), and measures C1 = <cos phase> and C2 = <cos 2 phase> less its value for an even spread. Errors resample stars.
Run from the repository root:  python3 reviews/duet-findings/flares/phase.py > reviews/duet-findings/flares/phase-output.txt   (writes flares.csv, flaring-rows.csv)"""
import os,pickle,numpy as np,pandas as pd,detect as D_
H=D_.H;C=['tic','s','sign','t','ph','amp','u','n','rise','dec','ed','csig','cpx','bk'];MC=['tic','s','P','T0','dep','cov','sg','N','h','T','fm']
D=pd.read_csv(os.path.join(H,'pool.csv')).drop_duplicates('tic').set_index('tic');E0=np.cos(4*np.pi*np.linspace(.08,.25,2000)).mean()
def read(f):
    R=[x for x in pickle.load(open(os.path.join(D_.CACHE,f),'rb'))];R=[([x[0]],x[1]) if isinstance(x[0],tuple) else x for x in R]
    A=pd.DataFrame([e for r in R for e in r[1]],columns=C);M=pd.DataFrame([m for r in R for m in r[0]],columns=MC);return A.merge(M[['tic','s','P']],on=['tic','s']),M
def shaped(A,nmax,u=6): q=np.minimum(A.ph%.5,.5-A.ph%.5);return (q>.08)&(A.cpx<.05)&(A.n<=nmax)&(A.dec>=2*A['rise'].clip(lower=.5))&(A.u>u)
def stat(f,l,rng=None):
    rng=np.random.default_rng(1);g=f.assign(a=np.cos(4*np.pi*f.ph),b=np.cos(2*np.pi*f.ph),n=1).groupby('tic')[['a','b','n']].sum().values;b=g[rng.integers(0,len(g),(4000,len(g)))].sum(1)
    print(f'  {l}: {len(f)} in {len(g)} stars, C2 {g[:,0].sum()/g[:,2].sum()-E0:+.3f} +- {(b[:,0]/b[:,2]).std():.3f}, C1 {g[:,1].sum()/g[:,2].sum():+.3f} +- {(b[:,1]/b[:,2]).std():.3f}')
if __name__=='__main__':
    out=[]
    for f,nm,cad in(('qlp.pkl',40,200),('spoc.pkl',90,120)):
        A,M=read(f);A['row']=D.row_id.reindex(A.tic).fillna('').values;A['dm']=M.groupby('tic').dep.median().reindex(A.tic).values;A['cadence_s']=cad;print(f'{f}: {len(M)} star-sectors of {M.tic.nunique()} stars')
        A=A[shaped(A,nm)];stat(A[A.sign==1],'every star in the pool');stat(A[A.sign==-1],'inverted light');out.append(A[(A.row!='')|(A.dm>.02)])
    A=pd.concat(out);A['tb']=(A.t/.02).round();A=A.sort_values('cadence_s').drop_duplicates(['tic','tb','sign']);F=A[A.sign==1];print('eclipsing stars, both sources, each flare once')
    for l,z in(('all',F),('P < 3 d',F[F.P<3]),('P 3-15 d',F[F.P>=3]),('peak over 10 sigma',F[F.u>10]),('catalogue rows',F[F.row!='']),('inverted light',A[A.sign==-1])): stat(z,l)
    print('  flares per 0.0425 of an orbit, distance from the nearer conjunction 0.08-0.25:',np.histogram(np.minimum(F.ph%.5,.5-F.ph%.5),np.linspace(.08,.25,5))[0].tolist())
    x=F.u[F.u>15];be=len(x)/np.log(x/15).sum();print(f'cumulative slope of the peak heights over 15 sigma: {be:.2f} +- {be/len(x)**.5:.2f}')
    ph=np.linspace(0,1,2000,endpoint=False);k=np.minimum(ph%.5,.5-ph%.5)>.08;r=np.random.default_rng(1)
    for sd in(0,20,40):
        for o,l in(((0,180),'both sides'),((0,),'facing side')):
            v=sum(np.clip(np.cos(2*np.pi*ph+np.radians(d+x)),0,None)**be for d in r.normal(0,sd,400) for x in o);print(f'  every flare within {sd} deg (1 sigma) of the line of centres, {l}: C2 {(v[k]*np.cos(4*np.pi*ph[k])).sum()/v[k].sum()-E0:+.3f}, C1 {(v[k]*np.cos(2*np.pi*ph[k])).sum()/v[k].sum():+.3f}')
    F=F.assign(amp_ppt=(F.amp*1e3).round(2),snr=F.u.round(1),phase=F.ph.round(4),btjd=F.t.round(4),minutes=(F.n*F.cadence_s/60).round(1));F[['tic','row','P','s','cadence_s','btjd','phase','amp_ppt','snr','minutes']].sort_values(['tic','btjd']).to_csv(os.path.join(H,'flares.csv'),index=False,lineterminator='\n')
    z=F[F.row!=''].groupby('row').agg(tic=('tic','first'),P=('P','first'),flares=('tic','size'),largest_ppt=('amp_ppt','max')).sort_values(['flares','largest_ppt'],ascending=False);z.to_csv(os.path.join(H,'flaring-rows.csv'),lineterminator='\n');print(len(z),'catalogue rows flare;',(z.flares>1).sum(),'more than once');print(z.head(15).to_string())
