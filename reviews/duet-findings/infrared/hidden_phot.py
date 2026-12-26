"""Photometry for hidden_star.py: each named row's TIC line (Tmag, Kmag, reddening, contamination ratio) and Gaia DR3 parallax, RUWE, colours and any orbit, from the HATS copies on MAST's bucket and the catalogue table.
Run from the repository root:  python3 reviews/duet-findings/infrared/hidden_phot.py R1116 R1087 ...   (adds or replaces lines of hidden-star-phot.csv; needs healpy, pyarrow, fsspec)"""
import os,sys,pandas as pd;D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D+'/../clusters',D+'/../gaia-geometry'];import tic_photometry as T,gaia_dr3_by_id as G;from concurrent.futures import ThreadPoolExecutor
if __name__=='__main__':
    R=sys.argv[1:];C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id').loc[R];T.C=['ID','Tmag','Kmag','ebv','contratio'];num=lambda v:int(str(v).split()[0].split('.')[0])
    with ThreadPoolExecutor(12) as p: t=pd.concat([x.assign(row_id=r) for r,x in zip(R,p.map(T.one,[(num(C.tic[r]),C.ra_deg[r],C.dec_deg[r]) for r in R])) if x is not None])
    k=['source_id','parallax','parallax_error','ruwe','phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','radial_velocity'];S=C.gaia_dr3_source_id.dropna().astype('int64')
    with ThreadPoolExecutor(8) as p: g=pd.concat(p.map(lambda s:G.fetch([s],k),S))
    t=t.merge(S.rename('source_id').reset_index(),on='row_id',how='left').merge(g,on='source_id',how='left').rename(columns=dict(parallax='plx',phot_g_mean_mag='GAIAmag',phot_bp_mean_mag='gaiabp',phot_rp_mean_mag='gaiarp')).merge(C[[c for c in('gaia_orbit_type','gaia_orbit_period_d','gaia_K1_kms') if c in C]].reset_index(),on='row_id',how='left')
    f=D+'/hidden-star-phot.csv';o=pd.read_csv(f);o=pd.concat([o[~o.row_id.isin(t.row_id)],t[[c for c in o.columns if c in t]]]);o.round(5).to_csv(f,index=False,lineterminator='\n');print(t.drop(columns=['parallax_error']).to_string(index=False))
