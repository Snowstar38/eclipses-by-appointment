"""Gaia DR3 columns of sample.csv's rows from the HATS copy on MAST's public bucket (long-orbits/gaia_rows.py's reader, about 8 min). Writes gaia-dr3.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/companions/gaia_dr3.py"""
import os,sys,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','long-orbits'));import gaia_rows as G
G.COL=['source_id','parallax','parallax_error','phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','teff_gspphot','logg_gspphot','mh_gspphot','ag_gspphot','ebpminrp_gspphot','rv_template_teff','rv_template_logg','rv_template_fe_h','vbroad','vbroad_error','l','b']
if __name__=='__main__': G.fetch([int(x) for x in pd.read_csv(os.path.join(H,'sample.csv')).sid],32).sort_values('source_id').to_csv(os.path.join(H,'gaia-dr3.csv'),index=False,lineterminator='\n')
