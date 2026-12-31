"""R5081 weighed: DR4's 24 epoch velocities of the bright star and the two passages in one chain.   python3 together.py > together-output.txt (1 min)
The passages enter as draws.csv's means and covariance (speed, nearest approach, pair's separation, in radii of the bright star) and the two mid-times."""
import os,sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';d=np.genfromtxt(H+'draws.csv',delimiter=',',names=True);V=np.genfromtxt(H+'velocities.csv',delimiter=',',names=True)
P2=1.2427532;G=2.9591220828559e-4;RS=.0046505;KMS=1731.46;TC0=np.median(d['tc2026']);tp=np.pi*2
LG=10**(-.4*(11.65+5*np.log10(1.4772/100)-.10-.13-4.74));RPH=LG**.5/(5137/5772)**2     # radius from Gaia's G, parallax and temperature (0.10 mag of dust, bolometric correction -0.13); +-0.25 covers 150 K and the dust
n=['v','b','a'];D=np.array([d[k] for k in n]);MU=D.mean(1);IC=np.linalg.inv(np.cov(D))
def kep(M,e):
    M=(M+np.pi)%tp-np.pi;E=M+e*np.sin(M)*1.2
    for _ in range(40): E=E-np.clip((E-e*np.sin(E)-M)/(1-e*np.cos(E)),-.7,.7)
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
def derive(x):      # M1, Mb (whole pair), R1, e cos w, e sin w, wide period, date star 1 is nearest, gamma, extra velocity noise
    M1,Mb,R1,ec,es,P,tc,g,j=x;e=np.hypot(ec,es);w=np.arctan2(es,ec);A=(G*(M1+Mb)*P*P/4/np.pi**2)**(1/3);nu=1.5*np.pi-w
    vrel=tp*A/P/np.sqrt(1-e*e)*(1-es);r=A*(1-e*e)/(1-es)
    a=(G*Mb*P2*P2/4/np.pi**2)**(1/3);K=Mb/(M1+Mb)*tp*A/P/np.sqrt(1-e*e)*KMS
    E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return e,w,A,vrel/(R1*RS),a/(R1*RS),K,tc-P*(E-e*np.sin(E))/tp,r/(R1*RS)
def lnl(x,use,ph=False):
    M1,Mb,R1,ec,es,P,tc,g,j=x;e=np.hypot(ec,es)
    if not(.2<M1<12 and .1<Mb<6 and .5<R1<12 and e<.95 and 0<j<10 and 180<P<200): return -1e99
    e,w,A,v,a,K,t0,_=derive(x);t=V['btjd'][use];nu=kep(tp*(t-t0)/P,e);m=g+K*(np.cos(nu+w)+ec);s2=V['err'][use]**2+j*j
    L=-.5*((V['rv'][use]-m)**2/s2+np.log(s2)).sum()-np.log(1+(j/1.)**2)
    q=np.array([v,0,a])-np.array([MU[0],0,MU[2]]);C=np.cov(D[[0,2]]);q=q[[0,2]];L-=.5*q@np.linalg.solve(C,q)
    L-=.5*((tc-TC0)/.005)**2+.5*((tc-15*P-np.median(d['tc2018']))/.005)**2
    return L-.5*((R1-RPH)/.25)**2 if ph else L
def chain(use,seed,N=9000,ph=False):
    r=np.random.default_rng(seed);W=40;X=np.c_[r.uniform(1,5,W),r.uniform(.8,3,W),r.uniform(2,5,W),r.uniform(-.75,-.3,W),r.uniform(-.65,-.2,W),r.normal(191.08,.0005,W),r.normal(TC0,.003,W),r.normal(5,2,W),r.uniform(.1,1,W)];L=np.array([lnl(x,use,ph) for x in X]);O=[]
    for k in range(N):
        for i in range(W):
            if r.random()<.5: a,b=r.choice(W,2,replace=False);y=X[i]+(1. if k%10==0 else .56)*(X[a]-X[b])+r.normal(0,1e-6,9);lq=0
            else: a=r.integers(W);z=(1+r.random())**2/2;y=X[a]+z*(X[i]-X[a]);lq=8*np.log(z);
            if a==i: continue
            c=lnl(y,use,ph)
            if np.log(r.random())<c-L[i]+lq: X[i],L[i]=y,c
        if k==N//4: g=np.argsort(L)[W//2:];X[np.argsort(L)[:W//2]]=X[g];L=np.array([lnl(x,use,ph) for x in X])
        if k>N/2 and k%10==0: O.append(np.c_[X,L])
    return np.concatenate(O)
def job(a): return chain(*a)
if __name__=='__main__':
    from multiprocessing import Pool
    al=np.ones(len(V),bool);one=V['rv']>-60;cl=V['clipped']==0
    N=int(sys.argv[1]) if len(sys.argv)>1 else 3000
    with Pool(4) as p: R=p.map(job,[(al,1,N),(al,2,N),(one,3,N),(cl,4,N),(al,5,N,True),(al,6,N,True)])
    for nm,O in(('all 24, chain 1',R[0]),('all 24, chain 2',R[1]),('without the epoch at -60.6 km/s',R[2]),('without the three Gaia clipped',R[3]),('all 24, and the radius that the brightness gives (%.2f +- 0.25)'%RPH,np.concatenate(R[4:]))):
        Q=np.array([derive(x[:9]) for x in O]);f=lambda y,n=2:'%.*f (%.*f to %.*f)'%(n,np.median(y),n,np.percentile(y,16),n,np.percentile(y,84))
        b=O[O[:,9].argmax()];q=derive(b[:9]);nu=kep(tp*(V['btjd']-q[6])/b[5],q[0]);m=b[7]+q[5]*(np.cos(nu+q[1])+b[3])
        print(nm,'\n  bright star',f(O[:,0]),'Msun',f(O[:,2]),'Rsun; the pair together',f(O[:,1]),'Msun; e',f(Q[:,0],3),'omega',f(np.degrees(Q[:,1])%360,1),'K1',f(Q[:,5],1),'km/s; extra noise',f(O[:,8]),'\n  each of the pair (halves)',f(O[:,1]/2),'Msun',f(O[:,2]*np.median(d['ra']+d['rb'])/2),'Rsun; log g',f(np.log10(27400*O[:,0]/O[:,2]**2),3),'; -60.6 km/s epoch foretold',f([g[7]+h[5]*(np.cos(kep(tp*(np.array([V['btjd'][V['rv']<-60][0]])-h[6])/g[5],h[0])[0]+h[1])+g[3]) for g,h in zip(O[::7],Q[::7])],1),'\n  best: misfit in sigmas',np.round((V['rv']-m)/V['err'],1))
    np.savetxt(H+'together.csv',np.concatenate(R[4:])[::60],delimiter=',',fmt='%.6g',header='M1,Mpair,R1,ecosw,esinw,P,t_front,gamma,jitter,lnL',comments='')
