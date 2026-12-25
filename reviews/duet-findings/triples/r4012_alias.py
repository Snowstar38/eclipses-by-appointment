"""R4012 (TIC 116276192, a giant eclipsed every 37.560 d): is Gaia DR4's 192.5-d astrometric orbit a third star?  The least period ratio a triple can keep (Mardling & Aarseth 2001, written in periods, as in dr4_outer_stability.py),
the photocentre orbit that the 37.6-d pair itself makes (K1, parallax, dark companion), and the frequencies at which that motion returns through the 62.97-d precession of Gaia's scan.
Run from the repository root:  python3 reviews/duet-findings/triples/r4012_alias.py > reviews/duet-findings/triples/r4012-alias-output.txt"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));d=pd.read_csv(os.path.join(H,'..','long-orbits','stacked','dr4-nss-rows.csv'),low_memory=False);d=d[d.row_id=='R4012'].set_index('solution_type');s,o=d.loc['SB1'],d.loc['Orbital'];P1=37.560081;PR=62.97
def limit(e,q,i): Y=2.8*(1-.3*i/180)*((1+q)*(1+e)/np.sqrt(1-e))**.4;return (Y/(1-e))**1.5/np.sqrt(1+q)
for e in(o.eccentricity,max(0,o.eccentricity-o.eccentricity_error),0): print(f'e2 {e:.2f}: a lasting triple needs P2/P1 over {limit(e,.1,180):.1f} (q 0.1, retrograde) to {limit(e,1,0):.1f} (q 1, coplanar); DR4 has {o.period/P1:.2f}')
a=s.semi_amplitude_primary*P1*86400/2/np.pi/1.495978707e8*o.parallax;print(f'photocentre of the pair itself {a:.3f} mas (dark companion); DR4 fits {o.semi_major_axis:.3f} +- {o.semi_major_axis_error:.3f} mas at {o.period:.2f} +- {o.period_error:.2f} d, i {o.inclination:.1f}, significance {o.significance:.1f}')
for j in(1,2,3): print(f'1/{P1:.3f} - {j}/{PR}: {1/(1/P1-j/PR):+.1f} d; off DR4 by {abs(abs(1/P1-j/PR)-1/o.period)*2000:.2f} of a resolution element (1/2000 d)')
n=8*2*abs(abs(1/P1-2/PR)-1/o.period)*60;print(f'chance that one of the eight aliases with j up to 4 falls as close: {n:.2f}')
