"""Independent checks of the archived folds and times. Run from this directory."""
import csv,json,math,sys
from adjudicate import choose,vet
from pathlib import Path
import numpy as np

def read(p):
    with open(p,encoding='utf-8-sig') as f: return list(csv.DictReader(f))

def write(p,data):
    with open(p,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n')
        w.writeheader()
        for r in data:
            w.writerow({k:format(v,'.10g') if isinstance(v,float) else v for k,v in r.items()})

def wrap(x):
    return (x+.5)%1-.5

def conj(q,side):
    P,e,omega,Tp=q
    v=(np.pi/2 if side=='A' else 3*np.pi/2)-omega
    E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2))
    return Tp+((E-e*np.sin(E))/(2*np.pi)%1)*P

def orbit(row,p):
    q,err=np.array([[float(row[k]),float(row[k+'_error'])] for k in ('period','eccentricity','arg_periastron','t_periastron')]).T
    q[2]=np.deg2rad(q[2])
    err[2]=np.deg2rad(err[2])
    q[3]+=936.875
    C=np.eye(4)
    for j in range(1,4):
        for i in range(j): C[i,j]=C[j,i]=float(row[f'corr_{i}{j}'])
    vals,vecs=np.linalg.eigh(C)
    assert min(vals)>-1e-5
    normal=np.random.default_rng(20261219+int(row['tic'])).normal(size=(4,20000))
    draws=q[:,None]+err[:,None]*((vecs*np.sqrt(np.maximum(vals,0))) @ normal)
    draws=draws[:,(draws[1]>=0)&(draws[1]<1)&(draws[0]>0)]
    P=q[0]
    # Compare the projection at periastron to the nearest conjunction.
    n=round((q[3]-p['T0'])/p['P'])
    te=p['T0']+n*p['P']
    d={s:wrap((te-conj(q,s))/P) for s in 'AB'}
    s=min(d,key=lambda x:abs(d[x]))
    other='B' if s=='A' else 'A'
    delta=wrap((te-conj(draws,s))/draws[0]-d[s])
    lo,hi=np.percentile(delta,[15.87,84.13])
    sig=(hi-lo)/2
    tsig=math.hypot(p['eT0'],n*p['eP'])/P
    combined=math.hypot(sig,tsig)
    phase=(conj(q,other)-conj(q,s))/P%1
    diff=wrap((conj(draws,other)-conj(draws,s))/draws[0]-phase)
    sig2=np.diff(np.percentile(diff,[15.87,84.13]))[0]/2
    sec=p.get('secondary_fit') if p.get('secondary_detected') else None
    return dict(solution=row['solution'],gaia_P=P,gaia_eP=err[0],dP_sigma=(p['P']-P)/math.hypot(err[0],p['eP']),
                conjunction=s,dphi=d[s],sigma_orbit=sig,sigma_tess=tsig,sigma_phase=combined,z_phase=d[s]/combined,
                predicted_secondary=phase,sigma_separation=sig2,secondary_delta=wrap(sec['phase']-phase) if sec else None,
                samples=draws.shape[1])

def clock(p):
    events=[ev for ev in p['events'] if ev[5]]
    cyc,t,sd,amp,sector=np.array([ev[:5] for ev in events]).T
    assert len(cyc)==len(set(cyc)) and np.all(np.rint((t-p['T0'])/p['P'])==cyc)
    assert len(cyc)>=2
    def line(mask):
        n=cyc[mask]
        w=np.maximum(sd[mask],0.0002)**-2
        z=np.average(n,weights=w)
        T=np.average(t[mask],weights=w)
        P=np.sum((n-z)*(t[mask]-T)*w)/np.sum((n-z)**2*w)
        r=t[mask]-(T+P*(n-z))
        e=math.sqrt(max(1,np.sum(w*r*r)/max(1,len(n)-2))/np.sum((n-z)**2*w))
        return P,e,T-P*z,1440*np.sqrt(np.mean(r*r))
    P,e,T,rms=line(np.ones(len(t),bool))
    alt={}
    for parity in (0,1):
        mask=cyc%2==parity
        y=amp[mask]
        alt[f'n{parity}']=len(y)
        alt[f'depth{parity}']=np.median(y)*p['depth_ppt'] if len(y) else None
        if len(y)>=2:
            Pa,ea,Ta,ra=line(mask)
            alt.update({f'P{parity}':2*Pa,f'eP{parity}':2*ea,f'T{parity}':Ta+parity*Pa,f'rms{parity}':ra})
    return dict(n_used=len(cyc),n_tabled=p['good_events'],refit_P=P,refit_eP=e,refit_T=T,refit_rms_min=rms,
                dP_refit_sigma=(P-p['P'])/max(e,p['eP']),**alt)

def shape(p):
    x=(np.arange(60)+.5)/10-3
    y=np.array(p['fold_prim'],float)*1000
    m=np.isfinite(y)&(abs(x)<1.8)
    # Avoid the other eclipse where the 3-duration panel includes it.
    sf=p.get('secondary_fit') if p.get('secondary_detected') else None
    if sf and abs(wrap(sf["phase"]))*24*p["P"]>p["T14_h"]: m&=np.abs(wrap(x*p['T14_h']/(24*p['P'])-sf['phase']))*24*p['P']>sf['T14_h']*.65
    x=x[m]
    y=y[m]-1000
    trap=np.clip((.5-np.abs(x))*2/p['fin'],0,1)
    base=np.column_stack([np.ones_like(x),x,x*x])
    def fit(X):
        b=np.linalg.lstsq(X,y,rcond=None)[0]
        return b,float(np.sum((y-X@b)**2))
    _,rss0=fit(base)
    coef,rss=fit(np.column_stack([base,-trap]))
    delta=len(x)*math.log(max(1e-12,rss0)/max(1e-12,rss))-math.log(len(x))
    return dict(shape_bins=len(x),shape_delta_bic=delta,shape_depth_ratio=coef[-1]/p['depth_ppt'],
                fractional_duration=p['T14_h']/(24*p['P']),fold_snr=p['depth_snr'],
                odd_even_sigma=(p.get('odd_even') or {}).get('sigma'))

def process(review):
    inputs={x['tic']:x for x in read('orbit-inputs.csv')}
    alias={x["tic"]:x for x in read("alias-clocks.csv")}
    out=[]
    for x in read(review/'host-stars.csv')+read(review/'ground-survey.csv'):
        t=x['tic']
        ground='outcome' in x
        d=dict(tic=t,lane='ground' if ground else 'dr4',tier=x.get('tier','hold'),reason='')
        out.append(d)
        f=review/'stars'/t/'phot.json'
        if not f.exists():
            d['reason']=x['outcome']
            continue
        p=json.loads(f.read_bytes())
        d.update(shape(p))
        d.update(clock(p))
        test=choose(x,p,d)
        if t in alias:
            alt=alias[t]
            d.update(alt)
            d["period_basis"]="new event fit"
            test=dict(P=float(alt["period_days"]),eP=float(alt["period_err_days"]),T0=float(alt["epoch_btjd"]),
                      eT0=float(alt["epoch_err"]),secondary_detected=bool(alt["secondary_phase"]),
                      secondary_fit={"phase":float(alt["secondary_phase"] or 0)})
        if t in inputs:
            d.update(orbit(inputs[t],test))
            if not ground:
                assert abs(d['gaia_P']-p['gaia']['P_gaia'])<1e-7
        else: assert ground
        vet(x,p,d)
    write('physical.csv',out)

if __name__=='__main__':
    process(Path(sys.argv[1]))
