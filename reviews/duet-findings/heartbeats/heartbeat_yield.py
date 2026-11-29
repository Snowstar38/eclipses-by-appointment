"""How many main-search targets should show a tidal (heartbeat) light curve, and how large?

Hosts come from the yield model (yield/fresh_band_yield.py stars(): radius from parallax, G and BP-RP,
no extinction; mass from luminosity; giants 1.4 Msun). Every Gaia orbit of the 6,357 main-search rows
(reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv) is given isotropic
inclinations (50 stratified cos i). At each i the companion mass follows from the mass function
(SB2: from K1/K2 instead), and both stars carry an equilibrium tide in the Kumar et al. (1995) /
Thompson et al. (2012) form used by the release's own heartbeat fits,
    dF/F = S [1 - 3 sin^2 i sin^2(nu + omega)] / (r/a)^3,  S = alpha q (R/a)^3 / 1.5,
alpha = 1.06 (Morris 1985, u 0.30, tau 0.25), weighted by light (companion on the main sequence,
L ~ M^4). The peak-to-peak over the orbit is the signal. Orbits whose host overfills its Roche lobe
at periastron (Eggleton) are not binaries (yield/significance_channels.py) and are left out, and so are
SB2 solutions with e >= 0.6, which fail where eclipses test them (gaia-errors/sb2_high_e.py).
Run from the repository root: python3 reviews/duet-findings/heartbeats/heartbeat_yield.py
Needs numpy, pandas, SciPy. Writes heartbeat-yield.csv and heartbeat-yield-output.txt here.
"""
import importlib.util, os, sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('fby', os.path.join(HERE, '..', 'yield', 'fresh_band_yield.py'))
fby = importlib.util.module_from_spec(spec); spec.loader.exec_module(fby)
ROWS = 'reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'
ALPHA = 0.15*(15 + 0.30)*(1 + 0.25)/(3 - 0.30)
NI, NPH = 50, 400
COSI = (np.arange(NI) + 0.5)/NI
KNOWN = {'51223058': 'HD 193389', '147413927': 'TYC 8203-301-1', '405590521': 'BD+59 2405'}  # Table 3, appointments search
GF = 1.0361e-7  # Msun / ((km/s)^3 day)

def eggleton(q):  # Roche-lobe radius / separation for the star of mass ratio q = M_star / M_other
    return 0.49*q**(2/3)/(0.6*q**(2/3) + np.log(1 + q**(1/3)))

def nu_grid(e):
    M = np.linspace(0, 2*np.pi, NPH, endpoint=False); E = M.copy()
    for _ in range(60): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))

def timing(e, w_deg, P):
    """Width (d) over which the tidal factor 1/(r/a)^3 exceeds half its periastron excess, and the time (d) from
    periastron to conjunction A (nu + omega = 90 deg) and B (270 deg)."""
    nu = nu_grid(e); M = np.linspace(0, 2*np.pi, NPH, endpoint=False)
    f = ((1 + e*np.cos(nu))/(1 - e*e))**3; hi = f > f.min() + 0.5*(f.max() - f.min())
    width = hi.mean()*P
    out = []
    for c in (90., 270.):
        n = np.radians(c - w_deg); E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(n/2))
        ph = ((E - e*np.sin(E))/(2*np.pi)) % 1
        out.append(min(ph, 1 - ph)*P)
    return width, out

def ptp(r, K2):
    e = min(r['e'], 0.95); w = np.radians(r['omega']); P = r['P']; M1 = r['M1']; R1 = r['R1']
    nu = nu_grid(e); rr = (1 - e*e)/(1 + e*np.cos(nu))
    sini = np.sqrt(1 - COSI**2)
    if np.isfinite(K2) and K2 > 0:
        M2 = np.full(NI, M1*r['K1']/K2)
    else:
        f = GF*(1 - e*e)**1.5*r['K1']**3*P
        M2 = np.full(NI, 0.1)
        for _ in range(100): M2 = (f*(M1 + M2)**2/sini**3)**(1/3)
    M2 = np.minimum(M2, 20.)
    R2 = np.where(M2 < 1.2, M2**0.8, 1.11*M2**0.57)
    a = 215.032*((M1 + M2)*(P/365.25)**2)**(1/3)
    L1 = (R1**2)*(r['teff']/5772.)**4; L2 = np.minimum(M2, 20.)**4
    w1 = L1/(L1 + L2); w2 = 1 - w1
    S = w1*ALPHA*(M2/M1)*(R1/a)**3/1.5 + w2*ALPHA*(M1/M2)*(R2/a)**3/1.5
    shape = (1 - 3*sini[:, None]**2*np.sin(nu[None, :] + w)**2)/rr[None, :]**3
    sig = S[:, None]*shape
    over = R1 > eggleton(M1/M2)*a*(1 - e)          # host bigger than its periastron Roche lobe
    return 1e3*(sig.max(1) - sig.min(1)), over

def main():
    out = open(os.path.join(HERE, 'heartbeat-yield-output.txt'), 'w')
    say = lambda *a: (print(*a), print(*a, file=out))
    m = pd.read_csv(ROWS, dtype={'tic': str, 'source_id': str, 'veb': str})
    pops = {r.tic: r._asdict() for r in m.itertuples(index=False)}
    rows = fby.stars(pops, {t: 1.0 for t in pops})
    K2 = dict(zip(m.tic, m.semi_amplitude_secondary))
    res = []
    for r in rows:
        r['K1'] = float(pops[r['tic']]['semi_amplitude_primary'])
        amp, over = ptp(r, float(K2.get(r['tic'], np.nan)))
        ok = ~over
        width, dts = timing(min(r['e'], 0.95), r['omega'], r['P'])
        res.append(dict(tic=r['tic'], band=pops[r['tic']]['band'], Tmag=pops[r['tic']]['Tmag'], sol=pops[r['tic']]['nss_solution_type'],
                        P=r['P'], e=r['e'], R1=round(r['R1'], 3), M1=round(r['M1'], 3), giant=r['giant'],
                        width_d=round(width, 3), peri_to_conj_d=round(min(dts), 3), significance=float(pops[r['tic']]['significance']),
                        overfill_frac=round(float(over.mean()), 3),
                        amp_med_ppt=round(float(np.median(amp[ok])), 4) if ok.any() else np.nan,
                        p_gt1=round(float((amp > 1)[ok].sum()/NI), 3), p_gt2=round(float((amp > 2)[ok].sum()/NI), 3),
                        p_gt5=round(float((amp > 5)[ok].sum()/NI), 3), veb=pops[r['tic']]['veb'], known=KNOWN.get(r['tic'], '')))
    d = pd.DataFrame(res)
    d.to_csv(os.path.join(HERE, 'heartbeat-yield.csv'), index=False)
    say(f'{len(d)} of {len(m)} main-search rows modelled (parallax > 0.2 mas, finite photometry)')
    imp = d.overfill_frac > 0.5
    hie = (d.sol == 'SB2') & (d.e >= 0.6)
    say(f'{int(imp.sum())} orbits overfill the host\'s Roche lobe at periastron for most inclinations and {int((hie & ~imp).sum())} more are SB2 '
        f'solutions with e >= 0.6; both are left out of the sums (the SB2s would add {d[hie & ~imp].p_gt2.sum():.1f} above 2 ppt)')
    imp = imp | hie
    g = d[~imp]
    for lab, sub in (('all', g), ('e >= 0.2', g[g.e >= 0.2]), ('e < 0.2', g[g.e < 0.2])):
        say(f'{lab:9s} ({len(sub)} targets): expected with peak-to-peak > 1 ppt {sub.p_gt1.sum():6.1f}, > 2 ppt {sub.p_gt2.sum():6.1f}, > 5 ppt {sub.p_gt5.sum():6.1f}')
    for b, sub in g.groupby('band'):
        e2 = sub[sub.e >= 0.2]
        say(f'  {b:9s} e >= 0.2: > 1 ppt {e2.p_gt1.sum():5.1f}, > 2 ppt {e2.p_gt2.sum():5.1f}; e < 0.2 (mostly ellipsoidal): > 2 ppt {sub[sub.e < 0.2].p_gt2.sum():5.1f}')
    e2 = g[g.e >= 0.2]
    say('eccentric (e >= 0.2) targets by host and orbit significance (expected numbers with peak-to-peak above 1, 2, 5 ppt; '
        'and above 2 ppt with a periastron signal narrower than 1 d):')
    for lab, sel in (('dwarfs, significance >= 20', ~e2.giant & (e2.significance >= 20)), ('dwarfs, significance < 20', ~e2.giant & (e2.significance < 20)),
                     ('giants, significance >= 20', e2.giant & (e2.significance >= 20)), ('giants, significance < 20', e2.giant & (e2.significance < 20))):
        x = e2[sel]
        say(f'  {lab:28s} {len(x):5d}: {x.p_gt1.sum():6.1f} {x.p_gt2.sum():6.1f} {x.p_gt5.sum():5.1f}; narrow {x[x.width_d < 1].p_gt2.sum():5.1f}')
    say('known appointment-search heartbeats (Table 3):')
    gs = g.sort_values('p_gt2', ascending=False).reset_index(drop=True)
    for t, n in KNOWN.items():
        x = d[d.tic == t]
        if len(x):
            x = x.iloc[0]; rank = int((g.p_gt2 > x.p_gt2).sum()) + 1
            say(f'  {n} (TIC {t}): P {x.P:.3f} e {x.e:.3f} R1 {x.R1:.2f} M1 {x.M1:.2f}; median peak-to-peak {x.amp_med_ppt:.2f} ppt, '
                f'P(>2 ppt) {x.p_gt2:.2f}; rank {rank} of {len(g)} by P(>2 ppt); width {x.width_d:.2f} d, periastron {x.peri_to_conj_d:.2f} d '
                f'from a conjunction')
    pct = [float((g.p_gt2 > d[d.tic == t].p_gt2.iloc[0]).mean()) for t in KNOWN]
    q = max(pct); say(f'all three lie in the top {100*q:.1f}% by P(> 2 ppt); chance that three random targets do: {q**3:.1e}')
    acc = set(pd.read_csv('accepted-systems.csv', dtype=str).tic)
    c = g[(g.e >= 0.2) & ~g.giant & (g.significance >= 20) & (g.p_gt2 > 0.5)].copy()
    c['accepted_eclipser'] = c.tic.isin(acc)
    c = c.sort_values('amp_med_ppt', ascending=False)
    c.to_csv(os.path.join(HERE, 'heartbeat-candidates.csv'), index=False)
    say(f'{len(c)} dwarf-host candidates (e >= 0.2, significance >= 20, P(> 2 ppt) > 0.5; {int(c.accepted_eclipser.sum())} are accepted eclipsers) '
        f'in heartbeat-candidates.csv:')
    say(c[['tic', 'band', 'Tmag', 'sol', 'P', 'e', 'R1', 'M1', 'width_d', 'peri_to_conj_d', 'amp_med_ppt', 'p_gt2', 'accepted_eclipser', 'known']].to_string(index=False))

if __name__ == '__main__':
    main()
