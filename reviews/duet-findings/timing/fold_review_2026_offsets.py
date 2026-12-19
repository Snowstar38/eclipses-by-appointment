"""Stars of the December 19 fold review (reviews/2026-12-19-dr4-fold-review) whose 2026 full-frame eclipse times
leave the line through their own QLP times by the same amount in two or more sectors.

Input: ffi-pixels/fold-review-ffi-residuals.csv (from ffi-pixels/fold_review_events.py): each accepted cube time
against the QLP-only line, with the line's propagated error and the time's own in quadrature. Per sector, the
weighted mean offset (error scaled by sqrt(reduced chi2), floor 0.3 min). A star is listed when at least two
sectors are off by >= 3 min and >= 5 sigma, all on the same side; eclipses longer than 12 h are left out.
Writes timing/fold-review-2026-offsets.csv. Run from the repository root:
python3 reviews/duet-findings/timing/fold_review_2026_offsets.py"""
import csv,json,sys,collections,os
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
base=os.path.join(HERE,'..','..','2026-12-19-dr4-fold-review')
resid=os.path.join(HERE,'..','ffi-pixels','fold-review-ffi-residuals.csv')
out=os.path.join(HERE,'fold-review-2026-offsets.csv')
lab={}
for fn,col in [('host-stars.csv','tier'),('probable-recheck.csv','outcome'),('confirmed-audit.csv','outcome')]:
    for r in csv.DictReader(open(f'{base}/{fn}')): lab.setdefault(r['tic'],[]).append((fn[:-4],r.get('row_id',''),r.get(col,'')))
ts={r['tic'] for r in csv.DictReader(open(f'{base}/timing-scatter.csv'))}
r=list(csv.DictReader(open(resid))); by=collections.defaultdict(list)
for x in r: by[x['tic']].append(x)
rows=[]
for t,L in by.items():
    if float(L[0]['T14_h'])>12: continue
    sec=collections.defaultdict(list)
    for x in L: sec[int(x['sector'])].append(x)
    means=[]
    for s,X in sec.items():
        res=np.array([float(x['resid_min']) for x in X]); err=np.array([float(x['err_min']) for x in X])
        w=1/err**2; m=(w*res).sum()/w.sum(); em=np.sqrt(1/w.sum())
        if len(X)>1: em*=max(1,np.sqrt(((res-m)**2*w).sum()/(len(X)-1)))
        means.append((s,m,max(em,0.3)))
    sig=[ (s,m,e) for s,m,e in means if abs(m)>=3 and abs(m/e)>=5]
    if len(sig)<2 or len({np.sign(m) for s,m,e in sig})>1: continue
    d=json.load(open(f'{base}/stars/{t}/phot.json')); g=d.get('gaia') or {}
    q=[e for e in d['events'] if e[5] and e[6]=='qlp']
    rows.append(dict(tic=t,P=round(d['P'],6),T14_h=round(d['T14_h'],2),depth_ppt=round(d['depth_ppt'],1),
        qlp_sectors='|'.join(sorted({str(e[4]) for e in q},key=int)),qlp_events=len(q),
        offsets_2026='; '.join(f's{s} {m:+.1f}+-{e:.1f}' for s,m,e in sorted(means)),
        gaia_P=g.get('P_gaia'),gaia_e=g.get('e'),in_review_timing_scatter='yes' if t in ts else '',
        rows='; '.join(':'.join(x) for x in lab.get(t,[]))))
rows.sort(key=lambda x:x['tic'])
with open(out,'w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows))
for x in rows: print(x)
