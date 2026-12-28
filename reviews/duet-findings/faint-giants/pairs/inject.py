"""would an eclipsing pair of two like dwarfs beside a giant be found?  Real light of giants with light partners, eclipses put in, the same search and cuts"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import numpy as np,pandas as pd,bls,coh
from concurrent.futures import ProcessPoolExecutor
W=bls.W;MS=np.array([[.5,.5,3700],[.6,.6,3950],[.7,.69,4450],[.8,.78,5050],[.9,.88,5400],[1.,1.0,5770],[1.1,1.1,6000],[1.2,1.25,6200],[1.35,1.4,6550],[1.5,1.6,7000]])
B=lambda T:1/(np.exp(14388/.79/T)-1)
def flux(R,T): return R**2*B(T)
def one(a):
    q,i,R1,Tg,Mp,seed=a;r=np.random.default_rng(seed);L=coh.light(q,i);m=Mp/2;Rd=np.interp(m,MS[:,0],MS[:,1]);Td=np.interp(m,MS[:,0],MS[:,2]);P=np.exp(r.uniform(np.log(.5),np.log(5)));a_=4.208*Mp**(1/3)*P**(2/3);b=r.uniform(0,1.5)     # b in units of one radius, grazing to 2
    f2=flux(Rd,Td)/(2*flux(Rd,Td)+flux(R1,Tg));T0=r.uniform(0,P)
    def dip(t):
        x=((t-T0)/P+.25)%.5-.25;d=np.hypot(2*np.pi*a_*x/Rd,b)      # centre distance in radii, equal stars
        d=np.minimum(d,2);A=(2*np.arccos(d/2)-d/2*np.sqrt(4-d*d))/np.pi;return f2*A
    n=[(s,t,f*(1-np.mean([dip(t+h/48/4) for h in(-1.5,-.5,.5,1.5)],0))) for s,t,f in L]
    z=bls.star((i,n))
    if z is None: return None
    ok=z['z']>45 and z['P']<6.2
    if ok:
        coh_=coh.light;coh.light=lambda q,i,key='k':n
        try: c=coh.refine((q,i,z['P']))
        finally: coh.light=coh_
        ok=c.get('S',0)>80 and c['S']/c['S_sin']>.9 and min(abs(c['P']/(P*h)-1) for h in(.5,1,1.5,2,.25,.75,3,1/3,2/3))<.01
    return Mp,R1,f2,b,ok
if __name__=='__main__':
    s=pd.read_pickle(W+'sample.pkl').drop_duplicates('source_id').set_index('source_id');b=pd.read_pickle(W+'b.pkl').set_index('source_id');I=coh.index();k=[i for i in b[(b.z<30)].index if s['T'][i]<5600];h=b[(b.m60>1.6)];H=h[[s['T'][i]<5600 for i in h.index]];r=np.random.default_rng(5);k=np.array(k);J=[]
    # stand-ins matched in radius to the heavy-partner giants
    R=s.R1[k].values
    for M in(1.2,1.6,1.9,2.2,2.6,3.0):
        for x in r.choice(H.R1.values,220): j=k[np.argsort(abs(R-x))[r.integers(0,60)]];J.append((I[int(j)],int(j),s.R1[j],s['T'][j],M,int(r.integers(1e9))))
    with ProcessPoolExecutor(4) as p: o=[x for x in p.map(one,J,chunksize=8) if x]
    o=pd.DataFrame(o,columns='Mp R1 f2 b ok'.split());o.to_csv(W+'inject.csv',index=False);print(o.groupby('Mp').agg(n=('ok','size'),found=('ok','mean'),light=('f2','median')).round(3));print(o[o.b<1].groupby('Mp').ok.mean().round(2).to_dict());print(o.groupby(['Mp',o.R1>8]).ok.mean().unstack().round(2))
