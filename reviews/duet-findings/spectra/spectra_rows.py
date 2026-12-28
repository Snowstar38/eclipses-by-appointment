"""DESI DR1 coadded spectra of every red giant of the backup programme brighter than G 14.6, read row by row from the public bucket, at rest and on one grid.  After epochs.py; two minutes, 1.7 GB.
python3 spectra_rows.py K [dwarfs]  (K = 0..3, four shares, run side by side) -> ~/.cache/duet-desi/rows-K.npz, rows-K.parquet"""
import numpy as np,pandas as pd,os,sys,time,urllib3
from concurrent.futures import ThreadPoolExecutor
from astropy_healpix import HEALPix
from astropy.io import fits
import astropy.units as u
D=os.path.expanduser('~/.cache/duet-desi/'); B='https://desidata.s3.amazonaws.com/dr1/spectro/redux/iron/healpix/'
GB=np.exp(np.arange(np.log(3950),np.log(5750),1.6e-4)); GR=np.exp(np.arange(np.log(5800),np.log(7500),1.0e-4)); WB=3600+.8*np.arange(2751); WR=5760+.8*np.arange(2326)
def sample():
    E=pd.read_parquet(D+'epochs-cal.parquet'); g=pd.read_csv(os.path.dirname(os.path.abspath(__file__))+'/../../2026-12-10-fable51-run107-giants/giants_dr4.csv',usecols=['source_id'])
    E=E[E['prog'].isin(['main-backup','special-backup'])&(E.fiberstatus==0)&(E.vrad_err<2)]; E['orbit']=E.source_id.isin(g.source_id)
    MG=E.phot_g_mean_mag+5*np.log10(np.clip(E.parallax,1e-3,None)/100); E=E[E.orbit|((E.logg<4)&(E.teff<5700)&(E.phot_g_mean_mag<14.6)&(MG<3.5)&(E.bp_rp>.8))]
    S=E.groupby(['targetid','prog']).agg(source_id=('source_id','first'),ra=('target_ra','first'),dec=('target_dec','first'),v=('vrad','mean'),teff=('teff','mean'),logg=('logg','mean'),feh=('feh','mean'),alpha=('alphafe','mean'),vsini=('vsini','mean'),g=('phot_g_mean_mag','first'),bp_rp=('bp_rp','first'),plx=('parallax','first'),orbit=('orbit','first'),n=('t','size'),vd=('vcal','mean'),rv=('radial_velocity','first'),amp=('rv_amplitude_robust','first'),ruwe=('ruwe','first'),nss=('non_single_star','first'),sn_b=('sn_b','max')).reset_index()
    S['hp']=HEALPix(64,order='nested').lonlat_to_healpix(S.ra.values*u.deg,S.dec.values*u.deg); return S
H=urllib3.PoolManager(num_pools=1,maxsize=64,ca_certs=os.environ.get('SSL_CERT_FILE') or os.environ.get('REQUESTS_CA_BUNDLE')) if not os.environ.get('HTTPS_PROXY') else urllib3.ProxyManager(os.environ['HTTPS_PROXY'],num_pools=1,maxsize=64,ca_certs=os.environ.get('SSL_CERT_FILE') or os.path.expanduser('~/.ccr/ca-bundle.crt'))
def rd(url,a,n):
    for k in range(6):
        try:
            r=H.request('GET',url,headers={'Range':f'bytes={a}-{a+n-1}'},timeout=30)
            if r.status==206 and len(r.data)==n: return r.data
            if r.status==416: raise EOFError
        except EOFError: raise
        except Exception: pass
        time.sleep(.3*2**k)
    raise RuntimeError(url)
pad=lambda n:(n+2879)//2880*2880
def hdr(buf):
    for k in range(0,len(buf),2880):
        if any(buf[k+j:k+j+80].rstrip()==b'END' for j in range(0,2880,80)): return fits.Header.fromstring(buf[:k+2880].decode('latin1')),k+2880
def layout(url):
    b=rd(url,0,57600); _,p=hdr(b); h,l=hdr(b[p:]); n,w=h['NAXIS2'],h['NAXIS1']; d=p+l; e=d+pad(n*w)
    t=b[d:d+n*w] if d+n*w<=len(b) else rd(url,d,n*w); tid=np.frombuffer(t,np.dtype({'names':['t'],'formats':['>i8'],'offsets':[0],'itemsize':w}))['t']
    h2,l2=hdr(rd(url,e,20160)); assert h2['EXTNAME']=='EXP_FIBERMAP'; q=e+l2+pad(h2['NAXIS1']*h2['NAXIS2'])
    o={}
    for c,m in (('B',2751),('R',2326)):
        q+=2880+pad(8*m); o[c+'F']=q+2880; q+=2880+pad(4*m*n); o[c+'I']=q+2880; q+=2880+pad(4*m*n); q+=2880+pad(4*m*n); q+=2880+pad(44*m*n)
    return tid,o
def norm(G,W,z,F,I):
    fl=np.interp(G*z,W,F); iv=np.interp(G*z,W,I,left=0,right=0); s=np.pad(fl[::20],10,mode='edge'); m=np.median(np.lib.stride_tricks.sliding_window_view(s,21),1); m=np.clip(np.interp(np.arange(len(G)),np.arange(0,len(G),20),m),1e-3,None); return (fl/m).astype('f4'),(iv*m*m).astype('f4')
def pix(k):
    (hp,pr),q=k; s,p=pr.split('-'); url=f'{B}{s}/{p}/{hp//100}/{hp}/coadd-{s}-{p}-{hp}.fits'; out=[]
    try:
        tid,o=layout(url)
        for i,r in q.iterrows():
            j=np.flatnonzero(tid==r.targetid)
            if not len(j): continue
            z=1+r.v/299792.458; f=[]
            for c,m,W,G in (('B',2751,WB,GB),('R',2326,WR,GR)): f+=norm(G,W,z,np.frombuffer(rd(url,o[c+'F']+4*m*int(j[0]),4*m),'>f4'),np.frombuffer(rd(url,o[c+'I']+4*m*int(j[0]),4*m),'>f4'))
            out.append((i,f))
    except Exception as e: print('lost',hp,pr,repr(e)[:80],flush=True)
    return out
if __name__=='__main__':
    K=int(sys.argv[1]); t=time.time(); O='dwarfs' if sys.argv[2:]==['dwarfs'] else 'rows'; S=pd.read_pickle(D+'dwarf-sample.pkl') if O=='dwarfs' else sample(); P=list(S.groupby(['hp','prog']))[K::4]
    with ThreadPoolExecutor(32) as ex: o=[y for x in ex.map(pix,P) for y in x]
    i=[a for a,_ in o]; np.savez(D+f'{O}-{K}.npz',GB=GB,GR=GR,**{n:np.array([f[k] for _,f in o]) for k,n in enumerate(('fb','ib','fr','ir'))}); S.loc[i].reset_index(drop=True).to_parquet(D+f'{O}-{K}.parquet'); print(K,len(P),len(o),round(time.time()-t),'s',flush=True)
