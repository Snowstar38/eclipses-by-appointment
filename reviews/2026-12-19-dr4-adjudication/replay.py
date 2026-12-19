"""Reconcile the three evidence streams by TIC with a separate credit decision."""
from base import *
import hashlib,html,re,subprocess,shutil
prev='8a937cbfec9e26261a025344ccf43dded04b945f'
review='reviews/2026-12-19-dr4-adjudication'
dest=repo/review
url='https://github.com/Snowstar38/eclipses-by-appointment/blob/main/'+review
method='Gaia DR4 spectroscopic-orbit period fold'
gm='Eclipse search of ground-survey spectroscopic binaries'
cohort='2026-12-19 eclipse review'
man='earlier public machine or TESS pipeline detection'
cb='no earlier eclipse candidate in the sources checked'
def index(path):
 a=read(here/path)
 z={r['tic']:r for r in a}
 assert len(z)==len(a)
 return z
P=index('orbits/physical.csv')
H=index('placement/hosts.csv')
C=index('catalogs/screen.csv')
D=index('tess.csv')
T=index('tces.csv')
G=index('gaia-g.csv')
assert all(set(j)==set(stars) for j in [P,H,C,D])
assert set(T)=={t for t in D if int(D[t]['dvt_count'])}
def decision(t):
 r,p,h,c,v=stars[t],P[t],H[t],C[t],D[t]
 assert r['gaia_dr3']==h['gaia_dr3']==c['gaia_dr3']
 tier=min([p['tier'],h['host_tier']],key=['hold','probable','confirmed'].index)
 g=G.get(t,{})
 if g.get('result')=='check weak core':tier='hold'
 prior=[c['candidate'],v['exofop']]
 if t in T:
  a=float(T[t]['first_tce_days'])
  ratio=a/float(p['period_days']) if p['period_days'] else 0
  flag='near P, P/2 or 2P' if min(abs(ratio/k-1) for k in [.5,1,2])<.005 else 'different period'
  prior.append(f"TESS validation record on this target, first threshold crossing examined at {a:.7f} d ({flag})")
 earlier=' | '.join(filter(None,prior))
 evidence=earlier or 'No earlier eclipse candidate found within the recorded coverage.'
 outcome='recovery' if c['known_eb'] else tier
 return dict(tic=t,gaia_dr3=r['gaia_dr3'],lane='ground-sb' if t in ground else 'dr4-orbit-fold',
  initial=r.get('tier',r.get('outcome','')),physical=p['tier'],placement=h['host_tier'],gaia_g=g.get('result','no test'),
  outcome=outcome,review_id='',credit='known signal' if c['known_eb'] else ('earlier flag' if earlier else 'no flag found'),
  prior=c['known_eb'] or evidence,gaps=c['gaps'],timing_note=p['reason'],host_note=h['host_note'])
A={t:decision(t) for t in stars}
order=sorted([t for t,q in A.items() if q['outcome'] in ['confirmed','probable']],key=lambda t:(A[t]['outcome'],t in ground,int(t)))
for i,t in enumerate(order,2021):A[t]['review_id']='R'+str(i)
n=len(order)
last='R'+str(2020+n)
conf=sum(A[t]['outcome']=='confirmed' for t in order)
prob=n-conf
ng=sum(t in ground for t in order)
known=sum(r['outcome']=='recovery' for r in A.values())
hold=len(A)-n-known
no=sum(A[t]['credit']=='no flag found' for t in order)
repeat=sum(A[t]['gaia_g']=='repeat deficit' for t in order)
def host(t):
 r,p,h,q=stars[t],P[t],H[t],A[t]
 population='Ground-survey spectroscopic binaries, November recheck' if t in ground else 'Gaia DR4 spectroscopic orbits with P < 20 d at 10 ≤ G < 13'
 status={'fold review':'Initial fold retained','new event fit':'Revised event fit','dip spacing, 2P open':'Dip spacing, double period still possible'}.get(p['period_basis'],p['period_basis'])+'.'
 if p['dphi'] and p['dP_sigma'] and abs(float(p['dP_sigma']))<=3.5:
  status+=f" Gaia DR4 {p['solution']} at {float(p['gaia_P']):.7f} d. ΔP = {float(p['dP_sigma']):+.2f}σ. Conjunction {p['conjunction']}, phase offset {float(p['dphi']):+.5f} ± {float(p['sigma_phase']):.5f}."
 elif p['dP_sigma']:
  status+=f" Gaia DR4 {p['solution']} at {float(p['gaia_P']):.7f} d does not pass the period test. The photometric signal cannot be assigned to that orbit here."
 desc='Recurring eclipses.'
 if p['secondary_phase']:desc+=f" Secondary estimate {float(p['secondary_depth_ppt']):.2f} ppt at phase {float(p['secondary_phase']):.5f}."
 evid=h['host_note']+' Gaia G check: '+q['gaia_g']+'.'
 return dict(tic=t,gaia_dr3=r['gaia_dr3'],ra_deg=r['ra_deg'],dec_deg=r['dec_deg'],tier=q['outcome'],lane=q['lane'],population=population,
  period_days=p['period_days'],epoch_btjd=p['epoch_btjd'],period_status=status,depth_ppt=p['depth_ppt'],primary_events=p['primary_events'],sectors=p['sectors'],
  claim_basis=cb if q['credit']=='no flag found' else man,prior_evidence=q['prior'],interpretation=desc+' '+p['reason'],evidence=evid,review_id=q['review_id'],
  period_err_days=p['period_err_days'],secondary_phase=p['secondary_phase'],secondary_depth_ppt=p['secondary_depth_ppt'],duration_h=p['duration_h'],
  timing_rms_min=p['timing_rms_min'],coverage_gaps=q['gaps'],gaia_g_mag=h['g'],
  tess_mag=str(json.loads((d/'stars'/t/'row.json').read_text('utf8')).get('tmag') or ''),
  dr4_solution=p['solution'],dr4_period_days=p['gaia_P'])
rows=[host(t) for t in order]
if __name__=='__main__':
 assert list(A.values())==read(here/'decisions.csv')
 assert rows==read(here/'host-stars.csv')
 print('Verified',n,'additions,',known,'recoveries and',hold,'holds.')
