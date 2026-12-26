"""R1692's three-body solutions against K2's campaign 13 (2017 March 8 to May 27), which no fit had seen: two primaries and two secondaries; then the solutions with K2 in the fit.
Run from the repository root:  python3 reviews/duet-findings/k2/r1692_k2.py [refit]"""
import os,sys,json,numpy as np,pandas as pd
D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(D,'..','triples')];import switch_photodyn as S
from scipy.optimize import least_squares
A=S.A;S.GAIA=True;S.setup('R1692');p=os.path.join(D,'r1692-c13.csv')
if not os.path.exists(p):
    L=pd.read_parquet(os.path.expanduser('~/.cache/duet-k2/light.parquet'));L=L[(L.row_id=='R1692')&L.sap.notna()&((L.qual&(1|2|4|8|32|64|128|32768|1048576))==0)];L[['btjd','sap','pdc']].round(6).to_csv(p,index=False)
L=pd.read_csv(p);col='pdc';t=L.btjd.values;y=L[col].values/np.nanmedian(L[col]);C=(837.114,858.323,879.82,901.05);ex=.0204;off=(np.arange(5)+.5)/5-.5
W=[(np.abs(t-c)<.42)&np.isfinite(y) for c in C]
def mod(x):
    b,f=S.BACK,S.FWD;S.BACK=A.T0R-t.min()+30;o=[]
    for w in W: u=t[w];o.append(S.flux(x,(u[:,None]+off*ex).ravel()).reshape(-1,5).mean(1))
    S.BACK,S.FWD=b,f;return o
def resid(x,full=False):
    R=[]
    for w,m in zip(W,mod(x)):
        u=t[w]-t[w].mean();q=y[w]/m;B=np.polyval(np.polyfit(u[m>.999],q[m>.999],1) if (m>.999).sum()>4 else [0,np.median(q)],u);R.append(y[w]/B-m)
    return R if full else np.concatenate(R)
if __name__=='__main__':

    J=lambda n:[(q['chi2'],np.array(q['x'])) for q in json.load(open(os.path.join(D,'..','triples',n)))]
    for n in('r1692-solutions-tess.json','r1692-solutions.json'):
        print(n)
        for c,x in J(n):
            S.BACK=A.T0R-800;E=[o for o in S.seasons(x,825,905)];r=resid(x)
            print('  chi2 %.1f tilt %.1f: K2 rms about the model %.4f in %d points (%.4f with no eclipse);'%(c,S.tilt(x),r.std(),len(r),np.concatenate([y[w]-1 for w in W]).std()),'; '.join('%+d %.4f depth %.0f'%(o[0],o[1],1e3*o[3]) for o in E),'; deepest point seen/model',' '.join('%.3f/%.3f'%(1-(y[w]).min(),1-m.min()) for w,m in zip(W,mod(x))),flush=True)
    if sys.argv[1:2]==['refit']:   # TESS, Gaia, ZTF and K2 together; K2 with light shares of its own (Kepler's band is bluer) and 2 ppt of error a point
        from multiprocessing import Pool
        S.use('R1692');S.TE,S.DE=S.__dict__.get('TE'),S.__dict__.get('DE');q=np.loadtxt(os.path.join(S.H,'r1692-ztf.csv'),delimiter=',',skiprows=1);q=q[np.argsort(q[:,2])];zt=q[:,2];Q=J('r1692-solutions.json')
        S.BACK,S.FWD=A.T0R-815,max(S.FWD,zt.max()-A.T0R+30);F=np.array([S.flux(x,zt) for _,x in Q]);out=(F>.9995).all(0);zy=np.zeros(len(zt));zs=zy.copy()
        for o in np.unique(q[:,0]):
            k=q[:,0]==o;m=np.array([np.median(q[k&out&(np.abs(zt-u)<200),3]) if (k&out&(np.abs(zt-u)<200)).sum()>4 else np.median(q[k&out,3]) for u in zt[k]]);zy[k]=10**(-.4*(q[k,3]-m));zs[k]=np.hypot(1.4826*np.median(np.abs(zy[k&out]-1)),.02)
        near=~out;LO=np.r_[S.LO,.05,0];HI=np.r_[S.HI,.6,.2];XS=np.r_[S.XS,.01,.01];N=len(S.LO)
        def parts(p):
            z=p[:N].copy();z[17],z[18]=p[N],p[N+1];b=S.BACK;a=S.resid(p[:N]);c=np.clip((zy[near]-S.flux(p[:N],zt[near]))/zs[near],-6,6);d=resid(z)/.002;S.BACK=b;return a,c,np.clip(d,-15,15)
        global job
        def job(x):
            f=lambda p:np.concatenate(parts(p));x=np.clip(np.r_[x,x[17],x[18]],LO+1e-6,HI-1e-6)
            for n in(12,25): w=least_squares(f,x,bounds=(LO,HI),x_scale=XS,loss='soft_l1' if n==12 else 'linear',max_nfev=n);x=np.clip(w.x,LO+1e-6,HI-1e-6)
            return 2*w.cost,[float((u**2).sum()) for u in parts(w.x)],w.x.tolist()
        rng=np.random.default_rng(3);X=[x for _,x in Q]+[x for _,x in J('r1692-solutions-tess.json')]+[Q[i%4][1]*(1+rng.normal(0,.01,N)*(np.arange(N)>8)) for i in range(7)]
        if sys.argv[2:]:                  # refit more: go on from the best of each family, shaken by a tenth of a step
            K=[]
            for q in json.load(open(os.path.join(D,'r1692-k2-solutions.json'))):
                x=np.array(q['x']);same=[z for z in K if abs(S.tilt(z[:N])-S.tilt(x[:N]))<8 and (z[4]-90)*(x[4]-90)>0]
                if len(same)<2: K.append(x)
            X=K[:6]+[x+rng.normal(0,.1,N+2)*XS for x in K[:6]]
            def job(x):
                f=lambda p:np.concatenate(parts(p))
                for n in(35,35): w=least_squares(f,np.clip(x,LO+1e-6,HI-1e-6),bounds=(LO,HI),x_scale='jac' if n==0 else XS,max_nfev=n,xtol=1e-10,ftol=1e-7);x=w.x+rng.normal(0,.02,N+2)*XS
                return 2*w.cost,[float((u**2).sum()) for u in parts(w.x)],w.x.tolist()
            globals()['job']=job
        with Pool(4) as p: R=sorted(p.map(job,X,chunksize=1))
        json.dump([dict(chi2=c,parts=b,x=x) for c,b,x in R],open(os.path.join(D,'r1692-k2-solutions.json'),'w'))
        for c,b,x in R:
            x=np.array(x);S.BACK=A.T0R-800;y4=[o for o in S.seasons(x[:N],4300,16500)];last=max([o[1] for o in y4 if o[3]>.002],default=0)
            print('chi2 %.1f (TESS+Gaia %.1f, ZTF %.1f, K2 %.1f) tilt %.1f i1 %.2f m %.3f %.3f %.3f R %.3f %.3f L2 TESS %.3f K2 %.3f; last eclipse over 2 ppt %s'%(c,*b,S.tilt(x[:N]),x[4],x[12],x[13],x[11],x[14],x[15],x[17],x[N],S.iso(last)[:7] if last else '-'),flush=True)
