"""Did the tide that circularised these orbits work at the hosts' present size, and does the tide that locks their spins? Logistic fits of 'eccentric' on the
hosts of masses/companions (P under 40 d) and of 'slow' on spin.py's rotators, on orbital period, host radius and M2/M1. A tide raised on a star of radius R1 depends on
a/R1, so at a coefficient B per dex of period (a goes as P^2/3) it asks for -1.5 B per dex of R1. Eccentric: Gaia e over 0.05 at 4 sigma, or a second eclipse more than 0.02 in
e cos w from half an orbit; circular: e error under 0.04, e under 3 sigma and no such second eclipse; under 6 d a second eclipse within 0.006 of half an orbit
overrules Gaia's e. Repeated with the second eclipses alone.
Run from the repository root:  python3 reviews/duet-findings/circularisation/spin/radius_test.py > reviews/duet-findings/circularisation/spin/radius-test-output.txt"""
import numpy as np,pandas as pd,scipy.optimize as so,spin
R=spin.R;d=R.d[(R.d.Kf<.12)&(R.d.R1<3.2)].copy();X=np.log10(d.Teff)-4.1;M=np.ones(len(d))
for _ in range(20): r=np.log10(M/d.R1**3);M=10**(.458+1.430*X+.329*X**2-.042*r+.067*r**2+.010*r**3)
F=1.0361e-7*d.gaia_K1_kms**3*d.P*(1-d.e_use**2)**1.5/d.sini.fillna(1)**3;d['m2']=[so.brentq(lambda m:m**3/(a+m)**2-f,1e-5,90) for f,a in zip(F,M)];d['q']=d.m2/M
d['la']=np.log10(4.2083*d.P**(2/3)*(M+d.m2)**(1/3)/d.R1);d['lP'],d['lR'],d['lq']=np.log10(d.P),np.log10(d.R1),np.log10(d.q)
S=pd.read_csv(R.P_('secondaries.csv')).set_index('row_id');ec=(np.pi/2*(d.row_id.map(S.sec_phase.where(S.sn>7))-.5)).abs();e,ee=d.gaia_eccentricity,d.e_err;off=ec>.02
d['slow']=np.where((e>4*ee)&(e>.05)|off,1,np.where((ee<.04)&(e<3*ee)&~off,0,-1));d.loc[(ec<.006)&(d.P<6),'slow']=0;d['by_eclipse']=np.where(off,1,np.where(ec<.006,0,-1))
def run(l,w,P=(0,40)):
    w=w[(w.slow>=0)&w.P.between(*P)&(w.m2<1)];print(f'{l}: {w.slow.sum()} of {len(w)}, R1 10-90% {w.R1.quantile(.1):.2f}-{w.R1.quantile(.9):.2f}')
    for C in(['lP'],['la'],['lP','lR','lq']): b,B=spin.logit(w,C)
    print(f'  R1 coefficient {b[2]:+.1f} +- {B[:,2].std():.1f}; a tide at the present radius asks for {-1.5*b[1]:+.1f}');return w
w=run('eccentric orbits, hosts under 6,200 K',d[d.Teff<6200])
for a,b in((.6,1.3),(1.3,1.7),(1.7,2.2),(2.2,3.2)): z=w[w.R1.between(a,b)];print(f'  R1 {a}-{b}: at 4-8 d {z[z.P.between(4,8)].slow.sum()}/{z.P.between(4,8).sum()}, at 8-16 d {z[z.P.between(8,16)].slow.sum()}/{z.P.between(8,16).sum()}')
run('eccentric orbits, hosts over 6,200 K',d[d.Teff>=6200]);run('eccentric by the second eclipse alone, hosts under 6,200 K',d[d.Teff<6200].assign(slow=d.by_eclipse))
q=spin.stars();q['lR']=np.log10(q.R1);q=q[q.x.between(.85,1.45)&(q.P<9)];run('slowly turning hosts, all',q);run('slowly turning hosts, under 6,200 K',q[q.Teff<6200])
