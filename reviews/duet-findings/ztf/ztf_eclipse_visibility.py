"""How many of a system's eclipses could ZTF have seen from Palomar? For each row of ztf-unseen-epoch.csv whose
in-eclipse ZTF count is low, every primary eclipse predicted by TESS's (T0, P_T) between ZTF's first and last
point is checked: dark at Palomar (Sun below -12 deg) with the target above 20 deg at mid-eclipse
(astropy AltAz, 30.0 min grid over the central 0.8 D). Reported: eclipses predicted, eclipses observable,
eclipses with any ZTF point inside 0.4 D, the local solar time of mid-eclipse over ZTF's span (first and last),
and, for comparison, the same count for the secondary at phase 0.5. A period close to a whole number of days keeps
the eclipses at nearly the same local time, so a night-only survey can miss all of them for years.
Needs numpy, pandas, astropy. Run from the repository root after ztf_unseen_epoch.py; prints
reviews/duet-findings/ztf/ztf-eclipse-visibility-output.txt."""
import importlib.util, sys
import numpy as np, pandas as pd
from astropy.coordinates import EarthLocation, SkyCoord, AltAz, get_sun
from astropy.time import Time
import astropy.units as u

spec = importlib.util.spec_from_file_location('ue', 'reviews/duet-findings/ztf/ztf_unseen_epoch.py')
ue = importlib.util.module_from_spec(spec); sys_argv = sys.argv; sys.argv = ['x']; spec.loader.exec_module(ue); sys.argv = sys_argv
PAL = EarthLocation(lat=33.3563 * u.deg, lon=-116.8650 * u.deg, height=1712 * u.m)
ROWS = sys.argv[1:] or ['R1337', 'R1597', 'R1628', 'R1674', 'R1685', 'R1763', 'R1778']


def observable(tb, coord):
    t = Time(tb + 2457000, format='jd')
    fr = AltAz(obstime=t, location=PAL)
    return (get_sun(t).transform_to(fr).alt.deg < -12) & (coord.transform_to(fr).alt.deg > 20)


o = pd.read_csv('reviews/duet-findings/ztf/ztf-unseen-epoch.csv').set_index('row_id')
cat = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
for rid in ROWS:
    r, c = o.loc[rid], cat.loc[rid]
    zt, zy = ue.ztf_target(c.ra_deg, c.dec_deg)
    coord = SkyCoord(c.ra_deg * u.deg, c.dec_deg * u.deg)
    line = f'{rid} (TIC {int(c.tic)}, P {r.P_T:.6f} d, D {24 * r.D_d:.2f} h, ZTF {len(zt)} points):'
    for name, off in (('primary', 0.0), ('secondary', 0.5)):
        n = np.arange(np.ceil((zt.min() - r.T0) / r.P_T - off), np.floor((zt.max() - r.T0) / r.P_T - off) + 1)
        tm = r.T0 + (n + off) * r.P_T
        ok = observable(tm, coord)
        hit = np.array([np.any(np.abs(zt - x) < 0.4 * r.D_d) for x in tm])
        lst = ((tm + 2457000 - 2451545.0) * 24 + 12 + PAL.lon.deg / 15) % 24
        line += (f' {name} {len(tm)} predicted, {ok.sum()} observable, {hit.sum()} with ZTF points'
                 f' (mid-eclipse local solar time {lst[0]:.1f} h to {lst[-1]:.1f} h);')
    print(line, flush=True)
