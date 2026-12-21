"""Compare the adopted clocks to Gaia G transits and later TESS Full Frame Images."""
from pathlib import Path
from collections import defaultdict,Counter
from astropy.time import Time
import numpy as np
from measure import sample,save,here
import csv,sys
stage=Path(sys.argv[1]) if len(sys.argv)>1 else here.parents[1]/'2026-12-20-next-400'
def read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
timing={r['tic']:r for r in read(here.parent/'timing/timing.csv')}
def clock(r):
 return [float(r[k]) for k in ('period_days','epoch_btjd','duration_h')]
def gtest():
 groups=defaultdict(list)
 for r in read(stage/'trial/visits.csv'):groups[r['tic'],r['source_id'],'target'].append(r)
 rivals={'469102517125138176': '372441593', '5890304830541154560': '144873362', '5890304830541156480': '144873362'}|{'957955110632453632': '190223929', '6644446146447572096': '406115330', '283277630322574336': '70663347', '3026047765636424576': '12036590', '5716987713101073280': '783534152', '5716987713101071872': '783534152', '5619290500035391232': '349208988', '5619290500040194304': '349208988', '5619290500035391104': '349208988', '5619290500035388928': '349208988', '5712031630080567296': '140679584', '6750715113501093632': '444131502', '6750715113503547136': '444131502'}|{'5348357370238865536':'300394159','3851183924625606272':'453051078','5681210498076558080':'1340608'}
 for r in read(here/'neighbour-visits.csv'):groups[rivals[r['dr3_source_id']],r['source_id'],'neighbour'].append(r)
 results=[];near=[]
 for (tic,sid,kind),rows in groups.items():
  r=timing[tic]
  if not all(r.get(k) for k in ('period_days','epoch_btjd','duration_h')):continue
  p,e,h=clock(r)
  data=np.array([[float(v[k] or 'nan') for k in ('g_obs_time','g_mag','g_n_obs')] for v in rows])
  data=data[(data[:,2]>=5)&np.isfinite(data).all(axis=1)]
  if len(data)<10:continue
  a=Time(data[:,0]+2455197.5,scale='tcb',format='jd').tdb.jd-2457000
  f=10**(-.4*(data[:,1]-np.median(data[:,1])))
  n=np.rint((a-e)/p).astype(int)
  dx=(a-e-n*p)*24
  outside=np.abs(dx)>.7*h
  if r['secondary_phase']:
   x=(a-e-p*float(r['secondary_phase'])+p/2)%p-p/2
   outside&=np.abs(x)*24>.7*h
  if sum(outside)<8:continue
  y=(1-f/np.median(f[outside]))*1000
  sigma=max(1.5,1.4826*np.median(abs(y[outside])))
  def field(w):
   m=abs(dx)<=h*w
   nh=len(set(n[m&(y>=3*sigma)]))
   return int(sum(m)),nh,round(float(np.median(y[m])),3) if m.any() else ''
  count,cycles,med=field(.25)
  total,allcycles,allmed=field(.5)
  label='no core visit' if not count else 'inconclusive'
  if cycles>=2 and med>=3*sigma:label='repeat deficit'
  elif cycles:label='single-cycle or inconsistent deficit'
  d=dict(tic=tic,source_id=sid,role=kind)
  results.append(dict(**d,good_visits=len(y),core_visits=count,core_median_ppt=med,scatter_ppt=round(float(sigma),3),cycles_above_3mad=cycles,full_visits=total,full_median_ppt=allmed,full_cycles_above_3mad=allcycles,result=label))
  for j in np.where(abs(dx)<.7*h)[0]:
   near.append(dict(**d,cycle=n[j],btjd=f'{a[j]:.8f}',hours_from_center=round(float(dx[j]),5),deficit_ppt=round(float(y[j]),3),in_core=int(abs(dx[j])<=.25*h)))
 save('gaia-g.csv',results)
 save('gaia-near.csv',near)
def later():
 results=[]
 with np.load(here/'later.npz',allow_pickle=False) as curves:
  for r in read(here/'later-fields.csv'):
   t,s=r['tic'],r['sector']
   q=timing[t]
   if not all(q.get(k) for k in ('period_days','epoch_btjd','duration_h')):continue
   p,e,h=clock(q)
   a,f,sky=curves[t+'_'+s].T
   keep=(f>0.2*np.median(f))&(sky<2.5*np.median(sky)+1)
   a,f=a[keep],f[keep]
   if len(a)<100:continue
   for n in range(int(np.ceil((min(a)-e)/p)),1+int(np.floor((max(a)-e)/p))):
    tc=e+p*n
    d,_=sample(a,f,tc,h)
    results.append(dict(tic=t,sector=s,cycle=n,center_btjd=round(tc,7),reference_hours=h,**d))
 save('later-windows.csv',results)
if __name__=='__main__':gtest();later()
