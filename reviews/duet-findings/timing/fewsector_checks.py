"""The three largest velocity changes in the one- and two-sector sweep (timing/etv-sweep-fewsector-output.txt), checked
product by product and eclipse by eclipse: R1159 (TIC 439994642), R1128 (TIC 353637132) and R049 (TIC 67651413).
Each sector's drift (timing/etv_sweep_fewsector.py's drift()) is refitted for every light-curve product separately,
and for primaries and secondaries apart. A change in the pair's velocity moves both eclipses alike in every product.
Needs numpy, pandas, astropy, tess-point. Network. Run from the repository root:
  python3 reviews/duet-findings/timing/fewsector_checks.py > reviews/duet-findings/timing/fewsector-checks-output.txt"""
import os, sys, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R, etv_sweep_untimed as U, etv_sweep_fewsector as F

for rid, tic, P, secs in (('R1159', 439994642, 5.22498, [57, 84]), ('R1128', 353637132, 1.533286, [60, 73]),
                          ('R049', 67651413, 6.83299524, [21, 48])):
    ks = U.keys_in(tic, secs); R.keys = lambda _t, _k=ks: _k
    with contextlib.redirect_stdout(io.StringIO()):
        ev, eph = R.run(rid, tic, P, sec_clear=True)
    print(f"{rid} (TIC {tic}, {eph['P']:.5f} d; secondary at phase {eph['sec_phase']:.3f})")
    for (s, pr), d in ev.groupby(['sector', 'product']):
        for kind in ('pri', 'sec', 'both'):
            dd = d if kind == 'both' else d[d.kind == kind]
            x = F.drift(dd) if len(dd) > 4 else None
            if x:
                print(f'  s{s} {pr:9s} {kind}: {x["n"]:2d} eclipses, drift {x["slope"]:+6.1f} +- {x["slope_err"]:4.1f} min per 100 d '
                      f'= {x["slope"] * F.KMS:+6.1f} km/s (errors x {x["scale"]:.2f})')
    if rid == 'R1159':
        print('  sector 57 times, O - C (min) by product:')
        piv = ev[ev.sector == 57].pivot_table(index=['kind', 'cycle'], columns='product', values='oc_min')
        print('  ' + piv.round(1).to_string().replace('\n', '\n  '))
