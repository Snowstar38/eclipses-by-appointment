"""How heavy and how old R801's eclipsing pair is: both eclipses in TESS's light, Gaia's velocity, colour and distance, then the evolution tracks of old-stars/tracks.py.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/r801_pair.py > reviews/duet-findings/ultraviolet/r801-pair-output.txt   (about a minute)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','old-stars')]
import numpy as np,tess;from scipy.optimize import least_squares;np.seterr(all='ignore')
x_=(np.arange(100)+.5)/100;mu=np.sqrt(1-x_**2)
def loss(z,k,u):                                                  # share of a darkened disc of radius 1 covered by a disc of radius k at distance z
    W=x_*(1-u[0]*(1-mu)-u[1]*(1-mu)**2);W=W/W.sum();z=np.abs(z)[:,None]+1e-9;r=x_[None,:];f=np.where(z+r<=k,1.,np.where((z>=r+k)|(r>=z+k),0.,np.arccos(np.clip((r*r+z*z-k*k)/(2*r*z),-1,1))/np.pi));return (f*W).sum(1)
P,T0=29.00633314,1694.499141;S={}
for k,s,t,y in tess.lc(233624506,('spoc','qlp')):
    if s not in S or k=='spoc': S[s]=(k,t,y)
D={0:[],1:[]}
for s,(k,t,y) in S.items():
    for w,ph in((0,0.),(1,.5704)):
        c=T0+ph*P+np.round((t.mean()-T0)/P-ph)*P;q=np.abs(t-c)<.55;h=.27;o=q&(np.abs(t-c)>h)
        if (q&(np.abs(t-c)<h)).sum()<18 or (q&(t<c-h)).sum()<6 or (q&(t>c+h)).sum()<6: continue
        x=t[q]-c;p=np.polyfit(t[o]-c,y[o],1);z=y[q]/np.polyval(p,x);ex=np.median(np.diff(t));sd=1.4826*np.median(np.abs((y[o]/np.polyval(p,t[o]-c))-1));D[w].append([x,z,np.full(len(x),max(sd,.0004)),np.full(len(x),ex)]);print('sector',s,k,'eclipse','AB'[w],len(x),'points, scatter %.2f ppt'%(1e3*sd),file=sys.stderr)
n0,n1=len(D[0]),len(D[1]);print(n0,'primary and',n1,'second eclipses, folded on one clock in 8-min steps')
Z=[]
for g in(0,1):                                                    # exposures of 30, 10 and 3 min kept apart, as they smear differently
    for ex in(.0208,.0069,.0023):
        q=[d for d in D[g] if abs(np.log(d[3][0]/ex))<.5]
        if not q: continue
        x,z,s=[np.concatenate([d[i] for d in q]) for i in range(3)];b=np.floor(x*180).astype(int)
        for c in np.unique(b):
            m=b==c;w=1/s[m]**2;v=(z[m]*w).sum()/w.sum();r=np.abs(z[m]-v)*np.sqrt(w)<5;w=w[r];Z.append((g,(x[m][r]*w).sum()/w.sum(),(z[m][r]*w).sum()/w.sum(),np.hypot(1/np.sqrt(w.sum()),1.5e-4),ex))
Z=np.array(Z)
def orbit(tt,e,w,r1,ci):                                          # sky distance in units of R1, and which star is in front; tt from primary's middle, both conjunctions kept near the data
    n=2*np.pi/P;nu0=np.pi/2-w;E0=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu0/2));M=E0-e*np.sin(E0)+n*tt;E=M.copy()
    for _ in range(12): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));r=(1-e*e)/(1+e*np.cos(nu))/r1;return r*np.sqrt(1-np.sin(nu+w)**2*(1-ci*ci)),np.sin(nu+w)
def model(p,full=False):
    r1,k,J,ci,ec,es,u1,z0,z1,b0,b1=p;e=np.hypot(ec,es);w=np.arctan2(es,ec);l2=k*k*J;nu=lambda a:2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan((a-w)/2));M=lambda E:E-e*np.sin(E);dt=((M(nu(1.5*np.pi))-M(nu(np.pi/2)))/(2*np.pi))%1*P;R=[]
    for g,sh,b in((0,z0,b0),(1,z1,b1)):
        q=Z[Z[:,0]==g];f=0
        for u in np.linspace(-.42,.42,7):
            d,_=orbit(q[:,1]+u*q[:,4]-sh+(dt if g else 0),e,w,r1,ci);f=f+((1-loss(d,k,(u1,.25))+l2) if g==0 else (1+l2*(1-loss(d/k,1/k,(.35,.25)))))/(1+l2)
        R.append((q[:,2]-b*f/7)/q[:,3])
    return np.concatenate(R+[[(dt/P-.5704)/3e-5,(e-.13)/.04,(u1-.33)/.08]])
B=None
for ci in(.002,.012,.02):
    for r1 in(.028,.036):
        o=least_squares(model,[r1,.4,.25,ci,.11,.05,.33,0,0,1,1],bounds=([.01,.1,0,0,-.5,-.5,.05,-.1,-.1,.98,.98],[.1,1.2,3,.08,.5,.5,.6,.1,.1,1.02,1.02]),x_scale=[.001,.01,.02,.002,.001,.02,.05,.001,.001,1e-4,1e-4],loss='soft_l1',max_nfev=80);print('  start',ci,r1,'chi2 %.0f'%(2*o.cost),o.x[:6].round(4))
        if B is None or o.cost<B.cost: B=o
C=np.linalg.pinv(B.jac.T@B.jac);N=len(B.fun);sc=max(1,2*B.cost/N);G=np.random.default_rng(1);X=G.multivariate_normal(B.x[:7],C[:7,:7]*sc,4000);X=X[(X[:,3]>0)&(X[:,1]>0)];q=lambda a:'%.4f (%.4f to %.4f)'%tuple(np.percentile(a,[50,16,84]))
print('chi2 %.0f for %d points; R1/a %s; R2/R1 %s; J %s; cos i %s; e %s'%(2*B.cost,N,q(X[:,0]),q(X[:,1]),q(X[:,2]),q(X[:,3]),q(np.hypot(X[:,4],X[:,5]))))
# star 1's own light: Gaia G and BP-RP less star 2's share (redder), dust 0.02 +- 0.015
n=len(X);E=np.clip(G.normal(.02,.015,n),0,None);plx=G.normal(2.53,.02,n);l2=X[:,1]**2*X[:,2];share=l2/(1+l2);sG=share*.72;G1=11.705-2.5*np.log10(1-sG);bp=0.854-1.31*E-G.normal(.035,.012,n)     # star 2 holds less of G than of TESS's band; it reddens the pair by about 0.035
T=5040/(.4929+.5092*bp-.0353*bp*bp)+G.normal(0,70,n);d=T-5772;BC=.06+6.731e-5*d-6.647e-8*d**2;Mb=G1-2.4*E+5*np.log10(plx/100)+BC;L=10**(-.4*(Mb-4.74));R1=np.sqrt(L)*(5772/T)**2
a=R1/X[:,0];Mt=a**3/(215.03**3)/(P/365.25)**2;K1=G.normal(33.47,.6,n);e=np.hypot(X[:,4],X[:,5]);f=1.0361e-7*K1**3*P*(1-e*e)**1.5;M2=(f*Mt**2)**(1/3);M1=Mt-M2
print('T1 %.0f +- %.0f K; L1 %.2f +- %.2f; R1 %.2f +- %.2f Rsun; R2 %.2f +- %.2f; M1 %.2f +- %.2f; M2 %.2f +- %.2f Msun'%tuple(v for z in(T,L,R1,R1*X[:,1],M1,M2) for v in(np.median(z),np.std(z))))
np.save(os.path.expanduser('~/.cache/duet-uv/r801-pair.npy'),np.c_[T,L,R1,M1,M2])
# age: every mass, metallicity and age of the tracks against star 1's size and temperature, its weight, and star 2's weight from the velocity
import tracks
I=tracks.load();ms=np.arange(.85,1.35,.005);ag=np.arange(.2,13.6,.1);fe=np.arange(-.5,.46,.1);rows=[]
for z in fe:
    A,Mm=np.meshgrid(ag,ms);pt=np.c_[np.full(A.size,np.log10(.0142)+z),Mm.ravel(),A.ravel()];r,l,t=[10**i(pt) for i in I];r1s,t1,m1=np.median(R1),np.median(T),np.median(M1)
    c=((r/r1s-1)/(np.std(R1)/r1s))**2+((t-t1)/np.std(T))**2+((Mm.ravel()-m1)/np.std(M1))**2+(z/.2)**2;rows.append(np.c_[np.full(A.size,z),Mm.ravel(),A.ravel(),c])
Q=np.concatenate(rows);Q=Q[np.isfinite(Q[:,3])];w=np.exp(-.5*(Q[:,3]-Q[:,3].min()));w/=w.sum();o=np.argsort(Q[:,2]);cw=np.cumsum(w[o]);print('tracks: M1 %.2f +- %.2f; age %.1f (%.1f to %.1f; 2.5%% under %.1f) Gyr; best chi2 %.1f'%((w*Q[:,1]).sum(),np.sqrt((w*(Q[:,1]-(w*Q[:,1]).sum())**2).sum()),*[Q[o,2][np.searchsorted(cw,v)] for v in(.5,.16,.84,.025)],Q[:,3].min()))
for a in(1,2,3,4): k=np.abs(Q[:,2]-a)<.06;print('   at %d Gyr worse by %.0f'%(a,Q[k,3].min()-Q[:,3].min()))
for m in(1.2,1.4,1.6,2.0,2.5,3.0): print('   a parent of %.1f Msun is gone after about %.1f Gyr'%(m,10*m**-2.5*1.12))
