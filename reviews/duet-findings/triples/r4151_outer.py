"""R4151 (TIC 240444921): near twins eclipsing every 7.24 d inside Gaia DR4's 100.8-d astrometric orbit; the third star from the eclipse times of three TESS sectors, with r3340_outer.py's flat three-star integration.
Steps, from the repository root:  python3 reviews/duet-findings/triples/r4151_outer.py times    TESS's eclipse times (r4151-times.csv) and ZTF's light (r4151-ztf.csv)
                                  python3 reviews/duet-findings/triples/r4151_outer.py scan N SEC [free] [retro]   (then hop N SEC, and hop N SEC light: with ZTF's points)  N starts on the times with Gaia's period and eccentricity (free: without Gaia), each shaken for SEC seconds
                                  python3 reviews/duet-findings/triples/r4151_outer.py show    the result, ZTF's light held against it, star 3's conjunctions (needs numba, scipy)"""
import os,sys;ARG=sys.argv[1:];D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D,D+'/../infrared',D+'/../ztf',D+'/../timing',D+'/../long-orbits'];sys.argv=['x','none'];import r3340_outer as R,json,math,time,numpy as np,pandas as pd;from scipy.optimize import least_squares;from multiprocessing import Pool
np_=np;P0,E0,TIC,RA,DE=7.235869,1713.08738,240444921,323.348153,47.47669;F=D+'/r4151-times.csv';FZ=D+'/r4151-ztf.csv'
def times():
    import shape_depth as H,qlp,time_offsets as TO,ztf_lc as Z;S=qlp.allsec(TIC);O=[];T=6.8/24
    for off in(0,.5):
        for s in sorted(S):
            t,y=S[s];k=np.isfinite(y);t=t[k];y=y[k]/np.nanmedian(y);ex=.0208 if s<27 else .00694 if s<56 else .00231;b0=TO.correction_min(s,t.mean(),RA,DE,tic=TIC)/1440
            for n in range(int((t[0]-E0)//P0),int((t[-1]-E0)//P0)+2):
                c=E0+(n+off)*P0;k=np.abs(t-c)<.45
                if k.sum()<8 or (np.abs(t[k]-c)<T/2).sum()<4: continue
                u,v=t[k]-c,y[k];f=lambda q:(v-(q[2]+q[3]*u+q[4]*u*u)*(1-q[1]*H.trap(u-q[0],6.85/24,.19,ex)));b=min((least_squares(f,[a,.14,1,0,0],bounds=([-.2,0,.8,-1,-1],[.2,.6,1.2,1,1]),x_scale=[.01,.01,.001,.01,.01],loss='soft_l1',f_scale=.004) for a in(-.05,0,.05)),key=lambda q:q.cost);J=b.jac;e=np.sqrt(np.linalg.pinv(J.T@J)[0,0]*2*b.cost/max(len(u)-5,1));O.append((s,'pri' if off==0 else 'sec',n,round(float(np.mean(c+b.x[0]-b0)),5),round(e*1440,2),round(b.x[1]*1e3,1)))
    pd.DataFrame(O,columns=['sector','kind','cycle','btjd','err_min','depth_ppt']).to_csv(F,index=False,lineterminator='\n');W=[]
    for q in Z.lightcurves(RA,DE,3.):
        if q['sep']<2 and len(q['t'])>15: m=np.asarray(q['mag']);y=1-10**(-.4*(m-np.median(m)));W+=[(t,v,max(1.4826*np.median(np.abs(y)),.008),q['filter']) for t,v in zip(q['t'],y)]
    pd.DataFrame(W,columns=['btjd','drop','err','band']).sort_values('btjd').round(5).to_csv(FZ,index=False,lineterminator='\n');print(open(F).read(),len(W),'ZTF points')
if ARG[:1]==['times']: times();sys.exit()
e=pd.read_csv(F);R.TP=e[e.kind=='pri'][['btjd','err_min']].values;R.TS=e[e.kind=='sec'][['btjd','err_min']].values;R.TR=float(R.TP[0,0]);TPR=R.TR;FREE='free' in ARG;R.SG=-1 if 'retro' in ARG else 1;R.DT=float(os.environ.get('DT',.18));MP=(2.6,.4)
def body(x):
    P1,T1,h1,k1,P2,l2,h2,k2,m3,M=x;m2=M/2.02;m1=M-m2;e1=math.hypot(h1,k1);W1=math.atan2(k1,h1);e2=math.hypot(h2,k2);W2=math.atan2(k2,h2)
    r1,v1=R.kep(R.G*M,P1,e1,W1,math.pi/2-W1);r2,v2=R.kep(R.G*(M+m3),P2,e2,W2,l2-W2,R.SG);m=np.array([m1,m2,m3]);b=-m3/(M+m3)*r2;vb=-m3/(M+m3)*v2;return m,np.array([b-m2/M*r1,b+m1/M*r1,b+r2]),np.array([vb-m2/M*v1,vb+m1/M*v1,vb+v2])
R.body=body
def res(x,z=None):
    e2=math.hypot(x[6],x[7]);n=len(R.TP)+len(R.TS)+4
    if e2>.85: return np.full(n,1e3)
    pr,se,_=R.ecl(x,1700.,3600.)
    if len(pr)<3 or len(se)<3: return np.full(n,1e3)
    f=1. if z is None else z;r=[(R.near(pr,R.TP[:,0])-R.TP[:,0])*1440/np.hypot(R.TP[:,1],.8)/f,(R.near(se,R.TS[:,0])-R.TS[:,0])*1440/np.hypot(R.TS[:,1],.8)/f]
    r.append([(x[4]-100.78)/(20. if FREE else .6),(e2-.335)/(.4 if FREE else .05),(x[9]-MP[0])/MP[1],x[8]/20]);return np.concatenate(r)
z_=pd.read_csv(FZ);ZT,ZY,ZS=z_.btjd.values,z_['drop'].values,z_.err.values
def shape(q,t,d=.143): return d*np.clip((.1427-np.abs(R.near(q,t)-t))/(.1427*.81),0,1)
LIGHT='light' in ARG;FL=1.5 if LIGHT else .8              # light: ZTF's points join the fit, and the TESS times get a 1.5-min floor for spots
def res0(x,z=None):
    if not LIGHT: return res(x,z)
    e2=math.hypot(x[6],x[7])
    if e2>.85: return np.full(len(R.TP)+len(R.TS)+4+len(ZT),1e3)
    pr,se,_=R.ecl(x,1200.,3600.);f=1. if z is None else z;r=(ZY-shape(pr,ZT)-shape(se,ZT))/ZS;r=r/np.sqrt(1+(r/5)**2)
    return np.concatenate([(R.near(pr,R.TP[:,0])-R.TP[:,0])*1440/np.hypot(R.TP[:,1],FL)/f,(R.near(se,R.TS[:,0])-R.TS[:,0])*1440/np.hypot(R.TS[:,1],FL)/f,[(x[4]-100.78)/(20. if FREE else .6),(e2-.335)/(.4 if FREE else .05),(x[9]-MP[0])/MP[1],x[8]/20],r])
R.res=res0;R.XS=np.array([.003,.0007,.0015,.01,.3,.1,.04,.04,.08,.2])
def lims(): R.LO=np.array([7.15,TPR-.02,-.05,-.25,60 if FREE else 98.5,-30,-.7,-.7,.02,1.2]);R.HI=np.array([7.32,TPR+.02,.06,.25,160 if FREE else 103,40,.7,.7,4.,4.5])
lims()
def start(a):
    seed,sec=a;rng=np.random.default_rng(seed);best=None;h0=np.pi/2*((e[e.kind=='sec'].btjd.values[0]-R.TP[0,0])/P0-.5)
    for _ in range(30):
        w=rng.uniform(0,2*math.pi);e2=rng.uniform(0,.6) if FREE else .335;x=np.array([7.2359+rng.normal(0,.008),TPR,.005+rng.normal(0,.004),rng.normal(0,.04),rng.uniform(70,140) if FREE else 100.78,rng.uniform(0,2*math.pi),e2*math.cos(w),e2*math.sin(w),rng.uniform(.3,2.2),MP[0]]);c=np.log1p(res(x,20.)**2).sum()
        if best is None or c<best[0]: best=(c,x)
        if c<best[0]+25:                      # the mean clock over 250 cycles is a needle: walk it
            for P1 in x[0]+np.arange(-.012,.0121,.0012):
                y=x.copy();y[0]=P1;c=np.log1p(res(y,20.)**2).sum()
                if c<best[0]: best=(c,y)
    x=best[1]
    try:
        for z in(20.,5.,1.): x=R.lsq(x,z,15).x
        return R.hop((x.tolist(),seed,sec))
    except Exception as ex: return None
def hopw(a): return R.hop((walk(a[0]),)+tuple(a[1:]))
def walk(x):                              # the mean clock over 250 cycles is a needle: walk it
    x=np.array(x);f=lambda P1:np.log1p((res(np.r_[P1,x[1:]],20.)[:15])**2).sum()
    for w,n in((.003,41),(.0002,21)): g=x[0]+np.linspace(-w,w,n);x[0]=g[int(np.argmin([f(v) for v in g]))]
    return x.tolist()
def line(c,x): x=np.array(x);return 'chi2 %.1f P2 %.2f m3 %.2f e2 %.3f w2 %.0f M %.2f e1 %.4f w1 %.0f P1 %.4f l2 %.2f'%(c,x[4],x[8],math.hypot(x[6],x[7]),math.degrees(math.atan2(x[7],x[6]))%360,x[9],math.hypot(x[2],x[3]),math.degrees(math.atan2(x[3],x[2]))%360,x[0],x[5]%(2*math.pi))
if __name__=='__main__' and ARG[0]=='scan':
    f=R.CK+'/r4151-%s%s.json'%('free' if FREE else 'gaia','-retro' if R.SG<0 else '');n,sec=int(ARG[1]),float(ARG[2]);sd=int(time.time())%100000
    with Pool(4) as p: Q=[list(q) for q in p.imap_unordered(start,[(sd+i,sec) for i in range(n)]) if q]
    Q=sorted(Q+(json.load(open(f)) if os.path.exists(f) else []));json.dump(Q[:200],open(f,'w'));[print(line(c,x)) for c,x in Q[:12]]
if __name__=='__main__' and ARG[0]=='hop':            # hop N SEC: the leaders shaken for SEC seconds each
    f=R.CK+'/r4151-%s%s.json'%('free' if FREE else 'gaia','-retro' if R.SG<0 else '');Q=json.load(open(f.replace('.json','-light.json') if LIGHT and os.path.exists(f.replace('.json','-light.json')) else f));f=f.replace('.json','-light.json') if LIGHT else f;Q=[[float((R.res(np.array(x))**2).sum()),x] for c,x in Q[:40]] if LIGHT else Q;Q.sort();K=[];sd=int(time.time())%100000
    for c,x in Q:
        if all(abs((x[5]-y[5]+math.pi)%(2*math.pi)-math.pi)>.05 or abs(x[8]-y[8])>.06 for _,y in K): K.append((c,x))
    with Pool(4) as p: W=[list(w) for w in p.map(hopw,[(x,sd+i,float(ARG[2])) for i,(c,x) in enumerate(K[:int(ARG[1])])],chunksize=1)]
    json.dump(sorted(W+(Q if 'keep' in ARG else []))[:200],open(f,'w'));[print(line(c,x)) for c,x in sorted(W)]
if __name__=='__main__' and ARG[0]=='show':
    g=D+'/r4151-outer.json';f=R.CK+'/r4151-gaia-light.json'
    if os.path.exists(f):
        K=[]
        for c,x in json.load(open(f)):
            if all(abs((x[5]-y[5]+math.pi)%(2*math.pi)-math.pi)>.3 or abs(x[8]-y[8])>.12 for _,y in K): K.append((c,x))
        json.dump([dict(chi2=c,x=x) for c,x in K[:4]],open(g,'w'))
    R.DT=.1;iso=lambda t:str(np.datetime64('2014-12-08T12:00')+np.timedelta64(int(round(t*1440)),'m')).replace('T',' ');print('%d TESS times, %d ZTF points; near twins (2.6 +- 0.4 Msun assumed for both), one plane, Gaia\'s period and eccentricity as priors'%(len(R.TP)+len(R.TS),len(ZT)));NX=[]
    for w in json.load(open(g)):
        x=np.array(w['x']);x[0]=walk(x)[0];pr,se,_=R.ecl(x,1200.,4800.);print(line(w['chi2'],x));d=lambda q,t:np.round((t-R.near(q,t))*1440,1);print('   seen less model (min): primaries',d(pr,R.TP[:,0]),'secondaries',d(se,R.TS[:,0]));c=lambda M:np.minimum(((ZY-M)/ZS)**2,25).sum();c0=c(0*ZY);print('   ZTF, chi2 against no eclipses: %.0f;'%(c(shape(pr,ZT)+shape(se,ZT))-c0),' all moved by',', '.join('%+d min %.0f'%(s,c(shape(pr+s/1440,ZT)+shape(se+s/1440,ZT))-c0) for s in(-60,-30,-15,15,30,60)))
        n=np.arange(256);P=np.polyfit(np.arange(len(pr)),pr,1);print('   mean period %.6f d; primaries swing %.0f min about it'%(P[0],np.ptp((pr-np.polyval(P,np.arange(len(pr))))*1440)));NX.append([iso(t) for t in pr[(pr>4385)&(pr<4430)]])
    print('primaries to come (UTC), one column a solution:');[print('  ','   '.join(q)) for q in zip(*NX)]
