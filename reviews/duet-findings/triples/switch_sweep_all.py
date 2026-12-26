"""Eclipses that come and go, over every catalogue row with a clock (switch_search.py stopped before the December additions).
Reads the binned QLP light curves that extra-dips/search_all.py keeps in ~/.cache/duet-qlp-binned.pkl. In each sector the primary's and the secondary's depth is measured:
light over a running median (eclipses masked), the mean dip of the central half of T14 with mid-eclipse free by up to max(0.5 T14, 1 h), each eclipse window levelled on its own shoulders;
the error is the scatter of the same measure at 40 places out of eclipse.  A row is flagged when a sector with 60% or more of the window covered holds under 40% of the
row's strongest sectors' depth, 6 sigma below them.   Run from the repository root:  python3 reviews/duet-findings/triples/switch_sweep_all.py   (writes switch-sweep-all.csv.gz, prints the flags; 1 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,pickle,collections,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','second-eclipsers'));import search as S
E=S.ephem();cat=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('tic').set_index('tic')
def num(v):
    try: return float(v)
    except (TypeError,ValueError): return np.nan
def level(t,y,c,T):
    """One window's points about c (within 2.2 T14), less a straight line through its shoulders; None if the shoulders are bare."""
    k=np.abs(t-c)<max(2.2*T,T+.12);o=k&(np.abs(t-c)>.62*T)
    if (o&(t<c)).sum()<2 or (o&(t>c)).sum()<2: return None
    q=np.polyfit(t[o]-c,y[o],1);return t[k]-c,1-y[k]/np.polyval(q,t[k]-c)
def depth(W,T,sh):
    a=[z[np.abs(d-sh)<.25*T] for d,z in W];a=np.concatenate(a) if a else np.array([]);return (a.mean(),len(a)) if len(a) else (np.nan,0)
def one(J):
    tic,L=J;P,T0,dur,sp=E[tic];T=num(cat.primary_duration_h.get(tic));T=(T if T==T and T>0 else dur)/24
    if not (np.isfinite(P) and np.isfinite(T0) and T==T and T>0): return []
    T=max(T,.06);O=[];rng=np.random.default_rng(tic%2**32);sp=sp if sp==sp and .02<sp<.98 else np.nan
    for s,t,f in L:
        ph=((t-T0)/P)%1;y=f/np.median(f);bin_=1/48
        for kd,p0 in (('P',0.),('S',sp)):
            if p0!=p0: continue
            C=[T0+(n+p0)*P for n in range(int((t[0]-T0)/P)-2,int((t[-1]-T0)/P)+3)];W=[];cov=0
            for c in C:
                m=(np.abs(t-c)<.25*T).sum();
                if m==0: continue
                w=level(t,y,c,T)
                if w: W.append(w);cov+=min(1,m/max(1,.5*T/bin_))
            if not W: continue
            G=np.arange(-max(.5*T,1/24),max(.5*T,1/24)+1e-6,1/96);v=[depth(W,T,g)[0] for g in G];v=np.array(v);j=np.nanargmax(v) if np.isfinite(v).any() else 0;N=[]
            for _ in range(60):
                X=[]
                for c in rng.uniform(t[0]+2*T,t[-1]-2*T,len(W)) if t[-1]-t[0]>5*T else []:
                    q=((c-T0)/P)%1
                    if min(abs((q+.5)%1-.5),abs(q-sp) if sp==sp else 1)*P<2.8*T: continue
                    w=level(t,y,c,T)
                    if w and (np.abs(w[0])<.25*T).sum()>0: X.append(w)
                if len(X)==len(W) or (X and len(W)>4): d=np.nanmax([depth(X,T,g)[0] for g in G[::2]]);N.append(d*np.sqrt(len(X)/len(W)))
                if len(N)>=25: break
            O.append((tic,s,kd,t.mean(),len(W),cov/len(W),1e3*v[j],1440*G[j],1e3*(np.median(N) if N else np.nan),1e3*(1.4826*np.median(np.abs(np.array(N)-np.median(N))) if len(N)>5 else np.nan)))
    return O
if __name__=='__main__':
    D=collections.defaultdict(list)
    for tic,s,t,f in pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb')): D[tic].append((s,t,f.astype(float)))
    J=[(k,sorted(v,key=lambda x:x[0])) for k,v in D.items() if k in E and k in cat.index]
    with Pool(4) as p: R=[x for r in p.imap_unordered(one,J,chunksize=16) for x in r]
    d=pd.DataFrame(R,columns='tic sector kind btjd events cover depth_ppt shift_min null_ppt err_ppt'.split());d.insert(0,'row_id',d.tic.map(cat.row_id));d['year']=2018+(d.btjd-1119.5)/365.25
    d.sort_values(['row_id','kind','sector']).round(3).to_csv(os.path.join(H,'switch-sweep-all.csv.gz'),index=False);F=[]
    for (r,k),g in d[(d.cover>.6)&d.err_ppt.notna()].groupby(['row_id','kind']):
        if len(g)<2: continue
        e=np.hypot(g.err_ppt,.06*g.depth_ppt);sn=g.depth_ppt/e;top=g[(g.depth_ppt>.6*g.depth_ppt.max())&(g.depth_ppt-g.null_ppt>5*g.err_ppt)]
        if not len(top): continue
        D0=top.depth_ppt.median();u=(D0-g.depth_ppt)/np.hypot(g.err_ppt,.1*D0);low=g[(g.depth_ppt-g.null_ppt.clip(lower=0)<.4*D0)&(u>6)]
        if len(low): F.append((r,k,cat.eclipse_period_d.get(g.tic.iloc[0]),D0,len(g),len(top),len(low),float(u[low.index].max()),' '.join(f'{int(a)}({y:.1f}):{b:.0f}' for a,y,b in zip(g.sector,g.year,g.depth_ppt))))
    f=pd.DataFrame(F,columns='row_id kind P depth sectors on off z sectors_depth'.split()).sort_values('z',ascending=False);print(d.row_id.nunique(),'rows,',len(d),'row-sectors;',f.row_id.nunique(),'rows flagged');print(f.round(2).to_string(index=False))
