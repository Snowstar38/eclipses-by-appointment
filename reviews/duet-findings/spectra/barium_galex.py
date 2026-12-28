"""GALEX measurements within 9 arcsec of the 1,061 barium dwarfs, of every other star of the DESI sample that DR3 finds wobbling, and of 1,500 it calls single, from MAST's public bucket.
Run from the repository root, after barium_dwarfs.py measure and barium_all.py:  python3 reviews/duet-findings/spectra/barium_galex.py   (5 min; writes barium-galex.csv.gz, the sample to $GP/sample-wide.pkl for barium_infrared.py and barium_uv.py, and a smaller one, 237 + 750 + 750, to $GP/sample.pkl for barium_spins.py)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));RT=os.path.dirname(os.path.dirname(os.path.dirname(H)));sys.path[:0]=[H,H+'/../ultraviolet'];os.chdir(RT)
import giants_galex as GG,numpy as np,pandas as pd,healpy,time;from concurrent.futures import ProcessPoolExecutor;A=GG.A
if __name__=='__main__':
    S=pd.read_parquet(os.path.expanduser('~/.cache/duet-desi/barium-dwarfs.parquet'));n=S[S.ba.abs()<1.5];w=n[(n.nss.astype(int)&1)>0].sample(750,random_state=1);o=n[n.nss==0].sample(750,random_state=1)
    small=pd.concat([S[S.ba>4].assign(set='barium'),w.assign(set='wobbling'),o.assign(set='single')]);import barium_all;M=barium_all.load();d=pd.concat([S[S.ba>4].assign(set='barium'),M[M.ba>4].assign(set='barium, single to DR3'),S[(S.ba<=4)&((S.nss.astype(int)&1)>0)].assign(set='wobbling'),S[(S.ba<=4)&(S.nss==0)].sample(1500,random_state=2).assign(set='single')])[['source_id','ra','dec','g','bp_rp','plx','teff','logg','feh','alpha','ba','ruwe','rv','vd','set']];Q={};G=os.path.expanduser(os.environ.get('GP','~/.cache/duet-ba'))+'/';os.makedirs(G,exist_ok=True);small.assign(kind=small['set']).to_pickle(G+'sample.pkl');d.to_pickle(G+'sample-wide.pkl')
    for r in d.itertuples():
        for k in range(12):
            p=int(healpy.ang2pix(2**k,r.ra,r.dec,nest=True,lonlat=True))
            if (k,p) in A.U.P: Q.setdefault((k,p),[]).append((r.source_id,r.ra,r.dec));break
    K=[(tuple(map(int,k)),s) for k,s in Q.items()];np.random.default_rng(0).shuffle(K);print(len(d),'stars',len(K),'files',flush=True);t=time.time();R=[]
    with ProcessPoolExecutor(12) as ex:
        for i,x in enumerate(ex.map(A.grp,K)):
            R+=x
            if i%100==0: print(i,len(R),round(time.time()-t),flush=True)
    a=pd.DataFrame(R).rename(columns=dict(row='source_id'));a=a.merge(d[['source_id','set']],on='source_id');a[['source_id','set','sep','type','tilenum','img','fov_radius','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','fuv_weight','E_bv','FUV_ALPHA_J2000','FUV_DELTA_J2000']].round(5).to_csv(H+'/barium-galex.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=1));print('done',len(a),flush=True)
