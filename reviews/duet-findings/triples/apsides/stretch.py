"""Do stretched pairs ride leaning orbits?  Pairs over 3 d whose second eclipse is timed, split by how far it falls from half way (that is e cos w); the lean is how far Gaia's wide orbit is from edge-on.
python3 reviews/duet-findings/triples/apsides/stretch.py   (2 s) -> stretch-output.txt"""
from common import *;from scipy.stats import mannwhitneyu
L=[];say=lambda s:(print(s),L.append(s));x=pd.read_csv(H+'drift.csv').set_index('tic').join(wide()[['inclination','inclination_error','period','significance','eccentricity','outcome','solution_type']],how='inner');x['off']=abs(x.inclination-90);x['stretch']=np.pi/2*abs(x.phase2-.5);x=x[(x.significance>12)&x.off.notna()&(x.period>8*x.P)&(x.P>3)];y=x[x.outcome=='confirmed']
def pair(n,z):
    s,r=z[z.stretch>.05].off,z[z.stretch<.01].off;say(f'{n}: {len(s)} stretched, {len(r)} round; middle {s.median():.1f} and {r.median():.1f} deg off edge-on; within 15 deg {100*(s<15).mean():.0f}% and {100*(r<15).mean():.0f}%; over 30 deg {100*(s>30).mean():.0f}% and {100*(r>30).mean():.0f}%; chance {mannwhitneyu(s,r,alternative="greater").pvalue:.1g}')
pair('confirmed hosts',y);pair('with the probable',x);pair('tilt from the wobble alone',y[y.solution_type.isin(['Orbital','OrbitalAlternative'])])
for a,b in((3,6),(6,30)): pair(f'pairs of {a}-{b} d',y[(y.P>a)&(y.P<=b)])
for a,b in((0,400),(400,1000),(1000,3000)): pair(f'wide orbits of {a}-{b} d',y[(y.period>a)&(y.period<=b)])
c=np.sin(np.radians(y.off)).rank()/len(y);X=np.c_[np.ones(len(y)),(y.stretch>.05)*1.,np.log10(y.period)-3,np.log10(y.P)-1,y.eccentricity-.3];b=np.linalg.lstsq(X,c,rcond=None)[0];s=np.sqrt(np.diag(np.linalg.inv(X.T@X))*(c-X@b).var());say(f'rank of the lean on stretch, with the wide period, the pair period and the wide eccentricity held: {b[1]:.3f} +- {s[1]:.3f}')
open(H+'stretch-output.txt','w').write('\n'.join(L)+'\n')
