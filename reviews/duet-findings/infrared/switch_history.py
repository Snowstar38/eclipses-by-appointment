"""The switching pairs before TESS: the three-body solutions of triples/switch_photodyn.py, fitted to 2018-2026, against NEOWISE's exposures of 2013-2024.
Each exposure's light (W1 and W2 averaged, less the star's own level) is set beside the depth the model gives at that moment, and beside a pair that never stops eclipsing (the model's mean clock and deepest eclipse).
Run from the repository root:  python3 reviews/duet-findings/infrared/switch_history.py [rows]   > reviews/duet-findings/infrared/switch-history-output.txt   (writes switch-history.csv; needs numba, tess-point)"""
import os,sys,json,numpy as np,pandas as pd;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(D,'..','triples'));A_=sys.argv[1:];sys.argv=sys.argv[:1]
from multiprocessing import Pool;import switch_photodyn as S
def one(r):
    q=json.load(open(os.path.join(S.H,f'switch-{r}.json')));S.setup(r);x=np.array(q['x']);e=pd.read_csv(D+'/epochs.csv.gz');e=e[e.row_id==r];w=[]
    for k in('w1','w2'):
        m=e[k+'mpro']-e[k+'mpro'].median();s=np.hypot(e[k+'sigmpro'],.008);w.append((m,1/s**2))
    W=sum(v.fillna(0) for _,v in w);y=sum((m*v).fillna(0) for m,v in w)/W;e=e.assign(dip=1-10**(-.4*y),sig=1/np.sqrt(W));e=e[W>0];t=e.btjd.values;S.BACK=max(S.A.T0R-t.min(),0)+30;S.FWD=max(t.max()-S.A.T0R,0)+30
    K=S.tracks(x);tt=t-x[19]*((t-S.A.T0R)/365.25)**2/1440;L=np.array([1-x[17]-x[18],x[17],x[18]]);f=S.A.light(tt,K[0],K[1],S.A.T0R,S.HH,K[2],K[3],np.array(x[14:17])*S.A.RS,L);e=e.assign(model=1-f)
    # exposures at a conjunction of the pair (within 0.3 of the tabled eclipse length) while the model has the plane turned away
    c=np.array([o[1] for o in S.seasons(x,t.min()-S.C['P'],t.max()+S.C['P'])]);W0=float(pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id').primary_duration_h[r])/24;j=np.clip(np.searchsorted(c,t),1,len(c)-1);d=np.minimum(np.abs(t-c[j-1]),np.abs(t-c[j]));e['off']=((d<.3*W0)&(e.model<.0005)).astype(int);return e[['row_id','btjd','dip','sig','model','off']]
if __name__=='__main__':
    R=A_ or [f[7:-5] for f in sorted(os.listdir(S.H)) if f.startswith('switch-R') and f.endswith('.json')];h=set(pd.read_csv(D+'/epochs.csv.gz').row_id)
    with Pool(4) as p: Z=p.map(one,[r for r in R if r in h],chunksize=1)
    a=pd.concat(Z);a.round(5).to_csv(D+'/switch-history.csv',index=False,lineterminator='\n')
    for r,g in a.groupby('row_id'):
        b=g[g.model>.004];o=g[(g.model<=.0005)&(g.off==0)];z=g[g.off==1];c=o.dip.median();n=o.dip.std();w=1/g.sig**2;m=g.model;A=np.sum(w*m*(g.dip-c))/max(np.sum(w*m*m),1e-9);eA=max(n/o.sig.median(),1)/np.sqrt(max(np.sum(w*m*m),1e-9));print(f'{r}: {len(g)} exposures, scatter {1e3*n:.0f} ppt; {len(b)} inside an eclipse by the model; depth over the model\'s {A:.2f} +- {eA:.2f}')
        if len(z): print(f'     conjunctions with the plane turned away: {len(z)} exposures at {(z.btjd.diff()>3).sum()+1} times, BTJD {z.btjd.min():.0f} to {z.btjd.max():.0f}, dip {1e3*(z.dip.mean()-c):.1f} +- {1e3*n/len(z)**.5:.1f} ppt')
        for v,k in b.groupby((b.btjd.diff()>3).cumsum()): print(f'     BTJD {k.btjd.min():.1f}: n {len(k)}, model {1e3*k.model.mean():.0f}, seen {1e3*(k.dip.mean()-c):.0f} +- {1e3*n/len(k)**.5:.0f} ppt')
