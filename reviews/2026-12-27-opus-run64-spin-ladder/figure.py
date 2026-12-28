"""The ladder, the scan that finds it and the two halves that agree on it."""
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0]
HERE = OUT + '/../duet-findings/faint-giants'
D0 = .1770
SP = np.linspace(.06, .60, 2701)
BANDS = ((.30, .322), (.44, .47), (.52, .546), (.615, .66), (.86, .915))


def power(x, sp=SP):
    return np.array([abs(np.exp(2j * np.pi * x / d).sum()) ** 2 / len(x) for d in np.atleast_1d(sp)])


def draw(x, h, rng, n=None):
    n = len(x) if n is None else n
    m, s = x.mean(), x.std(ddof=1)
    c = np.hypot(s, h) / s
    o = []
    while len(o) < n:
        need = n - len(o)
        v = m + (rng.choice(x, 2 * need + 8) - m) / c + rng.normal(0, h, 2 * need + 8)
        q = np.exp(v)
        v = v[(q > .28) & (q < 1.2) & (np.minimum.reduce([abs(q - 1), abs(2 * q - 1), abs(3 * q - 1)]) >= .03)]
        o.extend(v[:need].tolist())
    return np.array(o)


u = pd.read_csv(HERE + '/giant-spins.csv')
v = u[(u.ratio > .28) & (u.ratio < 1.2)
      & (np.minimum.reduce([abs(u.ratio - 1), abs(2 * u.ratio - 1), abs(3 * u.ratio - 1)]) >= .03)]
x = np.log(v.ratio.values)
later = v.later.values
rng = np.random.default_rng(23)
mu = np.angle(np.exp(2j * np.pi * x / D0).mean()) / 2 / np.pi % 1

plt.rcParams.update({'font.size': 11, 'axes.edgecolor': '#999', 'xtick.color': '#444',
                     'ytick.color': '#444', 'axes.labelcolor': '#222'})
fig, ax = plt.subplots(1, 3, figsize=(15, 4.3))

a = ax[0]
rungs = [D0 * (n + mu) for n in range(-8, 2)]
for r in rungs:
    a.axvline(np.exp(r), color='#3b6fb6', lw=10, alpha=.13)
for lo, hi in BANDS:
    a.axvspan(lo, hi, color='#c77', alpha=.18, lw=0)
a.hist(v.ratio.values, bins=np.exp(np.linspace(np.log(.28), np.log(1.2), 46)), color='#3b6fb6', alpha=.85)
a.set_xscale('log')
a.set_xticks([.3, .4, .5, .6, .8, 1.0])
a.set_xticklabels(['0.3', '0.4', '0.5', '0.6', '0.8', '1.0'])
a.set_xlabel('time to turn once / time to orbit once')
a.set_ylabel('giants')
a.set_title(f'{len(x)} spotted giants; rungs of a ladder\nspaced by a factor 1.1936 (blue), the five bands (red)', loc='left', fontsize=11)
a.spines[['top', 'right']].set_visible(False)

b = ax[1]
P = power(x)
z = np.array([power(draw(x, .15, rng)) for _ in range(300)])
b.fill_between(SP, np.percentile(z, 50, 0), np.percentile(z, 99.7, 0), color='#bbb', alpha=.5, lw=0,
               label='middle to 99.7% of a smoothed null')
b.plot(SP, P, color='#3b6fb6', lw=1.4)
b.axvline(D0, color='#c33', lw=1, ls=(0, (4, 3)))
b.text(D0 + .012, P.max() * .96, f'{D0:.4f}', color='#c33')
b.set_xlabel('spacing of the ladder, in ln(ratio)')
b.set_ylabel('power of a comb at that spacing')
b.set_title('one free spacing, scanned over its whole range', loc='left', fontsize=11)
b.legend(frameon=False, fontsize=9, loc='upper right')
b.spines[['top', 'right']].set_visible(False)

c = ax[2]
for m, col, lbl in ((~later, '#c87', 'the 35 the bands were drawn on'), (later, '#3b6fb6', 'the 57 gathered afterwards')):
    Q = power(x[m])
    c.plot(SP, Q, color=col, lw=1.4, label=f'{lbl} (peak {SP[Q.argmax()]:.4f})')
c.axvline(D0, color='#c33', lw=1, ls=(0, (4, 3)))
c.set_xlim(.09, .35)
c.set_xlabel('spacing of the ladder, in ln(ratio)')
c.set_ylabel('power')
c.set_title('the two halves of the sample, apart', loc='left', fontsize=11)
c.legend(frameon=False, fontsize=9)
c.spines[['top', 'right']].set_visible(False)

fig.tight_layout()
fig.savefig(OUT + '/spin-ladder.png', dpi=100, bbox_inches='tight')
print('wrote spin-ladder.png;  rung ratios',
      [round(float(np.exp(r)), 4) for r in rungs if .28 < np.exp(r) < 1.2])
