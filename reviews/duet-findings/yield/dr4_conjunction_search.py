"""A coherent search of every fresh-band target at Gaia DR4's predicted conjunctions, with an off-conjunction null.
Targets: the fresh-band yield targets with a DR4 spectroscopic solution within 2% of DR3's period
(dr4-freshband-spectroscopic.csv; the highest-significance row per source; astrometric rows are left out, Gaia errors).
Light curves: every QLP sector in the cohorts' downloads.json (SAP flux, quality 0, 15-min bins, 2.5 h trimmed at
gaps; sha256 checked), fetched from the public bucket and deleted after use.
For each conjunction kind, boxes of 0.5, 0.75, 1 and 1.5 times the model duration (1-30 h, fresh-band-yield.csv) are
placed at every phase (step D/4) and their depths, measured against side windows 0.75-2.5 D out, are stacked over all
covered cycles with inverse-variance weights into Z; period trials of DR4's period +-2 sigma are added where the drift
over the baseline exceeds D/4. The statistic is the largest Z within +-hw of DR4's conjunction at the light curves'
median epoch, hw = 3 sigma (T_p, period and omega errors; 0.5 d to 0.2 P). Nulls from the same Z curve away from
both conjunctions: fap, the share of windows of the same width whose maximum reaches it; fap_pt and pt_p99 from
single phases. SHIFT=0.25 moves both predicted conjunctions by a quarter period (the control run).
Run from the repository root: python3 reviews/duet-findings/yield/dr4_conjunction_search.py
Needs numpy, pandas, astropy. Writes dr4-conjunction-search.csv (or dr4-conjunction-search-control.csv) here."""
import glob, json, os, sys, hashlib, urllib.request, numpy as np, pandas as pd
from astropy.io import fits
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__))
BUCKET='https://stpubdata.s3.amazonaws.com/mast/hlsp/'; LCD=os.path.join(os.environ.get('TMPDIR','/tmp'),'qlp-dr4-search')
IDX={}
for f in glob.glob('reviews/2026-11-0*/**/downloads.json', recursive=True):
    try: L=json.load(open(f))
    except Exception: continue
    for r in L:
        if r.get('status')=='success' and 'uri' in r: IDX.setdefault(int(r['tic']),{})[r['sector']]=(r['uri'],r.get('sha256'))
def fetch(tic):
    os.makedirs(LCD,exist_ok=True); out=[]
    for s,(u,h) in sorted(IDX.get(tic,{}).items()):
        p=f'{LCD}/{tic}_s{s:03d}.fits'
        if not os.path.exists(p):
            try: urllib.request.urlretrieve(BUCKET+u.split('HLSP/')[1],p)
            except Exception: continue
        if h and hashlib.sha256(open(p,'rb').read()).hexdigest()!=h: continue
        out.append((s,p))
    return out
def load(p, binmin=15, trim_h=2.5, gap=0.2):
    x=fits.open(p)[1].data; t=np.asarray(x['TIME'],float); f=np.asarray(x['SAP_FLUX'],float)
    m=np.isfinite(t)&np.isfinite(f)&(x['QUALITY']==0)&(f>0); t,f=t[m],f[m]
    if len(t)<50: return None
    f=f/np.median(f)
    if np.median(np.diff(t))<0.8*binmin/1440:
        k=np.floor((t-t[0])/(binmin/1440)).astype(int); _,inv,n=np.unique(k,return_inverse=True,return_counts=True)
        t,f=np.bincount(inv,t)/n,np.bincount(inv,f)/n
    tr=trim_h/24; gi=np.flatnonzero(np.diff(t)>gap); keep=np.ones(len(t),bool)
    for s,e in zip(np.r_[t[0],t[gi+1]],np.r_[t[gi],t[-1]]): keep&=~(((t>=s)&(t<s+tr))|((t>e-tr)&(t<=e)))
    t,f=t[keep],f[keep]
    dt=np.diff(t); cad=np.median(dt); df=np.diff(f)[dt<1.8*cad]
    sg=1.4826*np.median(np.abs(df-np.median(df)))/np.sqrt(2)
    return t,f,sg,cad
def mean_anom(nu,e):
    E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2)); return (E-e*np.sin(E))%(2*np.pi)

def zgrid(T,F,V,CAD,cref,P,D,phis,cov=0.5):
    """Z(phi): stacked box depth at times cref+phi+k*P, k over all covered cycles. T,F sorted; V per-point variance."""
    S=np.r_[0,np.cumsum(F)]; SW=np.r_[0,np.cumsum(V)]
    kmin=int(np.floor((T[0]-cref)/P))-1; kmax=int(np.ceil((T[-1]-cref)/P))+1
    ks=np.arange(kmin,kmax+1)
    c=cref+phis[None,:]+ks[:,None]*P   # (k, phi)
    def seg(a,b):
        lo=np.searchsorted(T,a); hi=np.searchsorted(T,b); return S[hi]-S[lo],SW[hi]-SW[lo],hi-lo
    sb,vb,nb=seg(c-D/2,c+D/2); sl,vl,nl=seg(c-2.5*D,c-0.75*D); sr,vr,nr=seg(c+0.75*D,c+2.5*D)
    ok=(nb>=np.maximum(2,cov*D/CAD))&(nl>=cov*1.75*D/CAD)&(nr>=cov*1.75*D/CAD)
    with np.errstate(invalid='ignore',divide='ignore'):
        base=0.5*(sl/nl+sr/nr); dep=base-sb/nb
        var=vb/nb**2+0.25*(vl/nl**2+vr/nr**2)
    w=np.where(ok,1/var,0); dep=np.where(ok,dep,0)
    sw=w.sum(0); nev=ok.sum(0)
    with np.errstate(invalid='ignore',divide='ignore'):
        mean=(w*dep).sum(0)/sw; Z=mean*np.sqrt(sw)
    Z[nev==0]=np.nan
    return Z,mean,nev,dep,ok,ks

def run(r):
    fl=fetch(int(r.tic)); L=[load(p) for s,p in fl]; L=[x for x in L if x is not None]
    for s,p in fl:
        try: os.remove(p)
        except Exception: pass
    if not L: return None
    T=np.concatenate([x[0] for x in L]); F=np.concatenate([x[1] for x in L]); V=np.concatenate([np.full(len(x[0]),x[2]**2) for x in L])
    o=np.argsort(T); T,F,V=T[o],F[o],V[o]; CAD=np.median([x[3] for x in L])
    P=r.period; e=0 if np.isnan(r.eccentricity) else r.eccentricity; w=0 if np.isnan(r.arg_periastron) else r.arg_periastron
    tp=r.t_periastron+936.875; Tref=np.median(T)
    res=[]
    for kind in 'AB':
        nu0=np.pi/2 if kind=='A' else 1.5*np.pi
        c0=tp+mean_anom(nu0-np.radians(w),e)/(2*np.pi)*P
        n=np.round((Tref-c0)/P); cref=c0+n*P+float(os.environ.get('SHIFT','0'))*P
        sw=P/(2*np.pi)*np.radians(0 if np.isnan(r.arg_periastron_error) else r.arg_periastron_error)
        sc=np.sqrt(np.nan_to_num(r.t_periastron_error)**2+(n*np.nan_to_num(r.period_error))**2+sw**2)
        res.append((kind,cref,sc))
    # other conjunction offset for null exclusion
    dAB=(res[1][1]-res[0][1])%P
    D0=np.clip(r.dur_h,1,30)/24
    out=[]
    for kind,cref,sc in res:
        hw=float(np.clip(3*sc,0.5,0.2*P))
        other=(dAB if kind=='A' else -dAB)%P; other_hw=float(np.clip(3*res[1 if kind=='A' else 0][2],0.5,0.2*P))
        best=None; Zall=None
        for Df in (0.5,0.75,1.0,1.5):
            D=D0*Df; step=max(D/4,10/1440); phis=np.arange(0,P,step)
            span=(T[-1]-T[0])/2
            dPs=np.unique(np.r_[0,np.linspace(-2,2,9)*np.nan_to_num(r.period_error)]) if np.isfinite(r.period_error) and span/P*np.nan_to_num(r.period_error)*2>D/4 else np.array([0.])
            for dP in dPs:
                Z,mean,nev,dep,ok,ks=zgrid(T,F,V,CAD,cref,P+dP,D,phis)
                Zi=np.interp(np.arange(0,P,10/1440),phis,np.nan_to_num(Z,nan=-99),period=P)
                Zall=Zi if Zall is None else np.maximum(Zall,Zi)
                ph=(phis+P/2)%P-P/2; inw=np.abs(ph)<=hw
                if inw.any() and np.isfinite(Z[inw]).any():
                    j=np.flatnonzero(inw)[np.nanargmax(np.where(inw,Z,-np.inf)[inw])]
                    if best is None or Z[j]>best['Z']:
                        dd=dep[:,j][ok[:,j]]
                        best=dict(Z=float(Z[j]),depth_ppt=float(mean[j]*1e3),nev=int(nev[j]),dt=float(ph[j]),D_h=float(D*24),dP=float(dP),
                                  npos=int((dd>0).sum()),ev_depths=';'.join(f'{x*1e3:.2f}' for x in dd),t_ev=float(cref+ph[j]))
        if best is None: continue
        g=np.arange(0,P,10/1440); ph=(g+P/2)%P-P/2
        # null: windows of half-width hw centred off both conjunctions
        po=((g-other)+P/2)%P-P/2
        ctr_ok=(np.abs(ph)>2*hw)&(np.abs(po)>hw+other_hw)
        Zp=np.r_[Zall,Zall]; m=int(round(hw/(10/1440)))
        # rolling max over +-hw
        from numpy.lib.stride_tricks import sliding_window_view
        Zpad=np.r_[Zall[-m:],Zall,Zall[:m]]; RM=sliding_window_view(Zpad,2*m+1).max(1)
        pt_ok=(np.abs(ph)>hw+D0)&(np.abs(po)>other_hw+D0)&(Zall>-50)
        zpt=Zall[pt_ok]; neff=max(1.0,2*hw/D0)
        p1=(1+(zpt>=best['Z']).sum())/(1+len(zpt)) if len(zpt) else np.nan
        best.update(n_pt=int(len(zpt)),p1=float(p1),fap_pt=float(1-(1-p1)**neff) if len(zpt) else np.nan,neff=float(neff),
                    pt_p99=float(np.percentile(zpt,99)) if len(zpt) else np.nan)
        nulls=RM[ctr_ok]
        nulls=nulls[nulls>-50]
        fap=(1+(nulls>=best['Z']).sum())/(1+len(nulls)) if len(nulls) else np.nan
        best.update(tic=int(r.tic),kind=kind,hw=float(hw),sc=float(sc),n_null=len(nulls),null_med=float(np.median(nulls)) if len(nulls) else np.nan,
                    null_p95=float(np.percentile(nulls,95)) if len(nulls) else np.nan,null_max=float(nulls.max()) if len(nulls) else np.nan,fap=float(fap),nsec=len(L))
        out.append(best)
    return out

def targets():
    S=pd.read_csv(os.path.join(HERE,'dr4-freshband-spectroscopic.csv'))
    SPEC=['SB1','AstroSpectroSB1','SB1ScanAngleK1','SB1ScanAngleK12','EclipsingSpectroSB1']
    S=S[S.solution_type.isin(SPEC)&((S.period-S.period_dr3).abs()/S.period_dr3<0.02)].sort_values('significance',ascending=False).drop_duplicates('tic')
    y=pd.read_csv(os.path.join(HERE,'fresh-band-yield.csv'))[['tic','dur_h']]
    return S.merge(y,on='tic').sort_values('significance_dr3')

if __name__=='__main__':
    tg=targets(); rows=[]
    def job(r):
        try: return run(r)
        except Exception as ex: return [dict(tic=int(r.tic),err=str(ex)[:200])]
    with ThreadPoolExecutor(8) as ex:
        for o in ex.map(job,[r for _,r in tg.iterrows()]):
            if o: rows+=o
    name='dr4-conjunction-search-control.csv' if float(os.environ.get('SHIFT','0')) else 'dr4-conjunction-search.csv'
    pd.DataFrame(rows).round(5).to_csv(os.path.join(HERE,name),index=False)
