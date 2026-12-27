"""GALEX measurements within 9 arcsec of 20,271 fainter giants with Gaia DR4 velocity orbits (reviews/2026-12-10-fable51-run107-giants: G 12.5-15, periods 10-10,000 d), more than 12 deg from the Milky Way's plane, K1 over 6 errors, significance over 8.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/giants_galex.py   (about 15 min; writes ~/.cache/duet-uv/giants-all.csv, cut to giants-measures.csv.gz)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));RT=os.path.dirname(os.path.dirname(os.path.dirname(H)));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import galex as A,numpy as np,pandas as pd,healpy,time,urllib3;from concurrent.futures import ProcessPoolExecutor;from astropy.coordinates import SkyCoord
A.C=['ra','dec','photoExtractID','tilenum','type','subvisit','img','fov_radius','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','fuv_weight','nuv_artifact','fuv_artifact','E_bv','FUV_ALPHA_J2000','FUV_DELTA_J2000'];F=A.U.TP.G.F;_N={}
def net():
    if os.getpid() not in _N:
        k=dict(maxsize=4,retries=urllib3.Retry(4,backoff_factor=.5,status_forcelist=(500,502,503)),ca_certs=os.environ.get('SSL_CERT_FILE') or os.environ.get('REQUESTS_CA_BUNDLE'));p=os.environ.get('HTTPS_PROXY');_N[os.getpid()]=urllib3.ProxyManager(p,**k) if p else urllib3.PoolManager(**k)
    return _N[os.getpid()]
def init(s,u): s.u=u;s.pos=0;s.c=[];s.n=int(net().request('HEAD',u,timeout=40).headers['Content-Length'])
def get(s,a,b):
    r=net().request('GET',s.u,headers={'Range':f'bytes={a}-{b-1}'},timeout=60)
    if r.status not in(200,206): raise OSError(r.status)
    return r.data
F.__init__=init;F.get=get          # connections kept open
def stars():
    d=pd.read_csv('reviews/2026-12-10-fable51-run107-giants/giants_dr4.csv');b=SkyCoord(d.ra.values,d.dec.values,unit='deg').galactic.b.deg;return d[(np.abs(b)>12)&(d.k1/d.k1_error>6)&(d.significance>8)]
if __name__=='__main__':
    d=stars();Q={}
    for r in d.itertuples():
        for o in range(12):
            p=int(healpy.ang2pix(2**o,r.ra,r.dec,nest=True,lonlat=True))
            if (o,p) in A.U.P: Q.setdefault((o,p),[]).append((r.source_id,r.ra,r.dec));break
    K=list(Q.items());np.random.default_rng(0).shuffle(K);K=[(tuple(map(int,k)),s) for k,s in K];print(len(d),'stars',len(Q),'files',flush=True);t=time.time();R=[]
    with ProcessPoolExecutor(12) as ex:
        for i,x in enumerate(ex.map(A.grp,K)):
            R+=x
            if i%100==0: print(i,len(R),round(time.time()-t),flush=True);pd.DataFrame(R).to_csv(O+'giants-all.csv',index=False)
    a=pd.DataFrame(R);a.to_csv(O+'giants-all.csv',index=False);a[['row','sep','type','tilenum','subvisit','img','fov_radius','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','fuv_weight','nuv_artifact','fuv_artifact','E_bv','FUV_ALPHA_J2000','FUV_DELTA_J2000']].round(5).to_csv(H+'/giants-measures.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=1));print('done',len(R),flush=True)
