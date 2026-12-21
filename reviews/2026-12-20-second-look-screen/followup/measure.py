"""Fixed-window photometry. Run from any directory using only Python and NumPy."""
from pathlib import Path
import csv,math
import numpy as np
here=Path(__file__).resolve().parent
# Keep these predictions fixed even if later observations improve the fitted ephemeris.
clocks={'1340608':(7.830185323958591,3710.731381422189,3.0),
        '143047115':(13.87738694274398,3007.610258431016,9.0),
        '239208882':(17.093591339212658,2641.271441462775,4.0)}
def save(name,rows):
 with (here/name).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
  w.writeheader()
  w.writerows(rows)
def sample(times,flux,tc,hours):
 x=(times-tc)*24/hours
 a=(x>=-1.35)&(x<=-.70)
 b=(x>=.70)&(x<=1.35)
 c=abs(x)<=.2
 n=[int(m.sum()) for m in (a,c,b)]
 info=dict(before=n[0],core=n[1],after=n[2],deficit_ppt='',scatter_error_ppt='')
 if min(n[0],n[2])<3 or n[1]<2:return info,None
 # Interpolate between the two shoulder medians.
 x0,x1=[np.median(x[m]) for m in (a,b)]
 y0,y1=[np.median(flux[m]) for m in (a,b)]
 base=y0+(x-x0)/(x1-x0)*(y1-y0)
 sel=abs(x)<=1.35
 if min(base[sel])<=0:return info,None
 y=(1-flux[sel]/base[sel])*1e3
 scat=1.4826*np.median(np.abs(y[(a|b)[sel]]))
 err=1.253*scat*np.sqrt(1/n[1]+.25/n[0]+.25/n[2])
 info.update(deficit_ppt=round(float(np.median(y[c[sel]])),4),scatter_error_ppt=round(float(err),4))
 return info,(x[sel]*hours,y)
def panels():
 with np.load(here/'apertures.npz',allow_pickle=False) as curves:
  for name in curves.files:
   t,s=name.split('_')
   p,e,h=clocks[t]
   tt,ap3,ap5,sky=curves[name].T
   for j in range(math.ceil((min(tt)-e)/p),1+math.floor((max(tt)-e)/p)):
    tc=e+j*p
    for ap,f in ((3,ap3),(5,ap5)):
     row,window=sample(tt,f,tc,h)
     yield dict(tic=t,sector=int(s),cycle=j,center_btjd=round(tc,7),reference_hours=h,aperture=ap,**row),window
if __name__=='__main__':
 rows=[r for r,_ in panels()]
 save('windows.csv',rows)
 for r in rows:
  if r['aperture']==3:print(r['tic'],r['sector'],r['cycle'],r['before'],r['core'],r['after'],r['deficit_ppt'],r['scatter_error_ppt'])
