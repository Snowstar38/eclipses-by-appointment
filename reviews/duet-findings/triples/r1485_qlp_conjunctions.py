"""R1485 (TIC 357041465): QLP's detrended light curves (KSPSAP_FLUX, or DET_FLUX from the sectors where QLP renamed it; quality 0) around the outer conjunctions that the best
three-body solution puts inside TESS sectors (r1485-outer-output.txt: BTJD 2350.62 in sector 38 with the third star in front,
3109.62 in 66 behind, 3847.88 in 93 in front), with every inner eclipse (timing/r1485-events.csv carried on at 4.799513 d,
+-0.12 d) masked, in 3-h bins within 2.5 d, and the sector's own 3-h-bin scatter for scale. A third star crossing the pair
dims it for hours; a pair crossing the third star (behind) takes that star's share of the light away for as long.
QLP files from the public TESS bucket (https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/).
Run from the repository root (network):  python3 reviews/duet-findings/triples/r1485_qlp_conjunctions.py > reviews/duet-findings/triples/r1485-qlp-conjunctions-output.txt"""
import os, io, csv, urllib.request
import numpy as np
from astropy.io import fits
HERE = os.path.dirname(os.path.abspath(__file__))
TIC = 357041465; P = 4.799513
CONJ = [(38, 2350.62, "third star in front"), (66, 3109.62, "third star behind"), (93, 3847.88, "third star in front")]
ev = list(csv.DictReader(open(os.path.join(HERE, '..', 'timing', 'r1485-events.csv'))))
ecl = np.array([float(r['btjd']) for r in ev])
for s, tc, what in CONJ:
    t16 = f'{TIC:016d}'
    url = (f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t16[0:4]}/{t16[4:8]}/{t16[8:12]}/{t16[12:16]}/'
           f'hlsp_qlp_tess_ffi_s{s:04d}-{t16}_tess_v01_llc.fits')
    d = fits.open(io.BytesIO(urllib.request.urlopen(url, timeout=120).read()))[1].data
    col = 'KSPSAP_FLUX' if 'KSPSAP_FLUX' in d.names else 'DET_FLUX'   # QLP renamed its detrended flux in later sectors
    t, f, q = d['TIME'], d[col], d['QUALITY']
    ok = np.isfinite(t) & np.isfinite(f) & (q == 0); t, f = t[ok], f[ok]/np.nanmedian(f[ok])
    m = np.ones(len(t), bool)
    for e in ecl:
        for k in range(-10, 11): m &= np.abs(t - (e + k*P)) > 0.12
    oo = f[m]; sc = np.std([np.median(oo[i:i + 8]) for i in range(0, len(oo) - 8, 8)])*1e3
    print(f'sector {s}: conjunction BTJD {tc:.2f} ({what}); {col} 3-h bins in ppt, sector bin scatter {sc:.2f} ppt')
    row = []
    for a in np.arange(tc - 2.5, tc + 2.5, 0.125):
        k = m & (t >= a) & (t < a + 0.125)
        row.append(f'{a + 0.0625 - tc:+.2f}:' + (f'{(np.median(f[k]) - 1)*1e3:.1f}' if k.sum() > 2 else '--'))
    for i in range(0, len(row), 10): print('   ' + ' '.join(row[i:i + 10]))
