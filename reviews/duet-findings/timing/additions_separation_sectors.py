"""Per-sector primary and secondary eclipse times for the December 19 additions with a kept secondary (template shift of the folded QLP eclipse, linear local baseline, both ingress and egress covered). Writes additions-separation-sectors.json; additions_separation_epochs.py tests it. QLP from the public bucket through ../ffi-pixels/qlp_lc.py."""
import os,sys,csv,json,concurrent.futures as cf
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..')
sys.path.insert(0,os.path.join(ROOT,'reviews','duet-findings','ffi-pixels')); import qlp_lc as q
A=os.path.join(ROOT,'reviews','2026-12-19-dr4-adjudication')
host={r['tic']:r for r in csv.DictReader(open(os.path.join(A,'host-stars.csv'),encoding='utf-8-sig'))}
def sectors_of(h): return sorted({int(s) for s in h['sectors'].split('|') if s and int(s)<=98})
def load(tic,secs):
    out=[]
    for s in secs:
        p=q.fetch(s,int(tic))
        if not p: continue
        d=q.read(p,cols=('TIME','KSPSAP_FLUX','SAP_FLUX','QUALITY'))
        k='KSPSAP_FLUX' if 'KSPSAP_FLUX' in d else 'SAP_FLUX'
        ok=np.isfinite(d['TIME'])&np.isfinite(d[k])&(d['QUALITY']==0)
        if ok.sum()<100: continue
        out.append((s,d['TIME'][ok],d[k][ok]/np.median(d[k][ok])))
    return out
def template(dt,f,half,nb):
    b=np.linspace(-half,half,nb+1); i=np.digitize(dt,b)-1
    m=np.array([np.median(f[i==j]) if (i==j).sum()>=3 else np.nan for j in range(nb)])
    c=0.5*(b[1:]+b[:-1]); g=np.isfinite(m); return c[g],m[g]
def shift(dt,f,tc,tm,half,w):
    """time shift of the data against the template by chi2 scan; error from the curvature, scaled by reduced chi2"""
    sel=np.abs(dt)<half*0.9
    if sel.sum()<20 or len(tc)<10: return None
    x,y=dt[sel],f[sel]
    occ=np.histogram(x,bins=np.linspace(-0.6*w,0.6*w,25))[0]
    if np.mean(occ>=3)<0.95: return None        # both ingress and egress covered
    # local linear baseline from points outside eclipse
    oot=np.abs(x)>w*0.75
    if oot.sum()<8: return None
    trial=np.linspace(-w*0.15,w*0.15,121); chi=[]
    for s in trial:
        mod=np.interp(x-s,tc,tm)
        r=y-mod; A=np.vstack([np.ones_like(x),x]).T
        coef,*_=np.linalg.lstsq(A[oot],r[oot],rcond=None); r=r-A@coef
        chi.append(np.sum(r*r))
    chi=np.array(chi); k=np.argmin(chi)
    if k in (0,len(trial)-1): return None
    sig2=chi[k]/(sel.sum()-3)
    a=np.polyfit(trial[max(0,k-6):k+7],chi[max(0,k-6):k+7]/sig2,2)
    if a[0]<=0: return None
    return -a[1]/(2*a[0]),1/np.sqrt(a[0]),int(sel.sum())
def run(tic):
    h=host[tic]
    P=float(h['period_days']);T0=float(h['epoch_btjd']);ph2=float(h['secondary_phase']);w=float(h['duration_h'])/24
    secs=load(tic,sectors_of(h))
    if len(secs)<2: return None
    T=np.concatenate([s[1] for s in secs]);F=np.concatenate([s[2] for s in secs])
    half=1.6*w; res=[]
    tpl={}
    for lab,off in (('p',0.0),('s',ph2)):
        dt=((T-T0-off*P)/P+.5)%1-.5; dt*=P
        sel=np.abs(dt)<half
        tpl[lab]=template(dt[sel],F[sel],half,60)
    for s,t,f in secs:
        row={'sector':s,'tmid':float(np.median(t))}
        for lab,off in (('p',0.0),('s',ph2)):
            dt=((t-T0-off*P)/P+.5)%1-.5; dt*=P
            r=shift(dt,f,*tpl[lab],half,w)
            row[lab]=r
        if row['p'] and row['s']: res.append(row)
    if len(res)<2: return None
    return tic,res
def safe(t):
    try: return t,run(t)
    except Exception as ex: print('fail',t,ex,file=sys.stderr); return t,None
if __name__=='__main__':
    pulls={r['tic']:r for r in csv.DictReader(open(os.path.join(ROOT,'reviews','duet-findings','gaia-errors','dr4-additions-ecosw.csv')))}
    tics=[t for t,r in pulls.items() if t in host and r['used']=='1' and host[t]['secondary_phase'] and len(sectors_of(host[t]))>=2]
    print(len(tics),'targets',file=sys.stderr)
    out={}
    with cf.ThreadPoolExecutor(12) as ex:
        for r in ex.map(safe,tics):
            t,v=r
            if v: out[t]=v[1]
    json.dump(out,open(os.path.join(HERE,'additions-separation-sectors.json'),'w'))
    print(len(out),'with >=2 sectors timed',file=sys.stderr)
