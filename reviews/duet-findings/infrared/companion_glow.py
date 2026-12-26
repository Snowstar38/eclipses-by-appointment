"""How brightly the red-dwarf companions of masses/companions shine at 3.4 and 4.6 microns: the light lost when each goes behind its host, from NEOWISE's exposures of 2013-2024.
Each star's exposures (~/.cache/duet-wise/*.csv, step `fetch`) are fitted at once with the second eclipse (a uniform disc of the tabled size going behind the host), the primary (limb-darkened a little), the orbital harmonics
of tide and heating (priors of 10 mmag) and an offset for each half-yearly visit; white noise and the visits' scatter are chosen by likelihood.  s is the companion's share of all the light, so its own magnitude is the total's - 2.5 log s
whatever neighbours add.
Steps: fetch K N    exposures of the K-th of N shares of the clean rows (about 15 min for all with three shares)
       fit          companion-glow.csv, one line a star
Run from the repository root:  python3 reviews/duet-findings/infrared/companion_glow.py <step>"""
import os,sys,glob,math,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');os.environ['OMP_NUM_THREADS']='1'
D=os.path.dirname(os.path.abspath(__file__));C=os.path.join(D,'..','masses','companions');W=os.path.expanduser('~/.cache/duet-wise')
def rows():
    c=pd.read_csv(C+'/companions.csv');c=c[c.good].drop(columns=['sec_depth','sec_err','sec_phase']);s=pd.read_csv(C+'/sample.csv');g=pd.read_csv(C+'/gaia-dr3.csv').rename(columns={'b':'b_gal'});f=pd.read_csv(C+'/fits.csv')[['row_id','esinw']]
    c=c.merge(s.drop(columns=['tic']),on='row_id').merge(g,left_on='sid',right_on='source_id',how='left').merge(f,on='row_id',how='left').merge(pd.read_csv(C+'/secondaries.csv').drop(columns=['sec_n']),on='row_id',how='left')
    e,ee=c.gaia_eccentricity,c.e_err;c['e_use']=np.where((e>0)&((e<3*ee)|(ee.isna()&(e<.05))),0,e);
    sys.path.insert(0,os.path.join(D,'..','second-eclipsers'));import search as Z;E=Z.ephem()   # the catalogue's own clocks, longer than the shape fits'
    c['P'],c['T0']=zip(*[E[t][:2] if t in E and abs(E[t][0]/p-1)<2e-3 else (p,q) for t,p,q in zip(c.tic,c.P,c['T0'])]);return c.drop_duplicates('row_id').set_index('row_id')
def cover(z,k):
    """Share of a disc of radius k (< 1) hidden by a unit disc at distance z."""
    z=np.abs(z);o=np.zeros(len(z));o[z<=1-k]=1;j=(z>1-k)&(z<1+k);d=z[j];a=np.arccos(np.clip((d*d+k*k-1)/(2*d*k),-1,1));b=np.arccos(np.clip((d*d+1-k*k)/(2*d),-1,1));o[j]=(k*k*(a-.5*np.sin(2*a))+b-.5*np.sin(2*b))/(np.pi*k*k);return o
def shapes(x,t):
    P=x.P;es=0 if x.e_use==0 else np.clip(x.esinw if np.isfinite(x.esinw) else 0,-.7,.7);q=(1+es)/(1-es);ph=((t-x['T0'])/P+.5)%1-.5;p2=x.sec_phase if x.sn>5 else x.orbit_phase if np.isfinite(x.orbit_phase) else .5
    b,k=min(x.b,.98-x.k),x.k;T=x.T14_h/24;v=2*math.sqrt((1+k)**2-b*b)/T;z1=np.hypot(b,ph*P*v);p=cover(z1,k)*k*k*(1-.12*(1-np.sqrt(np.clip(1-z1**2,0,1))))/(1-.12/3)
    b2=min(b*q,1.2);u=((ph-p2+.5)%1-.5)*P;z2=np.hypot(b2,u*v/q);return p,cover(z2,k),ph,p2
def fit(y,s,t,x):
    p,c,ph,p2=shapes(x,t);v=np.cumsum(np.r_[True,np.diff(t)>20])-1;nv=v[-1]+1;a=2*np.pi*ph
    A=np.c_[np.ones(len(t)),c,p,np.cos(a),np.sin(a),np.cos(2*a),np.sin(2*a),np.eye(nv)[v]];best=None;K=np.ones(len(t),bool)
    for it in range(3):
        best=None
        for j in(0,.004,.008,.012,.018,.027,.04,.06):
            for sv in(.0005,.002,.005,.01,.02,.04):
                w=1/(s[K]**2+j*j);pr=np.r_[0,1,1,[1/.01**2]*4,[1/sv**2]*nv];M=(A[K]*w[:,None]).T@A[K]+np.diag(pr);q=np.linalg.solve(M,(A[K]*w[:,None]).T@y[K]);r=y[K]-A[K]@q
                L=-.5*((w*r*r).sum()+(pr*q*q).sum())+.5*np.log(w).sum()-nv*math.log(sv)-.5*np.linalg.slogdet(M)[1]
                if best is None or L>best[0]: best=(L,j,sv,q,np.linalg.inv(M))
        L,j,sv,q,V=best;r=y-A@q;n=1.4826*np.median(np.abs(r[K]));K2=np.abs(r)<np.where((p>0)|(c>0),7,4.5)*np.maximum(n,np.hypot(s,j))
        if (K2==K).all(): break
        K=K2
    i=c>.5;return dict(s=q[1],e=math.sqrt(V[1,1]),p=q[2],pe=math.sqrt(V[2,2]),jit=j,sv=sv,n=int(K.sum()),ns=int((i&K).sum()),ns_cut=int((i&~K).sum()),np=int(((p>0)&K).sum()),nv=int(len(np.unique(v[i&K]))),p2=p2)
def clock(x,g):
    """The period that puts the primaries where NEOWISE has them, held at TESS's epoch; changed only for a gain of 25 or more in chi2.  Returns the slip at BTJD 0 in hours and the gain."""
    Y=[]
    for b in('w1','w2'): v=g[b+'mpro']-g[b+'mpro'].median();Y.append((1-10**(-.4*v),1/(g[b+'sigmpro']**2+max(1.4826*v.abs().median(),.01)**2)))
    w=sum(q.fillna(0) for _,q in Y).values;y=sum((a*q).fillna(0) for a,q in Y).values/np.maximum(w,1e-9);t=g.btjd.values;w=np.where(np.abs(y)<.6,w,0);T=x.T14_h/24;lim=min(.2*x.P,max(6*T,.6));H=[]
    for sl in np.arange(-lim,lim+1e-9,T/12):
        z=x.copy();z['P']=x.P*(1+sl/x['T0']);p,c,_,_=shapes(z,t);m=p+.9*x.k**2*.6*c;H.append((sl*24,(w*(y*y-(y-m)**2)).sum()))
    H=np.array(H);i=H[:,1].argmax();j=np.abs(H[:,0]).argmin();return (H[i,0],H[i,1]-H[j,1]) if H[i,1]-H[j,1]>25 else (0.,H[i,1]-H[j,1])
def one(a):
    r,g=a;x=R.loc[r].copy();o=dict(row_id=r);sl,gain=clock(x,g);x['P']*=1+sl/24/x['T0'];o.update(slip_h=sl,gain=gain)
    for b in('w1','w2'):
        k=g[b+'mpro'].notna()&g[b+'sigmpro'].notna();h=g[k]
        if len(h)<40: continue
        m0=h[b+'mpro'].median();y=1-10**(-.4*(h[b+'mpro'].values-m0));s=np.clip(h[b+'sigmpro'].values,.004,None);o[b+'mag']=m0
        o.update({b+'_'+n:v for n,v in fit(y,s,h.btjd.values,x).items()})
    return o
def load(): return pd.concat([pd.read_csv(f) for f in sorted(glob.glob(W+'/*.csv'))]).drop_duplicates(['row_id','btjd']).sort_values(['row_id','btjd'])
R=rows()
if __name__=='__main__':
    if sys.argv[1]=='fetch':
        import neowise as N;k,n=int(sys.argv[2]),int(sys.argv[3]);os.makedirs(W,exist_ok=True);Q=list(R.index)
        for b in [Q[i:i+6] for i in range(0,len(Q),6)][k::n]:
            if not os.path.exists(f'{W}/{b[0]}.csv'): N.fetch(b,12).to_csv(f'{W}/{b[0]}.csv',index=False)
    if sys.argv[1]=='fit':
        from multiprocessing import Pool;E=load();E=E[E.row_id.isin(R.index)]
        with Pool(4) as p: z=pd.DataFrame(p.map(one,list(E.groupby('row_id')),chunksize=2))
        z.round(6).to_csv(D+'/companion-glow.csv',index=False,lineterminator='\n');print(len(z),'rows')
