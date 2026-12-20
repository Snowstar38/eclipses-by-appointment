"""Eclipse times for the DR4 spectroscopic-tertiary rows that had none in the repository (R467, TIC 310996111, 2.983 d;
TESS sectors 15, 16, 22, 23, 49, 76), with the sweeps' machinery (timing/ruwe_all_sectors.py: per-event template fits,
the best product per sector, here TESS-SPOC in every sector, which is barycentric). Writes
triples/dr4-sb-tertiary-R467-times.csv (sector means, the sweeps' format) and triples/dr4-sb-tertiary-R467-events.csv.
Network (the public TESS bucket). Run from the repository root:
  python3 reviews/duet-findings/triples/dr4_sb_tertiary_times.py"""
import sys, io, contextlib
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R, etv_sweep_untimed as U
ks = U.keys_in(310996111, [15, 16, 22, 23, 49, 76]); R.keys = lambda _t, _k=ks: _k
with contextlib.redirect_stdout(io.StringIO()):
    ev, eph = R.run('R467', 310996111, 2.98263252)
ev = ev[ev.best]
ev.to_csv('reviews/duet-findings/triples/dr4-sb-tertiary-R467-events.csv', index=False, float_format='%.7g')
sm = R.sector_means(ev); sm.to_csv('reviews/duet-findings/triples/dr4-sb-tertiary-R467-times.csv', index=False, float_format='%.7g')
print(f"R467: P {eph['P']:.7f} d, {len(ev)} eclipse times"); print(sm.to_string(index=False))
