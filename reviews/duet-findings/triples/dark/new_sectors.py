"""The eclipse clocks of the hidden pairs carried into 2026: every pair with a DR4 orbit of 12 sigma or better and eclipses of 0.8% or more, timed in the full-frame cubes of sectors 99-111, which no clock here had used (pull/times.csv.gz and times-fainter.csv.gz stop at sector 98).
fetch N K   light of the K-th of N shares (some 2 s a star and sector; ~/.cache/duet-psf, ~/.cache/duet-unseen/new-K.pkl)
times       eclipse times, each sector's alone -> times-new.csv.gz (3 min)
Run from the repository root:  python3 reviews/duet-findings/triples/dark/new_sectors.py STEP"""
import os,sys,glob,pickle;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../pull',H+'../turning',H+'../../edge-on/unseen'];import photometry as F,pull as U,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
W=os.path.expanduser('~/.cache/duet-unseen/')
def rows():
    d=F.hosts().rename_axis('review_id').reset_index().sort_values('significance',ascending=False).drop_duplicates('tic');return d[(d.significance>12)&(d.period<3000)&(d.depth_ppt>8)&(d.gaia_g_mag<15)]
def looks():
    import common as K;d=rows();t,s=K.looks(d.tic.values,d.ra_deg.values,d.dec_deg.values);k=(s>=99)&(s<=111);p=d.set_index('tic');return [(int(a),int(b),float(p.ra_deg[a]),float(p.dec_deg[a])) for a,b in zip(t[k],s[k])]
def one(a):
    t,D,q=a;x=U.timed((t,D,q));return x
if __name__=='__main__':
    if sys.argv[1]=='fetch': import common as K;n,k=int(sys.argv[2]),int(sys.argv[3]);J=sorted(looks())[k::n];print(len(J),flush=True);print(len(K.cubes(J,f'new-{k}.pkl')))
    if sys.argv[1]=='times':
        L={}
        for f in glob.glob(W+'new-*.pkl'):
            for (t,s),v in pickle.load(open(f,'rb')).items():
                if not isinstance(v,str): L.setdefault(t,{})[s]=v
        d=rows().set_index('tic')
        with ProcessPoolExecutor(4) as p: R=[x for x in p.map(one,[(t,D,d.loc[t]) for t,D in L.items()],chunksize=2) if x is not None]
        x=pd.DataFrame(np.concatenate(R),columns='tic second sector cycle btjd err_d depth chi2'.split()).astype(dict(tic=int,second=int,sector=int));x.sort_values(['tic','second','btjd']).round(dict(cycle=4,btjd=5,err_d=6,depth=5,chi2=2)).to_csv(H+'times-new.csv.gz',index=False,compression=dict(method='gzip',mtime=0));print(len(x),'times of',x.tic.nunique(),'stars')
