"""Gaia DR3 rows of the catalogue's stars and of the main search's Gaia orbits (reviews/2026-11-26-fable51-main-search-gaia), 10,504 stars, by source_id from MAST's public bucket.
Run from the repository root:  python3 reviews/duet-findings/old-stars/gaia_rows.py   (network, 14 min with four processes and 10 GB of memory; writes ~/.cache/duet-old/gaia.csv)"""
import os,sys,pandas as pd;H=os.path.dirname(os.path.abspath(__file__));R=os.path.join(H,'..','..','..');sys.path.insert(0,os.path.join(H,'..','long-orbits'));C=os.path.expanduser('~/.cache/duet-old');os.makedirs(C,exist_ok=True)
COL=['source_id','ra','dec','parallax','parallax_error','pmra','pmra_error','pmdec','pmdec_error','ruwe','phot_g_mean_mag','bp_rp','teff_gspphot','logg_gspphot','mh_gspphot','ag_gspphot','radial_velocity','radial_velocity_error','rv_nb_transits','rv_template_teff','rv_template_logg','rv_template_fe_h','vbroad','l','b']
def ids(): return sorted(set(pd.read_csv(os.path.join(R,'catalogue','systems-table.csv'),dtype=str).gaia_dr3_source_id.astype('int64'))|set(pd.read_csv(os.path.join(R,'reviews','2026-11-26-fable51-main-search-gaia','main-search-gaia-rows.csv')).source_id.astype('int64')))
def job(a):
    import importlib.util as u;s=u.spec_from_file_location('gr',os.path.join(H,'..','long-orbits','gaia_rows.py'));G=u.module_from_spec(s);s.loader.exec_module(G);G.COL[:]=COL;return G.fetch(a,24)
if __name__=='__main__':
    from multiprocessing import Pool;I=ids();n=len(I)
    with Pool(4) as p: pd.concat(p.map(job,[I[n*k//4:n*(k+1)//4] for k in range(4)])).drop_duplicates('source_id').to_csv(os.path.join(C,'gaia.csv'),index=False)
