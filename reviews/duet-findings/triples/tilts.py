"""How far the third stars' orbits lean from the eclipsing pairs they circle, and how that grows with the size of the outer orbit.
(1) Gaia DR4's astrometric outer orbits of catalogue rows (last_eclipses.py's table plus dr4-outer-inclinations.csv; stable, significance >= 5; the additions chosen for edge-on orbits, R4139 on, are left out).
The pair is edge-on, so an outer orbit leaning by j has cos i_out = sin(j) sin(psi) with psi, the node, unknown and uniform: one inclination only bounds j from below, but many together give the spread of j.
Each j's density of cos i_out is blurred by the row's own inclination error (at least 1 deg) and by the pair's distance from edge-on, uniform within its eclipse limit pi T14 / P1; the weights of five ranges of j
(folded at 90 deg: a retrograde orbit looks the same) are found by expectation-maximisation, errors from 300 resamplings of the rows.
(2) Triples whose lean is measured by a three-body fit (solved-triples.csv, one row each from this folder's entries).
Run from the repository root:  python3 reviews/duet-findings/triples/tilts.py > reviews/duet-findings/triples/tilts-output.txt   (writes outer-tilts.csv; about 20 s)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import numpy as np,pandas as pd;from scipy.stats import spearmanr,norm
import last_eclipses as L
rng=np.random.default_rng(0);SIG=float(os.environ.get('SIG',5));B=[(0,5),(5,10),(10,20),(20,39),(39,90)];NB=len(B)
def sample():
    t=L.table()[['row_id','P1','P3','e3','i3','si3','aph','T14']];o=pd.read_csv(H+'dr4-outer-inclinations.csv');c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id')
    o=o[~o.row_id.isin(t.row_id)&(o.significance>=SIG)&(o.nss_solution_type!='OrbitalAlternative')&(o.eccentricity<.95)]
    Y=2.8*1.1**.4*(1+o.eccentricity)**.4*(1-o.eccentricity)**-1.2*.7;o=o[o.period/o.eclipse_period_d>Y**1.5/1.1**.5]
    u=pd.DataFrame(dict(row_id=o.row_id,P1=o.eclipse_period_d,P3=o.period,e3=o.eccentricity,i3=o.inclination,si3=o.inclination_error.clip(1,20).fillna(3),T14=c.primary_duration_h.reindex(o.row_id).values))
    a=pd.concat([t,u],ignore_index=True);n=a.row_id.str.extract(r'(\d+)')[0].astype(int);a=a[~(a.row_id.str.startswith('R')&(n>=4139))].reset_index(drop=True)
    a['lean_min']=(90-a.i3).abs();a['b1']=np.degrees(np.arcsin(np.clip(np.pi*pd.to_numeric(a.T14,errors='coerce').fillna(4)/24/a.P1,.01,.3)));return a
def like(a,n=40000):
    """density of the observed inclination (deg) under each range of j, isotropic inside the range"""
    Q=np.zeros((len(a),NB))
    for k,(lo,hi) in enumerate(B):
        c=rng.uniform(np.cos(np.radians(hi)),np.cos(np.radians(lo)),n);s=np.sqrt(1-c*c);psi=rng.uniform(0,2*np.pi,n);u=rng.uniform(-1,1,n)
        for i,x in enumerate(a.itertuples()):
            d=np.radians(x.b1)*u;z=np.degrees(np.arcsin(np.clip(s*np.sin(psi)*np.cos(d)+c*np.sin(d),-1,1)));m=90-x.i3          # outer pole leans by j round a pair pole that itself leans by d toward us
            Q[i,k]=np.mean(norm.pdf(m,z,x.si3))
    return Q
def em(Q,it=400):
    w=np.full(NB,1/NB)
    for _ in range(it): r=Q*w;r/=r.sum(1,keepdims=True);w=r.mean(0)
    return w
def boot(Q,n=300): return np.array([em(Q[rng.integers(0,len(Q),len(Q))],120) for _ in range(n)])
iso=np.array([np.cos(np.radians(l))-np.cos(np.radians(h)) for l,h in B])
if __name__=='__main__':
    a=sample();Q=like(a);print(f'{len(a)} outer orbits of Gaia DR4 (significance >= {SIG:g}), {a.P3.min():.0f} to {a.P3.max():.0f} d');a['a_out']=(2.8*(a.P3/365.25)**2)**(1/3)
    print('\n|90 - i_out|, the least lean, by outer period');E=[0,300,600,1000,1500,2200,1e5]
    for lo,hi in zip(E[:-1],E[1:]): x=a.lean_min[(a.P3>=lo)&(a.P3<hi)];print(f'  {lo:5.0f}-{min(hi,9999):5.0f} d  n {len(x):3d}  median {x.median():5.1f}  75% {x.quantile(.75):5.1f}  over 39 deg {np.mean(x>39):.2f}')
    def perm(q,nm,n=20000):
        r=spearmanr(q,a.lean_min)[0];k=np.argsort(rng.random((n,len(a))),1);ra=pd.Series(q).rank().values;rb=a.lean_min.rank().values;ra=(ra-ra.mean())/ra.std(ddof=0);rb=(rb-rb.mean())/rb.std(ddof=0);s=(ra[None]*rb[k]).mean(1);print(f'  {nm:32s} rank correlation {r:+.2f}, shuffled orders reach it {np.sum(np.abs(s)>=abs(r))} times in {n}')
    print('\nwhat the lean goes with');perm(a.P3,'outer period');perm(a.P3/a.P1,'outer period over inner');perm(a.P1,'inner period');perm(a.e3,'outer eccentricity');perm(a.si3,'inclination error')
    g=a.si3<2;z=a[g];print(f'  inclination error under 2 deg only ({g.sum()} rows): rank correlation with outer period {spearmanr(z.P3,z.lean_min)[0]:+.2f}, p {spearmanr(z.P3,z.lean_min)[1]:.1e}')
    # partial: outer period at fixed ratio and the other way round
    R=lambda v:pd.Series(np.asarray(v)).rank().values;f=lambda x,y:np.polyval(np.polyfit(y,x,1),y)
    for n1,p,n2,q in(('outer period',a.P3,'period ratio',a.P3/a.P1),('period ratio',a.P3/a.P1,'outer period',a.P3),('outer period',a.P3,'inclination error',a.si3)):
        x,y,l=R(p),R(q),R(a.lean_min);print(f'  {n1} with {n2} held: {np.corrcoef(x-f(x,y),l-f(l,y))[0,1]:+.2f}')
    print('\ntrue lean j, share of the triples in each range (deg)');print(' '*28+''.join(f'{l:>6d}-{h:<6d}' for l,h in B)+'   within 20');print(f'{"  orbits thrown at random":28s}'+''.join(f'{v:9.2f}    ' for v in iso)+f'   {iso[:3].sum():.2f}')
    for nm,k in(('all',a.P3>0),('outer period under 500 d',a.P3<500),('500-1200 d',(a.P3>=500)&(a.P3<1200)),('1200-2000 d',(a.P3>=1200)&(a.P3<2000)),('over 2000 d',a.P3>=2000)):
        w=em(Q[k]);b=boot(Q[k]);lo,hi=np.percentile(b,[16,84],0);s=np.percentile(b[:,:3].sum(1),[16,84]);print(f'  {nm:18s} n {k.sum():4d} '+''.join(f'{v:5.2f} ({l:.2f}-{h:.2f})'[:18].rjust(13) if 0 else f' {v:.2f}({l:.2f}-{h:.2f})' for v,l,h in zip(w,lo,hi))+f'   {w[:3].sum():.2f} ({s[0]:.2f}-{s[1]:.2f})')
    a.round(4).to_csv(H+'outer-tilts.csv',index=False,lineterminator='\n')
    if os.path.exists(H+'solved-triples.csv'):
        s=pd.read_csv(H+'solved-triples.csv');print('\ntriples solved by three-body fits');print(s.to_string(index=False))
        m=s[s.lean_deg.notna()];print(f'\n{len(m)} with a measured lean; median {m.lean_deg.median():.1f} deg under 500 d ... ' if 0 else '')
        for lo,hi in((0,300),(300,1e3),(1e3,1e5)): x=m[(m.P_out>=lo)&(m.P_out<hi)];print(f'  outer period {lo:.0f}-{hi:.0f} d: n {len(x)}, median lean {x.lean_deg.median():.1f}, {x.lean_deg.min():.1f}-{x.lean_deg.max():.1f}')
        n=m[m.route=='clock'];r=spearmanr(n.P_out,n.lean_deg);print(f'  found by their clocks or by Gaia, not by a changing depth ({len(n)}): rank correlation of lean and outer period {r[0]:+.2f}, p {r[1]:.4f}');r=spearmanr(m.P_out,m.lean_deg);print(f'  all {len(m)}: {r[0]:+.2f}, p {r[1]:.4f}')
