import sys; sys.path.insert(0, '/home/user/work/agent_scripts/b17')
from lc import *
for tic in sys.argv[1:]:
    R = json.load(open(f'/home/user/work/out/json/{tic}.json'))
    P = R['P']; T0 = R['T0']
    t, f, s, g = load(tic)
    y = f / np.nanmedian(f) - 1
    ph = ((t - T0) / P + 0.25) % 1   # phase 0 of the json epoch sits at 0.25 here
    print('===', tic, 'P', P, 'T0', T0, 'sectors', sorted(set(s.tolist())), '(json epoch at bin 25 of 100)')
    b, c = binned(ph, y, 0, 1, 100)
    print('ALL100', fmt(b * 1e3))
    # residual after 4 harmonics, 100 bins
    w, cf = harm(t, y, P, T0, 4)
    b, c = binned(ph, y - w, 0, 1, 100)
    print('RES100', fmt(b * 1e3))
    for sec in sorted(set(s.tolist())):
        m = s == sec
        b, c = binned(ph[m], y[m] - np.median(y[m]), 0, 1, 40)
        print(f's{sec:<4d}', fmt(b * 1e3, 0))
