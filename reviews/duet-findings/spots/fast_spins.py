"""Stars that spin much faster than they are circled (period under 0.75 of the orbit's, orbits over 6 d; half the orbit's excluded): do they still turn the same way?  Every primary eclipse of all of them together, eclipses up to half a turn long
allowed; error by resampling stars; the control windows beside it.  Then R803 alone, eclipse by eclipse.
Run from the repository root:  python3 reviews/duet-findings/spots/fast_spins.py > reviews/duet-findings/spots/fast-spins-output.txt   (20 s)"""
from spin import *
o=table().set_index('row_id');r=pd.read_csv(H+'rotation.csv').set_index('row_id');d=pd.read_csv(os.path.expanduser('~/.cache/duet-spots/events.csv.gz')).merge(pd.read_csv(os.path.expanduser('~/.cache/duet-spots/slopes.csv.gz')),on=['row_id','kind','n'],how='left',suffixes=('','_h'))
for c in('P','W'): d[c]=o[c].reindex(d.row_id).values
d['Pr']=r.Prot.reindex(d.row_id).values;d['Q']=r.quality.reindex(d.row_id).values;d['x']=d.Pr/d.P;rng=np.random.default_rng(4)
def pool(q,n):
    q=q[(q.quality>.6)&(q.lean.abs()<3)&(q.lean_e<1)&(q.W<.5*q.Prot)]
    for k,m in((0,'primary eclipses'),(2,'control windows')):
        z=q[q.kind==k];G=[(((v.s*v.lean)/np.hypot(v.lean_e,.05)**2).sum(),(v.s**2/np.hypot(v.lean_e,.05)**2).sum()) for _,v in z.groupby('row_id')];G=np.array(G);cap=np.percentile(G[:,1],90);G*=np.minimum(1,cap/G[:,1])[:,None]          # no star counts more than the tenth heaviest per cent
        f=lambda g:g[:,0].sum()/g[:,1].sum();B=np.std([f(G[rng.integers(0,len(G),len(G))]) for _ in range(2000)]);print(f'  {n}, {m}: {len(z)} of {len(G)} stars, lean/slope {f(G):+.2f} +- {B:.2f}')
a=d[(d.Q>.6)&(d.Pr<12)];print('stars turning');pool(a[(a.x<.75)&(a.P>6)&((a.x-.5).abs()>.04)],'much faster than the orbit');pool(a[(a.x<.92)&(a.x>.75)&(a.P>3)],'a little faster');pool(a[(a.x-1).abs()<.05],'in step');pool(a[(a.x>1.08)&(a.x<1.7)],'slower')
for i in('R803',):
    q=d[(d.row_id==i)&(d.kind==0)].copy();q['s']=q.wave*r.Prot[i]/2/np.pi;q['se']=q.wave_e*r.Prot[i]/2/np.pi;f=fit(q);x=pd.read_csv(H+'../../../catalogue/systems-table.csv',low_memory=False).set_index('row_id').loc[i]
    print(f'\n{i} TIC {int(x.tic)}: orbit {o.P[i]:.3f} d, spin {r.Prot[i]:.2f} d, eclipse {o.W[i]*24:.1f} h, G {x.gaia_g_mag}, {x.gaia_orbit_type} e {x.gaia_eccentricity} K1 {x.gaia_K1_kms}; ratio {f["ratio"]:+.2f} +- {f["err"]:.2f}, chi2 {f["chi2"]:.2f}');print(q[['sector','t','D','shift','shift_e','lean','lean_e','s','se']].round(4).to_string(index=False))
