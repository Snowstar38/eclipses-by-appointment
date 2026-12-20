"""Compare the within-cycle spacing of the eclipses of TIC 198181362 in two extractions."""
import csv
from collections import defaultdict
import numpy as np
from growth import HERE, P, PH2, T0, TIC, trend, report, write

def measurements():
    data=defaultdict(dict)
    with (HERE/f'events-{TIC}.csv').open(encoding='utf8') as f:
        for r in csv.DictReader(f):
            if r['lag_min'] and int(r['sector'])>=75:
                key=int(r['n']),r['kind']
                data['qlp'][key]=dict(sector=int(r['sector']),**{k:float(r[k]) for k in
                    ('lag_min','lag_err_min','width_h','peak_ppt','peak_err_ppt','width_err_h')})
    groups=defaultdict(list)
    with (HERE.parent/'spoc-windows.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            sec=int(r['sector'])
            if sec>=75 and abs(float(r['dt_h']))<10:
                groups[sec,int(r['cycle']),r['kind']].append([float(r[col]) for col in ('dt_h','sap','pdc')])
    for (sec,n,k),group in groups.items():
        x,sap,pdc=np.array(group).T
        if len(x)<15:continue
        dt=np.median(np.diff(x))
        if min(sum(x<-4),sum(x>4))*dt<2.5 or sum(abs(x)<2)*dt<3.2:continue
        for src,y in [('spoc_sap',sap),('spoc_pdc',pdc)]:
            z,sig=trend(x,y,2)
            fit=report(x,z,np.full(len(z),sig),np.full(len(z),dt))
            if fit:data[src][(n,k)]=dict(sector=sec,**fit)
    return data

def main():
    data=measurements()
    fits=[]
    rows=[]
    for src,group in data.items():
        for (n,k),r in sorted(group.items()):
            t=T0+P*(n+(PH2 if k=='secondary' else 0))+r['lag_min']/1440.
            fits.append(dict(source=src,n=n,kind=k,btjd=t,**r))
            if k!='primary' or (n,'secondary') not in group:continue
            q=group[(n,'secondary')]
            lag=q['lag_min']-r['lag_min']
            nominal_err=np.hypot(q['lag_err_min'],r['lag_err_min'])
            row=dict(source=src,n=n,primary_sector=r['sector'],secondary_sector=q['sector'],
                     primary_lag_min=r['lag_min'],secondary_lag_min=q['lag_min'],
                     separation_h=PH2*P*24+lag/60.,relative_min=lag,formal_error_min=nominal_err,
                     phase=PH2+lag/(P*1440.))
            # Where the next primary is also measured, use it to set the local cycle length.
            if (n+1,'primary') in group:
                next_lag=group[(n+1,'primary')]['lag_min']
                row['local_phase']=row['phase']/(1+(next_lag-r['lag_min'])/(P*1440.))
            rows.append(row)
    write('timings',fits);write('separation',rows)
    for r in rows:
        print(r['source'],r['n'],r['primary_sector'],r['secondary_sector'],round(r['relative_min'],2),round(r['formal_error_min'],2),round(r['phase'],6),round(r.get('local_phase',np.nan),6))

if __name__=='__main__':main()
