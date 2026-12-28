"""Is the ladder in the ratio, or in some other mix of the two periods?

ln(ratio) is ln(wave) - ln(period): one line through the plane of the two
periods. If the ladder belongs to the ratio, the comb should be sharpest along
exactly that line and fade as the line is turned. If it is sharpest somewhere
else, the quantity that is laddered is not the ratio.
"""
import numpy as np, pandas as pd

HERE = __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0] + '/../duet-findings/faint-giants'
D0 = .1770
SP = np.linspace(.06, .60, 1351)


def power(x, sp):
    return np.array([abs(np.exp(2j * np.pi * x / d).sum()) ** 2 / len(x) for d in np.atleast_1d(sp)])


def main():
    u = pd.read_csv(HERE + '/giant-spins.csv')
    v = u[(u.ratio > .28) & (u.ratio < 1.2)
          & (np.minimum.reduce([abs(u.ratio - 1), abs(2 * u.ratio - 1), abs(3 * u.ratio - 1)]) >= .03)]
    lw, lp = np.log(v.wave.values), np.log(v.period.values)

    print('  turning the line, from ln(wave) alone to ln(period) alone')
    print('   a*ln(wave) + b*ln(period)      best spacing   power   at the ratio ladder 0.1770')
    rows = []
    for th in np.arange(0, 181, 7.5):
        a, b = np.cos(np.radians(th)), -np.sin(np.radians(th))
        x = a * lw + b * lp
        # turning the line shortens the projection of ln(ratio) onto it, so the
        # spacing a given ladder would show at shortens by the same factor
        n = np.hypot(a, b) / np.sqrt(2)
        P = power(x, SP * n)
        lbl = f'{a:+.3f} ln(wave) {b:+.3f} ln(period)'
        rows.append((th, lbl, SP[P.argmax()], P.max(), power(x, D0 * n)[0]))
    for th, lbl, s, p, p0 in rows:
        mark = '   <- the ratio' if abs(th - 45) < 1 else ''
        print(f'  {lbl:<32} {s:.4f}   {p:5.2f}   {p0:5.2f}{mark}')

    print('\n  a finer turn near the ratio')
    for th in np.arange(33, 58, 1.5):
        a, b = np.cos(np.radians(th)), -np.sin(np.radians(th))
        x = a * lw + b * lp
        n = np.hypot(a, b)
        P = power(x, SP * n)
        print(f'   {th:5.1f} deg  (b/a {b / a:+.3f})   best {SP[P.argmax()]:.4f}  power {P.max():5.2f}'
              f'   at 0.1770 {power(x, D0 * n)[0]:5.2f}')


if __name__ == '__main__':
    main()
