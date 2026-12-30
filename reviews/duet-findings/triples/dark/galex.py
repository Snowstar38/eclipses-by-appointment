"""GALEX measurements within 9 arcsec of the dwarfs of odds.csv (hidden pairs with a DR4 orbit over 8 times its error), from the merged catalogue on MAST's bucket -> galex.csv.gz.  python3 galex.py (5 min, network)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';U_=H+'../../ultraviolet/';sys.path.insert(0,U_);import galex as A,pandas as pd,healpy;from concurrent.futures import ProcessPoolExecutor
A.C=['ra','dec','type','fov_radius','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','nuv_flux','fuv_flux','fuv_fluxerr','nuv_weight','fuv_weight','nuv_artifact','fuv_artifact','E_bv']
if __name__=='__main__':
    d=pd.read_csv(H+'odds.csv');Q={}
    for r in d.itertuples():
        for o in range(12):
            p=int(healpy.ang2pix(2**o,r.ra_deg,r.dec_deg,nest=True,lonlat=True))
            if (o,p) in A.U.P: Q.setdefault((o,p),[]).append((r.review_id,r.ra_deg,r.dec_deg));break
    print(len(d),len(Q),flush=True)
    with ProcessPoolExecutor(10) as ex: R=[y for x in ex.map(A.grp,Q.items(),chunksize=2) for y in x]
    pd.DataFrame(R).round(5).to_csv(H+'galex.csv.gz',index=False,compression=dict(method='gzip',mtime=0));print(len(R),flush=True)
