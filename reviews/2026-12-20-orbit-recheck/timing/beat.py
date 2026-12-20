"""TIC 14257439. Test if a wave between eclipses can mimic alternating eclipse times."""
import json, csv, math
import numpy as np
from astropy.timeseries import LombScargle
from scipy.optimize import minimize_scalar
import eclib as E
from summarize import HERE, save

tic='14257439'
r=json.loads((HERE/f'stars/{tic}.json').read_text())
P,T0,T14=r['P'],r['T0'],r['T14_h']/24
data=E.load_star(tic)
t,f,g,s=[data[k] for k in ('t','f','g','s')]
ph=E.phase(t,P,T0)
ooe=(abs(ph)>.075)&(abs(ph)<.425)
table=[]
def model(i,freq=None):
    tt=t[i]-t[i].mean()
    w=[(g[i]==k) for k in np.unique(g[i])]
    w.extend(fn(2*np.pi*ph[i]*order) for fn in (np.sin,np.cos) for order in (1,2,3))
    if freq is not None:w.extend(fn(2*np.pi*tt*freq) for fn in (np.sin,np.cos))
    m=np.array(w).T
    ok=ooe[i].copy()
    for _ in range(3):
        co=np.linalg.lstsq(m[ok],f[i][ok],rcond=None)[0]
        resid=f[i]-m@co
        err=1.4826*np.median(abs(resid[ok]))
        ok=ooe[i]&(abs(resid)<5*err)
    return resid,ok,co[-2:],m[:,-2:]@co[-2:]

def timing(y):
    sig=np.ones(len(y))
    for sec in np.unique(s):
        j=(s==sec)
        sig[j]=1.4826*np.median(abs(y[j&ooe]-np.median(y[j&ooe])))
    events=E.event_times(t,y,sig,P,T0,r['depth_ppt']/1e3,T14,r['fin'])
    epochs={e['n']:e for e in r['events'] if e['good']}
    ev=[e for e in events if e['n'] in epochs]
    assert len(ev)==len(epochs)
    return np.array([epochs[e['n']]['sector'] for e in ev]),np.array([e['n'] for e in ev]),np.array([e['tc'] for e in ev]),np.array([e['amp'] for e in ev])

def differences(n,tc,a):
    dt=(tc-T0-P*n)*1440
    return (np.mean(dt[n%2==1])-np.mean(dt[n%2==0]),
            (np.mean(a[n%2==1])-np.mean(a[n%2==0]))*r['depth_ppt'],np.std(dt))

def main():
    base=f.copy()
    corrected=f.copy()
    stats={}
    for sec in np.unique(s):
        i=s==sec
        res,ok,_,_=model(i)
        freq=np.arange(.05,10,.0005)
        power=LombScargle(t[i][ok],res[ok]).power(freq,method='fast')
        f0=freq[np.argmax(power)]
        def cost(w):
            vals,_,_,_=model(i,w)
            return np.mean(vals[ok]**2)
        w=minimize_scalar(cost,bounds=(f0-.01,f0+.01),method='bounded').x
        res2,ok2,co,wave=model(i,w)
        stats[sec]=dict(sector=sec,frequency_per_d=w,cycles_per_orbit=w*P,semi_amplitude_ppt=np.linalg.norm(co)*1e3)
        base[i]=1+res
        corrected[i]=1+res2
    S,n,tc,a=timing(base)
    _,n2,tc2,a2=timing(corrected)
    assert np.array_equal(n,n2)
    for sec in np.unique(s):
        i=sec==S
        d0,w0,q0=differences(n[i],tc[i],a[i])
        d1,w1,q1=differences(n[i],tc2[i],a2[i])
        table.append(dict(**stats[sec],n=i.sum(),lag_min=d0,clean_lag_min=d1,depth_diff_ppt=w0,clean_depth_diff_ppt=w1,rms_min=q0,clean_rms_min=q1))
    save('beat-14257439.csv',table)
    print('mean lag / depth diff / rms',differences(n,tc,a),'after',differences(n,tc2,a2))

if __name__=='__main__':main()
