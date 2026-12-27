"""Where the far-ultraviolet light of each detected star falls: the FUV and NUV centroids of every measurement of the stars with an FUV magnitude.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/positions.py   (after excess.py; about 6 min; writes fpos.csv in ~/.cache/duet-uv)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys; import galex as A,numpy as np,pandas as pd,healpy,time
from concurrent.futures import ProcessPoolExecutor
A.C=['ra','dec','photoExtractID','tilenum','img','fov_radius','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','nuv_flux','fuv_flux','nuv_weight','fuv_weight','nuv_artifact','fuv_artifact','E_bv','NUV_ALPHA_J2000','NUV_DELTA_J2000','FUV_ALPHA_J2000','FUV_DELTA_J2000','fuv_poserr','nuv_poserr','FUV_FWHM_WORLD','FUV_MAG_AUTO','FUV_NUMBER']
if __name__=='__main__':
    z=pd.read_csv((O+'uv.csv')); z=z[z.fuv_mag.notna()]; Q={}
    for r in z.itertuples():
        for o in range(12):
            p=int(healpy.ang2pix(2**o,r.ra,r.dec,nest=True,lonlat=True))
            if (o,p) in A.U.P: Q.setdefault((o,p),[]).append((r.row_id,r.ra,r.dec)); break
    R=[]; t=time.time()
    with ProcessPoolExecutor(14) as ex:
        for i,x in enumerate(ex.map(A.grp,Q.items())):
            R+=x
            if i%60==59: print(i+1,len(Q),len(R),round(time.time()-t),flush=True)
    pd.DataFrame(R).to_csv((O+'fpos.csv'),index=False); print('done',len(R),flush=True)
