"""The six sets of predicted eclipses around TIC 320524760."""
from base import *
sys.path.insert(0,str(here/'timing'))
import eclib as E
import numpy as np
tic='320524760'
p=json.load(open(here/'timing/stars/320524760.json'))
def extract():
 a=E.load_star(tic)
 x=(a['t']-p['T0'])/p['P']
 y,s=E.detrend(a['t'],a['f'],a['g'],abs((x+.5)%1-.5)<.11,1.5)
 rows=[]
 for i in range(6):
    k=(x-i+3)%6-3
    for j in range(-49,51):
        v=y[abs(k-j/100)<.005]*1000-1000
        rows.append(dict(slot=i,phase=j/100,flux_ppt=round(np.median(v),4),points=len(v)))
    ys=np.array([r['flux_ppt'] for r in rows[-100:]])
    print(i,ys.argmin()-49,np.round(ys.min(),2),np.round(ys[40:60:2],1))
 savecsv(here/'six.csv',rows)
if __name__=='__main__':extract()
