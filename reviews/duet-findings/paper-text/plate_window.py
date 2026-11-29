"""For each Table A1 system the paper detects on the Harvard plates (note HP), how far its
TESS ephemeris must be carried back to 1890-1990 and how large the propagated period error
becomes compared with the eclipse duration. Usage: python plate_window.py <repo root>"""
import re, html, sys
import numpy as np
root = sys.argv[1] if len(sys.argv) > 1 else '.'
s = open(f'{root}/paper.html').read()
def panel(a, b):
    seg = s[s.index(f'<b>Table {a}.</b>'):s.index(f'<b>Table {b}.</b>')]
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', seg, flags=re.S)
    out = {}
    for r in rows:
        c = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<sup>.*?</sup>', '', x)))).strip()
             for x in re.findall(r'<td[^>]*>(.*?)</td>', r, flags=re.S)]
        if c and re.fullmatch(r'A\d+', c[0]): out[c[0]] = c
    return out
b = panel('A1b', 'A1c')
cc = panel('A1c', 'A1d')
dseg = s[s.index('<b>Table A1d.</b>'):]
dseg = dseg[:dseg.index('</table>')]
notes = {}
for r in re.findall(r'<tr[^>]*>(.*?)</tr>', dseg, flags=re.S):
    c = [html.unescape(re.sub(r'<[^>]+>', ' ', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, flags=re.S)]
    if c and re.fullmatch(r'A\d+', c[0]): notes[c[0]] = c[1] if len(c) > 1 else ''
num = lambda x: float(re.match(r'\d+\.?\d*', x).group())
hp = [k for k, v in notes.items() if re.search(r'\bHP\b', v)]
print(len(hp), 'systems carry HP:', ' '.join(hp))
print(f"{'lab':5} {'P':>11} {'sigP':>9} {'dur_h':>6} {'N(1940)':>7} {'N*sigP_h':>8} {'ratio':>6} {'N(1890)':>7} {'ratio1890':>9}")
res = []
for k in hp:
    P = num(b[k][1]); m = re.search(r'±\s*([\d.]+)', b[k][1]); sP = float(m.group(1)) if m else np.nan
    T0 = num(b[k][2]); dur = cc[k][3] if len(cc[k]) > 3 and cc[k][3] else ''
    dur = num(dur) if dur else np.nan
    N40 = (T0 - 2429630.0) / P; N90 = (T0 - 2411368.0) / P      # 1940 Jan 1, 1890 Jan 1
    e40 = N40 * sP * 24; e90 = N90 * sP * 24
    res.append((k, P, sP, dur, N40, e40, e40 / dur, N90, e90 / dur))
    print(f"{k:5} {P:11.7f} {sP:9.7f} {dur:6.1f} {N40:7.0f} {e40:8.2f} {e40/dur:6.2f} {N90:7.0f} {e90/dur:9.2f}")
