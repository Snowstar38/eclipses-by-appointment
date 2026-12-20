"""Check measured ephemerides and local dip shapes from the archived evidence alone."""
from pathlib import Path
import csv, json, math
import numpy as np
from eclib import trap

HERE=Path(__file__).resolve().parent

def shape(r,raw=False):
    y=np.array(r["fold_prim"],float)
    x=(np.arange(len(y))+.5)/len(y)*6-3
    if raw:
        y=np.array(r['fold_raw'],float)
        x=((np.arange(len(y))+.5)/len(y)-.5)*r['P']*24/r['T14_h']
    ok=np.isfinite(y)&(abs(x)<1.8)
    if 'secondary_fit' in r:
        sec=r['secondary_fit']
        delta=((x*r['T14_h']/24/r['P'] - sec['phase'] +.5)%1-.5)*r['P']*24
        ok&=(abs(delta)>.6*sec['T14_h'])
    if ok.sum()<12 or (ok & (abs(x)<.5)).sum()<4:return {}
    x=x[ok]; y=(1-y[ok])*1000
    m=np.array([np.ones_like(x),x,x*x]).T
    def fit(a):
        coef=np.linalg.lstsq(a,y,rcond=None)[0]
        err=y-a@coef
        return coef,np.mean(err*err)
    _,u=fit(m)
    full,v=fit(np.column_stack([m,trap(x,1,r['fin'])]))
    diff=len(y)*math.log(u/v)-math.log(len(y))
    return dict(delta_bic=diff,depth_ratio=full[-1]/r['depth_ppt'],shape_rms=np.sqrt(v)/r['depth_ppt'])

def ephemeris(r):
    good=[e for e in r['events'] if e['good']]
    assert len(good)==r['good_events']==len({e['n'] for e in good})
    assert len(r['events'])==r['covered_events']
    n,tc,et,amp=np.array([[e['n'],e['tc'],e['et'],e['amp']] for e in good],float).T
    w=1/np.maximum(et,.0002)
    x=np.column_stack([np.ones_like(n),n])
    def fit(design):
        a=w[:,None]*design
        b=tc*w
        coef=np.linalg.lstsq(a,b,rcond=None)[0]
        residual=tc-design@coef
        cov=np.linalg.inv(a.T@a)*max(1,np.sum((w*residual)**2)/max(1,len(n)-design.shape[1]))
        return coef,np.sqrt(cov.diagonal()),np.sqrt(np.mean(residual**2))*1440
    coef,err,rms=fit(x)
    assert abs(coef[0]-r['T0'])<1e-7 and abs(coef[1]-r['P'])<1e-7
    assert abs(err[1]-r['eP'])<1e-8 and abs(err[0]-r['eT0'])<1e-8
    assert abs(rms-r['timing_rms_min'])<1e-4
    info=dict(primaries=len(good),period_days=coef[1],epoch_btjd=coef[0],rms_min=rms,
              amplitude_scatter=np.std(amp),fraction=len(good)/len(r['events']),
              scan_ratio=r['scan']['snr']/max(1e-6,r['scan']['ctrl_max']))
    if min(sum(n%2==0),sum(n%2==1))>=3:
        co,er,_=fit(np.column_stack([x,n%2]))
        info.update(parity_offset_min=co[2]*1440,parity_z=co[2]/er[2])
    return info

def inspect(r):
    raw={'raw_'+k:v for k,v in shape(r,True).items()}
    return dict(tic=r['tic'],tier=r['tier'],**shape(r),**raw,**ephemeris(r))

def main():
    rows=[]
    for p in sorted((HERE/'stars').glob('*.json')):
        rec=json.loads(p.read_text(encoding='utf8'))
        if rec['status']=='ok':rows.append(inspect(rec))
    with (HERE/'checks.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
        w.writeheader(); w.writerows(rows)
    print('Verified',len(rows),'clocks.')

if __name__=='__main__':main()
