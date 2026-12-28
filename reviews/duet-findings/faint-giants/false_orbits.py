"""Which way do false orbits point?  A pulsating giant's velocity curve, read as an orbit, has its own lopsided shape, so its "periastron" falls at one place in the cycle; real orbits point every way.
omega of DR4's single-lined orbits of giants (e over 0.1 at 3 sigma, parallax over 5 sigma): Gaia's own pulsators, the orbits that would lie inside their star (inside-giants.csv), and the possible ones by the giant's size.
V test: the mean direction along the pulsators' own, in units of its scatter for orbits that point anywhere.
Run from the repository root:  python3 reviews/duet-findings/faint-giants/false_orbits.py > reviews/duet-findings/faint-giants/false-orbits-output.txt   (2 s)"""
import numpy as np,pandas as pd,inside_giants as N
H=N.H;d,_,_=N.table();d=d[(d.eccentricity>3*d.eccentricity_error)&(d.eccentricity>.1)&(d.parallax_over_error>5)&d.arg_periastron.notna()&~d.index.duplicated()];bad=d.index.isin(pd.read_csv(H+'inside-giants.csv').source_id);pul=d.solution_type.str.startswith('Pulsation')
def say(name,q,mu=None):
    w=np.radians(q.arg_periastron.values);n=len(w);z=np.exp(1j*w).mean();s=f'{name:58s}{n:6d}  toward {np.degrees(np.angle(z))%360:4.0f} deg, mean length {abs(z):.3f}, chance {np.exp(-n*abs(z)**2):.1e}'
    if mu is not None: v=(z*np.exp(-1j*np.radians(mu))).real;s+=f'; along the pulsators {v:+.3f} +- {(2*n)**-.5:.3f}, share like them {v/L:+.2f} +- {(2*n)**-.5/L:.2f}'
    print(s+'   by 45 deg '+' '.join(map(str,np.histogram(q.arg_periastron%360,np.arange(0,361,45))[0])))
p=d[pul&bad];z=np.exp(1j*np.radians(p.arg_periastron.values)).mean();MU=np.degrees(np.angle(z));L=abs(z)
say("Gaia's pulsators, orbit inside the star",p);say("Gaia's pulsators, the others",d[pul&~bad],MU)
o=d[~pul];b=bad[~pul]
say('called binaries, orbit inside the star',o[b],MU);say('  of these over 60 Rsun',o[b&(o.R>60)],MU);say('  under 60 Rsun',o[b&(o.R<=60)],MU)
for ty,nm in(('SB1','velocities alone'),('AstroSpectroSB1','velocities and the sky')):
    for lo,hi in((0,20),(20,40),(40,80),(80,130),(130,500)): say(f'possible orbits, {nm}, {lo}-{hi} Rsun',o[~b&(o.solution_type==ty)&o.R.between(lo,hi)],MU)
