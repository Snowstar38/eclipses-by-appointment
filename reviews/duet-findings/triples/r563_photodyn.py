"""R563 (TIC 427095568) as three stars, with a73_photodyn.py's machinery: the pair's eclipses that switched on by 2022 and off in 2024, their moving times, the seasons without any, and the one dip of BTJD 3587.92.
Steps (search files go to ~/.cache/duet-r563; the result is r563-photodyn.json):
  data, events      the QLP light (sectors 16-85) and each eclipse's time and depth from it (needs circumbinary/fetch.py's cache)
  scan LO HI N S    N starts at outer periods LO to HI d (even in log), fitted to times, depths and the empty seasons; the dip is not used
Run from the repository root:  python3 reviews/duet-findings/triples/r563_photodyn.py <step>   (needs numba, SciPy, Astropy)"""
import os;os.environ['OMP_NUM_THREADS']='1';os.environ['NUMBA_NUM_THREADS']='1'
import sys,json,math,numpy as np
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import a73_photodyn as A
TIC=427095568;TR=2863.0;P0,E0=8.6518605,1746.95868;SEC=.4698;DIP=3587.918;K1=49.9;A.T0R=TR;NM=A.NM;CD=os.path.expanduser('~/.cache/duet-r563');os.makedirs(CD,exist_ok=True)
def data():
    sys.path[:0]=[os.path.join(H,'..','circumbinary'),os.path.join(H,'..','timing')];import dips as D,time_offsets as TO;O=[]
    for s,t,c in D.data()[TIC]:
        f=c['F'].astype(float);ph=((t-E0)/P0)%1;m=(np.abs((ph+.5)%1-.5)*P0<.2)|(np.abs(ph-SEC)*P0<.26)|(np.abs(t-DIP)<.25);y=f/D.S.rmed(t,f,~m,1.2)
        g=np.diff(t)>.25;ed=np.r_[t[0],t[1:][g],t[:-1][g],t[-1]];ok=np.isfinite(y)&(np.min(np.abs(t[:,None]-ed[None]),1)>.1);q=ok&~m;t=t-np.ravel(TO.correction_min(s,t,320.950316,62.273232,tic=TIC))/1440;sd=1.4826*np.median(np.abs(np.diff(y[q])))/1.414;ok&=~(q&(np.abs(y-1)>6*sd));O+=[(s,a,b,sd) for a,b in zip(t[ok],y[ok])]
    np.savetxt(os.path.join(H,'r563-light.csv'),O,fmt=['%d','%.5f','%.6f','%.6f'],delimiter=',',header='sector,btjd,flux,sigma',comments='')
def events():
    d=np.loadtxt(os.path.join(H,'r563-light.csv'),delimiter=',',skiprows=1);T,Y,S=d[:,1],d[:,2],d[:,3];O=[];f=lambda q,t:1-q[1]*np.clip((q[2]/2-np.abs(t-q[0]))/(q[2]/2*q[3]),0,1)
    for ph,kd in((0.,1),(SEC,-1)):
        for n in range(0,225):
            c=E0+(n+ph)*P0;k=np.abs(T-c)<.3
            if k.sum()<18 or (np.abs(T-c)<.08).sum()<5: continue
            y=1-Y[k];t=T[k]
            if np.sort(y)[-3]<.006 or not(2800<c<3430): O.append((0,c,.05,max(0.,float(np.mean(y[np.abs(t-c)<.08]))),0.)) if c<2100 or c>3500 else None;continue
            c=(t*y*(y>.4*y.max())).sum()/(y*(y>.4*y.max())).sum();k=np.abs(T-c)<.2;t,y=T[k],Y[k]
            if (t<c-.05).sum()<3 or (t>c+.05).sum()<3: continue
            q=least_squares(lambda q:(f(q,t)-y)/.0015,[c,1-y.min(),.21,.5],bounds=([c-.1,.004,.05,.2],[c+.1,.5,.3,1]),x_scale=[.01,.01,.02,.1]);J=np.linalg.pinv(q.jac.T@q.jac)*max(1,2*q.cost/max(1,len(t)-4));O.append((kd,q.x[0],max(float(np.sqrt(J[0,0])),4e-4),1-float(y.min()),q.x[2]*24))
    np.savetxt(os.path.join(H,'r563-events.csv'),sorted(O,key=lambda o:o[1]),fmt=['%d','%.5f','%.5f','%.4f','%.3f'],delimiter=',',header='kind,btjd,err_d,depth,t14_h',comments='')
if os.path.exists(os.path.join(H,'r563-events.csv')): EV=np.loadtxt(os.path.join(H,'r563-events.csv'),delimiter=',',skiprows=1)
TE,DE=.003,.06
LO=[8.45,2863.0-.4,-.14,-.2,83.,30,TR-300,-.75,-.75,60,-60,.08,.9,.45,1.2,.4,.08,.02,0.];HI=[8.85,2863.0+.4,.05,.2,97.,900,TR+300,.75,.75,120,60,1.8,1.6,1.2,2.2,1.4,2.,.3,.4]
XS=[.003,.01,.01,.02,.3,.3,.5,.05,.05,.3,1,.05,.05,.03,.04,.03,.05,.01,.01]
def prior(p):
    """Star 1's mass and radius (TIC, Gaia), Gaia DR3's K1, main-sequence radii for stars 2 and 3, small outer e."""
    ms=lambda M:M**.9 if M<1.05 else M**1.25;a=((p[12]+p[13])*(p[0]/365.25)**2)**(1/3);k=29.7847*a/(p[0]/365.25)*p[13]/(p[12]+p[13])/math.sqrt(max(1e-3,1-p[2]**2-p[3]**2))
    return np.array([(p[12]-1.25)/.12,(k-K1)/2.,(p[14]-1.65)/.2,(p[15]-ms(p[13]))/(.12*p[15]),(p[16]-ms(p[11]))/(.12*p[16]),p[7]/.35,p[8]/.35])
def use(thin=1):
    """QLP light for a73_photodyn's model: eclipses, the dip's day and every `thin`th point elsewhere."""
    d=np.loadtxt(os.path.join(H,'r563-light.csv'),delimiter=',',skiprows=1);ph=((d[:,1]-E0)/P0)%1;k=(np.abs((ph+.5)%1-.5)<.022)|(np.abs(ph-SEC)<.03)|(np.abs(d[:,1]-DIP)<1.2)|(np.arange(len(d))%thin==0);d=d[k];A.SEC,A.T,A.Y,A.SG=d.T;A.SS=[A.SEC==s for s in np.unique(A.SEC)];A.BACK=TR-A.T.min()+1;A.HH=.35
def resid(p,clip,cut=False):
    m=A.model(p,False,fwd=790)
    if cut: g=1.
    else: m,g=A.scaled(m)
    r=(A.Y-m)/np.hypot(A.SG,.006*(1-m)+2e-4)
    if cut: ph=((A.T-E0)/P0)%1;r=np.where((np.abs((ph+.5)%1-.5)*P0<.25)|(np.abs(ph-SEC)*P0<.35),0,r/2)
    r=np.sign(r)*np.where(np.abs(r)>clip,np.sqrt(np.maximum(2*clip*np.abs(r)-clip**2,0)),np.abs(r));return np.r_[r,(np.atleast_1d(g)-1)/.03,prior(p)]
def close(a):
    """From a times-and-depths solution: the light outside the pair's eclipses added (dip included), then all the light at once."""
    x,seed,n=a;rng=np.random.default_rng(seed);use(12);x=np.array(x);lo,hi=np.array(LO)+1e-6,np.array(HI)-1e-6;c=1e99;F=lambda p:np.r_[times(p,False),resid(p,20,True)]
    for k in range(n):
        y=np.clip(x+(0 if k==0 and seed==0 else 1)*rng.normal(0,1,19)*np.array(XS)*rng.choice([.5,2,5]),lo,hi)
        try: q=least_squares(F,y,bounds=(LO,HI),x_scale=XS,max_nfev=30)
        except Exception: continue
        if 2*q.cost<c: c,x=float(2*q.cost),q.x
    return c,[float(v) for v in x]
def family(a):
    """One outer period of the scan, as found and turned by 180 degrees: refitted to the times and depths, then with the dip added."""
    x,flip,seed=a;y=np.array(x)
    if flip: y[7]*=-1;y[8]*=-1;y[6]-=y[5]/2
    c,z=hop((np.clip(y,np.array(LO)+1e-6,np.array(HI)-1e-6),seed,3));d,w=close((z,1000+seed,3));use(12);r=resid(np.array(w),20,True);k=np.abs(A.T-DIP)<.3;return c,z,float((r[:len(A.T)][k]**2).sum()),float((times(np.array(w),False)[:-7]**2).sum()),w
def rival(a):
    """One family against the light of the eclipses themselves, the dip left out of the count."""
    global TE,DE
    x,seed=a;TE,DE=.0008,.02;c,x=hop((x,seed,3));c2,x=full((x,8,[(200,10),(20,10),(6,10),(4,12)]));r=resid(np.array(x),4);k=np.abs(A.T-DIP)<.5;return c,float((r[:len(A.T)][~k]**2).sum()),int((~k).sum()),float((r[:len(A.T)][k]**2).sum()),x
def full(a):
    x,thin,S=a;use(thin);x=np.array(x)
    for cl,k in S: x=least_squares(lambda p:resid(p,cl),np.clip(x,np.array(LO)+1e-6,np.array(HI)-1e-6),bounds=(LO,HI),x_scale=XS,max_nfev=k).x
    return float((resid(x,4)**2).sum()),[float(v) for v in x]
def times(p,sup):
    if math.hypot(p[7],p[8])>.93: return np.full(2*len(EV)+7,99.)
    h=min(.35,p[5]/200);x,v,m=A.state(p,sup);Xp,Vp=A.track(x,v,m,h,int(790/h));Xm,Vm=A.track(x,v,m,-h,int(1140/h));r=[];L=[1-p[17]-p[18],p[17]];R=p[14:16]
    for kd,t,e,d,_ in EV:
        tc,s,k=A.meet(t,TR,Xp,Vp,Xm,Vm,h);s/=A.RS;i=0 if k>0 else 1;dm=L[i]*A.lost(s/R[i],R[1-i]/R[i])
        r+=[(t-tc)/math.hypot(TE,e),(dm-d)/math.hypot(DE*d,.002) if k==kd else 20.] if kd else [0.,dm/.002]
    return np.r_[r,prior(p)]
def start(rng,P2):
    f=P2/(2*math.pi);return np.clip([P0+rng.normal(0,.01),E0+129*P0+rng.normal(0,.01),rng.normal(-.047,.02),rng.normal(0,.05),90+rng.uniform(-3,3),P2,TR+rng.uniform(-.5,.5)*P2,rng.normal(0,.25),rng.normal(0,.25),90+rng.normal(0,.4),rng.choice([-1,1])*rng.uniform(5,40),rng.uniform(.2,1.2),1.25,.75,1.65,.75,.6,.11,.05],np.array(LO)+1e-6,np.array(HI)-1e-6)
def job(a):
    seed,P2,nd=a;rng=np.random.default_rng(seed);best=(1e99,None)
    for _ in range(nd):
        x=start(rng,P2*rng.uniform(.99,1.01));c=np.log1p((times(x,False)[:-7]/8)**2).sum()
        if c<best[0]: best=(c,x)
    try:
        q=least_squares(times,best[1],bounds=(LO,HI),x_scale=XS,args=(False,),loss='soft_l1',f_scale=4,max_nfev=40);q=least_squares(times,q.x,bounds=(LO,HI),x_scale=XS,args=(False,),loss='soft_l1',f_scale=4,max_nfev=30)
    except Exception: return None
    return float(2*q.cost),[float(v) for v in q.x],P2
def hop(a):
    x,seed,n=a;rng=np.random.default_rng(seed);x=np.array(x);c=1e99;lo,hi=np.array(LO)+1e-6,np.array(HI)-1e-6
    for k in range(n):
        y=np.clip(x+(0 if k==0 else 1)*rng.normal(0,1,19)*np.array(XS)*rng.choice([.5,2,6]),lo,hi)
        try: q=least_squares(times,y,bounds=(LO,HI),x_scale=XS,args=(False,),loss='soft_l1',f_scale=4,max_nfev=40)
        except Exception: continue
        if 2*q.cost<c: c,x=float(2*q.cost),q.x
    return c,[float(v) for v in x]
if __name__=='__main__':
    from multiprocessing import Pool
    m=sys.argv[1]
    if m=='data': data()
    if m=='events': events()
    if m=='scan':
        a,b,n,s=float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]);P=np.exp(np.linspace(math.log(a),math.log(b),n));f=f'{CD}/scan-{s}.json';R=[]
        with Pool(4) as p:
            for r in p.imap_unordered(job,[(s+i,float(P[i]),150) for i in np.random.default_rng(s).permutation(n)]):
                if r: R.append(r);json.dump(sorted(R),open(f,'w'))
        for c,x,p2 in sorted(R)[:8]: print(round(c,1),round(p2,1),dict(zip(NM,np.round(x,3).tolist())))
    if m=='families':
        R=[];
        for g in sys.argv[2:]:
            for r in sorted(json.load(open(g))):
                if r[0]<130 and all(abs(r[1][5]/q[5]-1)>.012 for q in R): R.append(r[1])
        with Pool(4) as p: Q=p.map(family,[(x,f,10*i+f) for i,x in enumerate(R[:12]) for f in(0,1)],chunksize=1)
        json.dump(Q,open(f'{CD}/families.json','w'));print('outer period (d), chi2 of the times, depths and empty eclipses; with the dip added: chi2 of the dip (28 points; 1,275 for none) and of the times')
        for q in sorted(Q,key=lambda q:q[2]+q[3])[:24]: print('  %.1f  %.1f | %.1f  %.0f  %.1f'%(q[1][5],q[0],q[4][5],q[2],q[3]))
    if m=='rivals':
        Q=[q for q in sorted(json.load(open(f'{CD}/families.json')),key=lambda q:q[0]) if q[0]<130];Z=[(q[1],i) for i,q in enumerate(Q)]+[(json.load(open(os.path.join(H,'r563-photodyn.json'))),99)]
        with Pool(4) as p: V=sorted(p.map(rival,Z,chunksize=1),key=lambda v:v[1])
        json.dump(V,open(f'{CD}/rivals.json','w'));print('outer period (d), chi2 of times and depths at 1.2 min and 2%%, chi2 of the light outside the dip (%d points), chi2 of the dip'%V[0][2])
        for v in V: print('  %.2f  %.1f  %.0f  %.0f  mutual tilt from node %.1f, e2 %.2f, m3 %.2f'%(v[4][5],v[0],v[1],v[3],v[4][10],math.hypot(v[4][7],v[4][8]),v[4][11]))
    if m=='close':
        R=sorted(json.load(open(sys.argv[2])))[:int(sys.argv[5]) if len(sys.argv)>5 else 1]
        with Pool(4) as p: Q=sorted(p.map(close,[(R[i%len(R)][1],i,int(sys.argv[3])) for i in range(8)],chunksize=1))
        json.dump(Q,open(f'{CD}/close.json','w'))
        for c,x in Q[:5]: use(12);r=resid(np.array(x),20,True);k=np.abs(A.T-DIP)<.3;print(round(c,1),'times %.1f dip %.1f/%d rest %.1f/%d'%((times(np.array(x),False)[:-7]**2).sum(),(r[:len(A.T)][k]**2).sum(),k.sum(),(r[:len(A.T)][~k]**2).sum(),(~k).sum()),dict(zip(NM,np.round(x,3).tolist())))
    if m=='light':
        R=sorted(json.load(open(sys.argv[2])))[:4]
        with Pool(4) as p: Q=sorted(p.map(full,[(x,4,[(100,8),(20,10),(6,10),(4,12)]) for c,x in R],chunksize=1))
        json.dump(Q,open(f'{CD}/light.json','w'));json.dump(Q[0][1],open(os.path.join(H,'r563-photodyn.json'),'w'));use(4)
        for c,x in Q: print(round(c,1),'for',len(A.T),dict(zip(NM,np.round(x,4).tolist())))
    if m=='show':
        from astropy.time import Time
        iso=lambda t:Time(t+2457000,format='jd').iso[:16];x=np.array(json.load(open(os.path.join(H,'r563-photodyn.json'))));use(4);r0=resid(x,4);n=len(A.T);S=np.array(XS);J=np.array([(resid(x+np.eye(19)[i]*S*.02,4)-resid(x-np.eye(19)[i]*S*.02,4))/.04 for i in range(19)]).T;J[:n]/=1.5*max(1,math.sqrt((r0[:n]**2).mean()));e=S*np.sqrt(np.diag(np.linalg.pinv(J.T@J)))
        for a,b,c in zip(NM,x,e): print('  %-3s %.4f +- %.4f'%(a,b,c))
        use(1);mm,g=A.scaled(A.model(x,False,fwd=790));k=1-mm>.0015;q=np.abs(A.T-DIP)<.25;ms=lambda z:1e3*1.4826*np.median(np.abs(z));i1,i2,d=map(math.radians,(x[4],x[9],x[10]))
        print('%d points; scatter about the model %.2f ppt in eclipse, %.2f out of it; the dip: chi2 %.0f with the crossing for %d points, %.0f without'%(len(A.T),ms((A.Y-mm)[k]),ms((A.Y-mm)[~k]),np.sum(((A.Y-mm)/A.SG)[q]**2),q.sum(),np.sum(((A.Y-1)/A.SG)[q]**2)))
        print('mutual inclination %.1f deg, e1 %.3f, e2 %.3f, a2 %.3f au, M2/M1 %.3f, M3/M1 %.3f'%(math.degrees(math.acos(math.cos(i1)*math.cos(i2)+math.sin(i1)*math.sin(i2)*math.cos(d))),math.hypot(x[2],x[3]),math.hypot(x[7],x[8]),(sum(x[11:14])*(x[5]/365.25)**2)**(1/3),x[13]/x[12],x[11]/x[12]))
        O=A.crossings(x,False,1500,16500);T3=[o for o in O if '3' in o[3]];print('crossings that involve the third star, to 2035:');[print('  BTJD %.2f  %s  %.0f ppt %.1f h  %s'%(o[0],iso(o[0]),*o[1:])) for o in T3 if o[0]<7400]
        E=np.array([o[0] for o in O if '3' not in o[3]]);b=np.where(np.diff(E)>60)[0];st=np.r_[E[0],E[b+1]];en=np.r_[E[b],E[-1]];print('eclipse seasons of the pair, to 2060:',', '.join('%s to %s'%(iso(a)[:7],iso(c)[:7]) for a,c in zip(st,en) if c>a+30))
    if m=='hop':
        import glob
        f=f'{CD}/hop.json';R=json.load(open(f)) if os.path.exists(f) and len(sys.argv)<5 else [(r[0],r[1]) for g in glob.glob(f'{CD}/scan-*.json') for r in json.load(open(g))];R=sorted(R)[:12]
        with Pool(4) as p: Q=sorted(p.map(hop,[(r[1],int(sys.argv[3])+i,int(sys.argv[2])) for i,r in enumerate(R)],chunksize=1))
        json.dump(Q,open(f,'w'));[print(round(c,1),dict(zip(NM,np.round(x,3).tolist()))) for c,x in Q[:6]]
