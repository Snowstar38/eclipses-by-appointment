"""Eclipse times in every TESS sector for R1257 (8.933 d) and R1533 (0.6737 d), whose secondaries drift against their
primaries, and for the five timing-survey candidates no entry has followed up (R364, R269, R253, R186, R478;
etv-candidates-output.txt), with the pipeline of ruwe_all_sectors.py (starting periods from the host table, and for
the five from etv-summary.csv). Writes
timing/sec-pri-drift-events.csv and timing/sec-pri-drift-sectors.csv. Run from the repository root (network:
stpubdata; numpy, pandas, astropy)."""
import sys
import pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R

OUT = 'reviews/duet-findings/timing/'
SYS = {'R1257': (198590539, 8.932995), 'R1533': (160134482, 0.673651), 'R364': (160258534, None),
       'R269': (443911710, None), 'R253': (419573851, None), 'R186': (416646907, None), 'R478': (238126968, None)}
if __name__ == '__main__':
    es = pd.read_csv(OUT + 'etv-summary.csv', dtype={'tic': str}).set_index('tic')
    E, S = [], []
    for rid, (tic, P0) in SYS.items():
        P0 = P0 or float(es.loc[str(tic), 'P_d'])
        ev, eph = R.run(rid, tic, P0, sec_min=8)
        if ev is None:
            print(rid, 'no light curves'); continue
        print(f"{rid} TIC {tic}: P {eph['P']:.7f} d, T0 {eph['t0']:.5f}, box {eph['D']*24:.2f} h, "
              f"secondary phase {eph['sec_phase']:.4f} (snr {eph['sec_snr']:.0f}); {len(ev)} events", flush=True)
        ev['P'] = eph['P']; ev['t0'] = eph['t0']; ev['sec_phase'] = eph['sec_phase']; ev['D'] = eph['D']; E.append(ev)
        sm = R.sector_means(ev); sm.insert(0, 'review_id', rid); S.append(sm)
    pd.concat(E).to_csv(OUT + 'sec-pri-drift-events.csv', index=False)
    pd.concat(S).to_csv(OUT + 'sec-pri-drift-sectors.csv', index=False)
