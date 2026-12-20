"""Does the other telescope see missing light at the TESS times?"""
from collections import Counter, defaultdict
import csv
from pathlib import Path
here=Path(__file__).resolve().parent
def read(p):
 with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def savecsv(p,rows):
 with p.open("w",encoding="utf8",newline="") as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
  w.writeheader()
  w.writerows(rows)
stars={r["tic"]:r for r in read(here.parent/"queue.csv")}
import numpy as np
from astropy.time import Time
visits=defaultdict(list)
for row in read(here/'visits.csv'):visits[row['tic']].append(row)
def measure(t,r):
 if not visits[t] or not r.get('period_days'):return
 times,mag,n=[np.array([float(a[x] or 'nan') for a in visits[t]],float) for x in ('g_obs_time','g_mag','g_n_obs')]
 good=(n>=5)&np.isfinite(times+mag)
 if good.sum()<10:return
 times=Time(times[good]+2455197.5,format='jd',scale='tcb').tdb.jd-2457000
 f=10**(-.4*(mag[good]-np.median(mag[good])))
 P,T,d,e,depth=map(float,(r['period_days'],r['epoch_btjd'],r['duration_h'],r['period_err_days'],r['depth_ppt']))
 x=(times-T+P/2)%P-P/2
 ref=(abs(x)>d*.7/24)
 if r.get('secondary_phase'):
  dt=abs((x-P*float(r['secondary_phase'])+P/2)%P-P/2)
  ref&=(dt>float(phot[t]['secondary_duration_h'])*.7/24)
 if sum(ref)<10:return
 y=(1-f/np.median(f[ref]))*1000
 s=max(1.5,1.4826*np.median(abs(y[ref])))
 def check(phase):
  offset=times-T-P*phase
  center=abs((offset+P/2)%P-P/2)<=.25*d/24
  hits=center&(y>=3*s)
  cycles=len(set(np.round(offset[hits]/P)))
  dep=np.median(y[center]) if center.any() else None
  return center,hits,cycles,dep,cycles>=2 and dep>=3*s
 center,hits,cycles,dep,repeat=check(0)
 lag=max(abs(times-T))*e/P*24/d
 label='no core visit'
 if dep is not None:
  label='inconclusive'
  if repeat:label='repeat deficit'
  elif center.sum()>=3 and depth>10*s and dep<.2*depth and lag<.08:label='check weak core'
  elif hits.any():label='single-cycle or inconsistent deficit'
 controls=sum(check(k/100)[4] for k in range(1,100))
 info=dict(tic=t,gaia_id=stars[t]['dr4_id'],good_visits=len(f),core_visits=sum(center),core_median_ppt='' if dep is None else round(dep,2),scatter_ppt=round(s,2),cycles_above_3mad=cycles,max_period_drift_durations=round(lag,4),result=label,other_phases_of_99=controls)
 return info,[dict(tic=t,btjd=f'{bt:.7f}',hours_from_center=f'{dx*24:.4f}',deficit_ppt=f'{z:.2f}') for bt,dx,z in zip(times[center],x[center],y[center])]
if __name__=='__main__':
 phot={r['tic']:r for r in read(here/'phot.csv')}
 a=[];b=[]
 for r in read(here/'physical.csv'):
  pair=measure(r['tic'],r)
  if pair:a.append(pair[0]);b+=pair[1]
 print(len(a),Counter(i['result'] for i in a))
 savecsv(here/'gaia-g.csv',a)
 savecsv(here/'core.csv',b)
 for i in a:
  if i['result']=='check weak core':print(i,phot[i['tic']]['depth_ppt'])
