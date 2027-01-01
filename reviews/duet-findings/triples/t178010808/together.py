"""TIC 178010808 weighed: DR4's velocities, the pair's eclipse clock its crossing of the third star's face (BTJD 1512.7) and eight more nights of that crossing in ASAS-SN and ZTF, under Kepler's laws.   python3 together.py [steps] [seed] [go on] > together-output.txt   (3 min on 4 cores) -> fits.json, draws2.csv
weigh.py's orbit and clock; the pair's own light is taken from the rest of sectors 7, so only the light of star 1 lost behind two discs is modelled.  The pair nearly touches, so its stars are not quite discs."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,datetime as DT,numpy as np
from multiprocessing import Pool
import weigh as W1
H=W1.H;Z=np.genfromtxt(H+'light.csv',delimiter=',',names=True);PB=W1.PB
i=Z['sector']==7;t,y=Z['btjd'][i],Z['light'][i];T=W1.T;k=T['sector']==7;cl=np.polyfit(T['btjd'][k]-1504,T['shift_d'][k],3);PH=lambda x:((x-np.polyval(cl,x-1504))/PB)%1
out=(abs(t-1512.72)>.75)&(abs(t-1512.72)<11);NK=9;B=lambda p:np.c_[np.ones(len(p)),np.cos(2*np.pi*np.outer(p,np.arange(1,NK+1))),np.sin(2*np.pi*np.outer(p,np.arange(1,NK+1)))]
def solve(yy): return np.linalg.lstsq(B(PH(t[out])),yy[out],rcond=None)[0]
dr=np.polyfit(t[out]-1504,y[out]/(B(PH(t[out]))@solve(y)),2);y=y/np.polyval(dr,t-1504);c=solve(y);g=np.arange(0,1,.001);m=B(g)@c;p1=g[m.argmin()];of=np.arange(-.03,.031,.001);w=np.arange(0,.06,.002);P1=(p1+of[np.argmin([((B((p1+x+w)%1)@c-B((p1+x-w)%1)@c)**2).sum() for x in of])])%1
w=abs(t-1512.72)<.95;x_,m_,r_=t[w],B(PH(t[w]))@c,y[w]/(B(PH(t[w]))@c);S=np.std((y/(B(PH(t))@c))[out&(abs(t-1512.72)<4)]);Q=np.linalg.qr(np.c_[np.ones(w.sum()),x_-1512.72])[0]
# hours when the pair could have been seen going behind star 1 and was not: every tenth of a day of the three sectors
_g=[]
for q_ in(7,34,111):
    a_=Z['btjd'][Z['sector']==q_];u_=np.unique(np.round(a_*10));_g+=[(v/10,np.interp(v/10,T['btjd'][T['sector']==q_],T['shift_d'][T['sector']==q_])) for v in u_ if (abs(a_-v/10)<.05).sum()>=3]
TG_,SG_=np.array(_g).T;PG_=((TG_-SG_)/PB)%1
def lost(X):      # share of all light gone while the pair is behind
    Mp,fb,R1,Ra,Rb,l1,co,ci,nd_=(X[:,j][:,None] for j in range(10,19));a=4.2083*PB**(2/3)*Mp**(1/3);A=4.2083*X[:,0][:,None]**(2/3)*(X[:,9]+X[:,10])[:,None]**(1/3);e,w,nu,_=W1.geo(w1(X),TG_);r=A*(1-e*e)/(1+e*np.cos(nu));bk=np.sin(nu+w)<0;cx,cy=-r*np.cos(nu+w),r*np.sin(nu+w)*co;th=2*np.pi*(PG_-P1);x,yy=a*np.sin(th),a*np.cos(th)*ci;xs,ys=x*np.cos(nd_)-yy*np.sin(nd_),x*np.sin(nd_)+yy*np.cos(nd_)
    h=lambda d,q:np.clip((R1+q-d)/(2*np.minimum(q,R1)),0,1);return bk*(1-l1)/2*(h(np.hypot(cx-fb*xs,cy-fb*ys),Ra)+h(np.hypot(cx+(1-fb)*xs,cy+(1-fb)*ys),Rb))
nd=360;R_=np.sqrt((np.arange(nd)+.5)/nd);A_=np.arange(nd)*2.39996323;SX,SY=(R_*np.cos(A_)).astype('f4'),(R_*np.sin(A_)).astype('f4');MU=np.sqrt(1-R_*R_).astype('f4')
# nights on which ASAS-SN and ZTF watched laps -11 to +30 of the same crossing (asassn-ztf-nights.csv, magnitudes below each camera's own median; found by Fable 5.1)
G_=np.genfromtxt(H+'asassn-ztf-nights.csv',delimiter=',',names=True,dtype=None,encoding='utf8');GT,GM,GE=G_['btjd'].astype(float),G_['dmag'].astype(float),np.hypot(G_['err'],.02);GI=np.array([s.endswith('i') for s in G_['source']]);MM=np.median(B(np.arange(0,1,.001))@c)
def ground(X,each=False):      # kappa: how much of the crossing's depth in TESS's light is left in g and V
    ph=((GT-W1.clock(w1(X),GT)/86400)/PB)%1;m=(B(ph.ravel())@c).reshape(ph.shape);L=blocked(X,GT,ph)*np.where(GI,1,X[:,20][:,None]);M=-2.5*np.log10(np.maximum(m-L,.05)/MM);return M if each else ((GM-M)**2/GE**2).sum(1)
# P ec es tF gamma T0 slope jv jt | M1 Mp fb(weight share of star b) R1 Ra Rb l1 co ci node u kappa
NM='P ec es tF gamma T0 slope jv jt M1 Mp fb R1 Ra Rb l1 co ci node u kappa'.split();n=len(NM)
LO=np.array([68.,-.6,-.2,1511.9,55,-600,-100,0,0,.4,.8,.3,.7,.5,.5,.08,-.08,0,-np.pi,.1,.3]);HI=np.array([70.,.6,.8,1513.6,80,600,600,25,60,5,7,.7,7,3.5,3.5,.8,.08,.6,np.pi,.7,1.5])
def w1(X): e=np.hypot(X[:,1],X[:,2]);Mt=X[:,9]+X[:,10];K1=X[:,10]/Mt*212.9*(Mt/X[:,0])**(1/3)/np.sqrt(1-e*e);return np.c_[X[:,:4],K1,X[:,4],np.log(X[:,10]/X[:,9]),X[:,5:9]]
def blocked(X,tt=x_,phs=None):
    Mp,fb,R1,Ra,Rb,l1,co,ci,nd_,u=(X[:,j][:,None] for j in range(10,20));a=4.2083*PB**(2/3)*Mp**(1/3);A=4.2083*X[:,0][:,None]**(2/3)*(X[:,9]+X[:,10])[:,None]**(1/3);I=1-u*(1-MU);I=(I/I.sum(1)[:,None]).astype('f4')[:,None,:];o=0;Y=w1(X)
    HH=(-1/144,0,1/144) if phs is None else (0,)
    for h in HH:
        e,w,nu,_=W1.geo(Y,tt+h);r=A*(1-e*e)/(1+e*np.cos(nu));cx,cy=-r*np.cos(nu+w)/R1,r*np.sin(nu+w)*co/R1;th=2*np.pi*((PH(tt+h) if phs is None else phs)-P1);x,yy=a*np.sin(th)/R1,a*np.cos(th)*ci/R1;xs,ys=x*np.cos(nd_)-yy*np.sin(nd_),x*np.sin(nd_)+yy*np.cos(nd_)
        ax,ay,bx,by=((cx-fb*xs),(cy-fb*ys),(cx+(1-fb)*xs),(cy+(1-fb)*ys));f=lambda q:q.astype('f4')[...,None];cov=((SX-f(ax))**2+(SY-f(ay))**2<((Ra/R1)**2).astype('f4')[...,None])|((SX-f(bx))**2+(SY-f(by))**2<((Rb/R1)**2).astype('f4')[...,None]);o=o+(cov*I).sum(-1)/len(HH)
    return o*l1
ARCH='noarchive' not in sys.argv
def chi(X,full=False):
    a=4.2083*PB**(2/3)*np.maximum(X[:,10],1e-3)**(1/3);ok=((X>LO)&(X<HI)).all(1)&(X[:,13]+X[:,14]<a*1.03)&(np.hypot(X[:,1],X[:,2])<.8);o=np.full(len(X),1e99)
    if ok.any():
        Y=X[ok];a=a[ok];q=(r_-1+blocked(Y)/m_)/S;q=q-(q@Q)@Q.T;L=-2*W1.lnl(w1(Y),'vt')
        # Roche lobes: neither star of the pair overfills
        f=Y[:,11];ql=f/(1-f);eg=lambda q:.49*q**(2/3)/(.6*q**(2/3)+np.log(1+q**(1/3)));ov=np.maximum(Y[:,14]/a/eg(ql)-1.04,0)**2+np.maximum(Y[:,13]/a/eg(1/ql)-1.04,0)**2
        c=np.c_[(q*q).sum(1),L,np.minimum((lost(Y)/.006)**2,16).sum(1),ground(Y) if ARCH else np.zeros(len(Y))];o[ok]=c.sum(1)+((Y[:,19]-.4)/.1)**2+ov/.03**2
        if full: return o,c
    return o
def job(a):
    seed,N,X0=a;r=np.random.default_rng(seed);W=56;D=np.genfromtxt(H+'draws.csv',delimiter=',',names=True);s=r.integers(len(D),size=W);X=LO+(HI-LO)*r.random((W,n))
    for j,k in((0,'P'),(1,'e_c'),(2,'e_s'),(3,'tF'),(4,'gamma'),(5,'T0'),(6,'slope'),(7,'jv'),(8,'jt')): X[:,j]=D[k][s]
    X[:,9]=r.uniform(1.,2.2,W);X[:,10]=X[:,9]*np.exp(D['lnq'][s]);X[:,12]=r.uniform(1.2,4,W);X[:,13:15]=r.uniform(1,2.3,(W,2));X[:,15]=r.uniform(.12,.6,W);X[:,16]=r.uniform(-.03,.03,W);X[:,17]=r.uniform(0,.35,W);X[:,0]=r.normal(69.01,.02,W)
    if X0 is not None: X=np.array(X0)[r.integers(len(X0),size=W)]+r.normal(0,1,(W,n))*(HI-LO)*2e-4
    C=chi(X);O=[]
    for k in range(N):
        pi=r.permutation(W);opt=k<N*.6
        for h in(pi[:W//2],pi[W//2:]):
            o_=np.setdiff1d(pi,h);a_,b_=r.choice(o_,len(h)),r.choice(o_,len(h))
            if opt and k%4: Y=X[h]+r.uniform(.3,.9,(len(h),1))*(X[a_]-X[b_])+r.uniform(0,.8,(len(h),1))*(X[C.argmin()]-X[h])*(r.random((len(h),1))<.4);Y=np.where(r.random(Y.shape)<r.choice([.9,.4]),Y,X[h])
            else: Y=X[h]+(1. if k%8==0 else .38*r.choice([1,.5]))*(X[a_]-X[b_])*(r.random((len(h),n))<r.choice([1.,.5]))+r.normal(0,1e-7,(len(h),n))
            Y[:,18]=(Y[:,18]+np.pi)%(2*np.pi)-np.pi;c=chi(Y);g=(c<C[h]) if opt else np.log(r.random(len(h)))<(C[h]-c)/2;X[h[g]],C[h[g]]=Y[g],c[g]
        if not opt and k>N*.72 and k%5==0: O.append(np.c_[X,C])
    return np.concatenate(O)
if __name__=='__main__':
    N=int(sys.argv[1]) if len(sys.argv)>1 else 1500;S_=int(sys.argv[2]) if len(sys.argv)>2 else 0;X0=json.load(open(H+'fits.json')) if len(sys.argv)>3 else None
    with Pool(4) as p: G=p.map(job,[(S_+i,N,X0) for i in range(4 if X0 else 8)],chunksize=1)
    G.sort(key=lambda o:o[:,-1].min());print('crossing: %d points, noise %.1f ppt, no crossing chi2 %.0f'%(len(x_),S*1e3,(((r_-1)/S-Q@(Q.T@((r_-1)/S)))**2).sum()))
    for o in G: b=o[o[:,-1].argmin()];_,c_=chi(b[None,:-1],True);print('%.1f'%b[-1],'median %.0f'%np.median(o[:,-1]),{k:float('%.4g'%x) if k not in('P','tF') else round(float(x),3) for k,x in zip(NM,b[:-1])},'| crossing %.0f, velocities and clock %.1f, unseen passages behind %.1f, the archives\' nights %.1f'%tuple(c_[0]),'for %d'%len(GT),flush=True)
    b0=G[0][:,-1].min();json.dump([o[o[:,-1].argmin()][:-1].tolist() for o in G if o[:,-1].min()<b0+12],open(H+'fits.json','w'));O=np.concatenate([o for o in G if o[:,-1].min()<b0+12]);np.savetxt(H+'draws2.csv',O[::20],delimiter=',',fmt='%.7g',header=','.join(NM+['chi2']),comments='')
    M=ground(G[0][G[0][:,-1].argmin()][None,:-1],True)[0]
    for l in np.unique(G_['lap']): k=G_['lap']==l;print('  lap %+d'%l,str(G_['utc'][k][0]),'%d points, fainter by %.3f, model %.3f'%(k.sum(),GM[k].mean(),M[k].mean()))
    f=lambda y,n=2:'%.*f +- %.*f'%(n,np.median(y),n,(np.percentile(y,84)-np.percentile(y,16))/2);day=lambda x:(DT.datetime(2014,12,8,12)+DT.timedelta(days=float(x))).strftime('%Y-%m-%d %H:%M')
    print('star 1',f(O[:,9]),'Msun',f(O[:,12]),'Rsun; pair',f(O[:,10]*(1-O[:,11])),'+',f(O[:,10]*O[:,11]),'Msun',f(O[:,13]),f(O[:,14]),'Rsun; star 1 light',f(O[:,15]),'; tilt of the wide orbit',f(90-np.degrees(np.abs(O[:,16]))),'pair',f(90-np.degrees(O[:,17])));[print('  crosses',day(np.median(O[:,3]+k*O[:,0])),'+- %.2f d'%np.std(O[:,3]+k*O[:,0])) for k in(42,43,44,45,46)];print('  P %.4f +- %.4f, tF %.3f +- %.3f, e %.3f +- %.3f, mass ratio %.2f +- %.2f, kappa %.2f +- %.2f'%tuple(v for y in(O[:,0],O[:,3],np.hypot(O[:,1],O[:,2]),O[:,10]/O[:,9],O[:,20]) for v in(np.median(y),np.std(y))))
