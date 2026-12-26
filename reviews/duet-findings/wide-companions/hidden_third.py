"""Do pairs with a close third body (Gaia DR3-to-DR4 proper-motion walk, DR4 acceleration, or a DR4 outer orbit) carry a wide
companion more often than pairs without one?  Run after search.py, from the repository root.  Writes nothing; prints the table."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rates import *
from scipy.stats import fisher_exact
D='reviews/duet-findings/'
t,p,c=load(); t=t[t.skip==0]; t['crowd']=t.crowd.fillna(0)
w=pd.read_csv(D+'gaia-geometry/pm-walk-corrected.csv').drop_duplicates('gaia_dr3_source_id').set_index('gaia_dr3_source_id')
bad=set(pd.read_csv(D+'gaia-geometry/pm-walk-candidates-revised.csv').query('renamed or seapipe or same_star').row_id)
o=pd.read_csv('reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv'); o=o[o.period>10*o.eclipse_period_d]
outer=set(o.row_id)|set(pd.read_csv(D+'triples/dr4-additions-outer-orbits.csv').row_id)|set(pd.read_csv(D+'triples/dr4-outer-inclinations.csv').query('period>10*eclipse_period_d').row_id)
r=t[(t.kind=='row')&(t.parallax>1)&(t.crowd<=3)&t.sid.isin(w.index)&~t.row.isin(bad)].copy()
r['loud']=(r.sid.map(w.chi2_corrected)>=23)|(r.sid.map(w.has_dr4_acceleration_solution).fillna(0)>0)|r.row.isin(outer)
q=p[(p.kind=='row')&(p.sep>4)&(p.s_au>1000)&(p.s_au<3e4)]; r['wide']=r.row.isin(q.row)
print('rows',len(r),'with a close third body',r.loud.sum(),'with a wide companion',r.wide.sum())
for d,lab in [(1,'to 1 kpc'),(2,'to 500 pc')]:
    print(lab)
    for a,b in [(0,3),(3,8),(8,5000),(0,5000)]:
        x=r[(r.P>=a)&(r.P<b)&(r.parallax>d)]; A=x[x.loud];B=x[~x.loud]; f=fisher_exact([[A.wide.sum(),(~A.wide).sum()],[B.wide.sum(),(~B.wide).sum()]])
        print(f'  {a}-{b} d: third body {A.wide.sum()}/{len(A)} = {A.wide.mean():.1%}; none seen {B.wide.sum()}/{len(B)} = {B.wide.mean():.1%}; odds {f[0]:.2f}, p {f[1]:.3f}')
x=r[r.loud&r.wide].merge(q[['row','sid2','sep','s_au','MG2','bp_rp2','phot_g_mean_mag2','ruwe2','wd']],on='row')
print('at least quadruple: pair + close third body + wide companion:',x.row.nunique()); print(x[['row','P','parallax','sep','s_au','MG2','bp_rp2','ruwe2','wd']].round(2).to_string(index=False))
# the companions themselves: binaries?
z=p[(p.sep>4)&(p.s_au>1000)&(p.s_au<3e4)&(p.parallax>2)&(p.crowd<=3)&(p.phot_g_mean_mag2<17)]
for k,g in z.groupby('kind'): g=g.drop_duplicates(['sid','sid2']); print(k,'companions G<17:',len(g),'RUWE>1.4',(g.ruwe2>1.4).mean().round(3),'NSS',(g.non_single_star2>0).mean().round(3))
for a,b in [(0,3),(3,8),(8,5000)]:
    g=z[(z.kind=='row')&(z.P>=a)&(z.P<b)]; print(f'  rows P {a}-{b}: {len(g)}, RUWE>1.4 {(g.ruwe2>1.4).mean():.2f}, NSS {(g.non_single_star2>0).sum()}')
s=set(c.gaia_dr3_source_id); m=p[(p.kind=='row')&p.sid2.isin(s)]; print('two catalogue rows moving together:'); print(m[['row','sid','sid2','sep','s_au','crowd','dpm','spm']].assign(row2=m.sid2.map(c.reset_index().set_index('gaia_dr3_source_id').row_id)).round(2).to_string(index=False))
