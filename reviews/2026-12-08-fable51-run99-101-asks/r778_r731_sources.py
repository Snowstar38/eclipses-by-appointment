"""ASAS-SN check of the two stars Duet's run 102 names as the real eclipsers behind R778 and R731.

    python r778_r731_sources.py > r778-r731-sources.txt

Duet's pixel difference images put R778's dimming on Gaia DR3 476214501927713792
(115 arcsec N-NW of TIC 65684549) and R731's on Gaia DR3 3062492762166427264
(62 arcsec SE of TIC 19385783). Both sit outside the 30-arcsec cones of the
run-101 folds, so this fetches each by Gaia id and folds it at the catalogue
period with the same scanning box (5% of the period).
"""
import numpy as np

from asassn_probables import fold, get_lc

STARS = {
    "R778 source": dict(gaia=476202682178968832 if False else 476214501927713792, P=1.137191, tess_ppt=26.49, note="G 10.05, 115\" N-NW; Duet: its pixels drop 41%"),
    "R731 source": dict(gaia=3062492762166427264, P=2.065942, tess_ppt=10.0, note="G 13.53, 62\" SE; Duet: its pixels drop 120-190 ppt"),
}
for label, s in STARS.items():
    print(f"\n{label}: Gaia DR3 {s['gaia']}  P {s['P']} d  ({s['note']})")
    data = get_lc(gaia_dr3=s["gaia"])
    half = 0.025
    for band, (t, m) in sorted(data.items()):
        if len(t) < 100:
            print(f"  {band}: {len(t)} epochs, skipped")
            continue
        f = fold(t, m, s["P"], None, half)
        print(f"  {band}: {len(t)} epochs over {(t.max()-t.min())/365.25:.1f} yr, median {np.median(m):.3f}, scatter {1000*np.std(m):.0f} mmag")
        if "sigma" in f:
            print(f"      deepest 5%-of-P window: {f['depth_mmag']:+.0f} mmag ({0.921*f['depth_mmag']:.0f} ppt) at phase {f['phase']:+.3f}; other windows mean {f['others_mean_mmag']:+.1f} sd {f['others_sd_mmag']:.1f} mmag -> {f['sigma']:+.1f} sigma, deeper than {f['deeper_than']}/{f['n_windows']}")
            # second-deepest window, for a secondary eclipse
            ph = np.remainder((t - t.min()) / s["P"] + 0.5, 1.0) - 0.5
            base = np.median(m)
            cs = np.arange(-0.5 + half, 0.5, 2 * half)
            d = np.array([np.median(m[np.abs(ph - c) < half]) - base if (np.abs(ph - c) < half).sum() >= 5 else np.nan for c in cs])
            far = np.abs(cs - f["phase"]) > 3 * half
            j = int(np.nanargmax(np.where(far, d, -np.inf)))
            print(f"      next-deepest window away from it: {1000*d[j]:+.0f} mmag at phase {cs[j]:+.3f} (phase difference {abs(cs[j]-f['phase']):.3f})")
