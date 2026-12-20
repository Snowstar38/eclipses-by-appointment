"""Second reduction at the preselected QLP times of TIC 198181362."""
from pathlib import Path
from collections import defaultdict
import csv,sys
import numpy as np
from astropy.io import fits
import hashlib
from base import here,read,savecsv
tic='198181362'
p=next(r for r in read(here/'timing/phot.csv') if r['tic']==tic)
T,P,S=map(float,(p['epoch_btjd'],p['period_days'],p['secondary_phase']))
def extract(folder):
 out=[]; files=[]
 for file in sorted(folder.glob('*.fits')):
    with fits.open(file) as hd:
        assert hd[0].header['TICID']==int(tic)
        sec=hd[0].header['SECTOR']
        a=hd[1].data
        t=a['TIME']
        mask=(a['QUALITY']==0)&np.isfinite(t+a['SAP_FLUX']+a['PDCSAP_FLUX'])
        files.append(dict(sector=sec,file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),crowdsap=hd[1].header.get('CROWDSAP')))
        for name,s in [('primary',0),('secondary',S)]:
            for n in range(int(np.nanmin((t-T)/P))-2,int(np.nanmax((t-T)/P))+3):
                x=(t-(T+(n+s)*P))*24
                k=mask&(abs(x)<=29)
                for i in np.flatnonzero(k):
                    out.append(dict(sector=sec,kind=name,cycle=n,dt_h=f'{x[i]:.7f}',sap=str(a['SAP_FLUX'][i]),pdc=str(a['PDCSAP_FLUX'][i])))
 savecsv(here/'spoc-windows.csv',out)
 savecsv(here/'spoc-files.csv',files)
def measure():
 groups=defaultdict(list)
 for r in read(here/'spoc-windows.csv'):
    groups[int(r['sector']),r['kind'],int(r['cycle'])].append(r)
 out=[]
 for (sec,name,n),g in groups.items():
    data=np.array([[float(r[k]) for k in ('dt_h','sap','pdc')] for r in g])
    for offset in [-16,0,16]:
        x=data[:,0]-offset
        sides=(abs(x)>4.5)&(abs(x)<=12)
        core=abs(x)<=1
        if core.sum()<3 or min((sides&(x<0)).sum(),(sides&(x>0)).sum())<6:continue
        if not (x[core].min()<0<x[core].max()):continue
        row=dict(sector=sec,kind=name,cycle=n,offset_h=offset,points=sum(core),btjd=f'{T+(n+(S if name=="secondary" else 0))*P+offset/24:.5f}')
        for col,k in [(1,'sap'),(2,'pdc')]:
            f=data[:,col]
            use=sides.copy()
            for _ in range(3):
                trend=np.polyval(np.polyfit(x[use],f[use],2),x)
                resid=(1-f/trend)*1000
                use=sides&(abs(resid)<max(1,6*np.median(abs(resid[use]))))
            row[k+'_ppt']=round(np.median(resid[core]),3)
        out.append(row)
 savecsv(here/'spoc-depths.csv',out)
 for sec in sorted(set(r['sector'] for r in out)):
    print(sec,[round(float(r['sap_ppt']),1) for r in out if r['sector']==sec and r['kind']=='primary' and not r['offset_h']],[round(float(r['sap_ppt']),1) for r in out if r['sector']==sec and r['kind']=='secondary' and not r['offset_h']])
if __name__=='__main__':
 if len(sys.argv)>1:extract(Path(sys.argv[1]))
 measure()
