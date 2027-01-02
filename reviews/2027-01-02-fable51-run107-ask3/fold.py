"""Fold Gaia DR4 epoch photometry of two stars on their TESS eclipse ephemeris and on Gaia's
orbit, and list the transits that fall inside a predicted eclipse.

    python fold.py

Reads epochphot.parquet (cdnpull.py output, one row per transit with G, BP and RP). Times are
Gaia TCB days since J2010.0; BTJD = t + 2455197.5 - 2457000. For each star and each ephemeris
(TESS eclipse mid and period; Gaia conjunction from t_periastron, omega, e, P) it prints the
phase of every transit within +-2 eclipse half-widths of a predicted eclipse, its G, BP and RP
offsets from the out-of-eclipse medians in ppt, and the flag words, then the out-of-eclipse
scatter (MAD in ppt) of each band. It lists the transits dimmed in all three bands, since an
artefact dims G alone. A scan slides a box of the eclipse width through the fold and reports
the deepest box and its significance against the out-of-eclipse points, blind to the
predicted time, with the transits inside it. Plots fold_<label>.png.
"""
import math
import numpy as np
import pyarrow.parquet as pq
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

T0_OFF = 2455197.5 - 2457000.0          # Gaia time origin J2010.0 in BTJD
J2017_5 = 936.875                       # t_periastron is days from J2017.5; BTJD of J2017.5

STARS = {
    'a': dict(sid=5309156688340409984, name='5309156688340409984',
              tess=dict(P=180.05619, Perr=0.01025, mid=3039.959, hours=43.3, depth=7.4,
                        other_turn=0.938, other_ppt=7.3),
              gaia=dict(P=180.0602006, Perr=0.0687, e=0.00623, omega=161.915, Tp=57.0348, Tperr=34.84)),
    'b': dict(sid=5345909268932688256, name='5345909268932688256',
              tess=dict(P=87.65623, Perr=0.00057, mid=4094.19, hours=49.6, depth=89.4,
                        other_turn=0.5, other_ppt=29.0),
              gaia=dict(P=87.4477206, Perr=0.0626, e=0.16301, omega=155.616, Tp=-27.5588, Tperr=2.009)),
}


def conj_phases(e, omega_deg):
    """Phase (from periastron) of the two conjunctions: the star behind (A, true anomaly
    90 - omega) and in front (B, 270 - omega)."""
    out = {}
    for lab, nu_deg in (('A', 90.0 - omega_deg), ('B', 270.0 - omega_deg)):
        nu = math.radians(nu_deg)
        E = 2 * math.atan2(math.sqrt(1 - e) * math.sin(nu / 2), math.sqrt(1 + e) * math.cos(nu / 2))
        M = E - e * math.sin(E)
        out[lab] = (M / (2 * math.pi)) % 1.0
    return out


def ppt(flux, ref):
    return (flux / ref - 1.0) * 1000.0


def row_line(d, bands, i):
    g, bp, rp = (bands[b][0][i] for b in ('g', 'bp', 'rp'))
    return f"G {g:+7.1f}  BP {bp:+7.1f}  RP {rp:+7.1f} ppt  acq {d.transit_acq_flags[i]} proc {d.transit_proc_flags[i]}"


def main():
    t = pq.read_table('epochphot.parquet').to_pandas()
    t = t[t.g_n_obs > 0]
    for lab, s in STARS.items():
        d = t[t.source_id == s['sid']].sort_values('g_obs_time').reset_index(drop=True)
        btjd = d.g_obs_time.to_numpy(float) + T0_OFF
        bands = {}
        for b in ('g', 'bp', 'rp'):
            f = d[f'{b}_flux'].to_numpy(float)
            ok = np.isfinite(f) & (f > 0)
            ref = np.nanmedian(f[ok])
            bands[b] = (ppt(f, ref), ok)
        tess, gaia = s['tess'], s['gaia']
        half = tess['hours'] / 48.0   # half-width in days
        print(f"\n=== {s['name']}  {len(d)} transits, BTJD {btjd.min():.1f} to {btjd.max():.1f}")
        ph_t = ((btjd - tess['mid']) / tess['P']) % 1.0
        ph_t = np.where(ph_t > 0.5, ph_t - 1, ph_t)
        other = tess['other_turn']
        ph_o = ((btjd - tess['mid']) / tess['P'] - other) % 1.0
        ph_o = np.where(ph_o > 0.5, ph_o - 1, ph_o)
        oot = (np.abs(ph_t) * tess['P'] > 2 * half) & (np.abs(ph_o) * tess['P'] > 2 * half)
        mads = {}
        for b in ('g', 'bp', 'rp'):
            v, ok = bands[b]
            mads[b] = 1.4826 * np.median(np.abs(v[ok & oot] - np.median(v[ok & oot])))
            print(f"  {b}: out-of-eclipse MAD {mads[b]:.2f} ppt over {int((ok & oot).sum())} transits")
        ncyc = (btjd - tess['mid']) / tess['P']
        drift = abs(ncyc.min()) * tess['Perr']
        print(f"  TESS ephemeris back-projected {abs(ncyc.min()):.1f} cycles: period error gives {drift:.2f} d"
              f" ({drift / half:.1f} half-widths)")
        for what, ph in (('primary', ph_t), ('other (turn %.3f)' % other, ph_o)):
            inside = np.abs(ph) * tess['P'] < 2 * half
            print(f"  TESS {what}: {int(inside.sum())} transits within 2 half-widths ({2*half:.2f} d)")
            for i in np.where(inside)[0]:
                print(f"    BTJD {btjd[i]:9.3f}  dt {ph[i]*tess['P']:+6.2f} d  {row_line(d, bands, i)}")
        cp = conj_phases(gaia['e'], gaia['omega'])
        Tp_btjd = gaia['Tp'] + J2017_5
        ph_g = ((btjd - Tp_btjd) / gaia['P']) % 1.0
        for clab, pc in cp.items():
            dph = (ph_g - pc + 0.5) % 1.0 - 0.5
            dt = dph * gaia['P']
            ncg = np.abs((btjd - Tp_btjd) / gaia['P'])
            sig = math.hypot(gaia['Tperr'], float(ncg.mean()) * gaia['Perr'])
            inside = np.abs(dt) < 2 * half
            print(f"  Gaia conjunction {clab} (phase {pc:.3f} from periastron; timing 1-sigma ~{sig:.1f} d here):"
                  f" {int(inside.sum())} transits within 2 half-widths")
            for i in np.where(inside)[0]:
                print(f"    BTJD {btjd[i]:9.3f}  dt {dt[i]:+6.2f} d  {row_line(d, bands, i)}")
            ph_mid = (((tess['mid'] - Tp_btjd) / gaia['P']) % 1.0 - pc + 0.5) % 1.0 - 0.5
            print(f"    TESS eclipse mid {tess['mid']} sits {ph_mid*gaia['P']:+.1f} d from Gaia's {clab} on Gaia's period")
        allok = bands['g'][1] & bands['bp'][1] & bands['rp'][1]
        dim = allok & (bands['g'][0] < -3 * mads['g']) & (bands['bp'][0] < -2 * mads['bp']) & (bands['rp'][0] < -2 * mads['rp'])
        print(f"  transits dimmed in all three bands (G < -3 MAD, BP and RP < -2 MAD): {int(dim.sum())}")
        for i in np.where(dim)[0]:
            print(f"    BTJD {btjd[i]:9.3f}  TESS phase {ph_t[i]:+.4f}  {row_line(d, bands, i)}")
        g, ok = bands['g']
        for pname, P in (('TESS P', tess['P']), ('Gaia P', gaia['P'])):
            ph = ((btjd - tess['mid']) / P) % 1.0
            best = None
            for c in np.arange(0, 1, 0.002):
                dph = (ph - c + 0.5) % 1.0 - 0.5
                inb = ok & (np.abs(dph) * P < half)
                if inb.sum() < 1:
                    continue
                outb = ok & ~inb
                m_in = np.median(g[inb]); m_out = np.median(g[outb])
                mad = 1.4826 * np.median(np.abs(g[outb] - m_out))
                z = (m_out - m_in) / (mad / math.sqrt(inb.sum()))
                if best is None or z > best[0]:
                    best = (z, c, m_out - m_in, int(inb.sum()))
            z, c, dep, n = best
            print(f"  blind scan on {pname} {P:.4f}: deepest box at phase {c:.3f} from the TESS mid,"
                  f" {dep:+.1f} ppt dimming from {n} transit(s), z {z:.1f}")
            dph = (ph - c + 0.5) % 1.0 - 0.5
            for i in np.where(ok & (np.abs(dph) * P < half))[0]:
                print(f"      in the box: BTJD {btjd[i]:9.3f}  {row_line(d, bands, i)}")
        fig, axes = plt.subplots(2, 1, figsize=(9, 7))
        for ax, (pname, P, ref) in zip(axes, (('TESS eclipse ephemeris', tess['P'], tess['mid']),
                                              ('Gaia orbit (phase 0 = conjunction A)', gaia['P'],
                                               Tp_btjd + cp['A'] * gaia['P']))):
            ph = ((btjd - ref) / P) % 1.0
            ph = np.where(ph > 0.5, ph - 1, ph)
            for b, col in (('g', 'k'), ('bp', 'b'), ('rp', 'r')):
                v, ok = bands[b]
                ax.plot(ph[ok], v[ok], '.', color=col, ms=4, label=b.upper())
            ax.axvspan(-half / P, half / P, color='0.85')
            if pname.startswith('TESS'):
                o = other - 1 if other > 0.5 else other
                ax.axvspan(o - half / P, o + half / P, color='0.85')
                ax.axhline(-tess['depth'], color='k', ls=':', lw=0.8)
            else:
                b_ph = (cp['B'] - cp['A']) % 1.0
                b_ph = b_ph - 1 if b_ph > 0.5 else b_ph
                ax.axvspan(b_ph - half / P, b_ph + half / P, color='0.85')
            ax.set_title(f"{s['name']}  {pname}  P {P:.4f} d")
            ax.set_ylabel('ppt'); ax.legend(loc='lower right')
        axes[1].set_xlabel('phase')
        fig.tight_layout(); fig.savefig(f'fold_{lab}.png', dpi=110)


if __name__ == '__main__':
    main()
