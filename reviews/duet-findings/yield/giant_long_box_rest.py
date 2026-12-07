"""Long boxes at Gaia's conjunctions for the rest of the circularised giants beyond the edge: those giant_long_box.py
left out for a model depth under 2 ppt or a Gaia significance under 15 (the eclipse model's depth assumes a
main-sequence companion's light; a hot companion's occultation can be ten times deeper, as TIC 399188408's is).
Same boxes, windows, controls and candidate rule as giant_long_box.py, whose functions are reused.
Run from the repository root (network; numpy, pandas, astropy, tess-point):
    python3 reviews/duet-findings/yield/giant_long_box_rest.py
Writes giant-long-box-rest-events.csv, giant-long-box-rest.csv and giant-long-box-rest-output.txt."""
import importlib.util, sys
import numpy as np, pandas as pd, concurrent.futures as cf

HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('glb', HERE + 'giant_long_box.py'); glb = importlib.util.module_from_spec(spec)
sys.modules['glb'] = glb; spec.loader.exec_module(glb)


def targets():
    ge = pd.read_csv(glb.GE)
    y = pd.read_csv(HERE + 'main-search-yield.csv')[['tic', 'depth_ppt', 'G']]
    g = pd.read_csv(glb.ROWS)[['tic', 'period', 'period_error', 't_periastron', 't_periastron_error', 'eccentricity',
                               'arg_periastron', 'significance', 'ra', 'dec', 'source_id']]
    d = ge[(ge.fill >= 0.265) & (ge.fill <= 1) & ~ge.found & ~ge.periodfree & ~ge.catalogued]
    d = d.merge(y, on='tic').merge(g, on='tic')
    d = d[d.t_periastron.notna() & ~((d.gaia_sig >= 15) & (d.depth_ppt >= 2))].copy()
    R2 = d.M2.clip(lower=0.08) ** 0.8
    d['pgeo'] = (d.R1 + R2) / d.a_Rsun
    d['dur_d'] = d.P / np.pi * np.arcsin(((d.R1 + R2) / d.a_Rsun).clip(upper=1))
    return d.sort_values('pgeo', ascending=False)


if __name__ == '__main__':
    q = targets()
    glb.P_(f'{len(q)} circularised giants beyond the edge not in giant_long_box.py (model depth < 2 ppt or significance < 15); '
           f'isotropic eclipse chance summed {q.pgeo.sum():.1f}; median central duration {24 * q.dur_d.median():.0f} h')
    with cf.ProcessPoolExecutor(6) as ex:
        res = dict(ex.map(glb.one, [r for _, r in q.iterrows()]))
    E = pd.DataFrame([e for v in res.values() for e in v])
    E.to_csv(HERE + 'giant-long-box-rest-events.csv', index=False, float_format='%.4f')
    # summarize() writes fixed file names; write to the rest's names instead
    import builtins
    real_open = builtins.open
    def redirect(path, *a, **k):
        path = str(path).replace('giant-long-box.csv', 'giant-long-box-rest.csv').replace('giant-long-box-output.txt', 'giant-long-box-rest-output.txt')
        return real_open(path, *a, **k)
    pd_to_csv = pd.DataFrame.to_csv
    def to_csv(self, path=None, *a, **k):
        if isinstance(path, str): path = path.replace('giant-long-box.csv', 'giant-long-box-rest.csv')
        return pd_to_csv(self, path, *a, **k)
    pd.DataFrame.to_csv = to_csv; glb.open = redirect
    glb.summarize(q, E)
