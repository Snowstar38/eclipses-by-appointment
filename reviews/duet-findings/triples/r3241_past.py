"""R3241 (TIC 198181362): the flat 237-d solution run back to 1998: when the pair last eclipsed, and how deeply.

The fits with Gaia DR4's astrometric terms (r3241-dr4orbit-fits-dr4-flat.json, best) and with DR4's epoch velocities
(r3241-joint.json) are integrated backwards with the three-body model of r3241_nbody.py; at every primary from 1998.0
to 2026.0 the pair's |cos i|, its time against the 2021-25 line and the model depths (r3241_model.py's eclipse shape,
third light 0, the 2021 epoch's e cos w and e sin w) are recorded, and summarised by year (r3241-past.csv per cycle).
The light curves cannot tell third light 0 from 0.30 (r3241_thirdlight.py), and the depths here are for 0; with 0.30
every depth is 0.7 times as deep and |cos i| about 0.006 lower.
--from YEAR starts there instead (five-year bins before 1990; writes r3241-past-YEAR.csv).
Run from the repository root:  python3 reviews/duet-findings/triples/r3241_past.py > reviews/duet-findings/triples/r3241-past-output.txt
  python3 reviews/duet-findings/triples/r3241_past.py --from 1890 > reviews/duet-findings/triples/r3241-past-1890-output.txt
Needs numpy, scipy, pandas, rebound, astropy."""
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FROM = float(sys.argv[sys.argv.index('--from') + 1]) if '--from' in sys.argv else 1998.0
sys.argv = [sys.argv[0]]
import r3241_dr4orbit as D
import r3241_model as M
N = D.N


def run(x, y0=1998.0, y1=2026.0):
    t = D.thirdlight_epochs(); r1, r2, J, L3 = (float(t[k].iloc[0]) for k in ('r1', 'r2', 'J', 'L3'))
    a, b = float(t.ecosw.iloc[0]), float(t.esinw.iloc[0])
    n0, n1 = (int(round(((y - 2014.94)*365.25 - N.T00)/N.P0)) for y in (y0, y1))
    keep = (N.TOB, N.KIND, N.ERR, N.EPT)
    tp = N.T00 + np.arange(n0, n1 + 1)*N.P0
    N.TOB, N.KIND, N.ERR, N.EPT = tp, np.array(['P']*len(tp)), np.ones(len(tp)), tp
    try: mt, mc, _ = N.model(x)
    finally: N.TOB, N.KIND, N.ERR, N.EPT = keep
    rows = []
    for n, m, p, c in zip(range(n0, n1 + 1), mt, tp, mc):
        pri = 1e3*(1 - M.flux(np.array([0.0]), 'P', abs(c), a, b, r1, r2, J, L3, 1e-6)[0])
        sec = 1e3*(1 - M.flux(np.array([0.0]), 'S', abs(c), a, b, r1, r2, J, L3, 1e-6)[0])
        rows.append(dict(cycle=int(n), btjd=round(float(m), 4), year=round(2014.94 + float(m)/365.25, 3),
                         o_minus_c_min=round(float((m - p)*1440), 1), cos_i=round(abs(float(c)), 4),
                         primary_ppt=round(float(pri), 1), secondary_ppt=round(float(sec), 1)))
    return pd.DataFrame(rows)


def run_long(x, y0):
    """Primaries back from 2000 to y0, each found from the previous one (the line drifts by days over a century)."""
    import math
    t = D.thirdlight_epochs(); r1, r2, J, L3 = (float(t[k].iloc[0]) for k in ('r1', 'r2', 'J', 'L3'))
    a, b = float(t.ecosw.iloc[0]), float(t.esinw.iloc[0])
    d0 = run(x, 2000.0, 2001.0)
    sim = N.build(x); sim.dt = -0.01
    tg = float(d0.btjd.iloc[0]); Pl = N.P0; rows = []; last = None
    while 2014.94 + tg/365.25 > y0:
        for _ in range(8):
            sim.integrate(tg, exact_finish_time=1); xx, vx, z = N.rel(sim)
            if z < 0: tg += Pl/2; continue
            st = xx/vx; tg -= st
            if abs(st) < 1e-6: break
        sim.integrate(tg, exact_finish_time=1)
        tm = tg - N.zcom(sim)/N.C; c = N.cosi(sim)
        n = int(round((tm - N.T00)/N.P0)); p = N.T00 + n*N.P0
        pri = 1e3*(1 - M.flux(np.array([0.0]), 'P', abs(c), a, b, r1, r2, J, L3, 1e-6)[0])
        sec = 1e3*(1 - M.flux(np.array([0.0]), 'S', abs(c), a, b, r1, r2, J, L3, 1e-6)[0])
        rows.append(dict(btjd=round(tm, 4), year=round(2014.94 + tm/365.25, 3), o_minus_c_min=round((tm - p)*1440, 1),
                         cos_i=round(abs(c), 4), primary_ppt=round(float(pri), 1), secondary_ppt=round(float(sec), 1)))
        if last is not None: Pl = last - tg
        last = tg; tg = tg - Pl
    return pd.DataFrame(rows[::-1])


def main():
    D.setup()
    sols = [('DR4 astrometric terms', json.load(open(os.path.join(HERE, 'r3241-dr4orbit-fits-dr4-flat.json')))[0]['x'])]
    nx = len(sols[0][1])
    jj = json.load(open(os.path.join(HERE, 'r3241-joint.json')))
    sols.append(('DR4 terms + epoch velocities', jj[0]['x'][:nx]))
    print(f'R3241 run back to {FROM:.0f}' + (' (five-year bins)' if FROM < 1990 else '') + f' (pair line P {N.P0} d, T0 {N.T00}); depths for third light 0')
    outs = []
    for name, x in sols:
        d = run(x, FROM) if FROM >= 1990 else run_long(x, FROM); d['solution'] = name; outs.append(d)
        d['yr'] = np.floor(d.year).astype(int) if FROM >= 1990 else (np.floor(d.year/5)*5).astype(int)
        print(f'\n{name}:')
        print('  year   |cos i|          primary ppt (max)   secondary ppt   O - C (min, mean and range)')
        for y, g in d.groupby('yr'):
            print(f'  {y}   {g.cos_i.iloc[0]:.4f}-{g.cos_i.iloc[-1]:.4f}    {g.primary_ppt.mean():6.1f} ({g.primary_ppt.max():5.1f})      {g.secondary_ppt.mean():6.1f}'
                  f'       {g.o_minus_c_min.mean():+7.0f} ({g.o_minus_c_min.min():+.0f} to {g.o_minus_c_min.max():+.0f})')
        j = int(np.argmax(d.cos_i.values))
        on = d[d.primary_ppt > 1.0]
        last = on[on.year < d.year.iloc[j]].year.max() if (on.year < d.year.iloc[j]).any() else np.nan
        first = on[on.year > d.year.iloc[j]].year.min()
        print(f'  |cos i| peaks at {d.cos_i.iloc[j]:.4f} in {d.year.iloc[j]:.2f}; primaries above 1 ppt end {last:.2f} and return {first:.2f}')
    pd.concat(outs).drop(columns='yr').to_csv(os.path.join(HERE, 'r3241-past.csv' if FROM >= 1990 else f'r3241-past-{FROM:.0f}.csv'), index=False)


if __name__ == '__main__':
    main()
