"""Check IDs, projection, signs, invariance, timing conversion and quoted results."""
from pathlib import Path
import re
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent


def read(name):
    return pd.read_csv(root/(name+'.csv'))


v, g, o, r, c, h = map(read,['visits','photometry','orbits','results','delays','checks'])
assert len(v)==663 and len(g)==726 and len(o)==8 and o.main.sum()==2
assert not v.duplicated(['source_id','transit_id']).any()
assert not v.blended.any() and not v.multipeak.any()
d = v.merge(g,on=['source_id','transit_id'],validate='one_to_one')
assert len(d)==len(v) and (d.g_flux_x==d.g_flux_y).all()
assert abs(d.day+2739.375-d.g_obs_time_x).max()*86400 < 2.64
assert (r.k_fit>0).all() and (r.drop_min>0).all() and (r.cv_null>r.cv_fixed).all()
assert (h.within_run>0).all() and (h.gate_aug>0).all()
six = r.loc[r.tic.isin(o.tic[~o.main])]
assert six.visits.sum()==511 and (six.gain>0).all()
np.testing.assert_allclose(six.gain.sum(),1.65897,atol=.00001)
assert (c.cv_vim<c.cv_null).all()
assert set(c.tic[c.cv_free>c.cv_null])==set(o.tic[o.main])
for a in o.itertuples():
    s = v[v.source_id==a.source_id]
    res = r[r.tic==a.tic].iloc[0]
    y = s.al.to_numpy()
    f = s.g_flux.to_numpy()
    # Independent sky-plane rotation using Thiele-Innes constants.
    w,i,n = np.deg2rad([a.arg_periastron,a.inclination,a.pos_ascending_node])
    C,S = np.cos,np.sin
    A,B = C(w)*C(n)-S(w)*S(n)*C(i), C(w)*S(n)+S(w)*C(n)*C(i)
    F,G = -S(w)*C(n)-C(w)*S(n)*C(i), -S(w)*S(n)+C(w)*C(n)*C(i)
    t = s.day.to_numpy()
    e = a.eccentricity
    M = 2*np.pi*(t-a.t_periastron)/a.period
    E = M.copy()
    for _ in range(70):
        E = M+e*S(E)
    X,Y = C(E)-e,np.sqrt(1-e*e)*S(E)
    theta = np.deg2rad(s.angle.to_numpy())
    q = C(theta)*(A*X+F*Y)+S(theta)*(B*X+G*Y)
    U = np.column_stack([C(theta),S(theta),C(theta)*t,S(theta)*t,s.parallax_factor_al,q])
    P = np.eye(len(s))-U@np.linalg.pinv(U)
    z = P@(q*(np.quantile(f,.9)/f-1))
    np.testing.assert_allclose(z@(P@y)/(z@z),res.k_fit,atol=1e-8)
    np.testing.assert_allclose(np.mean((P@y-z*res.k_pred)**2),res.rms_fixed**2,atol=1e-10)
    # Fit q and q/F directly. The first coefficient must be -a_B.
    eq = np.column_stack([U,q*np.median(f)/f])
    coeff = np.linalg.lstsq(eq,y,rcond=None)[0]
    clock = c.loc[c.tic==a.tic].iloc[0]
    np.testing.assert_allclose(-coeff[-2]*499.004783836*S(i)/a.parallax,
                               clock.vim*clock.seconds,atol=1e-5)
    if a.tic==47935311:
        assert clock.blocks_won==6
        assert [round(clock.seconds*x) for x in [clock.vim,clock.g6,clock.tess2]]==[452,450,458]
for note in root.rglob('*.md'):
    for link in re.findall(r'\]\(([^)]+)\)',note.read_text(encoding='utf-8')):
        if not link.startswith(('http:', 'https:', '#')):
            assert (note.parent/link).exists(),link
print('Verified 663 position matches, eight projections and timing scales, block comparisons and local links.')
