"""Eclipse times for the accepted R systems that Gaia DR3 fits with an acceleration solution but that had no
timing yet, to see whether their eclipses show the curvature a tertiary producing Gaia's acceleration should give.
Light curves and the timing method are those of timing/ruwe_all_sectors.py (imported; same cache and products).
Gaia rows: reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_acceleration_astro.csv; periods and TICs from
catalogue/systems-table.csv.
Scale of the test: a pair accelerated at a (au/yr^2) along the line of sight has eclipses that drift by
0.5 a t^2 / c, i.e. 4.16 min x (a / au yr^-2) x (t / yr)^2 over the TESS baseline. Gaia gives the sky-plane
acceleration of the photocentre; the line-of-sight part is of the same order for random orientations but can be
zero, and the orbit can turn over within the baseline. So a quadratic far below the Gaia scale is allowed, one far
above it is not explained by the same body.
Usage: python3 reviews/duet-findings/triples/gaia_accel_sweep_timing.py R1286 [R1513 ...] (one target per process
is fine; each writes its own events file under reviews/duet-findings/triples/gaia-accel-sweep/). Needs numpy, pandas,
astropy. Run from the repository root; the printed lines of all fourteen runs are in
triples/gaia-accel-sweep-output.txt."""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R

OUT = 'reviews/duet-findings/triples/gaia-accel-sweep/'
NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_acceleration_astro.csv'
AU_MIN = 499.005 / 60  # light minutes per au


def main():
    os.makedirs(OUT, exist_ok=True)
    a = pd.read_csv(NSS).set_index('review_id'); t = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
    for rid in sys.argv[1:]:
        tic, P0 = int(t.loc[rid, 'tic']), float(t.loc[rid, 'eclipse_period_d'])
        g = np.hypot(a.loc[rid, 'accel_ra'], a.loc[rid, 'accel_dec']); plx = a.loc[rid, 'parallax']; au = g / plx
        ev, eph = R.run(rid, tic, P0)
        if ev is None:
            print(rid, 'no light curves'); continue
        ev.round(7).to_csv(OUT + f'{rid}-events.csv', index=False)
        sm = R.sector_means(ev); sm.insert(0, 'review_id', rid); sm.round(5).to_csv(OUT + f'{rid}-sector-means.csv', index=False)
        pm = sm[sm.kind == 'pri']; W = 1 / pm.err_min ** 2; yr = (pm.btjd - pm.btjd.mean()) / 365.25
        c1 = np.polyfit(yr, pm.oc_min, 1, w=np.sqrt(W)); chi1 = np.sum(W * (pm.oc_min - np.polyval(c1, yr)) ** 2)
        span = yr.max() - yr.min()
        print(f"{rid} TIC {tic}: {a.loc[rid, 'nss_solution_type']} |g| = {g:.2f} mas/yr^2 at parallax {plx:.3f} mas = {au:.2f} au/yr^2; "
              f"P = {eph['P']:.7f} d, box {eph['D']*24:.2f} h, secondary at phase {eph['sec_phase']:.4f} (S/N {eph['sec_snr']:.0f})")
        print(f"   {len(pm)} sectors with primaries over {span:.1f} yr; sector-mean primary O-C (min): " +
              ', '.join(f"s{int(r.sector)} {r.oc_min:+.2f}±{r.err_min:.2f}" for r in pm.itertuples()))
        print(f"   linear chi2 {chi1:.1f} / {len(pm)-2} dof; range {pm.oc_min.max()-pm.oc_min.min():.2f} min")
        if len(pm) > 3:
            c2, cov = np.polyfit(yr, pm.oc_min, 2, w=np.sqrt(W), cov='unscaled'); chi2 = np.sum(W * (pm.oc_min - np.polyval(c2, yr)) ** 2)
            s = np.sqrt(max(1, chi2 / max(len(pm) - 3, 1)))
            acc = 2 * c2[0] / AU_MIN; eacc = 2 * np.sqrt(cov[0, 0]) * s / AU_MIN  # au/yr^2 along the line of sight
            print(f"   quadratic chi2 {chi2:.1f} / {len(pm)-3} dof; line-of-sight acceleration {acc:+.3f} ± {eacc:.3f} au/yr^2 "
                  f"(Gaia sky-plane {au:.2f}); Gaia-scale drift over the span 0.5 a t^2/c = {0.5*au*span**2*AU_MIN/4:.1f} min about the mid-point")
        sec = sm[sm.kind == 'sec']
        if len(sec):
            d = [r.oc_min - pm.set_index('sector').oc_min.get(r.sector, np.nan) for r in sec.itertuples()]
            print(f"   secondary - primary (min): median {np.nanmedian(d):+.2f}, range {np.nanmin(d):+.2f} to {np.nanmax(d):+.2f} over {len(sec)} sectors")
        sys.stdout.flush()


if __name__ == '__main__':
    main()
