"""Sort the stars with one eclipse, or one of each kind, into clean eclipses and faults of the light.

A fault is a dip that three or more unrelated stars share to 0.1 d (the spacecraft's), one that takes
over 60% of a Sun-like star's light (more than any companion can hide), or one that fails by eye: no
slopes at its edges, or no more than the scatter. Dips the pixels put on another star are kept apart.

    python3 false_singles.py      writes false-singles.csv and false-singles-output.txt
"""
import os
import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__)) + '/'
EYE = {38426162: 'square edges', 302791038: 'square edges', 459766423: 'square edges', 403237548: 'every pixel drops alike',
       35159684: 'ragged', 393235362: 'ragged', 34636180: 'within the scatter', 274940690: 'within the scatter'}

E = pd.read_csv(H + 'eclipsers.csv')
E = E[E.kind != 'repeats']
back = set(pd.read_csv(H + 'second-looks-periods.csv').tic)
t = E.epoch_btjd.values
# 403237548: beside a dead column, all of the cutout falls by the same 8 counts
near = np.array([(abs(t - a) < 0.1).sum() for a in t])


def sort(r, n):
    if r.tic in back:
        return 'repeats'
    if r.place == 'off the star':
        return 'another star'
    if r.depth > 0.6:
        return 'fault: over 60% deep'
    if n >= 3:
        return 'fault: shared by %d stars' % n
    if r.tic in EYE:
        return 'fault: ' + EYE[r.tic]
    return 'clean'


E['verdict'] = [sort(r, n) for r, n in zip(E.itertuples(), near)]
E[~E.verdict.isin(['clean', 'repeats'])].sort_values(['verdict', 'tic'])[
    ['tic', 'kind', 'epoch_btjd', 'depth', 'hours', 'verdict']].to_csv(H + 'false-singles.csv', index=False)
out = ['%d stars with one eclipse or one of each kind' % len(E)]
g = E.verdict.str.split(':').str[0]
for k, n in g.value_counts().items():
    out.append('%4d %s' % (n, k))
out += ['clean: %s' % E[E.verdict == 'clean'].kind.value_counts().to_dict(), '', E.verdict[g == 'fault'].value_counts().to_string()]
open(H + 'false-singles-output.txt', 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
