"""KIC 5620305: the giant's own ringing, once 160 waves of its partner are taken out: its spacing, its peak, and the weight they give.   python3 ringing.py   (2 min; ringing.npz)"""
from orbit import *
k,n=K,160;z=np.load(H+'orbit.npz');p=z['p'];t,Y=load(k,w=3.);e=np.hypot(p[2],p[3]);w=np.arctan2(p[3],p[2]);x=t+p[0]/86400*zorb(t,p[1],p[4]+w/2/np.pi*p[1],e,w)
f=z['f'].copy();lo=3.;c,A,N=solve(x,Y,f);r=Y-A@c
while len(f)<n:
    F,S=spec(x,r);P=abs(S);m=int(.5/F[1]);med=np.array([np.median(P[q:q+m]) for q in range(0,len(P)-m,m)]);ns=np.interp(np.arange(len(P)),(np.arange(len(med))+.5)*m,med)*1.06;Q=np.where((F>13.5)&(F<48.9)|(F>3)&(F<13.5)&(P>1.6*ns*5),P/ns,0);new=[]
    for _ in range(25):
        j=int(Q.argmax())
        if Q[j]<4.5: break
        new.append(F[j]);Q[abs(F-F[j])<4/np.ptp(x)]=0
    if not new: break
    f=np.r_[f,new];c,A,N=solve(x,Y,f);r=Y-A@c;pass
F,S=spec(t,r);nu=F/.0864;P=abs(S)**2*1e12/4*len(t)*.02043/.0864*2*0+abs(S)**2*1e12*np.ptp(t)*.0864/2*.9
P=P[nu<283];nu=nu[nu<283]
print(len(f),'waves out, %.0f ppm left'%(r.std()*1e6));fw=f/.0864;lo,hi=70.,135.
g=(nu>lo)&(nu<hi);q=P[g];x=nu[g];d=nu[1]
ny=283.2;al=np.r_[fw,abs(2*ny-fw)];mask=np.zeros(len(x),bool)
for a in al: mask|=abs(x-a)<.06
m=int(5/d);ix=np.arange(0,len(q),200);bg=np.array([np.median(q[max(0,i-m):i+m]) for i in ix])/.693;q=q/np.interp(np.arange(len(q)),ix,bg);q[mask]=1;q=np.clip(q,0,10);print('masked %.2f'%mask.mean())
b=.1;nb=int((hi-lo)/b);bi=((x-lo)/b).astype(int).clip(0,nb-1);S=np.bincount(bi,q,nb)/np.bincount(bi,minlength=nb);X=lo+(np.arange(nb)+.5)*b
S=(S-S.mean())/S.std()
def ch2(S,D,w=.16):   # folded power of ridge l=0+2: widest contrast for a window w of the spacing
    ph=(X/D)%1;best=(-9,0)
    for e in np.arange(0,1,.02):
        u=abs((ph-e+.5)%1-.5)<w/2;s=S[u].sum()/np.sqrt(u.sum())
        if s>best[0]: best=(s,e)
    return best
DD=np.arange(4,17,.05);V=np.array([ch2(S,D) for D in DD]);i=np.argsort(-V[:,0])[:8];print('fold:',[(round(DD[j],2),round(V[j,0],2),round(V[j,1],2)) for j in i]);j=abs(DD-8.3).argmin();print('at 8.3',V[j-4:j+5].round(2).tolist())
rng=np.random.default_rng(0);mx=[]
for _ in range(60):
    bl=rng.permutation(nb//5);T=np.concatenate([S[a*5:a*5+5] for a in bl]);X0=X;X=X[:len(T)];mx.append(max(ch2(T,D)[0] for D in DD[::2]));X=X0
print('shuffled maxima',np.percentile(mx,[50,90,100]).round(2))
g=(nu>45)&(nu<185)
for a in np.r_[fw,abs(2*ny-fw)]: g&=abs(nu-a)>.08
x=nu[g];q=P[g];b=.1;X=np.arange(45.05,185,b);n=np.bincount(((x-45)/b).astype(int),minlength=len(X))[:len(X)]
sm=np.interp(x,*(lambda e:(np.sqrt(e[1:]*e[:-1]),[np.median(q[(x>=i)&(x<j)])/.693 for i,j in zip(e[:-1],e[1:])]))(np.exp(np.linspace(np.log(45),np.log(185),18))))
q=np.minimum(q,8*sm);S=np.bincount(((x-45)/b).astype(int),q,len(X))[:len(X)]/np.maximum(n,1);ok=n>5;X,S,n=X[ok],S[ok],n[ok]
def model(p,parts=0):   # log-slope background, gaussian envelope with l=0,2,1 ridges; eps free
    A,sl,cu,h,nm,s,D,eps,wd=p;L=np.log(X/100);B=np.exp(A+sl*L+cu*L*L);ph=(X/D-eps)%1;u=lambda c:np.exp(-.5*(((ph-c+.5)%1-.5)*D/wd)**2)
    R=u(0)+.6*u(-.12)+1.2*np.exp(-.5*(((ph-.48+.5)%1-.5)*D/(.9))**2)*wd/.9;return B+h*np.exp(-.5*((X-nm)/s)**2)*R
def chi(p): m=model(p);return 2*((np.log(m)+S/m)*n).sum()
rng=np.random.default_rng(1);lo=np.array([3,-3,-2,10,80,10,8.1,0,.15]);hi=np.array([5,0,1,300,135,45,8.5,1,.9]);best=None;res=[]
def de(chi,seed,N=40,G=500):
    r=np.random.default_rng(seed);Q=lo+(hi-lo)*r.random((N,9));C=np.array([chi(p) for p in Q])
    for g_ in range(G):
        for i in range(N):
            a,b_,c=r.choice(N,3,replace=False);v=np.where(r.random(9)<.8,Q[i]+.7*(Q[a]-Q[i])*(r.random()<.5)+.6*(Q[b_]-Q[c]),Q[i])
            if (v[[3,5,8]]<lo[[3,5,8]]*.5).any() or v[5]>60 or not 60<v[4]<160: continue
            y=chi(v)
            if y<C[i]: Q[i],C[i]=v,y
    return Q[C.argmin()],C.min(),Q,C
from multiprocessing import Pool
def go(s): p,c,Q,C=de(chi,s);return p,c
def boot(s):   # whole orders drawn again
    r=np.random.default_rng(100+s);global n;n0=n;o=((X-45)/8.28).astype(int);w=np.bincount(r.integers(0,o.max()+1,o.max()+1),minlength=o.max()+1)[o];n=n0*w;p,c,_,_=de(chi,s,30,260);n=n0;return p
if __name__=='__main__':
    with Pool(4) as q_: R=q_.map(go,range(4));B=np.array(q_.map(boot,range(16),chunksize=1))
    R.sort(key=lambda a:a[1]);print([round(r[1],1) for r in R]);p=R[0][0];print('A sl cu h numax width Dnu eps w',p.round(3));print('boot',B.mean(0).round(3),B.std(0).round(3))
    D,eD,nm,en=p[6],np.std(B[:,6]),p[4],np.std(B[:,4]);N=200000;r_=np.random.default_rng(0);d_,n_,T_=r_.normal(D,eD,N),r_.normal(nm,en,N),r_.normal(4950,120,N);M=(n_/3090)**3*(d_/135.1)**-4*(T_/5777)**1.5;R=(n_/3090)*(d_/135.1)**-2*(T_/5777)**.5
    print('peak %.1f +- %.1f uHz, spacing %.2f +- %.2f uHz; weight by ringing %.2f +- %.2f suns, radius %.2f +- %.2f'%(nm,en,D,eD,M.mean(),M.std(),R.mean(),R.std()));m=r_.normal(2.22,.10,N);R2=(m/(d_/135.1)**2)**(1/3);print("with the orbit's weight and the spacing: radius %.2f +- %.2f, and the peak due at %.1f +- %.1f uHz"%(R2.mean(),R2.std(),(3090*m/R2**2*(5777/T_)**.5).mean(),(3090*m/R2**2*(5777/T_)**.5).std()))
    np.savez(H+'ringing.npz',X=X.astype('f4'),S=S.astype('f4'),p=p)
