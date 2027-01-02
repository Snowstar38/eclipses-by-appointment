"""R4612 (TIC 61344237) as three stars, all its eclipse light at once: an 8.67-d pair inside a 116.8-d orbit, eclipsing each other and the third star, 2018-2026.
Input r4612-light.csv (step `data`: QLP in sectors 6 and 33, cubes in 108-111; 15-min bins, 30 in sector 6; windows round every eclipse and two empty ones).  Each window has its own baseline: a line, or a quartic under the crossings of BTJD 2219-2223 and 4311-4314.
Steps: search N    how the solution was found: N seconds of a two-orbit model with random masses and shapes on the crossings alone, printed best first (none of it is needed by the steps below)
       fit K S     from r4612-solution.json: K perturbed refits of S seconds on each of 4 cores; keeps the best
       held        the crossing of BTJD 4380.4 (the third star in front of star 1) left out, refitted, foretold
       tilts       refits from outer orbits turned by up to 180 deg on the sky
       sample N    N steps of an emcee sampler;  errors: medians and 68% ranges from its second half (r4612-errors.csv, r4612-draws.csv)
       figure      r4612-crossings.png
       show        the fit window by window, light, masses, tilt, coming crossings
Run from the repository root:  python3 reviews/duet-findings/triples/r4612_photodyn.py <step>   (needs numba, SciPy; `data` also Astropy and tess-point)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,math,time,numpy as np
from multiprocessing import Pool
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import a73_photodyn as A
A.T0R=TR=2220.;P1,P2=8.67365,116.8;NM=A.NM;HH=P1/16;JS=os.path.join(H,'r4612-solution.json');CSV=os.path.join(H,'r4612-light.csv')
TIC,RA,DE=61344237,99.5624228227714,-14.355211084196098
WIN={6:((1470.2,1471.),(1478.8,1479.6),(1487.5,1488.35),(1483.,1483.8)),33:((2207.2,2208.),(2215.9,2216.7),(2224.55,2225.3),(2218.9,2223.3),(2203.,2203.9),(2211.6,2212.6)),108:((4305.95,4306.7),(4310.9,4314.2),(4314.55,4315.35),(4298.,4298.4)),109:((4323.3,4324.),(4340.6,4341.4)),110:((4349.3,4350.1),(4357.9,4358.7),(4366.6,4367.2)),111:((4379.,4381.7),(4383.95,4384.8),(4385.,4386.))}
def data():
    sys.path[:0]=[os.path.join(H,'..',d) for d in('long-orbits','ffi-pixels','novelty','timing')];import qlp,ffi_wcs as W,tess_cube as TC,time_offsets as TO
    from tess_stars2px import tess_stars2px_function_entry as X
    O=[]
    for s,win in WIN.items():
        if s<99:
            t,f=qlp.lc(TIC,s);t=t-np.ravel(TO.correction_min(s,t,RA,DE,tic=TIC))/1440
        else:
            o=X(TIC,RA,DE,trySector=s)
            try: L=list(W.locate(s,RA,DE))
            except Exception: L=[]
            if not L or not np.isfinite(L[0][2]): L=[(int(o[4][0]),int(o[5][0]),float(o[6][0])-1,float(o[7][0])-1)]
            cam,ccd,c,r=L[0];r0,c0=int(round(r))-6,int(round(c))-6;d=TC.cached_cutout(s,cam,ccd,r0,c0,13,f'cl{TIC}');t=(d['TSTART']+d['TSTOP'])/2;q=d.get('DQUALITY',d.get('QUALITY'));f=d['flux'].astype(float);k=(q==0)&np.isfinite(f).all(axis=(0,1));f,t=f[:,:,k],t[k]
            y,x=np.mgrid[:13,:13];R=np.hypot(y-(r-r0),x-(c-c0));f=(f-np.median(f[R>=4.5],axis=0))[R<=1.9].sum(0)
        f=f/np.median(f);m=30 if s==6 else 15;b=np.floor(t*1440/m).astype(int);b-=b[0];n=np.bincount(b);g=n>.5*np.median(n[n>0]);t,f=np.bincount(b,t)[g]/n[g],np.bincount(b,f)[g]/n[g];sd=1.4826*np.median(np.abs(np.diff(f)))/1.414
        for i,(a,b) in enumerate(win): O+=[(s,i,x,y,sd) for x,y in zip(t,f) if a<x<b and abs(x-2207.7756)>.005]   # one bad frame
    np.savetxt(CSV,O,fmt=['%d','%d','%.5f','%.6f','%.6f'],delimiter=',',header='sector,window,btjd,flux,sigma',comments='')
MT0=3.36   # the system's absolute TESS magnitude (T 12.34, Gaia DR3's 1.674 mas, a tenth of a magnitude of dust)
MM=np.array([.15,.23,.37,.44,.50,.57,.63,.70,.73,.82,.88,.94,1.02,1.08,1.33,1.61,1.9,2.5]);MT=np.array([12.1,11.,9.6,8.7,8.05,7.4,7.05,6.3,6.,5.45,5.05,4.7,4.1,3.9,3.,2.35,1.6,.5])
MS=lambda M:M**.9 if M<1.05 else M**1.25
LO=np.array([P1-.05,2216.,-.6,-.6,84,114.5,2171.5,-.6,-.6,86,-200,.12,.12,.08,.12,.1,.12,0,0]);HI=np.array([P1+.05,2216.6,.6,.6,96,118.5,2175.5,.6,.6,94,200,2.5,2.5,2.,4,3.,4,.98,.99])
XS=np.array([.001,.01,.02,.02,.2,.05,.1,.02,.02,.05,2,.05,.05,.05,.04,.04,.04,.02,.02])
def use(skip=lambda s,w:False):
    global S,W,T,Y,SG,J
    D=np.loadtxt(CSV,delimiter=',',skiprows=1);D=D[[not skip(s,w) for s,w in D[:,:2]]];S,W,T,Y,SG=D.T;SG=np.hypot(SG,4e-4);K=S*100+W;J=[]
    for q in np.unique(K):
        j=np.where(K==q)[0];n=5 if T[j[-1]]-T[j[0]]>3 else 2;u=2*(T[j]-T[j[0]])/(T[j[-1]]-T[j[0]])-1;V=np.vander(u,n)/SG[j,None];J.append((j,np.vander(u,n)@np.linalg.pinv(V)/SG[j][None]))   # projector on the window's baseline
def tracks(p,fwd=2195): x,v,m=A.state(p,False);return *A.track(x,v,m,HH,int(fwd/HH)),*A.track(x,v,m,-HH,int(770/HH))
def flux(p,t,fwd=2195): K=tracks(p,fwd);return A.light(t,K[0],K[1],TR,HH,K[2],K[3],np.array(p[14:17])*A.RS,np.array([1-p[17]-p[18],p[17],p[18]]))
def prior(p):
    """Wide: each star's light within 0.6 mag and radius within 20% of the main sequence for its mass; Gaia DR4's eccentricity and inclination."""
    M=[p[12],p[13],p[11]];L=[1-p[17]-p[18],p[17],p[18]];return np.array([(MT0-2.5*math.log10(max(l,1e-5))-np.interp(m,MM,MT))/.6 for l,m in zip(L,M)]+[(r-MS(m))/(.2*r) for r,m in zip(p[14:17],M)]+[(math.hypot(p[7],p[8])-.134)/.03,p[2]/.4,p[3]/.4,(abs(p[9]-90)-2.3)/2.6*0,min(0,L[0])*200])
def model(p):
    o=flux(p,T)-1;B=np.zeros(len(T))
    for j,V in J: B[j]=V@(Y[j]-1-o[j])
    return o,B
def res(p,fl=0.):
    if math.hypot(p[2],p[3])>.7 or math.hypot(p[7],p[8])>.7: return np.full(len(T)+11,30.)
    try: o,B=model(p)
    except Exception: return np.full(len(T)+11,30.)
    return np.nan_to_num(np.r_[(Y-1-o-B)/np.hypot(np.hypot(SG,fl),.01*np.abs(o)),prior(p)],nan=30.)
chi=lambda x:float((np.clip(np.abs(res(x)),0,6)**2).sum())
DX=np.array([2e-5,2e-4,2e-4,5e-4,.01,.002,.005,2e-4,3e-4,.002,.02,.005,.005,.003,.004,.003,.004,2e-4,4e-4])   # steps for the derivatives, wide enough to stand clear of rounding in the disc integrals
def jac(x,fl=0.):
    f=res(x,fl);return np.array([(res(x+d*np.eye(19)[i],fl)-f)/d for i,d in enumerate(np.where(x+DX<HI,DX,-DX))]).T
solve=lambda x,n,fl=0.:least_squares(res,np.clip(x,LO+1e-6,HI-1e-6),jac=jac,bounds=(LO,HI),x_scale=XS,loss='soft_l1',f_scale=5.,max_nfev=n,args=(fl,)).x
def tilt(x): i1,i2,d=(math.radians(x[k]) for k in(4,9,10));return math.degrees(math.acos(min(1,math.cos(i1)*math.cos(i2)+math.sin(i1)*math.sin(i2)*math.cos(d))))
def hop(a):
    x,seed,secs=a;rng=np.random.default_rng(seed);b=solve(np.array(x),20);c=chi(b);t0=time.time()
    while time.time()-t0<secs:
        z=b+rng.normal(0,1,19)*XS*rng.choice([1,3,8])
        if rng.random()<.5: z[9]=180-z[9]
        if rng.random()<.3: z[4]=180-z[4]
        q=solve(solve(z,8,.004),15);d=chi(q)
        if d<c-.01: c,b=d,q
    return c,[float(v) for v in b]
def shaken(a):
    x,i=a;rng=np.random.default_rng(i);z=np.array(x);z[2:4]+=rng.normal(0,.01,2);z[7:9]+=rng.normal(0,.006,2);z[4]+=rng.normal(0,.2);z[9]+=rng.normal(0,.05);z[10]+=rng.normal(0,1);z[11:14]*=rng.uniform(.93,1.07,3);z[14:17]*=rng.uniform(.95,1.05,3)
    for fl in(.03,.01,.004): z=solve(z,15,fl)
    z=solve(z,30);return chi(z),[float(v) for v in z]
def turned(a):
    x,d=a;z=np.array(x);z[10]=d
    for fl in(.02,.006,.002): z=solve(z,12,fl)
    z=solve(z,20);return chi(z),[float(v) for v in z],d
def cov(x): r=res(x);n=len(T);J_=np.array([(res(x+np.eye(19)[i]*DX)-res(x-np.eye(19)[i]*DX))/2/DX[i] for i in range(19)]).T;J_[:n]/=max(1,math.sqrt((np.clip(r[:n],-6,6)**2).mean()));J_*=XS;return np.linalg.inv(J_.T@J_)*np.outer(XS,XS)
def lnp(x):
    if (x<=LO).any() or (x>=HI).any(): return -np.inf
    r=res(x);n=len(T);return -.5*((np.clip(r[:n],-6,6)**2).sum()/SCALE+(r[n:]**2).sum())
SCALE=1.25   # chi2 per point of the best fit
def dips(x,a,b,step=.01):
    t=np.arange(a,b,step);l=1-flux(x,t,max(2195,b-TR+5));n=l>.002;n[0]=n[-1]=False;e=np.where(np.diff(n.astype(int))!=0)[0]+1;return [(t[p+l[p:q].argmax()],1e3*l[p:q].max(),(q-p)*step*24) for p,q in zip(e[::2],e[1::2])]
def iso(t):
    import datetime;return (datetime.datetime(2000,1,1,12)+datetime.timedelta(days=t+2457000-2451545)).strftime('%Y-%m-%d %H:%M')
def line(c,x): return '%.0f '%c+' '.join('%s %.5g'%z for z in zip(NM,x))+'  tilt %.2f'%tilt(x)
if __name__=='__main__':
    m=sys.argv[1]
    if m=='data': data();sys.exit()
    if m=='search': import r4612_search as R4;R4.main(float(sys.argv[2]));sys.exit()
    use();Q=json.load(open(JS));x=np.array(Q['x'])
    if m=='fit':
        with Pool(4) as p: R=sorted(p.map(hop,[(x,i+int(sys.argv[4]) if len(sys.argv)>4 else i,float(sys.argv[3])) for i in range(int(sys.argv[2]))]),key=lambda r:r[0])
        for r in R: print(line(*r))
        if R[0][0]<chi(x): json.dump(dict(chi2=R[0][0],points=len(T),x=R[0][1]),open(JS,'w'))
    if m=='held':
        use(lambda s,w:s==111 and w==0)
        with Pool(4) as p: R=sorted(p.map(shaken,[(x,i) for i in range(8)],chunksize=1),key=lambda r:r[0])
        print('starts end at',[round(r[0]) for r in R]);y=np.array(R[0][1]);print(line(chi(y),y));f=lambda z:[(round(float(a),3),round(float(d),1),round(h,1)) for a,d,h in dips(z,4377.5,4383.5)];print('foretold (BTJD, ppt, h):',f(y));print('fitted with it:',f(x));use();o,B=model(y);k=(S==111)&(W==0);n=np.median((Y-1)[k][(T[k]<4379.6)|(T[k]>4381.2)]);z=((Y-1-n-o)/SG)[k];print('chi2 of its %d points, only the level free: %.0f; with no dip %.0f'%(k.sum(),(z**2).sum(),(((Y-1-n)/SG)[k]**2).sum()))
    if m=='tilts':
        with Pool(4) as p: R=sorted(p.map(turned,[(x,d) for d in(-60,-30,-12,12,30,60,150,165,180,195)],chunksize=1),key=lambda r:r[0])
        for c,z,d in R: print('started at %4d deg: '%d,line(c,z))
    if m=='sample':   # sample N: N steps of 48 walkers (emcee), kept in ~/.cache/duet-r4612.npy and continued from there
        import emcee
        F=os.path.expanduser('~/.cache/duet-r4612.npy');rng=np.random.default_rng(3);C=np.load(F) if os.path.exists(F) else None
        if C is None: V=cov(x);Z=np.array([z for z in rng.multivariate_normal(x,V*.3,400) if np.isfinite(lnp(z)) and lnp(z)>lnp(x)-60][:48])
        else: Z=C[-1,:,:19]
        with Pool(4) as p: E=emcee.EnsembleSampler(len(Z),19,lnp,pool=p,moves=[(emcee.moves.DEMove(),.7),(emcee.moves.DESnookerMove(),.1),(emcee.moves.StretchMove(),.2)]);E.run_mcmc(Z,int(sys.argv[2]))
        D=np.concatenate([E.get_chain(),E.get_log_prob()[:,:,None]],2)[4::5];D=D if C is None else np.concatenate([C,D]);np.save(F,D);b=D.reshape(-1,20)[D[:,:,-1].argmax()];print(len(D)*5,'steps, acceptance %.2f, best lnp %.1f (start %.1f), median by quarter'%(E.acceptance_fraction.mean(),b[-1],lnp(x)),[round(float(np.median(q)),1) for q in np.array_split(D[:,:,-1],4)])
        if chi(b[:19])<chi(x)-.01: json.dump(dict(chi2=chi(b[:19]),points=len(T),x=[float(v) for v in b[:19]]),open(JS,'w'))
    if m=='errors':
        D=np.load(os.path.expanduser('~/.cache/duet-r4612.npy'));Z=D[len(D)//2:,:,:19].reshape(-1,19);Z[:,9]=90+np.abs(Z[:,9]-90)
        with open(os.path.join(H,'r4612-errors.csv'),'w') as f:
            f.write('parameter,median,minus,plus\n');G=[(n,Z[:,i]) for i,n in enumerate(NM)]+[(n,np.array([g(z) for z in Z[::7]])) for n,g in(('tilt_deg',tilt),('e1',lambda z:math.hypot(z[2],z[3])),('e2',lambda z:math.hypot(z[7],z[8])),('M2/M1',lambda z:z[13]/z[12]),('M3/(M1+M2)',lambda z:z[11]/(z[12]+z[13])),('density1',lambda z:z[12]/z[14]**3),('density2',lambda z:z[13]/z[15]**3),('density3',lambda z:z[11]/z[16]**3),('R1/R3',lambda z:z[14]/z[16]),('R2/R3',lambda z:z[15]/z[16]))]
            for n,v in G: a,b,c=np.percentile(v,[16,50,84]);f.write('%s,%.7g,%.2g,%.2g\n'%(n,b,b-a,c-b))
        np.savetxt(os.path.join(H,'r4612-draws.csv'),Z[np.random.default_rng(0).permutation(len(Z))[:60]],fmt='%.7g',delimiter=',',header=','.join(NM),comments='');print(open(os.path.join(H,'r4612-errors.csv')).read())
    if m=='show': Z=np.loadtxt(os.path.join(H,'r4612-draws.csv'),delimiter=',',skiprows=1)
    if m=='figure':
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        from datetime import datetime
        o,B=model(x);F,ax=plt.subplots(1,4,figsize=(15,4.2),gridspec_kw=dict(width_ratios=(4.4,3.3,2.7,2.2)));ink,blue='#1f2933','#2563eb'
        for a,(s_,w,tt) in zip(ax,((33,3,'January 2021: the pair crosses the bright star'),(108,1,'September 2026: again'),(111,0,'December 2026: it covers the K dwarf'))):
            k=(S==s_)&(W==w);a.plot(T[k],100*(Y-B)[k],'.',color='#9aa5b1',ms=3);t=np.arange(T[k].min(),T[k].max(),.01);a.plot(t,100*flux(x,t),color=blue,lw=1.6);a.set_title(tt,fontsize=10,color=ink,loc='left')
        t=np.arange(4427.5,4429.9,.01);ax[3].plot(t,100*flux(x,t,2400),color=blue,lw=1.6);ax[3].set_title('January 22-23, 2027: forecast',fontsize=10,color=ink,loc='left');ax[0].set_ylabel('light, % of full',color=ink)
        for i,a in enumerate(ax): a.set_ylim((95.8,100.8) if i==2 else (79,102));a.set_xlabel('day (BTJD)',color=ink,fontsize=9);a.grid(alpha=.2);a.spines[['top','right']].set_visible(False);a.ticklabel_format(useOffset=False);a.xaxis.set_major_locator(plt.MaxNLocator(5,integer=True))
        plt.tight_layout();plt.savefig(os.path.join(H,'r4612-crossings.png'),dpi=110)
    if m=='show':
        print(line(chi(x),x),'for',len(T),'points');o,B=model(x);r=(Y-1-o-B)/SG
        for j,_ in J: print('  sector %d, %.1f to %.1f: chi2 %.0f for %d points'%(S[j[0]],T[j[0]],T[j[-1]],(np.clip(r[j],-6,6)**2).sum(),len(j)))
        for a,b in((4394,4480),(4480,4960)):
            for t,d,h in dips(x,a,b):   # one cut off by the end of the window is left out
                if t<b-.3 and d>8 and (b<4500 and d>8 or d>25): s=[dips(z,t-.8,t+.8,.002) for z in Z[:12]];s=[min(q,key=lambda v:abs(v[1]-d))[0] for q in s if q];print('  dip at BTJD %.3f +- %.3f  %s UTC  %.0f ppt  %.1f h'%(t,np.std(s) if s else 0,iso(t),d,h))
