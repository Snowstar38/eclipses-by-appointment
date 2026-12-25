"""Are close eclipsing pairs younger? The share of catalogue dwarfs (M_G > 2.6, BP-RP 0.65-1.2) that move like the thick disc or halo, by orbital period; below 4 d against 4-40 d, matched in colour and brightness, and by search.
Run from the repository root:  python3 reviews/duet-findings/old-stars/close_pairs.py > reviews/duet-findings/old-stars/close-pairs-output.txt"""
import os,numpy as np,pandas as pd;from scipy.stats import fisher_exact
H=os.path.dirname(os.path.abspath(__file__));q=pd.read_csv(os.path.join(H,'kinematics.csv'));S=pd.read_csv(os.path.join(H,'..','..','..','catalogue','systems-table.csv'),low_memory=False).drop_duplicates('row_id').set_index('row_id');q=q[q.row_id.notna()&(q.radial_velocity_error<15)&(q.M_G>2.6)&q.bp_rp.between(.65,1.2)].copy()
q['cat']=S.method_category.reindex(q.row_id).values;q['orbit']=S.gaia_orbit_type.reindex(q.row_id).notna().values;r=np.random.default_rng(1);w=lambda k,n:f'{k} of {n} ({100*k/n:.1f}%)'
for a,b in((0,2),(2,4),(4,8),(8,16),(16,40),(40,400)):
    x=q[q.P_eclipse.between(a,b)];print(f'P {a}-{b} d: thick disc or halo '+w((x.tdd>2).sum(),len(x)),'; median error of the velocity %.1f km/s'%x.radial_velocity_error.median())
def cmp(x,l,cut=2):
    c,f=x[x.P_eclipse<4],x[x.P_eclipse.between(4,40)];T=[[(c.tdd>cut).sum(),(c.tdd<=cut).sum()],[(f.tdd>cut).sum(),(f.tdd<=cut).sum()]];print(f'{l}: under 4 d {w(T[0][0],len(c))}, 4-40 d {w(T[1][0],len(f))}, Fisher p {fisher_exact(T)[1]:.4f}')
cmp(q,'all, tdd > 2');cmp(q,'all, tdd > 1',1);cmp(q,'all, tdd > 10',10);cmp(q[q.orbit],'with a Gaia orbit in the table');cmp(q[~q.orbit],'without one');cmp(q[q.radial_velocity_error<6],'velocity error under 6 km/s')
q['vb']=q.V;v=4.74047;t=q.copy()
c,f=q[q.P_eclipse<4],q[q.P_eclipse.between(4,40)];X=lambda d:np.column_stack([d.bp_rp/.05,d.M_G/.25,d.phot_g_mean_mag/.4]);n=np.argsort(((X(c)[:,None]-X(f)[None])**2).sum(2),1)[:,:8];o=f.tdd.values[n]>2;s=np.array([o[np.arange(len(c)),r.integers(0,8,len(c))].sum() for _ in range(20000)]);print(f'matched in colour, absolute and apparent brightness: {o.mean()*len(c):.1f} of {len(c)} expected, {(c.tdd>2).sum()} seen, as few in {np.mean(s<=(c.tdd>2).sum()):.4f} of draws')
