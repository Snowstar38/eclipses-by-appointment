"""How deep each eclipse is at 3.4 and 4.6 microns against TESS: both eclipses of every row whose clock holds in NEOWISE, folded on the reviews' own ephemerides with a trapezoid of the tabled length (depths and an offset for each half-yearly visit fitted; period and epoch fixed).
A pair on its own cannot show both eclipses deeper in the infrared: what the hotter star loses the cooler gains.  Both deeper means that TESS's light holds something bluer than the pair.
Run from the repository root:  python3 reviews/duet-findings/infrared/depth_ratio.py   (after neo_clock.py; writes depth-ratio.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from multiprocessing import Pool
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);import neo_clock as N;sys.path.insert(0,os.path.join(D,'..','second-eclipsers'));import search as Z
def one(a):
    r,e,x,sp,ds=a;o=dict(row_id=r,P=x.P,dp=x.depth,ds=ds,sp=sp,gain=x.gain);T=x.T_h/24;t0=x['T0']+(x.all_min/1440 if abs(x.all_min)<x.T_h*20 else 0)
    for b in('w1','w2'):
        m=e[b+'mpro'].values;s=np.hypot(e[b+'sigmpro'].values,.005);k=np.isfinite(m)&np.isfinite(s);t=e.btjd.values[k];m,s=m[k],s[k]
        if len(t)<50: continue
        y=10**(-.4*(m-np.median(m)));s=s*y/1.0857;ph=((t-t0)/x.P)%1;q=np.minimum(ph,1-ph)*x.P;A=[-N.trap(q,T,x.flat)]
        if sp==sp: q2=np.abs((ph-sp+.5)%1-.5)*x.P;A.append(-N.trap(q2,T,x.flat))
        V=np.cumsum(np.r_[True,np.diff(t)>20]);G=[(V==v)*1. for v in np.unique(V)];n=len(A);M=np.array(A+[np.ones(len(t))]+G).T;pr=np.r_[np.full(n,1.),1e-6,np.full(len(G),1/.01**2)];w=1/s**2
        for it in range(6): C=np.linalg.inv((M*w[:,None]).T@M+np.diag(pr));c=C@((M*w[:,None]).T@y);z=(y-M@c);sc=max(1.4826*np.median(np.abs(z)),np.median(s));w=1/sc**2/(1+(z/(3*sc))**2)
        o.update({b+'p':c[0],b+'p_e':C[0,0]**.5})
        if n>1: o.update({b+'s':c[1],b+'s_e':C[1,1]**.5,b+'n':int((A[1]<-.5).sum())})
        o[b+'np']=int((A[0]<-.5).sum())
    return o
if __name__=='__main__':
    z=pd.read_csv(D+'/neo-clock.csv').set_index('row_id');C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');E=Z.ephem();L=dict(list(N.load().groupby('row_id')));J=[]
    for r in z.index[(z.gain>25)&(z.amp_e<.3)]: q=E.get(int(N.num(C.tic[r])));J.append((r,L[r],z.loc[r],q[3] if q else np.nan,N.num(C.secondary_depth_ppt[r])/1e3)) if r in L else None
    with Pool(3) as p: o=pd.DataFrame(p.map(one,J,chunksize=8))
    for b in('w1','w2'): o['rp_'+b]=o[b+'p']/o.dp;o['rs_'+b]=o[b+'s']/o.ds
    f=D+'/depth-ratio.csv';w=pd.read_csv(f) if os.path.exists(f) and 'all' not in sys.argv else o[:0];o=pd.concat([w[~w.row_id.isin(o.row_id)],o]).sort_values('row_id')      # rows whose exposures are not at hand keep their lines
    o.round(5).to_csv(D+'/depth-ratio.csv',index=False,lineterminator='\n');print(len(o),'rows')
