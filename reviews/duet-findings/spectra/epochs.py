"""Every DESI DR1 single-exposure velocity of a star brighter than G 17.5, from the public bucket (s3 desidata, 11 GB read, some 90 s), put on Gaia's velocity scale.
Zero points: the other stars of the same exposure and spectrograph that Gaia finds steady (a median 47), after a trend with Teff and log g; they wander by 2.8 km/s (robust) from one spectrograph and exposure to the next.
python3 reviews/duet-findings/spectra/epochs.py          fetch, join, calibrate -> ~/.cache/duet-desi/epochs-cal.parquet (vcal, zerr in km/s; t in BTJD), epochs-output.txt"""
import os,sys,time,glob,numpy as np,pandas as pd,urllib.request
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
def get(url,a,b):
    r=urllib.request.Request(url,headers={'Range':f'bytes={a}-{b}'}); return urllib.request.urlopen(r).read()
def heads(url):
    pos=0; out=[]
    size=int(urllib.request.urlopen(urllib.request.Request(url,method='HEAD')).headers['Content-Length'])
    while pos<size:
        n=2880*20; h=None
        while True:
            buf=get(url,pos,min(size,pos+n)-1)
            i=next((k for k in range(0,len(buf),2880) if any(buf[k+j:k+j+80].rstrip()==b'END' for j in range(0,2880,80))),None)
            if i is not None: break
            n*=3
        h=fits.Header.fromstring(buf[:i+2880].decode('latin1'))
        d=pos+i+2880
        nb=abs(h['BITPIX'])//8 if h['NAXIS'] else 0
        for k in range(h['NAXIS']): nb*=h[f'NAXIS{k+1}']
        nb+=h.get('PCOUNT',0); out.append((h,d)); pos=d+(nb+2879)//2880*2880
    return out
B='https://desidata.s3.amazonaws.com/dr1/vac/dr1/mws/iron/v1.0/rv_output/240521/rvpix_exp-%s.fits'
SETS=[f'{s}-{p}' for s in ('main','sv1','sv2','sv3','special') for p in ('backup','bright','dark')]+['sv1-other','special-other','cmx-other']
W={'K':8,'D':8,'E':4,'J':4,'I':2,'L':1,'B':1}; T={'K':'>i8','D':'>f8','E':'>f4','J':'>i4','I':'>i2','L':'S1','B':'u1'}
WANT={'RVTAB':['VRAD','VRAD_ERR','LOGG','TEFF','FEH','ALPHAFE','VSINI','CHISQ_TOT','CHISQ_C_TOT','RVS_WARN','TARGET_RA','TARGET_DEC','TARGETID','EXPID','SN_B','SN_R','SN_Z','FIBER'],
 'FIBERMAP':['FIBERSTATUS','EXPTIME','MJD','NIGHT'],
 'GAIA':['SOURCE_ID','PHOT_G_MEAN_MAG','BP_RP','PARALLAX','NON_SINGLE_STAR','RADIAL_VELOCITY','RV_AMPLITUDE_ROBUST','RUWE']}
def dt(h,cols):
    off=0; n=[];f=[];o=[]
    for i in range(1,h['TFIELDS']+1):
        fm=h[f'TFORM{i}'].strip(); c=fm[-1]; r=int(fm[:-1] or 1); w=r*(1 if c=='A' else W[c])
        nm=h[f'TTYPE{i}'].strip()
        if nm in cols: n.append(nm);f.append(T[c]);o.append(off)
        off+=w
    assert off==h['NAXIS1']; return np.dtype({'names':n,'formats':f,'offsets':o,'itemsize':off})
def one(url,d,a,b,start):
    for k in range(6):
        try:
            x=get(url,start+a*d.itemsize,start+b*d.itemsize-1)
            assert len(x)==(b-a)*d.itemsize; break
        except Exception as e:
            time.sleep(1+k)
    else: raise SystemExit('lost '+url)
    y=np.frombuffer(x,d); return {n:np.array(y[n]).astype(y[n].dtype.newbyteorder('=')) for n in d.names}
def run(s):
    f=os.path.expanduser(f'~/.cache/duet-desi/{s}.npz')
    if os.path.exists(f): return
    url=B%s
    try: H={h.get('EXTNAME'):(h,p) for h,p in heads(url)}
    except Exception as e: print(s,'none',e); return
    N=H['RVTAB'][0]['NAXIS2']; D={k:dt(H[k][0],WANT[k]) for k in WANT}; step=20000; out=[]
    def job(a):
        b=min(N,a+step); r={}
        g=one(url,D['GAIA'],a,b,H['GAIA'][1]); k=(g['PHOT_G_MEAN_MAG']<17.5)&(g['SOURCE_ID']>0)
        r.update({n:v[k] for n,v in g.items()})
        if k.any():
            for t in ('RVTAB','FIBERMAP'): r.update({n:v[k] for n,v in one(url,D[t],a,b,H[t][1]).items()})
        return r if k.any() else None
    with ThreadPoolExecutor(12) as ex: out=[r for r in ex.map(job,range(0,N,step)) if r]
    c={n:np.concatenate([r[n] for r in out]) for n in out[0]}
    np.savez(f,**c); print(s,N,len(c['VRAD']),flush=True)
def join():
    c={}
    for f in sorted(glob.glob(os.path.expanduser('~/.cache/duet-desi/*-*.npz'))):
        if os.path.basename(f)[:-4] not in SETS: continue
        z=np.load(f);[c.setdefault(k,[]).append(z[k]) for k in z.files];c.setdefault('prog',[]).append(np.repeat(os.path.basename(f)[:-4],len(z['VRAD'])))
    E=pd.DataFrame({k.lower():np.concatenate(v) for k,v in c.items()}).drop_duplicates(['source_id','expid']);E['t']=E.mjd-56999.5;return E
def calibrate(E):
    E['spec']=E.fiber//500;r=(E.vrad-E.radial_velocity).astype(float);good=(E.vrad_err<2)&(E.fiberstatus==0);cell=lambda T,l:np.clip(np.nan_to_num((T-3500)//250).astype(int),0,18)*20+np.clip(np.nan_to_num(l*2).astype(int),0,10)
    ok=good&np.isfinite(r)&(E.non_single_star==0)&(E.rv_amplitude_robust.fillna(5)<20)&(abs(r)<40)&(E.phot_g_mean_mag<15)&(E.ruwe<1.4);q=E[ok].copy();q['r']=r[ok];q['x']=0.;key=pd.Series(cell(q.teff,q.logg),index=q.index)
    for _ in range(3): y=q.r-(q.r-q.x).groupby([q.expid,q.spec]).transform('median');t=y.groupby(key).agg(['median','size']);med=t['median'].where(t['size']>50,0);q['x']=key.map(med)
    g=(q.r-q.x).groupby([q.expid,q.spec]);z=g.agg(['median','size',lambda v:1.4826*np.median(abs(v-np.median(v)))]);z.columns=['z','nz','sz'];E=E.merge(z,left_on=['expid','spec'],right_index=True,how='left')
    E['vcal']=np.where(E.nz>=8,E.vrad-E.z-pd.Series(cell(E.teff,E.logg),index=E.index).map(med).fillna(0),np.nan);E['zerr']=1.25*E.sz/np.sqrt(E.nz)
    print(len(E),'velocities of',E.source_id.nunique(),'stars;',len(z),'zero points, robust spread %.2f km/s, stars per point %.0f'%(1.4826*np.median(abs(z.z-z.z.median())),z.nz.median()))
    s=E[ok.values&E.vcal.notna()].sort_values(['source_id','t']);i=np.flatnonzero(s.source_id.values[1:]==s.source_id.values[:-1]);d=(s.vcal.values[i+1]-s.vcal.values[i])/2**.5;dt=s.t.values[i+1]-s.t.values[i]
    for a,b in((0,.05),(.05,2),(2,60),(60,2000)): k=(dt>=a)&(dt<b);print('  one velocity repeats, %g-%g d apart: %.2f km/s (%d pairs)'%(a,b,1.4826*np.median(abs(d[k])),k.sum()))
    return E
if __name__=='__main__':
    os.makedirs(os.path.expanduser('~/.cache/duet-desi'),exist_ok=True)
    with ThreadPoolExecutor(3) as ex: list(ex.map(run,SETS))
    calibrate(join()).to_parquet(os.path.expanduser('~/.cache/duet-desi/epochs-cal.parquet'))
