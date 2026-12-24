"""Gaia DR3 rows (parallax, magnitudes, RUWE, temperatures) of every catalogue star with a Gaia K1 and an eclipse depth outside R3504-R3858, for
k1_test.py; long-orbits/gaia_rows.py's reader of the HATS copy on MAST's public bucket. Writes k1-gaia-dr3.csv.
Run from the repository root:  python3 reviews/duet-findings/triples/k1_gaia.py   (about 5 min; numpy, pandas, pyarrow, fsspec, aiohttp)"""
import sys,csv,os
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','long-orbits'));import gaia_rows as g
g.COL=['source_id','parallax','parallax_error','ruwe','phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','teff_gspphot','ag_gspphot','ebpminrp_gspphot','rv_template_teff']
r=[x for x in csv.DictReader(open(os.path.join(H,'..','..','..','catalogue','systems-table.csv'))) if x['gaia_K1_kms'] and x['primary_depth_ppt'] and x['gaia_dr3_source_id']]
have={x['source_id'] for x in csv.DictReader(open(os.path.join(H,'..','long-orbits','gaia-dr3-rows.csv')))}
g.fetch([int(x['gaia_dr3_source_id']) for x in r if x['gaia_dr3_source_id'] not in have],48).drop_duplicates('source_id').sort_values('source_id').to_csv(os.path.join(H,'k1-gaia-dr3.csv'),index=False)
