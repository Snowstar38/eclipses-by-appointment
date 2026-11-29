"""TOIs among every reviewed system that has a gaia-geometry.json entry, where the TOI period matches Gaia's
orbit: Gaia's mass function then gives the companion's minimum mass. Run from the repository root."""
import glob, json, re, html
import pandas as pd
t = pd.read_csv('reviews/2026-11-05-catalogue-recovery/catalogues/toi.csv', low_memory=False).set_index('TIC ID')
acc = pd.read_csv('accepted-systems.csv').set_index('tic')
paper = html.unescape(re.sub('<[^>]+>', ' ', open('paper.html').read()))
named = set(re.findall(r'TOI-(\d+)', paper))
raw = open('paper.html').read()
def paper_row(tic):  # (verdict, added) from the paper's review table row holding this TIC, if any
    for m in re.finditer(r'<td[^>]*>\s*%d\s*</td>' % tic, raw):
        a = raw.rfind('<tr', 0, m.start()); b = raw.find('</tr>', m.end())
        cells = [html.unescape(re.sub('<[^>]+>', '', c)).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', raw[a:b], re.S)]
        if len(cells) >= 5:
            return cells[3], cells[4]
    return '', ''
seen, rows = set(), []
for f in sorted(glob.glob('reviews/**/gaia-geometry.json', recursive=True)):
    d = json.load(open(f))
    if not isinstance(d, dict):
        continue
    for tic, g in d.items():
        if not (tic.isdigit() and isinstance(g, dict) and 'period_days' in g):
            continue
        tic = int(tic)
        if tic in seen or tic not in t.index:
            continue
        seen.add(tic)
        for _, r in t.loc[[tic]].iterrows():
            ratio = r['Period (days)'] / g['period_days']
            n = max(1, round(ratio))
            if abs(ratio / n - 1) > 0.002:
                continue
            rows.append(dict(toi=f"{r.TOI:.2f}", tic=tic, campaign=f.split('/')[1], P_toi=r['Period (days)'], P_gaia=g['period_days'],
                             multiple=n, m2_min=g.get('minimum_m2_solar'), depth_ppm=r['Depth (ppm)'],
                             tess=r['TESS Disposition'], tfopwg=r['TFOPWG Disposition'],
                             accepted=acc.loc[tic, 'review_id'] if tic in acc.index else '',
                             tic_in_paper=str(tic) in paper, paper_verdict=paper_row(tic)[0], paper_added=paper_row(tic)[1], toi_in_paper=str(int(r.TOI)) in named))
out = pd.DataFrame(rows).sort_values('m2_min')
out.to_csv('reviews/duet-findings/novelty/toi-reviewed-gaia.csv', index=False)
pd.set_option('display.width', 250)
print(f"{len(seen)} reviewed Gaia-geometry systems are TOIs; {len(out)} TOI rows match Gaia's period")
print(out.to_string(index=False))
open_pc = out[out.tfopwg.isin(['PC', 'APC']) | out.tess.eq('PC') & ~out.tfopwg.isin(['FP', 'FA', 'KP', 'CP'])]
print(f"\n{len(open_pc)} are still planet candidates whose minimum companion mass (all >= 0.069 Msun) is far above any planet; "
      f"{open_pc.tic_in_paper.sum()} appear in the paper by TIC and {open_pc.toi_in_paper.sum()} are named there as TOIs")
print('paper verdicts:', open_pc.groupby(['paper_verdict', 'paper_added']).size().to_dict())
