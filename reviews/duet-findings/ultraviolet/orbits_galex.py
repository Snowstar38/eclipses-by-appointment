"""Every GALEX measurement within 9 arcsec of the main search's 7,835 Gaia orbits, with the places of the FUV and NUV light, from the HATS copy of the merged catalogue on MAST's public bucket.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/orbits_galex.py   (about 10 min; writes ~/.cache/duet-uv/orbits-all.csv, the source of orbits-measures.csv.gz)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));RT=os.path.dirname(os.path.dirname(os.path.dirname(H)));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import galex as A,pandas as pd,healpy,time;from concurrent.futures import ProcessPoolExecutor
A.C=['ra','dec','photoExtractID','tilenum','type','subvisit','img','fov_radius','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','nuv_flux','fuv_flux','fuv_fluxerr','nuv_weight','fuv_weight','nuv_artifact','fuv_artifact','E_bv','fuv_ncat_flux','fuv_ncat_fluxerr','NUV_ALPHA_J2000','NUV_DELTA_J2000','FUV_ALPHA_J2000','FUV_DELTA_J2000','fuv_poserr','nuv_poserr']
if __name__=='__main__':
    d=pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv').drop_duplicates('source_id');Q={}
    for r in d.itertuples():
        for o in range(12):
            p=int(healpy.ang2pix(2**o,r.ra,r.dec,nest=True,lonlat=True))
            if (o,p) in A.U.P: Q.setdefault((o,p),[]).append((r.source_id,r.ra,r.dec));break
    print(len(d),'stars',len(Q),'files',flush=True);t=time.time();R=[]
    with ProcessPoolExecutor(14) as ex:
        for i,x in enumerate(ex.map(A.grp,Q.items(),chunksize=2)):
            R+=x
            if i%100==0: print(i,len(R),round(time.time()-t),flush=True);pd.DataFrame(R).to_csv(O+'orbits-all.csv',index=False)
    pd.DataFrame(R).to_csv(O+'orbits-all.csv',index=False);print('done',len(R),flush=True)
