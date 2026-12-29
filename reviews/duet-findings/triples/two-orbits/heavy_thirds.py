"""How often the third body turns out to be an eclipsing pair, by the least mass Gaia's two orbits allow it.   python3 .../heavy_thirds.py > heavy-thirds-output.txt
Pairs are those on the star's own pixels (partners.py, placed.csv) whose light folds into eclipses or the two humps of a contact pair; pulsators and waves were set aside by eye."""
import numpy as np,pandas as pd,partners as R
s=R.stars();b=pd.read_parquet(R.W+'searched.parquet').set_index('tic');s=s[s.index.isin(b.index)&s.period2.notna()&(s.period2/s.period>5)&(s.period2>45)].copy()
PAIR={149804746:8.2259,434452777:.89984,265143271:1.57864,456855363:.79454,167800999:.792756,192008625:.294140,52368472:.325826,36951305:2.5737,204698586:.843813,72542478:1.12032,258507555:.8706715}
f1=1.0361e-7*s.semi_amplitude_primary**3*s.period*(1-s.eccentricity**2)**1.5;f2=1.0361e-7*s.semi_amplitude_primary2**3*s.period2*(1-s.eccentricity2**2)**1.5
# least masses: both orbits edge-on; the double-lined pairs give m1+m2 themselves
def least(r,a,b):
    if r.semi_amplitude_secondary==r.semi_amplitude_secondary: M=1.0361e-7*(r.semi_amplitude_primary+r.semi_amplitude_secondary)**3*r.period*(1-r.eccentricity**2)**1.5;M=max(M,r.m1)
    else: M=r.m1+R.share(a,r.m1)
    return R.share(b,M)
s['m3min']=[least(r,a,b_) for (_,r),a,b_ in zip(s.iterrows(),f1,f2)];s['pair']=s.index.isin(PAIR);print(len(s),'stars searched; third body an eclipsing pair in',s.pair.sum())
for lo,hi in((0,.5),(.5,.8),(.8,1.),(1.,1.2),(1.2,1.5),(1.5,9)): g=s[(s.m3min>=lo)&(s.m3min<hi)];print(f'  least mass {lo}-{hi} Msun: {g.pair.sum()} of {len(g)}')
print(s[s.pair].assign(P_B=[PAIR[t] for t in s[s.pair].index])[['g','period','period2','P_B','m1','m3min']].sort_values('m3min',ascending=False).round(3).to_string())
g=s[s.m3min>1.1];print('the',len(g),'over 1.1 Msun, and the light a single star of that mass would add to the bright star (its own mass from colour):');print(g.sort_values('m3min',ascending=False)[['g','bp_rp','R','m1','period','period2','m3min','pair','significance','gof']].round(2).head(40).to_string())
