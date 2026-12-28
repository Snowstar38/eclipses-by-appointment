"""Gaia DR3 rows (parallax, colour, temperature) of 1,728 edge-on astrometric orbits (Chopard & Vilhem's track 3, picked by tilt alone), the ordinary binaries that barium_partners.py sets the barium dwarfs against.
Run from the repository root:  python3 reviews/duet-findings/spectra/control_orbits.py   (12 min; writes control-orbits.csv.gz)"""
import os,sys,pandas as pd;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H+'/../long-orbits');import gaia_rows as G
t=pd.read_csv(H+'/../../novelty-reconciliation/chopard-evidence/extracted/gaia-dr3-edge-on-orbits-tess-eclipses-v1.2.0/track3_astrometric_orbits_selected.csv');G.COL+=['mh_gspphot','rv_amplitude_robust']
if __name__=='__main__':
    r=G.fetch(list(t.source_id.astype('int64')),32)[['source_id','parallax','parallax_error','ruwe','phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','teff_gspphot','logg_gspphot','mh_gspphot']]
    t.drop(columns='g').merge(r,on='source_id').round(6).to_csv(H+'/control-orbits.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=1))
