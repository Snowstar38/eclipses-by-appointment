"""The tide in the light of Gaia DR4's giants: two humps an orbit in ZTF, with the troughs at Gaia's own conjunctions (the light of wide_giants.py fetch).
A band's points: nightly means; model: a level a season (gaps over 60 d) or, for orbits over 150 d, one level and a slope, with one and two waves an orbit at Gaia's period; eclipses masked for the known ones.
lock  = the double wave's part with troughs at conjunction (mag, >0 is the tide's sense); cross = the part a quarter wave off, which a tide does not make and which gives the noise.
noise = the median size of the double wave at 24 other periods within a factor 1.6."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor
import wide_giants as W
H=W.H
def design(t,ph,slow):
    X=[np.sin(ph),np.cos(ph),np.sin(2*ph),np.cos(2*ph)]
    if slow: X+=[np.ones(len(t)),(t-t.mean())/1000]
    else:
        s=np.r_[0,np.cumsum(np.diff(t)>60)];X+=[s==k for k in range(s[-1]+1)]
    return np.array(X,float).T
def wave(t,m,P,T,clip=True):
    ph=2*np.pi*(t-T)/P;X=design(t,ph,P>150);u=np.ones(len(t),bool)
    for _ in range(4 if clip else 1):
        c=np.linalg.lstsq(X[u],m[u],rcond=None)[0];r=m-X@c;s=1.4826*np.median(np.abs(r[u]));n=np.abs(r)<4*s
        if (n==u).all(): break
        u=n
    C=np.linalg.pinv(X[u].T@X[u])*s*s;return c[:4],np.sqrt(np.diag(C)[:4]),s,u.sum()
def star(a):
    r,q,fit=a;o=[]
    P,T0,e,w=r.period,r.t_periastron+936.875,r.eccentricity if np.isfinite(r.eccentricity) else 0,r.arg_periastron if np.isfinite(r.arg_periastron) else 0
    T=T0+W.phase(e,w,'B')*P;D=0
    if fit is not None: P,T,D=fit
    for b,g in q.groupby('band'):
        if b not in 'gr': continue
        g=g.sort_values('t');g=g.assign(n=np.floor(g.t-.2)).groupby('n').agg(t=('t','mean'),m=('mag','median'))
        t,m=g.t.values.astype(float),g.m.values.astype(float)
        if D: k=np.abs((t-T+P/2)%P-P/2)>.55*D;k&=np.abs((t-T)%P-P/2)>.55*D;t,m=t[k],m[k]
        if len(t)<50: continue
        try:
            c,s,sc,n=wave(t,m,P,T);nz=[np.hypot(*wave(t,m,P*f,T)[0][2:]) for f in np.r_[np.geomspace(1/1.6,1/1.12,12),np.geomspace(1.12,1.6,12)]]
        except Exception: continue
        o.append((r.source_id,b,n,round(sc,4),*(round(x,5) for x in (c[3],s[3],c[2],s[2],-c[1],c[0],np.median(nz)))))
    return o
if __name__=='__main__':
    d=W.table();f=pd.read_csv(H+'wide-giants-found.csv');F={r.source_id:(r.P,r.mid_btjd,r.T14_d) for r in f.itertuples()};K=dict(zip(f.source_id,f.conjunction));O=[];seen=set()
    with ProcessPoolExecutor(4) as ex:
        for s in W.shards()[::-1]:
            z=pd.read_parquet(s);J=[]
            for i,q in z.groupby('source_id' if 'source_id' in z else 'obj'):
                if i in seen or i not in d.index: continue
                seen.add(i);J.append((d.loc[i],q,F.get(i)))
            O+=[y for x in ex.map(star,J,chunksize=20) for y in x];print(s[-14:],len(O),flush=True)
    pd.DataFrame(O,columns='source_id band n scatter lock lock_err cross cross_err once_B once_sin noise'.split()).to_csv(H+'tides.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0))
