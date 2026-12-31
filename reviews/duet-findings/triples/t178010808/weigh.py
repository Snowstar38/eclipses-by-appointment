"""TIC 178010808 weighed: DR4's velocities of the star that goes round the pair, and the pair's eclipse clock, on one orbit.   python3 weigh.py > weigh-output.txt (1 min on 4 cores)
The clock carries light travel (which gives the pair's own swing, so the weights) and the star's tide on the pair (coplanar, round inner orbit)."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,datetime as DT,numpy as np
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';V=np.genfromtxt(H+'velocities.csv',delimiter=',',names=True);T=np.genfromtxt(H+'times.csv',delimiter=',',names=True);PB=1/1.2110432109;C=299792.458
NM='P e_c e_s tF K1 gamma lnq T0 slope jv jt'.split();TR=2900.
def kep(M,e):
    M=(M+np.pi)%(2*np.pi)-np.pi;E=M+e*np.sin(M)
    for _ in range(12): E=E-np.clip((E-e*np.sin(E)-M)/(1-e*np.cos(E)),-.7,.7)
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
def geo(X,t):
    P,ec,es,tF=(X[:,j][:,None] for j in range(4));e=np.hypot(ec,es);w=np.arctan2(es,ec);nu0=np.pi/2-w;E0=2*np.arctan2(np.sqrt(1-e)*np.sin(nu0/2),np.sqrt(1+e)*np.cos(nu0/2));M=E0-e*np.sin(E0)+2*np.pi*(t-tF)/P;return e,w,kep(M,e),M
def clock(X,t,tide=True):
    e,w,nu,M=geo(X,t);P,K1,q=X[:,0][:,None],X[:,4][:,None],np.exp(X[:,6])[:,None];z1=K1*P*86400*np.sqrt(1-e*e)/2/np.pi*(1-e*e)/(1+e*np.cos(nu))*np.sin(nu+w)
    d=-z1/q/C;l=(nu-M+np.pi)%(2*np.pi)-np.pi+e*np.sin(nu);D=PB*PB/2/np.pi/P/(1+q)*(1-e*e)**-1.5*86400
    return X[:,7][:,None]+X[:,8][:,None]*(t-TR)/1e3+d+(D*l if tide else 0)
def lnl(X,m):
    e=np.hypot(X[:,1],X[:,2]);ok=(abs(X[:,0]-68.93)<1)&(e<.9)&(X[:,4]>5)&(X[:,4]<150)&(abs(X[:,6])<3)&(X[:,9]>0)&(X[:,9]<40)&(X[:,10]>0)&(X[:,10]<100);o=np.full(len(X),-1e99);X=X[ok]
    if not len(X): return o
    L=np.zeros(len(X))
    if 'v' in m: k=V['clipped']==0 if 'c' not in m else V['btjd']>-1e9;e_,w,nu,_=geo(X,V['btjd'][k]);p=X[:,5][:,None]+X[:,4][:,None]*(np.cos(nu+w)+e_*np.cos(w));s2=V['err'][k]**2+X[:,9][:,None]**2;L-=.5*((V['rv'][k]-p)**2/s2+np.log(s2)).sum(1)
    if 't' in m: s2=(T['err_d']*86400)**2+X[:,10][:,None]**2;L-=.5*((T['shift_d']*86400-clock(X,T['btjd'],'n' not in m))**2/s2+np.log(s2)).sum(1)
    if 'p' in m: L-=.5*((X[:,3]-1512.718)/.08)**2
    L-=np.log(1+(X[:,9]/5)**2)+np.log(1+(X[:,10]/15)**2);o[ok]=L;return o
def chain(a):
    seed,m,N=a;r=np.random.default_rng(seed);W,n=44,len(NM);X=np.c_[r.normal(68.93,.03,W),r.normal(.14,.06,W),r.normal(.36,.06,W),r.normal(1512.5,.4,W),r.normal(57,4,W),r.normal(68,2,W),r.normal(.3,.4,W),r.normal(0,50,W),r.normal(250,60,W),r.uniform(1,5,W),r.uniform(3,20,W)];L=lnl(X,m);O=[]
    for k in range(N):
        pi=r.permutation(W)
        for h in(pi[:W//2],pi[W//2:]):
            o_=np.setdiff1d(pi,h);a_,b_=r.choice(o_,len(h)),r.choice(o_,len(h));Y=X[h]+(1. if k%8==0 else .5*r.choice([1,.4]))*(X[a_]-X[b_])+r.normal(0,1e-7,(len(h),n));c=lnl(Y,m);g=np.log(r.random(len(h)))<c-L[h];X[h[g]],L[h[g]]=Y[g],c[g]
        if k==N//4: g=np.argsort(L);X[g[:W//2]]=X[g[W//2:]]+r.normal(0,1e-7,(W//2,n));L=lnl(X,m)
        if k>N/2 and k%10==0: O.append(np.c_[X,L])
    return np.concatenate(O)
def weights(O):
    P,K1,q=O[:,0],O[:,4],np.exp(O[:,6]);e=np.hypot(O[:,1],O[:,2]);Mt=1.0361e-7*(K1*(1+1/q))**3*P*(1-e*e)**1.5;return Mt/(1+q),Mt*q/(1+q),e,np.degrees(np.arctan2(O[:,2],O[:,1]))
if __name__=='__main__':
    N=int(sys.argv[1]) if len(sys.argv)>1 else 12000;J=[('velocities, clock and the dip','vtp'),('velocities, clock and the dip, chain 2','vtp'),('velocities and clock, dip foretold','vt'),('velocities alone','v'),('clock with no tide of the star','vtpn'),('with the epoch Gaia left out','vtpc')]
    with Pool(4) as p: R=p.map(chain,[(i,m,N) for i,(_,m) in enumerate(J)],chunksize=1)
    f=lambda y,n=2:'%.*f +- %.*f'%(n,np.median(y),n,(np.percentile(y,84)-np.percentile(y,16))/2);day=lambda x:(DT.datetime(2014,12,8,12)+DT.timedelta(days=float(x))).strftime('%Y-%m-%d %H:%M')
    for (nm,m),O in zip(J,R):
        M1,Mb,e,w=weights(O);print(nm,'\n  star',f(M1),'the pair',f(Mb),'Msun; ratio',f(np.exp(O[:,6])),'P',f(O[:,0],4),'e',f(e,3),'omega',f(w,1),'K1',f(O[:,4],1),'pair in front',f(O[:,3]),'jitter',f(O[:,9],1),'km/s',f(O[:,10],1),'s; best lnL %.1f'%O[:,-1].max())
        nx=O[:,3]+42*O[:,0];print('  pair in front next:',[day(np.median(nx+k*O[:,0]))+' +- %.2f d'%np.std(nx+k*O[:,0]) for k in(0,1,2)])
        nu0=-np.pi/2-np.radians(w);E0=2*np.arctan2(np.sqrt(1-e)*np.sin(nu0/2),np.sqrt(1+e)*np.cos(nu0/2));nu1=np.pi/2-np.radians(w);E1=2*np.arctan2(np.sqrt(1-e)*np.sin(nu1/2),np.sqrt(1+e)*np.cos(nu1/2));dm=((E0-e*np.sin(E0)-E1+e*np.sin(E1))/2/np.pi)%1*O[:,0];print('  pair behind, days after:',f(dm),'; next',day(np.median(nx+dm)),'+- %.2f'%np.std(nx+dm),'; last in TESS sectors:',[round(float(np.median(O[:,3]+dm+k*O[:,0])),2) for k in range(-1,43) if any(a<np.median(O[:,3]+dm+k*O[:,0])<b for a,b in((1491,1517),(2228,2255),(4377,4391)))])
        b=O[O[:,-1].argmax()][None,:-1]
        if m=='vtp' : r=T['shift_d']*86400-clock(b,T['btjd'])[0];print('  clock left over, s:',np.round(r).astype(int).tolist(),'chi2 %.1f for %d'%(((r/T['err_d']/86400)**2).sum(),len(r)))
    np.savetxt(H+'draws.csv',np.concatenate(R[:2])[::60],delimiter=',',fmt='%.7g',header=','.join(NM+['lnL']),comments='')
