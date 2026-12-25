"""Do old stars keep circular orbits out to longer periods? Gaia orbits of dwarfs (M_G > 2.8), thick-disc and halo stars (tdd > 2) against thin-disc ones (tdd < 0.1), and against thin-disc stars matched in colour, brightness and period.
Run from the repository root:  python3 reviews/duet-findings/old-stars/circular.py > reviews/duet-findings/old-stars/circular-output.txt"""
import os,numpy as np,pandas as pd;from scipy.stats import fisher_exact
q=pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)),'kinematics.csv'));q=q[q.e.notna()&(q.M_G>2.8)&(q.P_orbit>0)];r=np.random.default_rng(1)
for a,b in((12,20),(20,30),(12,30),(30,60)):
    z=q[q.P_orbit.between(a,b)];o,t=z[z.tdd>2],z[z.tdd<.1];X=lambda d:np.column_stack([d.bp_rp/.05,d.M_G/.25,np.log10(d.P_orbit)/.04]);n=np.argsort(((X(o)[:,None]-X(t)[None])**2).sum(2),1)[:,:8]
    for cut in(.05,.1):
        c=t.e.values[n]<cut;T=[[(o.e<cut).sum(),(o.e>=cut).sum()],[(t.e<cut).sum(),(t.e>=cut).sum()]];s=np.array([np.mean(c[np.arange(len(o)),r.integers(0,8,len(o))]) for _ in range(20000)]);print(f'P {a}-{b} d, e < {cut}: old {T[0][0]} of {len(o)} ({T[0][0]/len(o):.2f}), thin disc {T[1][0]} of {len(t)} ({T[1][0]/len(t):.2f}), Fisher p {fisher_exact(T)[1]:.4f}; matched thin disc {c.mean():.3f}, as many as the old ones in {np.mean(s>=T[0][0]/len(o)):.4f} of draws')
