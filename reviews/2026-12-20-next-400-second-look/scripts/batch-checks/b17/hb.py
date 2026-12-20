import sys; sys.path.insert(0, '/home/user/work/agent_scripts/b17')
from lc import *
import csv
O = {r['tic']: r for r in csv.DictReader(open(ROOT + '/orbits/orbit-inputs.csv', encoding='utf-8-sig'))}
for tic in sys.argv[1:]:
    R = json.load(open(f'/home/user/work/out/json/{tic}.json'))
    P = R['P']; T0 = R['T0']
    o = O[tic]
    Pg = float(o['period']); e = float(o['eccentricity']); om = float(o['arg_periastron']); Tp = float(o['t_periastron']) + 936.875
    eTp = float(o['t_periastron_error'])
    # phase of periastron relative to fold epoch, propagated with the photometric period
    n = round((T0 - Tp) / Pg)
    dph = wrap((Tp - T0) / Pg)
    # conjunctions relative to periastron
    def conj(side):
        v = (np.pi / 2 if side == 'A' else 3 * np.pi / 2) - np.deg2rad(om)
        E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(v / 2), np.sqrt(1 + e) * np.cos(v / 2))
        return ((E - e * np.sin(E)) / (2 * np.pi)) % 1
    print(f'=== {tic} P={P:.6f} Pg={Pg:.6f}+-{float(o["period_error"]):.6f} e={e:.3f}+-{float(o["eccentricity_error"]):.3f} omega={om:.0f}+-{float(o["arg_periastron_error"]):.0f} Tp err {eTp:.3f} d = {eTp/Pg:.3f} cyc; cycles from Gaia epoch {n}; drift error {abs(n)*float(o["period_error"])/Pg:.3f} cyc')
    print(f'   periastron at phase {dph:+.3f} of the fold epoch; conj A at {wrap(dph+conj("A")):+.3f}, conj B at {wrap(dph+conj("B")):+.3f}')
    t, f, s, g = load(tic); seg = s * 100 + g
    y = f / runmed(t, f, seg, min(3.0, max(1.5, 0.6 * P))) - 1 if P > 3 else f / np.nanmedian(f) - 1
    ph = ((t - T0) / P + 0.5) % 1
    b, c = binned(ph, y, 0, 1, 80)
    print('ALL80 (epoch at bin 40)', fmt(b * 1e3))
    for sec in sorted(set(s.tolist())):
        m = s == sec
        b, c = binned(ph[m], y[m] - np.median(y[m]), 0, 1, 40)
        print(f's{sec:<4d}', fmt(b * 1e3, 0))
