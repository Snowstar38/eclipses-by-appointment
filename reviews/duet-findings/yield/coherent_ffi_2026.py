"""Out-of-sample read of the orbit-coherent sweep's other low-FAP giants on the 2026 FFI cubes (sectors 99-110).

The coherent sweep (coherent_sweep.py) gives 140 giants outside the known eclipsers at random-phase FAP <= 0.025, of
which 23 also hold at tide order 4 and are read by leads_ffi_test.py. This reads the other 117 the same way, with the
same light (FFI-cube aperture photometry), tide model, box and random-position noise as leads_ffi_test.py, at Gaia's
conjunctions moved by the star's order-2 coherent shift. Every event in sectors 99-110 is a prediction made before the
data were looked at. Run one star per process so cutouts are freed between stars.

Run from the repository root:
  python3 reviews/duet-findings/yield/coherent_ffi_2026.py list            # the stars
  python3 reviews/duet-findings/yield/coherent_ffi_2026.py star TIC         # one star, rows appended to the CSV
  python3 reviews/duet-findings/yield/coherent_ffi_2026.py summary
Needs numpy, pandas, astropy, tess-point; network (FFI cube byte ranges from MAST's public bucket).
Writes coherent-ffi-2026.csv and coherent-ffi-2026-output.txt."""
import importlib.util, os, sys
import numpy as np, pandas as pd
HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('lft', HERE + 'leads_ffi_test.py')
lft = importlib.util.module_from_spec(spec); a_ = sys.argv; sys.argv = a_[:1]; spec.loader.exec_module(lft); sys.argv = a_
CSV = HERE + 'coherent-ffi-2026.csv'
ROWS = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'coherent-ffi-2026-rows')


def others():
    d2 = pd.read_csv(HERE + 'coherent-sweep.csv').drop_duplicates('tic', keep='last')
    d2['fap'] = pd.to_numeric(d2.fap, errors='coerce'); d2['shift'] = pd.to_numeric(d2['shift'], errors='coerce')
    lead = {t for t, *_ in lft.stars()}
    o = d2[(d2.known.fillna('') == '') & (d2.fap <= 0.025) & ~d2.tic.isin(lead)]
    return [(int(x.tic), float(x['shift']), x['depthA'], x['depthB'], 'other') for _, x in o.iterrows()]


def star(tic):
    st = [x for x in others() if x[0] == tic]
    lft.stars = lambda: st
    lft.OUT.clear()
    real = lft.HERE; lft.HERE = f'/tmp/cffi-{tic}-'                   # leads_ffi_test writes its csv there; we keep rows only
    try:
        lft.main()
    except Exception as e:
        print('error', e)
    lft.HERE = real
    p = f'/tmp/cffi-{tic}-leads-ffi-test.csv'
    if os.path.exists(p) and os.path.getsize(p) > 5:
        try: df = pd.read_csv(p)
        except Exception: df = pd.DataFrame()
        if len(df):
            os.makedirs(ROWS, exist_ok=True); df.to_csv(f'{ROWS}/{tic}.csv', index=False, float_format='%.4f')
        os.remove(p)
    os.makedirs(ROWS, exist_ok=True); open(f'{ROWS}/{tic}.log', 'w').write('\n'.join(lft.OUT) + '\n')


def summary():
    fs = sorted(f for f in os.listdir(ROWS) if f.endswith('.csv'))
    df = pd.concat([pd.read_csv(os.path.join(ROWS, f)) for f in fs]).drop_duplicates(['tic', 'sector', 'kind', 't_pred'])
    df.to_csv(CSV, index=False, float_format='%.4f')
    lft.OUT.clear(); lft.SMAX = 110
    real = lft.HERE; lft.HERE = '/tmp/cffi-'; lft.summary(df); lft.HERE = real
    open(HERE + 'coherent-ffi-2026-output.txt', 'w').write('\n'.join(lft.OUT) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'list':
        for x in others(): print(x[0], round(x[1], 3))
    elif sys.argv[1] == 'star': star(int(sys.argv[2]))
    else: summary()
