"""Masses (times sin^3 i) of the stacked-appointment additions with a double-lined DR4 orbit (long-orbits/stacked/dr4-nss-rows.csv), with errors from K1, K2 and e drawn independently.
Run from the repository root:  python3 reviews/duet-findings/masses/dr4_sb2_stacked.py > reviews/duet-findings/masses/dr4-sb2-stacked-output.txt"""
import os,numpy as np,pandas as pd
d=pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','long-orbits','stacked','dr4-nss-rows.csv'),low_memory=False);r=np.random.default_rng(1);n=100000
for x in d[d.solution_type=='SB2'].itertuples():
    e=np.clip(r.normal(x.eccentricity,x.eccentricity_error,n),0,.98);a=r.normal(x.semi_amplitude_primary,x.semi_amplitude_primary_error,n);b=r.normal(x.semi_amplitude_secondary,x.semi_amplitude_secondary_error,n);f=1.0361e-7*(1-e*e)**1.5*(a+b)**2*x.period
    print(f'{x.row_id}: P {x.period:.4f} d, e {x.eccentricity:.3f}, K1 {x.semi_amplitude_primary:.2f}, K2 {x.semi_amplitude_secondary:.2f} km/s; M1 sin3i {np.median(f*b):.3f} +- {np.std(f*b):.3f}, M2 sin3i {np.median(f*a):.3f} +- {np.std(f*a):.3f} Msun')
