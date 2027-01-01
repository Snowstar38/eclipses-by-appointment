"""One crossing of a giant by the pair that circles it, fitted with three discs under Kepler's laws, the giant-to-pair weight ratio held to what the clock gave (clock.py).
STORE=... MINE=... python3 crossing.py GAIA_ID INNER_PERIOD EVENT_BTJD SECTOR RATIO RATIO_ERR [half-width of the window, d] [steps]   -> crossing-ID.json, crossing-ID.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,numpy as np
from multiprocessing import Pool
import clock as K
ID=sys.argv[1];PI=float(sys.argv[2]);TE=float(sys.argv[3]);SE=int(sys.argv[4]);Q0,QE=float(sys.argv[5]),float(sys.argv[6]);HW=float(sys.argv[7]) if len(sys.argv)>7 else 1.6;N=int(sys.argv[8]) if len(sys.argv)>8 else 2500
S,q=K.light('G'+ID);_,T,Y=[s for s in S if s[0]==SE][0];g=np.r_[True,np.diff(T)<.1];PO=q.period;FM=1.0361e-7*q.k1**3*PO*(1-q.eccentricity**2)**1.5;FE=3*q.k1_error/q.k1
_w=np.radians(q.arg_periastron);FAC=(1+q.eccentricity*np.sin(_w))/np.sqrt(1-q.eccentricity**2)      # speed across the sky as the pair passes in front, in units of a round orbit's
NB=int(PI*48/1.);w=abs(T-TE)<HW;far=(abs(T-TE)>HW)&(abs(T-TE)<9)
# the pair's own light: harmonics with a slow drift, from the same sector outside the crossing
def H(t,n=14): x=2*np.pi*np.outer((t/PI)%1,np.arange(1,n+1));return np.c_[np.cos(x),np.sin(x)]
u=lambda t:(t-TE)/9.;D=lambda t:np.c_[np.ones(len(t)),u(t),u(t)**2,u(t)**3]
ok=far.copy()
for _ in range(4):
    c=np.linalg.lstsq(np.c_[D(T[ok]),H(T[ok])],Y[ok],rcond=None)[0];r=Y-np.c_[D(T),H(T)]@c;s=1.48*np.median(abs(r[ok]));ok=far&(abs(r)<4*s)
M=1+H(T[w])@c[4:];y=Y[w]/(D(T[w])@c[:4]);t=T[w];SG=max(s,2e-4)
ph=np.arange(0,1,.0005);m=H(ph*PI)@c[4:];pa=ph[m.argmin()]     # the deeper eclipse: star a behind b
nd=300;R_=np.sqrt((np.arange(nd)+.5)/nd);A_=np.arange(nd)*2.39996323;SX,SY=(R_*np.cos(A_)).astype('f4'),(R_*np.sin(A_)).astype('f4');MU=np.sqrt(1-R_*R_).astype('f4')
NM='tc q f fb R1 Ra Rb l1 b ci u node'.split();LO=np.array([TE-.8,.2,FM*(1-4*FE),.25,2.,.4,.4,.2,0,0,.1,-.6]);HI=np.array([TE+.8,3.,FM*(1+4*FE),.75,40.,5,5,.98,1.2,.35,.8,.6]);BASE=np.linalg.qr(np.c_[np.ones(len(t)),t-TE])[0];SGN=1
def block(X,tt):
    tc,qq,f,fb,R1,Ra,Rb,l1,b,ci,uu,nd_=[X[:,j][:,None] for j in range(12)];Mp=f*(1+qq)**2;M1=qq*Mp;a=4.2083*PI**(2/3)*Mp**(1/3);A=4.2083*PO**(2/3)*(M1+Mp)**(1/3)
    I=1-uu*(1-MU);I=(I/I.sum(1)[:,None]).astype('f4')[:,None,:];o=0
    for h in(-1/144,0,1/144):
        x=A*FAC*np.sin(2*np.pi*(tt+h-tc)/PO)/R1;yy=b;th=2*np.pi*((tt+h)/PI-pa);xs=SGN*a*np.sin(th)/R1;ys=a*np.cos(th)*ci/R1;xs,ys=xs*np.cos(nd_)-ys*np.sin(nd_),xs*np.sin(nd_)+ys*np.cos(nd_)
        # star a (weight share fb) is behind at th=0
        ax,ay,bx,by=x-(1-fb)*xs,yy-(1-fb)*ys,x+fb*xs,yy+fb*ys;F=lambda v:np.broadcast_to(v,(len(X),len(tt))).astype('f4')[...,None]
        o=o+(((SX-F(ax))**2+(SY-F(ay))**2<F((Ra/R1)**2))|((SX-F(bx))**2+(SY-F(by))**2<F((Rb/R1)**2)))@I.transpose(0,2,1)/3
    return o[...,0]*l1
def chi(X):
    o=np.full(len(X),1e99);Mp=X[:,2]*(1+X[:,1])**2;a=4.2083*PI**(2/3)*np.maximum(Mp,1e-3)**(1/3);ok=((X>LO)&(X<HI)).all(1)&(X[:,5]+X[:,6]<a)
    if ok.any():
        Z=X[ok];r=(y-(M-block(Z,t)))/SG;r=r-(r@BASE)@BASE.T;o[ok]=(r*r).sum(1)+((Z[:,1]-Q0)/QE)**2+((Z[:,2]/FM-1)/FE)**2+((Z[:,10]-.45)/.1)**2
    return o
def job(a):
    global SGN
    seed,SGN=a;r=np.random.default_rng(seed);W=60;n=12;X=LO+(HI-LO)*r.random((W,n));X[:,1]=np.clip(r.normal(Q0,QE,W),.25,2.9);X[:,2]=FM*(1+r.normal(0,FE,W));X[:,4]=q.R1*r.uniform(.6,1.5,W);X[:,11]=r.normal(0,.05,W);C=chi(X);O=[]
    for k in range(N):
        pi=r.permutation(W);opt=k<N*.65
        for h in(pi[:W//2],pi[W//2:]):
            o_=np.setdiff1d(pi,h);a_,b_=r.choice(o_,len(h)),r.choice(o_,len(h))
            if opt: V=X[h]+r.uniform(.3,.9,(len(h),1))*(X[a_]-X[b_])+r.uniform(0,.7,(len(h),1))*(X[C.argmin()]-X[h])*(r.random((len(h),1))<.35)
            else: V=X[h]+(1. if k%8==0 else .5)*(X[a_]-X[b_])*(r.random((len(h),n))<r.choice([1.,.5]))+r.normal(0,1e-7,(len(h),n))
            V=np.where(r.random(V.shape)<r.choice([1.,.5]),V,X[h]);c_=chi(V);g=(c_<C[h]) if opt else np.log(r.random(len(h)))<(C[h]-c_)/2;X[h[g]],C[h[g]]=V[g],c_[g]
        if k>N*.75 and k%10==0: O.append(np.c_[X,C])
    return SGN,np.concatenate(O)
if __name__=='__main__':
    with Pool(4) as p: G=p.map(job,[(1,1),(2,-1),(3,1),(4,-1)])
    r0=(y-M)/SG;print('G'+ID,'points',len(t),'noise %.2f ppt; no crossing chi2 %.0f'%(SG*1e3,((r0-(r0@BASE)@BASE.T)**2).sum()))
    G.sort(key=lambda g:g[1][:,-1].min())
    for s,o in G: b=o[o[:,-1].argmin()];print('same way round' if s>0 else 'other way','chi2 %.1f'%b[-1],{k:round(float(v),3) for k,v in zip(NM,b)})
    b0=G[0][1][:,-1].min();O=np.concatenate([o for s,o in G if o[:,-1].min()<b0+15]);O=O[O[:,-1]<b0+40];Mp=O[:,2]*(1+O[:,1])**2
    for n,v in dict(giant_msun=Mp*O[:,1],pair_msun=Mp,a_msun=Mp*O[:,3],b_msun=Mp*(1-O[:,3]),giant_rsun=O[:,4],a_rsun=O[:,5],b_rsun=O[:,6],giant_light=O[:,7],impact=O[:,8],mid=O[:,0],logg=np.log10(27400*Mp*O[:,1]/O[:,4]**2)).items(): print('  %-12s %.3f +- %.3f'%(n,np.median(v),(np.percentile(v,84)-np.percentile(v,16))/2))
    SGN=G[0][0];b=G[0][1][G[0][1][:,-1].argmin()];mod=M-block(b[None,:12],t)[0];np.savetxt('crossing-%s.csv'%ID,np.c_[t,y,M,mod],delimiter=',',header='btjd,light,pair_alone,model',comments='',fmt='%.5f');json.dump(dict(way=SGN,best=dict(zip(NM,map(float,b[:12]))),chi2=float(b[-1]),inner_period=PI),open('crossing-%s.json'%ID,'w'))
