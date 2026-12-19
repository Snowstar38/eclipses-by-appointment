"""Fixed-ephemeris independent check on Gaia DR4 G visits."""
from base import *
import numpy as np
from astropy.time import Time
visits=defaultdict(list)
for row in read(here/'visits.csv'):visits[row['tic']].append(row)
def measure(t,r):
 if not visits[t] or not r.get('period_days'):return
 times,mag,n=[np.array([float(a[x] or 'nan') for a in visits[t]],float) for x in ('g_obs_time','g_mag','g_n_obs')]
 good=(n>=5)&np.isfinite(times+mag)
 times=Time(times[good]+2455197.5,format='jd',scale='tcb').tdb.jd-2457000
 f=10**(-.4*(mag[good]-np.median(mag[good])))
 P,T,d,e,depth=map(float,(r['period_days'],r['epoch_btjd'],r['duration_h'],r['period_err_days'] or 0,r['depth_ppt']))
 x=(times-T+P/2)%P-P/2
 ref=(abs(x)>d*.7/24)
 if r.get('secondary_phase'):
  dt=abs((x-P*float(r['secondary_phase'])+P/2)%P-P/2)
  ref&=(dt>d*.7/24)
 if sum(ref)<10:return
 y=(1-f/np.median(f[ref]))*1000
 s=max(1.5,1.4826*np.median(abs(y[ref])))
 center=abs(x)<=.25*d/24
 hits=center&(y>=3*s)
 nights=len(set(np.round((times[hits]-T)/P)))
 lag=max(abs(times-T))*e/P*24/d
 dep=np.median(y[center]) if center.any() else None
 label='no core visit'
 if dep is not None:
  label='inconclusive'
  if nights>=2 and dep>=3*s:label='repeat deficit'
  elif hits.any():label='single-cycle or inconsistent deficit'
  elif center.sum()>=3 and depth>10*s and dep<.2*depth and lag<.08:label='check weak core'
 info=dict(tic=t,gaia_id=stars[t]['gaia_dr3'],good_visits=len(f),core_visits=sum(center),core_median_ppt='' if dep is None else round(dep,2),scatter_ppt=round(s,2),cycles_above_3mad=nights,max_period_drift_durations=round(lag,4),result=label)
 return info,[dict(tic=t,btjd=f'{bt:.7f}',hours_from_center=f'{dx*24:.4f}',deficit_ppt=f'{z:.2f}') for bt,dx,z in zip(times[center],x[center],y[center])]
if __name__=='__main__':
 phys=here/'orbits/physical.csv'
 source={r['tic']:stars[r['tic']]|r for r in read(phys)} if phys.exists() else stars
 a=[];b=[]
 for t,r in source.items():
  pair=measure(t,r)
  if pair:a.append(pair[0]);b+=pair[1]
 print(len(a),Counter(i['result'] for i in a))
 savecsv(here/'gaia-g.csv',a)
 savecsv(here/'core.csv',b)
 for i in a:
  if i['result']=='check weak core':print(i,stars[i['tic']]['depth_ppt'])
