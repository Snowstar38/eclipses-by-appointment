"""Shared by others.py, rows.py, first.py and forecast.py: which sectors saw a star, QLP light (sectors to 98), light from the full-frame cubes (99 on), lone dips, and where on the pixels the light goes missing.
sectors.json: first and last day of every sector on MAST's public bucket (BTJD).  orbits.csv.gz: Gaia DR4's elements and conjunctions for the 12,214 near-edge-on orbits (errata's join; conj_a: the partner in front, conj_b: behind).  Caches in ~/.cache/duet-unseen and ~/.cache/duet-psf."""
import os,sys,json,pickle,time;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';F=H+'../../';W=os.path.expanduser('~/.cache/duet-unseen/');os.makedirs(W,exist_ok=True);sys.path[:0]=[H,F+'edge-on',F+'triples/compact']
import numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor,as_completed
S={s:(a,b) for s,a,b in json.load(open(H+'sectors.json'))};NEW=99
def orbits(): return pd.read_csv(H+'orbits.csv.gz',dtype={'source_id':str})
def looks(tic,ra,dec):
    from tess_stars2px import tess_stars2px_function_entry as tp
    r=tp(np.array(tic),np.array(ra),np.array(dec));return np.array(r[0]),np.array(r[3])
def qlp(q,name):
    """{tic: {sector: (time, light)}} of QLP's half hours, kept in the cache; the times are QLP's own, minutes wrong in sectors 14, 15, 80 and 85: ../../triples/pull/clock_faults.py mends times read from them"""
    import fetch as Q
    if not os.path.exists(W+name):
        with ProcessPoolExecutor(4) as p:
            L=sorted({y for x in p.map(Q.PP,[q.iloc[i::8] for i in range(8) if len(q.iloc[i::8])]) for y in x});R=[r for x in p.map(Q.job,[L[i:i+100] for i in range(0,len(L),100)]) for r in x]
        pickle.dump(R,open(W+name,'wb'))
    D={}
    for r in pickle.load(open(W+name,'rb')):
        if len(r)==4: D.setdefault(r[0],{})[r[1]]=(r[2],r[3][0].astype(float))
    return D
def _cube(a):
    import psf
    for _ in range(2):
        try: return a[:2],psf.star(str(a[0]),a[1],a[2],a[3],30)
        except Exception as e: r=repr(e)[:200]
    return a[:2],r
def cubes(J,name):
    """{(tic, sector): (time, light)} from the full-frame cubes; J: (tic, sector, ra, dec)"""
    if not os.path.exists(W+name):
        R={}
        with ProcessPoolExecutor(12) as p:
            for f in as_completed([p.submit(_cube,j) for j in J]): k,r=f.result();R[k]=r
        pickle.dump(R,open(W+name,'wb'))
    return {k:v for k,v in pickle.load(open(W+name,'rb')).items() if not isinstance(v,str)}
def clean(T,y,hrs):
    o=np.isfinite(y)&(y>0)&np.isfinite(T);T,y=T[o],y[o];w=max(1.5,3*hrs/24);f=np.full(len(T),np.nan)
    for g in np.split(np.arange(len(T)),np.flatnonzero(np.diff(T)>.3)+1):
        if len(g)>11:
            t,v=T[g],y[g]
            for i in range(len(g)): f[g[i]]=v[i]/np.percentile(v[abs(t-t[i])<w/2],70)
    return T,f
def dips(T,f,hrs):
    """(time, depth, depth over the point scatter) of up to six lone dips"""
    n=max(1.48*np.nanmedian(abs(np.diff(f)))/1.41,2e-4);h=max(hrs/24*.35,.05);O=[]
    if len(T)<50: return O
    G=np.arange(T.min(),T.max(),h/2);d=np.zeros(len(G));md=np.nanmedian
    for i,c in enumerate(G):
        k=abs(T-c)<h/2;l=(T<c-1.6*h)&(T>c-5*h);r=(T>c+1.6*h)&(T<c+5*h)
        if np.isfinite(f[k]).sum()<2: continue
        b=[md(f[q]) for q in(l,r) if np.isfinite(f[q]).sum()>=4]
        if b: d[i]=(min(b)-md(f[k])) if len(b)==2 else .8*(b[0]-md(f[k]))
    while d.max()>max(3*n,.0015) and len(O)<6: i=d.argmax();O.append((G[i],d[i],d[i]/n));d[abs(G-G[i])<max(hrs/24*1.6,.4)]=0
    return O
def place(tic,s,x,hrs):
    """pixels between the star and the middle of the light that goes missing at x"""
    z=np.load(os.path.expanduser(f'~/.cache/duet-psf/{tic}_{s}.npz'));c=z['c'].astype(float);T=z['t'];q=((z['q'].astype(int)&~4096)==0)&np.isfinite(c).all((0,1));i=q&(abs(T-x)<max(hrs/24*.2,.06));h=max(hrs,6)/24;o=q&(abs(T-x)>h)&(abs(T-x)<2.2*h)
    if i.sum()<2 or o.sum()<3: return np.nan
    D=np.median(c[:,:,o],2)-np.median(c[:,:,i],2);Y,X=np.mgrid[:D.shape[0],:D.shape[1]];M=(abs(X-z['x'])<2.6)&(abs(Y-z['y'])<2.6);D=D-np.median(D[~M]);P=np.where(M,np.clip(D,0,None),0);P=np.where(P>.15*P.max(),P,0);return np.hypot((P*X).sum()/P.sum()-z['x'],(P*Y).sum()/P.sum()-z['y'])
def width(sig): return np.maximum(.01,.5/sig)        # error of a conjunction, in turns, from the orbit's significance (set on the stars that repeat)
