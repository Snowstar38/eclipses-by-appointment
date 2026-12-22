"""R2347 (TIC 234527336): do Gaia DR4's epoch velocities still carry the 234-d third star's reflex for the orbits that the
slow term brings (outer e 0.10-0.13 in place of 0.20)?
Runs errata's reviews/2026-12-21-errata-flat-triples/nbodyrv.py (full and hybrid fits, k3 = 1 the solution's own reflex for a
dark third star, Student t with fitted jitter, outer phase slide) on: the 3-min-floor fit without the term
(r2347-nbody-asassn-floor.json), Earthshine's 234.5-d joint solution (r2347-nbody-earthshine.json), the best q-free fits
of r2347_quad.py (half-year and per-night ASAS-SN times) and r2347_fourth.py's 9-yr fourth-body fit. Velocities:
r2347-dr4-rv.csv (copied to a scratch folder as R2347.csv, the name nbodyrv.py reads). The fourth body's own drift is not in
these curves; r2347_fourth.py tests it separately.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_reflex.py > reviews/duet-findings/triples/r2347-reflex-output.txt
Writes r2347-reflex-solutions.json and r2347-reflex.json. Needs numpy, scipy, rebound."""
import os, sys, json, shutil, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ERRATA = os.path.join(HERE, '..', '..', '2026-12-21-errata-flat-triples')

fl = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn-floor.json')))[0]
es = json.load(open(os.path.join(HERE, 'r2347-nbody-earthshine.json')))[0]
q1 = min(json.load(open(os.path.join(HERE, 'r2347-quad.json')))['free'], key=lambda o: o['chi2'])
q2 = min(json.load(open(os.path.join(HERE, 'r2347-quad-pernight.json')))['free'], key=lambda o: o['chi2'])
f4 = [r for r in json.load(open(os.path.join(HERE, 'r2347-fourth.json'))) if r['P4'] == 9.0][0]
sols = [dict(label='3-min-floor fit, no slow term', x=fl['x'], chi2=fl['chi2']),
        dict(label="Earthshine's 234.5-d joint solution", x=es['x'], chi2=None),
        dict(label='slow term, half-year ASAS-SN shifts', x=q1['p'][:12], chi2=q1['chi2']),
        dict(label='slow term, per-night ASAS-SN times', x=q2['p'][:12], chi2=q2['chi2']),
        dict(label='fourth body, 9 yr', x=f4['p'][:12], chi2=f4['chi2'])]
json.dump(sols, open(os.path.join(HERE, 'r2347-reflex-solutions.json'), 'w'))
print('Solutions, in order: ' + '; '.join(f'{j + 1} {s["label"]}' for j, s in enumerate(sols)))
tmp = tempfile.mkdtemp()
shutil.copy(os.path.join(HERE, 'r2347-dr4-rv.csv'), os.path.join(tmp, 'R2347.csv'))
env = dict(os.environ, DUET_TRIPLES=HERE)
out = subprocess.run([sys.executable, os.path.join(ERRATA, 'nbodyrv.py'), 'R2347', 'r2347-reflex-solutions.json'],
                     cwd=tmp, env=env, capture_output=True, text=True)
print(out.stdout); sys.stderr.write(out.stderr[-2000:])
src = os.path.join(ERRATA, 'nbodyrv-R2347-r2347-reflex-solutions.json')
if os.path.exists(src): shutil.move(src, os.path.join(HERE, 'r2347-reflex.json'))
shutil.rmtree(tmp)
