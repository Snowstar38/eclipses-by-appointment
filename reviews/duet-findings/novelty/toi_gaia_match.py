"""TOIs among the main search's Gaia-orbit targets whose TESS period matches Gaia's period (or a whole
multiple of it), with the TOI epoch placed against Gaia's two conjunctions. Run from the repository root.
Writes toi-gaia-match.csv beside this script."""
import re, html
import numpy as np, pandas as pd
t = pd.read_csv('reviews/2026-11-05-catalogue-recovery/catalogues/toi.csv', low_memory=False)
g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv')
y = pd.read_csv('reviews/duet-findings/yield/main-search-yield.csv')[['tic', 'found', 'review_id', 'M2', 'R1']]
acc = pd.read_csv('accepted-systems.csv')[['tic', 'review_id']].rename(columns={'review_id': 'accepted_id'})
paper = html.unescape(re.sub('<[^>]+>', '', open('paper.html').read()))
named = set(re.findall(r'TOI-(\d+)', paper))
tics = set(re.findall(r'TIC\s*(\d+)', paper))
m = g.merge(t, left_on='tic', right_on='TIC ID').merge(y, on='tic', how='left').merge(acc, on='tic', how='left')
GAIA0 = 2457389.0  # Gaia DR3 periastron times are BJD - 2457389.0

def ecc_to_time(f, e, P):
    E = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(f / 2))
    return (E - e * np.sin(E)) / (2 * np.pi) * P

rows = []
for _, r in m.iterrows():
    P, Pt = r.period, r['Period (days)']
    if not np.isfinite(Pt) or not np.isfinite(P):
        continue
    ratio = Pt / P
    n = max(1, round(ratio))
    if abs(ratio / n - 1) > max(0.002, 3 * r.period_error / P):
        continue
    e = r.eccentricity if np.isfinite(r.eccentricity) else 0.0
    has_w = np.isfinite(r.arg_periastron)
    w = np.radians(r.arg_periastron) if has_w else 0.0
    tp = r.t_periastron + GAIA0
    ep = r['Epoch (BJD)']
    off = {}
    for kind, f in ((0, np.pi / 2 - w), (1, 3 * np.pi / 2 - w)):
        tc = tp + ecc_to_time(np.mod(f + np.pi, 2 * np.pi) - np.pi, e, P)
        d = (ep - tc) / P
        off[kind] = (d - round(d)) * P
    kind = min(off, key=lambda k: abs(off[k]))
    if not has_w:  # no periastron angle published: the conjunctions cannot be placed
        off = {0: np.nan, 1: np.nan}; kind = -1
    cyc = abs(round((ep - tp) / P))
    r0 = (1 - e * e) / (1 + e * np.cos(np.pi / 2 - w)); r1 = (1 - e * e) / (1 + e * np.cos(3 * np.pi / 2 - w))
    rows.append(dict(toi=f"{r.TOI:.2f}", tic=r.tic, gaia_type=r.nss_solution_type, P_gaia=P, P_gaia_err=r.period_error,
                     P_toi=Pt, multiple=n, e=round(e, 3), omega_deg=r.arg_periastron,
                     nearest_conjunction=kind, offset_d=round(off[max(kind, 0)], 3), other_offset_d=round(off[1 - max(kind, 0)], 3),
                     naive_err_d=round(cyc * r.period_error, 3),
                     sep_ratio_this_over_other=round((r0 if kind == 0 else r1) / (r1 if kind == 0 else r0), 3) if has_w else np.nan,
                     tess_disp=r['TESS Disposition'], tfopwg=r['TFOPWG Disposition'], depth_ppm=r['Depth (ppm)'],
                     search_found=r.found, accepted_id=r.accepted_id,
                     in_paper=(f"{int(r.TOI)}" in named) or (str(r.tic) in tics), main_z=r.z))
out = pd.DataFrame(rows).sort_values('toi')
out.to_csv('reviews/duet-findings/novelty/toi-gaia-match.csv', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(f"{len(m)} TOI rows among {len(g)} main-search Gaia rows; {len(out)} with matching period")
print(out.drop(columns=['omega_deg']).to_string(index=False))

# Conjunction kinds: 0 = the Gaia primary behind its companion (the companion transits the primary),
# 1 = the companion behind the primary (an occultation of the companion).
# TOI-5156.01: does a grazing occultation of a ~0.2 Msun companion fit the TOI's depth and duration?
r = out.set_index('toi').loc['5156.01']
yy = pd.read_csv('reviews/duet-findings/yield/main-search-yield.csv').set_index('tic').loc[r.tic]
R1, M2 = yy.R1, yy.M2
M1 = 1.0  # solar-type host (BP-RP 0.81); only enters a/R1 through a cube root
R2 = 0.22 * (M2 / 0.2)  # single M dwarfs at 0.2 Msun have R ~ M
a = (r.P_gaia / 365.25) ** (2 / 3) * (M1 + M2) ** (1 / 3) * 215.03  # Rsun
e, w = r.e, np.radians(r.omega_deg)
def conj(kind):
    f = np.pi / 2 - w if kind == 0 else 3 * np.pi / 2 - w
    rr = a * (1 - e * e) / (1 + e * np.cos(f))
    v = 2 * np.pi * a / (r.P_gaia * 24) / np.sqrt(1 - e * e) * np.sqrt(1 + e * e + 2 * e * np.cos(f))  # Rsun/h (tangential ~ total at conj.)
    return rr, v
r1, v1 = conj(1); r0, v0 = conj(0)
def bb(T, lam): return 1 / lam**5 / (np.exp(1.4388e4 / (lam * T)) - 1)
lam = np.linspace(0.6, 1.0, 200)
share = (R2 / R1) ** 2 * bb(3150, lam).mean() / bb(5600, lam).mean()
print(f"\nTOI-5156.01 check: R1 {R1:.2f}, companion ~{M2:.2f} Msun / {R2:.2f} Rsun, a {a:.1f} Rsun")
print(f"  separation at the TOI's conjunction (occultation) {r1:.1f} Rsun, at the other {r0:.1f} Rsun (ratio {r0/r1:.2f})")
print(f"  companion's TESS light share ~{share*1e6:.0f} ppm; TOI depth {r.depth_ppm:.0f} ppm -> {r.depth_ppm/(share*1e6):.0%} of it occulted")
print(f"  central occultation would last ~{2*(R1+R2)/v1:.1f} h; the TOI lasts 2.0 h, so the chord is grazing")
for frac_b in (0.0,):
    pass
bmin = np.sqrt(max(0, 1 - (2.0 * v1 / 2 / (R1 + R2)) ** 2)) * (R1 + R2) / R1  # impact parameter (in R1) for a 2.0 h chord of the summed radii
cosi = bmin * R1 / r1
print(f"  a 2.0 h chord needs b ~{bmin:.2f} R1 at the occultation, so b ~{cosi*r0/R1:.2f} R1 at the other conjunction:"
      f" no transit there (would need b < {(R1+R2)/R1:.2f}); a transit would have been ~{(R2/R1)**2*1e6:.0f} ppm deep")
def overlap(R, rr, d):  # fraction of the small disk (radius rr) behind the large one (radius R), centres d apart
    if d >= R + rr: return 0.0
    a1 = rr * rr * np.arccos((d * d + rr * rr - R * R) / (2 * d * rr)); a2 = R * R * np.arccos((d * d + R * R - rr * rr) / (2 * d * R))
    return (a1 + a2 - 0.5 * np.sqrt((-d + rr + R) * (d + rr - R) * (d - rr + R) * (d + rr + R))) / (np.pi * rr * rr)
print(f"  at b {bmin:.2f} the deepest point hides {overlap(1, R2/R1, bmin):.0%} of the companion; the TOI depth needs"
      f" {r.depth_ppm/(share*1e6):.0%} for a 3150 K companion, so the two agree to within the companion's temperature and size")
