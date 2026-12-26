"""R2912 (TIC 319440860) as three stars: the 6.84-d pair inside Gaia DR4's 131.4-d orbit, fitted at once to TESS's 13 eclipses (times; depths only loosely, as a neighbour as bright 14" off dilutes each sector by an unknown share),
NEOWISE's exposures of 2013-2024, ZTF's g light of 2018-2024 and ASAS-SN's visits of 2013-2026 near eclipses (r2912-exposures.csv; ASAS-SN reduced by Earthshine, each visit's dithers averaged, 0.006 added to the errors, one free depth scale), with switch_photodyn.py's machinery.  Gaia's velocity orbit (period, periastron, e, w, K of the third star) is a prior.
Steps: fit S [start.json]   refits of S seconds on each core from the stored solutions, shaken, best kept (r2912-photodyn.json)
       held S start.json    ZTF left out, refitted from solutions that never saw it (or, without a file, from the stored one shaken), ZTF foretold;   nogaia: Gaia's orbit left out
       foretell     ASAS-SN's light against r2912-without-asassn.json, a solution that never saw it
       sample N             N steps of emcee from the best;   show: the fit, masses, errors, the eclipse's changes, coming eclipses
Run from the repository root:  python3 reviews/duet-findings/triples/r2912_photodyn.py <step>   (needs numba, SciPy, Astropy, tess-point, emcee)"""
import os,sys;NOG='nogaia' in sys.argv;os.environ['GAIA']='' if NOG else '1'
import json,time,math,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);A_=sys.argv[1:];sys.argv=sys.argv[:1]
import switch_photodyn as S;from scipy.optimize import least_squares;from multiprocessing import Pool
JS=H+'/r2912-photodyn.json';D=pd.read_csv(H+'/r2912-exposures.csv');NOZ='held' in A_;T,Y,SG=D.btjd.values,D.dip.values,D.sigma.values;ZT=(D.source=='ztf').values;AS=(D.source=='asassn').values;USE=~ZT if NOZ else np.ones(len(D),bool)
S.setup('R2912');S.TE,S.DE=.0008,.02;S.BACK=S.A.T0R-T.min()+30;S.FWD=max(T.max(),S.EV[:,1].max())-S.A.T0R+30
def model(p,t): return 1-S.flux(p,t)
def scaled(m,k):   # ASAS-SN's own depth scale (its beam takes in the neighbour), solved for each model
    a=AS[k];s=(Y[k][a]*m[a]/SG[k][a]**2).sum()/max((m[a]**2/SG[k][a]**2).sum(),1e-9) if a.any() else 1.;s=min(max(s,.7),1.4);m=m.copy();m[a]*=s;return m,s
def res(p,cl=4.):
    a=S.times(p)
    try: m=scaled(model(p,T[USE]),USE)[0]
    except Exception: return np.r_[a,np.full(USE.sum(),9.)]
    r=(Y[USE]-m)/SG[USE];r=np.sign(r)*np.where(np.abs(r)>cl,np.sqrt(np.maximum(2*cl*np.abs(r)-cl*cl,0)),np.abs(r));return np.nan_to_num(np.r_[a,r],nan=9.)
def parts(p):
    r=S.times(p);n=2*len(S.EV);m,s=scaled(model(p,T),np.ones(len(T),bool));q=np.minimum(((Y-m)/SG)**2,16);return 'TESS %.0f (%d eclipses), priors %.0f, NEOWISE %.0f (%d), ZTF %.0f (%d), ASAS-SN %.0f (%d, depth scale %.3f)'%((r[:n]**2).sum(),len(S.EV),(r[n:]**2).sum(),q[~ZT&~AS].sum(),(~ZT&~AS).sum(),q[ZT].sum(),ZT.sum(),q[AS].sum(),AS.sum(),s)
def job(a):
    x,seed,secs=a;rng=np.random.default_rng(seed);t0=time.time();best=None;x=np.array(x)
    while best is None or time.time()-t0<secs:
        y=x+(0 if best is None and seed<4 else 1)*rng.normal(0,1,20)*S.XS*rng.choice([.03,.1,.3,1.])
        if rng.random()<.4: y[9]=180-y[9]
        if rng.random()<.3: y[4]=180-y[4]
        try:
            for cl,n in((9.,10),(4.,15)): q=least_squares(res,np.clip(y,S.LO+1e-6,S.HI-1e-6),bounds=(S.LO,S.HI),x_scale=S.XS,loss='soft_l1',f_scale=4.,max_nfev=n,args=(cl,));y=q.x
        except Exception: continue
        if best is None or q.cost<best[0]: best=(float(q.cost),[float(v) for v in q.x]);x=q.x
    return best
def lnp(x):
    if (x<=S.LO).any() or (x>=S.HI).any(): return -np.inf
    r=res(x,4.);return -.5*(r**2).sum()
def say(c,x): print('%.0f '%(2*c)+S.line(0,x)[4:]+'  tilt %.2f'%S.tilt(x));print('    ',parts(np.array(x)))
if __name__=='__main__':
    m=A_[0]
    if m=='fit':
        X=[q[1] for q in json.load(open(A_[2]))][:3] if len(A_)>2 else [json.load(open(JS))['x']]
        with Pool(4) as p: Q=sorted(p.map(job,[(X[i%len(X)],i,float(A_[1])) for i in range(4 if len(X)<3 else 6)],chunksize=1))
        for q in Q: say(*q)
        if not os.path.exists(JS) or Q[0][0]<json.load(open(JS))['cost']: json.dump(dict(names=S.NM,cost=Q[0][0],x=Q[0][1]),open(JS,'w'))
    x=np.array(json.load(open(JS))['x']) if os.path.exists(JS) else None
    if m in('held','nogaia'):
        with Pool(4) as p: 
            X=[q[1] for q in json.load(open(A_[2]))][:4] if len(A_)>2 else [x]*4;Q=sorted(p.map(job,[(X[i],i if len(A_)>2 else 10+i,float(A_[1]) if len(A_)>1 else 40) for i in range(4)],chunksize=1))
        json.dump(Q,open(os.path.expanduser('~/.cache/duet-r2912-%s.json'%m),'w'));print('without ZTF, then ZTF foretold:' if m=='held' else 'without Gaia\'s orbit:');[say(*q) for q in Q[:3]]
        if m=='nogaia': S.ROW='R2912';g=S.G3['R2912'];v=S.gaia(np.array(Q[0][1]));print('   its outer orbit against Gaia\'s in Gaia\'s own errors (place on the orbit in 2016 and 2019, e cos w, e sin w, inclination [none given], size [none given], K of star 3):',np.round(v,1))
        print('   ZTF with no eclipses at all: %.0f'%np.minimum((Y[ZT]/SG[ZT])**2,16).sum())
    if m=='foretell':
        z=np.array(json.load(open(H+'/r2912-without-asassn.json'))['x']);m0=model(z,T);n=np.minimum((Y[AS]/SG[AS])**2,16).sum();print('ASAS-SN foretold by a solution that never saw it (depths as they are, no scale): %.0f for %d visits; with no eclipses %.0f'%(np.minimum(((Y-m0)/SG)[AS]**2,16).sum(),AS.sum(),n))
        yr=2000+(T+5455.5)/365.25;print('depth seen over depth foretold, by year:','; '.join('%d %.2f+-%.2f (%d)'%(y,(Y*m0/SG**2)[k].sum()/(m0**2/SG**2)[k].sum(),(m0**2/SG**2)[k].sum()**-.5,k.sum()) for y in range(2013,2027) for k in [AS&(m0>.02)&(yr.astype(int)==y)] if k.any()))
    if m=='sample':
        import emcee;F=os.path.expanduser('~/.cache/duet-r2912.npy');rng=np.random.default_rng(1);C=np.load(F) if os.path.exists(F) else None
        if C is None:
            J=np.array([(res(x+np.eye(20)[i]*S.XS*.02)-res(x-np.eye(20)[i]*S.XS*.02))/.04 for i in range(20)]).T;V=np.linalg.pinv(J.T@J)*np.outer(S.XS,S.XS);Z=np.array([v for v in rng.multivariate_normal(x,V*.3,900) if lnp(v)>lnp(x)-40][:44])
        else: Z=C[-1,:,:20]
        with Pool(4) as p: E=emcee.EnsembleSampler(len(Z),20,lnp,pool=p,moves=[(emcee.moves.DEMove(),.7),(emcee.moves.DESnookerMove(),.1),(emcee.moves.StretchMove(),.2)]);E.run_mcmc(Z,int(A_[1]))
        G=np.concatenate([E.get_chain(),E.get_log_prob()[:,:,None]],2)[4::5];G=G if C is None else np.concatenate([C,G]);np.save(F,G);print(len(G)*5,'steps, acceptance %.2f, best %.1f (start %.1f), medians by quarter'%(E.acceptance_fraction.mean(),G[:,:,-1].max(),lnp(x)),[round(float(np.median(q)),1) for q in np.array_split(G[:,:,-1],4)]);b=G.reshape(-1,21)[G[:,:,-1].argmax(),:20]
        json.dump(dict(names=S.NM,cost=float(-lnp(b)),x=[float(v) for v in b]),open(JS,'w')) if lnp(b)>lnp(x) else None;R=G[len(G)//2:].reshape(-1,21)[:,:20];np.savetxt(H+'/r2912-draws.csv',R[rng.permutation(len(R))[:80]],fmt='%.8g',delimiter=',',header=','.join(S.NM),comments='')
    if m=='show':
        print('best fit:');say(json.load(open(JS))['cost'],x);R=np.loadtxt(H+'/r2912-draws.csv',delimiter=',',skiprows=1) if os.path.exists(H+'/r2912-draws.csv') else x[None]
        for n,f in list(zip(S.NM,[lambda z,i=i:z[i] for i in range(20)]))+[('tilt',S.tilt),('e1',lambda z:math.hypot(z[2],z[3])),('e2',lambda z:math.hypot(z[7],z[8])),('light of star 1',lambda z:1-z[17]-z[18]),('m3/(M1+M2)',lambda z:z[11]/(z[12]+z[13]))]:
            v=np.array([f(z) for z in R]);v=90+np.abs(v-90) if n in('i1','i2') else np.abs(v) if n=='dO' else v;print('   %-16s %10.4f +- %.4f'%(n,np.median(v),1.4826*np.median(np.abs(v-np.median(v)))))
        yr=lambda t:2000+(t+2457000-2451544.5)/365.25;O=S.seasons(x,-400,9000);print('eclipse depth by the model (ppt, primary) and the drift of each kind against its own mean clock (min), by half-year:')
        for kd in(1,-1):
            o=np.array([(q[1],q[2],q[3]) for q in O if q[0]==kd]);n=np.round((o[:,0]-o[0,0])/S.C['P']);c=np.polyfit(n,o[:,0],1);d=(o[:,0]-np.polyval(c,n))*1440;print('  %s mean period %.6f d; '%('primary' if kd>0 else 'secondary',c[0]),' '.join('%.1f:%.0f/%+.0f'%(a,1e3*o[k,2].mean(),d[k].mean()) for a in np.arange(2014,2042,2.) for k in [np.abs(yr(o[:,0])-a)<.25] if k.any()))
        for t,y,s_,v in zip(T,Y,SG,model(x,T)):
            if v>.03 and t<0: pass
        A=np.arange(2014,2045.);U=[]
        for z in R[:24]:
            o=np.array([(yr(q[1]),1e3*q[3]) for q in S.seasons(z,-400,10700) if q[0]==1]);U.append([o[np.abs(o[:,0]-a)<.2,1].mean() if (np.abs(o[:,0]-a)<.2).any() else 0. for a in A])
        U=np.array(U);print('primary depth over 24 draws (ppt, median and middle two thirds), January of:',' '.join('%d: %.0f (%.0f-%.0f)'%(a,*np.quantile(U[:,i],[.5,.16,.84])) for i,a in enumerate(A)))
        print('exposures inside eclipses (BTJD seen/model ppt):');q=model(x,T);k=q>.03
        for src in('neowise','ztf'): j=k&(D.source==src).values;print('  ',src,'; '.join('%.2f %.0f/%.0f'%v for v in zip(T[j],1e3*Y[j],1e3*q[j])))
        print('coming eclipses:');[print('   %s BTJD %.3f  %s UTC  %.0f ppt undiluted'%('P' if o[0]>0 else 'S',o[1],S.iso(o[1]),1e3*o[3])) for o in S.seasons(x,4385,4450)]
