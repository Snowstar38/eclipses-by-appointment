"""R5732 (TIC 210238087): three stars fitted to its growing eclipses (QLP, sectors 14 to 82; ZTF g, 2018-25) and to the two dips of August 2022, when the pair's stars pass the third one by one.
Stars 1 and 2 are the 17.25-d pair, star 3 the wide companion of Gaia's 503-d orbit; integrator, discs and parameters are a73_photodyn.py's, overlaps r4920_photodyn.py's.  Priors: Gaia's e, date of periastron (either way round), period, tilt and size of the light's orbit; no star smaller than the main sequence.
  data            r5732-light.npy (needs ../pull/pull.py fetch, and ZTF DR23 by ../../ztf/ztf_fast.py)
  search SEC SEED random starts;   refine SEC K  the K best families shaken;   HIDE=1 before either: the small dip of BTJD 2818.5 left out, to be foretold
  show            the solutions kept in r5732-solutions.json, the small dip foretold by those that never saw it, and the next crossings -> r5732-output.txt
Run from the repository root:  python3 reviews/duet-findings/triples/hidden-pairs/r5732.py STEP   (needs numba, SciPy; fits in ~/.cache/duet-hidden-fits)"""
import os;os.environ['OMP_NUM_THREADS']='1';os.environ['NUMBA_NUM_THREADS']='1'
import sys,json,math,time,pickle,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'..');FT=os.path.expanduser('~/.cache/duet-hidden-fits/');os.makedirs(FT,exist_ok=True)
import a73_photodyn as A,r4920_photodyn as B
from multiprocessing import Pool
from scipy.optimize import least_squares
TIC=210238087;P1,E0=17.2542467,3503.99856;T0=2820.;A.T0R=B.TR=T0;HH=P1/20
NM=A.NM+['L2g','L3g'];N=len(NM)
W=[(41,2433.75,2435.6,1),(55,2811.9,2815.4,2),(55,2816.2,2824.3,3),(81,3520.55,3522.4,2),(82,3537.3,3539.35,2),(82,3554.4,3557.3,2),(14,1709.0,1710.4,1)]
def data():
    D={r[1]:(r[2],r[3][0].astype(float)) for r in pickle.load(open(os.path.expanduser('~/.cache/duet-unseen/wide-qlp.pkl'),'rb')) if len(r)==4 and r[0]==TIC};O=[]
    for g,(s,a,b,o) in enumerate(W):
        t,f=D[s];m=(t>a)&(t<b)&np.isfinite(f);t,f=t[m],f[m]/np.median(D[s][1]);bw=.0208 if g!=2 else .06;j=np.floor((t-t[0])/bw+1e-6).astype(int);n=np.bincount(j);k=n>0;tt=(np.bincount(j,t)/np.maximum(n,1))[k];ff=np.array([np.median(f[j==i]) for i in np.where(k)[0]]);sd=max(np.median(abs(np.diff(ff,2)))/6**.5*1.48,.0012);O.append(np.c_[tt,ff,np.full(len(tt),sd),np.full(len(tt),bw),np.full(len(tt),g),np.full(len(tt),o),np.zeros(len(tt)),np.full(len(tt),s)])
    p=os.path.expanduser('~/.cache/duet-ztf-giants/r5732-000.parquet')
    if not os.path.exists(p): sys.path.insert(0,H+'../../ztf');import ztf_fast;ztf_fast.fetch(pd.DataFrame(dict(source_id=[TIC],ra=[308.8824933],dec=[20.0086831])),'r5732')
    d=pd.read_parquet(p);d=d[(d.source_id==TIC)&(d.band.astype(str).str.endswith('g'))]
    for h,(ob,q) in enumerate(d.groupby('obj')):
        y=10**(-.4*(q.mag-q.mag.median())).values;t=q.t.values;ph=abs((t-E0)/P1-np.round((t-E0)/P1))*P1;k=(abs(y-1)<.045)|(ph<.2);O.append(np.c_[t,y,np.full(len(t),.012),np.full(len(t),.0004),np.full(len(t),20+h),np.zeros(len(t)),np.ones(len(t)),np.zeros(len(t))][k])
    np.save(H+'r5732-light.npy',np.concatenate(O));print([len(o) for o in O],[round(o[0,2],4) for o in O])
def setup():
    global T,Y,S,EX,BD,GR,LO,HI,XS,DX
    a=np.load(H+'r5732-light.npy')
    if os.environ.get('HIDE'): a=a[~((a[:,0]>2817.7)&(a[:,0]<2819.6)&(a[:,6]==0))]
    T,Y,S,EX=a[:,0],a[:,1],a[:,2],a[:,3];BD=a[:,6].astype(int);GR=[]
    for w in np.unique(a[:,4]): i=np.where(a[:,4]==w)[0];x=(T[i]-T[i].mean())/np.ptp(T[i]);GR.append((i,np.vander(x,int(a[i[0],5])+1),int(a[i[0],7])))
    LO=np.array([P1-.08,2813.55,-.6,-.6,70,485.,2805,-.75,-.75,80,-200,.2,.4,.2,.4,.2,.3,.0003,.001,.0003,.001]);HI=np.array([P1+.08,2814.05,.6,.6,110,520.,2840,.75,.75,100,200,4,4,3,8,6,10,.6,.995,.6,.995])
    XS=np.array([.002,.01,.02,.03,.5,1.,1.,.05,.05,.5,5,.1,.1,.08,.1,.05,.2,.01,.03,.01,.03]);DX=np.array([2e-6,1e-4,2e-4,5e-4,.01,3e-3,3e-3,5e-4,5e-4,.004,.04,.004,.004,.004,.003,.003,.005,3e-4,5e-4,3e-4,5e-4])
SUP=False
def tr(p,lo,hi): x,v,m=A.state(p[:19],SUP);return (*A.track(x,v,m,HH,int((hi-T0)/HH)+4),*A.track(x,v,m,-HH,int((T0-lo)/HH)+4))
def raw(p,t=None,ex=None,bd=None):
    t,ex,bd=(T,EX,BD) if t is None else (t,ex,bd);K=tr(p,min(t.min(),T0-5)-1,max(t.max(),T0+5)+1);r=np.empty(len(t));R=np.array(p[14:17])*A.RS
    for b,(l2,l3) in enumerate(((p[17],p[18]),(p[19],p[20]))):
        i=bd==b
        if i.any(): r[i]=B.light(t[i],ex[i],K[0],K[1],T0,HH,K[2],K[3],R,np.array([1-l2-l3,l2,l3]))
    return r
def fitted(p):
    r=raw(p);o=np.empty(len(r))
    for i,V,_ in GR: M=V*r[i][:,None]/S[i][:,None];o[i]=V@np.linalg.lstsq(M,Y[i]/S[i],rcond=None)[0]
    return o*r,r
def outer(p):
    """e, a [au], time of periastron nearest T0, i of the wide orbit; the photocentre's share"""
    x,v,m=A.state(p[:19],SUP);c=(m[0]*x[0]+m[1]*x[1])/(m[0]+m[1]);u=(m[0]*v[0]+m[1]*v[1])/(m[0]+m[1]);r=x[2]-c;w=v[2]-u;mu=A.G*m.sum();R=np.linalg.norm(r);a=1/(2/R-w@w/mu);ev=((w@w-mu/R)*r-(r@w)*w)/mu;e=np.linalg.norm(ev);E=math.atan2((r@w)/math.sqrt(mu*a),1-R/a);M=E-e*math.sin(E);n=math.sqrt(mu/a**3);tp=T0-M/n;L3=p[18];q=m[2]/m.sum();return e,a,tp,2*math.pi/n,abs((1-L3)*q-L3*(1-q))*a
ms=lambda M:M**.9 if M<1.05 else M**1.25
def prior(p):
    e,a,tp,P2,ph=outer(p);d=(tp-(803.376+4*503.294)+251.6)%503.294-251.6
    big=lambda R,M:max(0,math.log(ms(M)/R))/.08       # not below the main sequence
    return np.array([(e-.3287)/.0616,d/17.6,(p[5]-503.294)/4,(p[9]-90.72)/1.6,(ph-.4085)/.025,p[2]/.3,p[3]/.3,big(p[14],p[12]),big(p[15],p[13]),big(p[16],p[11]),(p[17]-p[19])/.05,(p[18]-p[20])/.08,(math.log(sum(p[11:14]))-math.log(2.6))/.4])
def res(p): m,r=fitted(p);return np.r_[(Y-m)/np.hypot(S,.03*(1-r)*(BD==0)),prior(p)]
def jac(x): f=res(x);return np.array([(res(x+d*np.eye(N)[i])-f)/d for i,d in enumerate(np.where(x+DX<HI,DX,-DX))]).T
def solve(x,n): return least_squares(res,np.clip(x,LO+1e-9,HI-1e-9),jac=jac,bounds=(LO,HI),x_scale=XS,loss='soft_l1',f_scale=3.,max_nfev=n)
def start(rg):
    e=rg.uniform(.2,.45);w=rg.choice([-1,1])*math.pi/2+rg.normal(0,.35);M1=rg.uniform(.9,1.8);M2=M1*rg.uniform(.3,1);m3=rg.uniform(.6,1.9);ev=rg.choice([0,1,2],p=[.35,.35,.3]);R1=ms(M1)*rg.uniform(1,2.2);R3=ms(m3)*rg.uniform(1,3.)
    if ev==1: R3=rg.uniform(2,5)
    if ev==2: R1=rg.uniform(2,5)
    l3=rg.uniform(.05,.95);l2=(1-l3)*(M2/M1)**3.5/(1+(M2/M1)**3.5);s=rg.choice([-1,1])
    e1=rg.uniform(0,.3);w1=rg.uniform(0,6.283);return np.array([P1+rg.normal(0,.01),2813.78,e1*math.cos(w1),e1*math.sin(w1),90+s*rg.uniform(.5,8),503.3+rg.normal(0,2),2822.2+rg.normal(0,2.5),e*math.cos(w),e*math.sin(w),90+rg.normal(0,1),rg.uniform(-40,40) if rg.random()<.75 else rg.uniform(140,190)*rg.choice([-1,1]),m3,M1,M2,R1,ms(M2)*1.02,R3,l2,l3,l2,l3])
def clk(p):
    """turn P1 and T1 until the primaries fall at E(-22), and E0 (40 later)"""
    p=p.copy()
    for _ in range(4):
        K=tr(p,T0-12,T0+700);X=np.r_[K[2][:0:-1],K[0]];t=T0+HH*(np.arange(len(X))-len(K[2])+1);d=X[:,1]-X[:,0];z=np.where((d[1:,0]*d[:-1,0]<0)&(d[1:,2]+d[:-1,2]<0 if False else (d[1:,0]*d[:-1,0]<0)&(d[1:,2]>0)))[0]
        if len(z)<42: return p
        u=d[z,0]/(d[z,0]-d[z+1,0]);c=t[z]+HH*u;i=np.argmin(abs(c-2813.78))
        if abs(c[i]-2813.78)>4: # other star in front
            return p
        p[1]+=2813.78-c[i]
        if len(c)<=i+40: return p
        p[0]+=(E0-2813.78-(c[i+40]-c[i]))/40
    return p
def cost(x): return np.minimum(np.abs(res(x)),8).sum()
def search(a):
    global SUP
    sd,sec,SUP=a;setup();rg=np.random.default_rng(sd);t0=time.time();L=[]
    while time.time()-t0<sec*.3:
        try: x=clk(start(rg));x=np.clip(x,LO+1e-6,HI-1e-6);L.append((cost(x),x))
        except Exception: pass
    L.sort(key=lambda z:z[0]);o=[];k=0
    while time.time()-t0<sec and k<len(L):
        try: r=solve(L[k][1],14 if len(o)>8 else 25);o.append((2*r.cost,r.x.tolist(),SUP))
        except Exception: pass
        k+=1
    return sorted(o,key=lambda z:z[0])[:15],len(L),k
def shake(a):
    global SUP
    x,sd,sec,SUP=a;setup();rg=np.random.default_rng(sd);t0=time.time();b=None
    while time.time()-t0<sec:
        try: r=solve(np.array(b.x if b is not None else x)+(rg.normal(0,1.5,N)*XS if b is not None or sd%4 else 0),14)
        except Exception: continue
        if b is None or r.cost<b.cost: b=r
    return 2*b.cost,b.x.tolist(),SUP
J=FT+'R5732%s.json'%('-hide' if os.environ.get('HIDE') else '')
load=lambda:json.load(open(J)) if os.path.exists(J) else []
def show(o):
    global SUP
    c,x,SUP=o;x=np.array(x);z=res(x);n=len(T);w=' '.join('%d:%.2f'%(s,(z[:n][i]**2).mean()) for i,_,s in GR);e=outer(x);return 'chi2 %.0f sup %s '%(c,SUP)+' '.join('%s %.4g'%v for v in zip(NM,x))+' | tilt %.1f e2 %.2f tp %.0f aph %.3f | %s | prior %.1f'%(B.tilt(x),e[0],e[2],e[4],w,(z[n:]**2).sum())
if __name__=='__main__':
    m=sys.argv[1]
    if m=='data': data()
    if m=='search':
        sec,sd=float(sys.argv[2]),int(sys.argv[3])
        with Pool(4) as p: R=p.map(search,[(sd+i,sec,bool(i%2)) for i in range(4)],chunksize=1)
        L=sorted(load()+[x for r in R for x in r[0]],key=lambda z:z[0])[:60];json.dump(L,open(J,'w'));print([r[1:] for r in R]);setup()
        for o in L[:8]: print(show(o))
    if m=='refine':
        sec=float(sys.argv[2]);k=int(sys.argv[3]);L=load();setup();sel=[]
        for o in L:
            if all(np.linalg.norm((np.array(o[1])-np.array(q[1]))/XS)>25 or o[2]!=q[2] for q in sel): sel.append(o)
            if len(sel)>=k: break
        with Pool(4) as p: R=p.map(shake,[(o[1],i+4*j+int(time.time())%1000*4,sec,o[2]) for j,o in enumerate(sel) for i in range(max(1,4//k))],chunksize=1)
        L=sorted(L+R,key=lambda z:z[0])[:60];json.dump(L,open(J,'w'))
        for o in sorted(R,key=lambda z:z[0])[:6]: print(show(o))
    if m=='show':
        global_=json.load(open(H+'r5732-solutions.json'));L=[];say=lambda *x:(print(*x),L.append(' '.join(map(str,x))))
        import datetime;day=lambda t:str(datetime.datetime(2014,12,8,12)+datetime.timedelta(days=float(t)))[:13]
        for k in('all','hidden'):
            setup()
            for o in global_[k]:
                SUP=o[2];x=np.array(o[1]);say(('saw every dip: ' if k=='all' else 'never saw the small dip: ')+show(o))
                t=np.arange(2816.5,2824,.02);d=1-raw(x,t,np.full(len(t),.02),np.zeros(len(t),int));a=t<2820.2;say('   small dip of the model: %.4f at %.2f; great one %.4f at %.2f'%(d[a].max(),t[a][d[a].argmax()],d[~a].max(),t[~a][d[~a].argmax()]))
                t=np.arange(4300,5700,.03);d=1-raw(x,t,np.full(len(t),.02),np.zeros(len(t),int));w=d>.006;e=np.flatnonzero(np.diff(np.r_[0,w.astype(int),0]));ev=[(t[i],t[j-1],d[i:j].max()) for i,j in zip(e[::2],e[1::2])];pr=[(q+r)/2 for q,r,z in ev if r-q<.5];say('   deepest eclipse of 2027: %.3f; dips off the pair\'s beat:'%max([z for q,r,z in ev if 4405<q<4770 and r-q<.5] or [0]),'; '.join('%s to %s %.1f%%'%(day(q),day(r),100*z) for q,r,z in ev if r-q>.55))
        open(H+'r5732-output.txt','w').write('\n'.join(L)+'\n')
