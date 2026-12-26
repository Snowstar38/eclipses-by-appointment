"""R4726 (TIC 352566383), all its light at once: r4612_photodyn.py's model (three stars under their own gravity, every pair eclipsing) on every window that holds, or should hold, an eclipse of the 6.97-d pair in sectors 13, 27, 67, 94 and 101-103, and on the passages of the 80-d orbit in 2020, 2023 and 2026.  Starts from r4726-solutions.json (times and depths only).
Steps: fit K S [seed] (K refits of S seconds from the best three, on 4 cores; keeps the best in r4726-light.json);  others (the best refit of each starting solution);  held (sectors 101-103 left out, then foretold);  sample N, errors, show
Run from the repository root:  python3 reviews/duet-findings/triples/r4726_light.py <step>   (needs numba, SciPy; emcee for sample)"""
import os,sys,json,math,time,numpy as np
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import r4612_photodyn as R
A=R.A;A.T0R=R.TR=3140.;R.HH=6.97/16;JS=os.path.join(H,'r4726-light.json');P,E0=6.9702,3141.796
R.MT0=3.43;R.SCALE=1.
R.LO=np.array([P-.12,3141.4,-.5,-.5,75,77,3115,-.7,-.7,75,-200,.2,.6,.2,.8,.2,.2,0,0]);R.HI=np.array([P+.12,3142.2,.5,.5,105,84,3175,.7,.7,105,200,1.4,1.7,.9,2.2,.9,1.2,.2,.3])
R.XS=np.array([.001,.003,.01,.02,.2,.05,.2,.02,.02,.2,.5,.03,.05,.03,.03,.02,.03,.002,.004]);R.DX=np.array([2e-5,2e-4,2e-4,5e-4,.01,.002,.005,3e-4,3e-4,.005,.02,.002,.003,.002,.003,.002,.004,1e-4,3e-4])
def tracks(p,fwd=1045): x,v,m=A.state(p,False);return *A.track(x,v,m,R.HH,int(fwd/R.HH)),*A.track(x,v,m,-R.HH,int(1495/R.HH))
R.tracks=tracks;R.flux=lambda p,t,fwd=1045:(lambda K:A.light(t,K[0],K[1],R.TR,R.HH,K[2],K[3],np.array(p[14:17])*A.RS,np.array([1-p[17]-p[18],p[17],p[18]])))(tracks(p,fwd))
def prior(p):
    """Light and radii loosely on the main sequence, the host's known mass and radius loosely, DR4's eccentricity."""
    M=[p[12],p[13],p[11]];L=[1-p[17]-p[18],p[17],p[18]];z=[(R.MT0-2.5*math.log10(max(l,1e-5))-np.interp(m,R.MM,R.MT))/.5 for l,m in zip(L,M)]
    return np.array(z+[(p[12]-1.08)/.12,(p[14]-1.38)/.15,(p[15]-R.MS(M[1]))/(.15*p[15]),(p[16]-R.MS(M[2]))/(.15*p[16]),(math.hypot(p[7],p[8])-.232)/.04,p[2]/.4,p[3]/.4,min(0,L[0])*200])
R.prior=prior
def use(skip=()):
    D=np.loadtxt(os.path.join(H,'switch-R4726-light.csv'),delimiter=',',skiprows=1);O=[];w=0;z=np.load(os.path.join(H,'r4726-cube-lc.npz'));S={int(s):D[D[:,0]==s][:,1:4].T for s in np.unique(D[:,0])}
    for s in(101,102,103): t,f=z['s%d'%s];S[s]=np.array([t,f/np.median(f),np.full(len(t),1.4826*np.median(np.abs(np.diff(f/np.median(f))))/1.414)])
    for s,(t,y,e) in sorted(S.items()):
        if s in skip: continue
        c=[(E0+n*P/2,.3) for n in range(-440,320)];c=[q for q in c if t[0]<q[0]<t[-1]];x={27:[(2050.2,.9)],67:[(3145.4,1.)],101:[(4109.6,2.2)],102:[(4140.65,.8)]}.get(s,[]);c=[q for q in c if all(abs(q[0]-a)>b+.3 for a,b in x)]+x
        for a,b in c:
            k=np.abs(t-a)<b
            if k.sum()>(8 if b<.5 else 30): w+=1;O+=[(s,w,p,q,r) for p,q,r in zip(t[k],y[k],e[k])]
    R.S,R.W,R.T,R.Y,R.SG=np.array(O).T;R.SG=np.hypot(R.SG,4e-4);R.J=[]
    for q in np.unique(R.W):
        j=np.where(R.W==q)[0];u=2*(R.T[j]-R.T[j[0]])/(R.T[j[-1]]-R.T[j[0]])-1;n=4 if R.T[j[-1]]-R.T[j[0]]>3 else 2;R.J.append((j,np.vander(u,n)@np.linalg.pinv(np.vander(u,n)/R.SG[j,None])/R.SG[j][None]))
def start(a):
    x,fl=a;z=np.clip(np.array(x[:19]),R.LO+1e-6,R.HI-1e-6)
    for f,n in fl: z=R.solve(z,n,f)
    return R.chi(z),[float(v) for v in z]
STAGES=((.01,12),(.004,15),(.0015,20),(0.,30))
def turned(a):
    x,d,i2=a;z=np.array(x);z[10]=d;z[9]=i2;b=min((R.solve(R.solve(np.r_[z[:4],i1,z[5:]],15,.03),12,.01) for i1 in(z[4],180-z[4])),key=R.chi)
    for f in(.004,.0015,0.,0.): b=R.solve(b,20,f)
    return R.chi(b),[float(v) for v in b],d,i2
def dips(x,a,b,step=.01):
    t=np.arange(a,b,step);l=1-R.flux(x,t,b-R.TR+5);n=l>.002;n[0]=n[-1]=False;e=np.where(np.diff(n.astype(int))!=0)[0]+1;return [(t[p+l[p:q].argmax()],1e3*l[p:q].max(),(q-p)*step*24) for p,q in zip(e[::2],e[1::2])]
def show(x):
    print(R.line(R.chi(x),x),'for',len(R.T),'points');o,B=R.model(x);r=(R.Y-1-o-B)/R.SG
    for s in np.unique(R.S): k=R.S==s;print('   sector %d: chi2 %.0f for %d points; deepest model dip %.1f ppt'%(s,(np.clip(r[k],-6,6)**2).sum(),k.sum(),-1e3*o[k].min()))
if __name__=='__main__':
    m=sys.argv[1];use();Q=[x for c,x in json.load(open(os.path.join(H,'r4726-solutions.json')))][:3];x=np.array(json.load(open(JS))['x']) if os.path.exists(JS) else None
    if m in('others','fit'):
        with Pool(4) as p:
            if m=='others': O=p.map(start,[(q,STAGES) for q in Q],chunksize=1)
            else: O=sorted(p.map(R.hop,[(x,i+int(sys.argv[4]) if len(sys.argv)>4 else i,float(sys.argv[3])) for i in range(int(sys.argv[2]))],chunksize=1),key=lambda r:r[0])
        for o in O: show(np.array(o[1]))
        b=min(O,key=lambda o:o[0])
        if x is None or b[0]<R.chi(x): json.dump(dict(chi2=b[0],points=len(R.T),x=b[1]),open(JS,'w'))
    if m=='show': show(x)
    if m=='held':
        use((101,102,103))
        with Pool(4) as p: O=sorted(p.map(R.shaken,[(x,i) for i in range(8)],chunksize=1),key=lambda r:r[0])
        print('without sectors 101-103, eight disturbed starts end at',[round(o[0]) for o in O],'for',len(R.T),'points');use()
        for o in O[:3]: y=np.array(o[1]);show(y);print('   foretold for 2026 (BTJD, ppt, h):',[(round(a,2),round(b,1),round(c,1)) for a,b,c in dips(y,4100,4182)])
        print('   fitted (BTJD, ppt, h):',[(round(a,2),round(b,1),round(c,1)) for a,b,c in dips(x,4100,4182)])
    if m=='tilts':
        with Pool(4) as p: O=sorted(p.map(turned,[(x,d,i) for d in(-11,0,11,25,169,180,191) for i in(x[9],180-x[9])],chunksize=1),key=lambda r:r[0])
        for c,z,d,i in O: print('node %4d, i2 %.1f: '%(d,i),R.line(c,z))
        c,z=O[0][:2]
        if c<R.chi(x)-.01: z=np.array(z);z=np.r_[z[:4],180-z[4],z[5:9],180-z[9],-z[10],z[11:]] if z[9]>90 else z;json.dump(dict(chi2=R.chi(z),points=len(R.T),x=[float(v) for v in z]),open(JS,'w'))   # the mirror image gives the same light
    if m=='sample':
        import emcee
        F=os.path.expanduser('~/.cache/duet-r4726.npy');rng=np.random.default_rng(3);C=np.load(F) if os.path.exists(F) else None
        Z=C[-1,:,:19] if C is not None else np.array([z for z in rng.multivariate_normal(x,R.cov(x)*.3,600) if R.lnp(z)>R.lnp(x)-60][:48])
        with Pool(4) as p: E=emcee.EnsembleSampler(len(Z),19,R.lnp,pool=p,moves=[(emcee.moves.DEMove(),.7),(emcee.moves.DESnookerMove(),.1),(emcee.moves.StretchMove(),.2)]);E.run_mcmc(Z,int(sys.argv[2]))
        D=np.concatenate([E.get_chain(),E.get_log_prob()[:,:,None]],2)[4::5];D=D if C is None else np.concatenate([C,D]);np.save(F,D);print(len(D)*5,'steps, acceptance %.2f, median lnp by quarter'%E.acceptance_fraction.mean(),[round(float(np.median(q)),1) for q in np.array_split(D[:,:,-1],4)],'; scatter/shift of each parameter, last quarter against third: %.2f worst'%max(abs(np.median(a)-np.median(b))/np.std(b) for a,b in zip(D[len(D)//2:3*len(D)//4,:,:19].transpose(2,0,1),D[3*len(D)//4:,:,:19].transpose(2,0,1))))
    if m=='errors':
        D=np.load(os.path.expanduser('~/.cache/duet-r4726.npy'));Z=D[len(D)//2:,:,:19].reshape(-1,19)
        with open(os.path.join(H,'r4726-errors.csv'),'w') as f:
            f.write('parameter,median,minus,plus\n');G=[(n,Z[:,i]) for i,n in enumerate(R.NM)]+[(n,np.array([g(z) for z in Z[::7]])) for n,g in(('tilt_deg',R.tilt),('e2',lambda z:math.hypot(z[7],z[8])),('M2/M1',lambda z:z[13]/z[12]),('M3/(M1+M2)',lambda z:z[11]/(z[12]+z[13])),('density1',lambda z:z[12]/z[14]**3))]
            for n,v in G: a,b,c=np.percentile(v,[16,50,84]);f.write('%s,%.7g,%.2g,%.2g\n'%(n,b,b-a,c-b))
        np.savetxt(os.path.join(H,'r4726-draws.csv'),Z[np.random.default_rng(0).permutation(len(Z))[:40]],fmt='%.7g',delimiter=',',header=','.join(R.NM),comments='');print(open(os.path.join(H,'r4726-errors.csv')).read())
    if m=='next':
        Z=np.loadtxt(os.path.join(H,'r4726-draws.csv'),delimiter=',',skiprows=1)
        with Pool(4) as p: V=p.starmap(dips,[(z,4395,5400) for z in [x,*Z]])
        for t,d,h in V[0]:
            if d<8: continue
            s=[min(v,key=lambda q:abs(q[0]-t)+abs(q[1]-d)/40) for v in V[1:]];s=np.array([q for q in s if abs(q[0]-t)<1.2]).reshape(-1,3);print('dip at BTJD %.2f +- %.2f  %s UTC  %.0f +- %.0f ppt  %.1f h  (in %d of %d draws)'%(t,s[:,0].std(),R.iso(t),d,s[:,1].std(),h,len(s),len(Z)))
