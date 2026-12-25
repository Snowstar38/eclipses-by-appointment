"""Is a flare as easy to find at every phase? Flares of the Davenport et al. (2014) shape, 7-60 sigma high and 4-25 min wide at half height, are added to the raw QLP light of the stars that flare,
and detect.py looks for them. Run from the repository root:  python3 reviews/duet-findings/flares/inject.py > reviews/duet-findings/flares/inject-output.txt   (network, 70 s; needs detect.py run first)"""
import detect as D_,phase as Ph,numpy as np,pandas as pd
from multiprocessing import Pool
def shape(t,t0,a,h):   # Davenport et al. 2014, h = t1/2 in days
    x=(t-t0)/h;y=np.zeros_like(x);r=(x>=-1)&(x<=0);X=x[r];y[r]=1+1.941*X-.175*X**2-2.246*X**3-1.125*X**4;d=x>0;y[d]=.6890*np.exp(-1.6*x[d])+.3030*np.exp(-.2783*x[d]);return a*y
def one(a):
    tic,s,P,n,seed=a;b=D_.get(tic,s);g=np.random.default_rng(seed+int(tic)%100000*100+s)
    try: t,f,X,Y,K=D_.load(b)
    except Exception: return []
    r,T0,dep,cov,dt,T=D_.flat(t,f,P);sg=1.4826*np.median(np.abs(r));t0=np.sort(g.uniform(t[0],t[-1],n));t0=t0[np.r_[True,np.diff(t0)>.25]];t0=t0[[np.abs(t-x).min()<.003 for x in t0]]
    A=sg*10**g.uniform(np.log10(7),np.log10(60),len(t0));H=10**g.uniform(np.log10(4),np.log10(25),len(t0))/1440;y=f/np.median(f)
    tt=t[:,None]+np.linspace(-.45,.45,9)*dt;m=np.zeros(len(t))
    for x,am,h in zip(t0,A,H): m+=shape(tt.ravel(),x,am,h).reshape(tt.shape).mean(1)
    L=D_.med(t,y,.3,dt);r,T1,dep,cov,dt,T=D_.flat(t,y+m*L,P);_,e=D_.events(t,r,X,Y,K,P,T1)
    E=np.array([[x[0],x[3],x[4],x[5],x[6]] for x in e]) if e else np.zeros((0,5));o=[]
    for x,am,h in zip(t0,A,H):
        k=np.where(np.abs(E[:,0]-x)<.015)[0] if len(E) else [];ok=0
        if len(k): q=E[k[np.argmax(E[k,1])]];ok=int(q[4]>=2*max(q[3],.5) and q[1]>6 and q[2]<=40)
        o.append((tic,s,P,((x-T0)/P)%1,am/sg,h*1440,ok))
    return o
if __name__=='__main__':
    A,M=Ph.read('qlp.pkl');f=A[Ph.shaped(A,40)&(A.sign==1)];M=M[M.tic.isin(f.tic)];print(len(M),'star-sectors of',M.tic.nunique(),'stars')
    with Pool(12) as p: R=sum(p.map(one,[(r.tic,r.s,r.P,40,1) for r in M.itertuples()],chunksize=4),[])
    R=pd.DataFrame(R,columns=['tic','s','P','ph','snr','h','ok']);print(len(R),'added, found %.3f'%R.ok.mean());R['q']=np.minimum(R.ph%.5,.5-R.ph%.5)
    k=R[R.q>.08]
    for l,z in(('all',k),('snr<15',k[k.snr<15]),('snr>25',k[k.snr>25]),('P<1',k[k.P<1]),('1-5',k[k.P.between(1,5)]),('5-15',k[k.P>5])):
        z=z.assign(b=pd.cut(z.q,[.08,.12,.165,.21,.25]));o=z[z.ok==1];e=np.cos(4*np.pi*np.linspace(.08,.25,500)).mean();c=np.cos(4*np.pi*o.ph)
        print(l,len(z),z.groupby('b').ok.mean().round(3).tolist(),'recovered C2 - flat %+.4f +- %.4f'%(c.mean()-e,c.std()/len(o)**.5),'C1 %+.4f'%np.cos(2*np.pi*o.ph).mean())
