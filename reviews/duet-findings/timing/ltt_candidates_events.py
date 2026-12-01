"""Eclipse times in every TESS sector for the light-travel candidates R1608, R1259 and R1125 (and R808, which bends
without a secondary to check against), with the pipeline of ruwe_all_sectors.py (SPOC > TESS-SPOC > QLP per sector;
QLP from sectors 14-15 and 100 on left out for its clock). Starting periods are the host table's adopted ones
(reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv; R808 at its faint-band 58.23928 d).
Writes timing/ltt-candidates-events.csv and timing/ltt-candidates-sectors.csv (sector means per eclipse kind).
Run from the repository root (network: stpubdata; numpy, pandas, astropy)."""
import sys
import pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R

OUT = 'reviews/duet-findings/timing/'
SYS = {'R1608': (358409326, 6.076846), 'R1259': (206536257, 6.379875), 'R1125': (341571622, 2.4687),
       'R808': (357128110, 58.23928)}
if __name__ == '__main__':
    hs = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
    E, S = [], []
    for rid, (tic, P0) in SYS.items():
        P0 = P0 or float(hs.loc[rid, 'adopted_period_days'])
        ev, eph = R.run(rid, tic, P0)
        if ev is None:
            print(rid, 'no light curves'); continue
        print(f"{rid} TIC {tic}: P {eph['P']:.7f} d, T0 {eph['t0']:.5f}, box {eph['D']*24:.2f} h, "
              f"secondary phase {eph['sec_phase']:.4f} (snr {eph['sec_snr']:.0f}); {len(ev)} events", flush=True)
        ev['P'] = eph['P']; ev['t0'] = eph['t0']; ev['sec_phase'] = eph['sec_phase']; ev['D'] = eph['D']
        E.append(ev)
        sm = R.sector_means(ev); sm.insert(0, 'review_id', rid); S.append(sm)
    pd.concat(E).to_csv(OUT + 'ltt-candidates-events.csv', index=False)
    pd.concat(S).to_csv(OUT + 'ltt-candidates-sectors.csv', index=False)
