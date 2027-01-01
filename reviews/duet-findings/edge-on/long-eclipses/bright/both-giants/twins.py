"""Bright eclipsing giants whose partner is a giant too (log g under 3.2, from Gaia's K1 and the eclipses' shape alone, ../weighed.csv): what they weigh if the two are alike in weight, as two giants of one age must be to a few parts in a hundred.
K1 as it stands, and raised by what one-line velocities lose to a partner with this share of the light (0.96 at 10-20%, 0.93 at 20-30%; masses/blended-lines/).   python3 twins.py"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/../';g=pd.read_csv(H+'gpair.csv',dtype={'row':str});w=pd.read_csv(H+'weighed.csv',dtype={'gaia':str});g['gaia']=g.row.str[1:]
m=w[(w.use=='partner swollen')&(w.logg2<3.2)].merge(g[['gaia','r1','K1','K1_e']],on='gaia')
for x in m.sort_values('g').itertuples():
    for cf in(1,.96 if x.light2<.2 else .93):
        a=2*x.K1/cf*x.period*86400*np.sqrt(1-x.ecc**2)/2/np.pi/np.sin(np.radians(x.inc))/6.957e5;M=(a/215.032)**3/(x.period/365.25)**2/2
        print(x.gaia,f'G {x.g:.2f} P {x.period:.4f} d, partner {100*x.light2:.0f}% of the light, K1/{cf}: {M:.2f} +- {3*x.K1_e/x.K1*M:.2f} Msun each, {x.r1*a:.1f} and {x.r1*x.k*a:.1f} Rsun, log g {4.438+np.log10(M/(x.r1*a)**2):.2f} and {x.logg2:.2f}; big one fills {x.r1/.379:.2f} of its lobe')
