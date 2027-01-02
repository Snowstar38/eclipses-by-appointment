"""ASAS-SN's visits of the two giants foretold to hide their stars: one trapezoid, free period and date with Gaia's as a prior (visits measured by Fable).   python3 ground.py > ground-output.txt"""
import csv,os,numpy as np,datetime;H=os.path.dirname(os.path.abspath(__file__))+'/'
U=lambda v:(datetime.datetime(2000,1,1,12)+datetime.timedelta(days=v+5455)).strftime('%Y-%m-%d %Hh')
for f,P0,eP,T0,eT,n in(('asassn-2198387123666741760.csv',628.0569,None,1286.935,1.5,5),('asassn-489558415560241024.csv',441.4844,.194,1509.894,2.4,7)):
    d=list(csv.DictReader(open(H+f)));t,y,e=[np.array([float(r[k]) for r in d]) for k in('btjd','depth_mmag','err_mmag')];g=np.array([r['band'] for r in d])=='g';eP=eP or .35;e=np.hypot(e,8)
    rng=np.random.default_rng(1);near=abs((t-T0+P0/2)%P0-P0/2)<15;t,y,e,g=t[near],y[near],e[near],g[near];print(f,len(t),'visits within 15 d')
    def c2(p):
        T,P,w,ig,dg,r=p
        if w<1 or w>12 or not 0.03<ig<.5 or not .2<r<1.1 or dg<20: return 1e9
        x=abs((t-T+P/2)%P-P/2)/(w/2);m=dg*np.where(g,1,r)*np.clip((1+ig-x)/(2*ig),0,1);z=((y-m)/e);return np.minimum(z*z,16).sum()+((P-P0)/eP)**2+((T-T0)/eT)**2
    best=None
    for s in range(60):
        p=np.array([T0+rng.normal()*2,P0+rng.normal()*eP,rng.uniform(2,8),.15,150 if '2198' in f else 300,.7]);c=c2(p);st=np.array([.4,.06,.4,.05,12,.05])
        for i in range(2500):
            q=p+rng.normal(size=6)*st*(.3 if i%2 else 1);k=c2(q)
            if k<c: p,c=q,k
        if best is None or c<best[0]: best=(c,p)
    print('null chi2',np.minimum((y/e)**2,16).sum().round(1),'best',best[0].round(1),best[1].round(3));p,c=best[1].copy(),best[0];Q_=[]
    for i in range(150000):
        q=p+rng.normal(size=6)*st*.35;k=c2(q)
        if np.log(rng.random())<(c-k)/2: p,c=q,k
        if i>20000 and i%5==0: Q_.append(p)
    Q_=np.array(Q_);fm=lambda v:'%.3f +- %.3f'%(v.mean(),v.std());print('T',fm(Q_[:,0]),'P',fm(Q_[:,1]),'length',fm(Q_[:,2]),'edge share',fm(Q_[:,3]),'g mmag',fm(Q_[:,4]),'V/g',fm(Q_[:,5]))
    for j in(n,n+1,n+2): v=Q_[:,0]+j*Q_[:,1];print('  next',j,U(v.mean()),'+- %.2f d'%v.std(),np.round(np.percentile(v-v.mean(),[2.5,97.5]),1))
