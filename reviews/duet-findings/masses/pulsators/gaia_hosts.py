"""Gaia DR3 temperatures, colours and parallaxes of the catalogue rows that triples/k1-test.csv lacks (period under 40 d, T under 12.5 or none tabled), by source_id; writes gaia-hosts.csv for search.py.
Run from the repository root:  python3 reviews/duet-findings/masses/pulsators/gaia_hosts.py   (network, about 8 min)"""
import os,sys,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','long-orbits'));import gaia_rows as G
G.COL=['source_id','parallax','ruwe','phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','teff_gspphot','logg_gspphot','ag_gspphot','rv_template_teff','vbroad','l','b']
t=pd.read_csv(os.path.join(H,'..','..','..','..','catalogue','systems-table.csv'),dtype=str);k=pd.read_csv(os.path.join(H,'..','..','triples','k1-test.csv'));n=lambda c:pd.to_numeric(t[c],errors='coerce')
t=t[~t.row_id.isin(k.row_id)&(n('eclipse_period_d')<40)&~(n('tess_mag')>12.5)&t.gaia_dr3_source_id.str.isdigit().fillna(False)]
if __name__=='__main__':
    d=G.fetch([int(s) for s in t.gaia_dr3_source_id],60).drop_duplicates('source_id');d['row_id']=d.source_id.map({int(s):r for r,s in zip(t.row_id,t.gaia_dr3_source_id)});d.sort_values('row_id').to_csv(os.path.join(H,'gaia-hosts.csv'),index=False,lineterminator='\n');print(len(t),len(d))
