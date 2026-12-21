"""Reconcile one row per staged target. Read the parent reviews as frozen inputs."""
import csv
from collections import Counter,defaultdict
from pathlib import Path
def read(path):
 with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def keyed(path):
 rows=read(path)
 out={r['tic']:r for r in rows}
 assert len(rows)==len(out),path
 return out
def write(path,ls):
 with path.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,list(ls[0]),lineterminator='\n')
  w.writeheader()
  w.writerows(ls)
def evaluate(here,root):
 stage=root/'2026-12-20-next-400'
 stars=keyed(stage/'queue.csv')
 v=keyed(root/'2026-12-20-next-400-second-look/verdicts.csv')
 p=keyed(here/'timing/timing.csv')
 h=keyed(here/'placement/hosts.csv')
 c=keyed(here/'catalogs/screen.csv')
 old=keyed(stage/'catalogs/register.csv')
 g={r['tic']:r for r in read(here/'followup/gaia-g.csv') if r['role']=='target'}
 assert list(stars)==list(v) and len(stars)==400
 assert set(stars)==set(h)==set(c)==set(p)
 results={}
 for t,x in stars.items():
  assert x['dr4_id']==v[t]['gaia_dr4']==h[t]['gaia_dr3']==c[t]['gaia_dr3']
  ph,host,credit=p[t],h[t],c[t]
  initial=v[t]['verdict']
  grade=('hold','probable','confirmed')
  ceiling=min(ph['tier'],host['host_tier'],key=grade.index)
  assert initial in ('confirmed','probable','hold') or ceiling=='hold'
  note=[]
  prior=credit['prior'] or 'No earlier public eclipse candidate found within the recorded coverage.'
  flag='known signal' if credit['known_eb']=='1' else 'earlier flag' if credit['candidate']=='1' else 'no flag found'
  if t in old:
   assert old[t]['count_addition']=='false'
   prior+=f" Earlier internal review {old[t]['review_id']} was uncounted."
  # Keep limits from the preceding catalogue screen even when a second minimum was timed.
  if ceiling=='confirmed' and (int(ph['primary_events'])<4 or int(ph['sectors'])<2):
   ceiling='probable'
   note.append('Fewer than four primary timings or fewer than two timed sectors. Secondary timings do not replace primaries for this cut.')
  if ceiling=='confirmed' and int(host['n_good_sectors'])<2:
   ceiling='probable'
   note.append('Fewer than two supporting sector images.')
  if ceiling!='hold' and host['min_median_target_share'] and float(host['min_median_target_share'])<.5:
   if t=='144873362' and int(g[t]['full_cycles_above_3mad'])>=2:
    ceiling='probable'
    note.append('TESS alone is ambiguous. The three faintest Gaia G visits are in eclipse on two cycles, supporting the target.')
   else:
    ceiling='hold'
    note.append('A rival takes more than half the median two-source signal. Attribution remains open.')
  cautions={
   '127799366':'After masking the separate 1.646-day signal the reviewers estimate a fold signal-to-noise ratio near 14. Later aperture deficits vary.',
   '128063701':'A star 4.6 arcsec away can supply the missing light and nearly matches the image profile in both sectors. The two-star fit favours the target.',
   '279283978':'A slightly brighter neighbour at 5.34 arcsec fits nearly as well in two sectors. The target share falls to 0.48 in sector 55.'}
  if t in cautions and ceiling!='hold':
   ceiling='probable'
   note.append(cautions[t])
  if ceiling!='hold' and initial=='hold':
   ceiling='probable'
   note.append('Reconsidered after the second look. Use the wider orbit tolerance only.')
  if ceiling=='probable' and not (ph['reason'] or host['host_tier']=='probable' or note):
   note.append('Retain the second-look confidence limit. '+v[t]['reason'])
  if t in ('239208882','428067995'):
   note.append('Variable timings. Treat the linear period and epoch as a reference only.')
  if t=='239208882':note.append('Four Gaia G visits near extrapolated primary times show no deep deficit. Over 61 to 102 cycles the formal timing drift spans hours.')
  if t=='1340608':
   note.append('The sector 99 aperture deficit is nearly twice that in sector 89.')
  if t=='143047115':
   note.append('Aperture depths decline across three sectors. A constant depth is a poor description.')
  if t=='300394159':
   note.append('The full eclipse window includes seven Gaia G deficits over three cycles. The brighter neighbour stays close to its usual brightness.')
  if t=='453051078':
   note.append('Gaia G places three core deficits on the target. TESS cannot cleanly separate the close pair.')
  outcome='recovery' if flag=='known signal' else ceiling
  results[t]=dict(tic=t,gaia_dr3=x['dr4_id'],rank=x['rank'],batch=x['batch'],second_look=initial,timing=ph['tier'],placement=host['host_tier'],gaia_g=g.get(t,{}).get('result','no test'),physical=ceiling,outcome=outcome,review_id='',credit=flag,prior=prior,gaps=credit['gaps'],timing_note=ph['reason'],host_note=host['host_note'],decision_note=' '.join(note),previous_review=old.get(t,{}).get('review_id',''))
 order=sorted([t for t in results if results[t]['outcome'] in ('confirmed','probable')],key=lambda t:(results[t]['outcome'],int(t)))
 for i,t in enumerate(order,3285):results[t]['review_id']=f'R{i}'
 return results,order
if __name__=='__main__':
 here=Path(__file__).resolve().parent
 a,order=evaluate(here,here.parent)
 assert list(a.values())==read(here/'decisions.csv')
 assert [r for r in a.values() if not r['review_id']]==read(here/'excluded.csv')
 assert [(t,a[t]['review_id'],a[t]['outcome']) for t in order]==[(r['tic'],r['review_id'],r['tier']) for r in read(here/'host-stars.csv')]
 print('400 decisions reproduced',Counter(r['outcome'] for r in a.values()))
