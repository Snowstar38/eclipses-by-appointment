"""R4777's outer period from its eclipse times alone: clock.py's model with Gaia's elements left out, started at twelve periods.
  python3 reviews/duet-findings/triples/compact/free_period.py > reviews/duet-findings/triples/compact/r4777-free-output.txt     (about a minute)
"""
import numpy as np;import clock as C
from multiprocessing import Pool
Z=C.load(C.SOL)['R4777:0'][1]
def g(P2):
    F=C.Fit('R4777',free=True);b=None
    for k in range(3):
        y=np.array(Z);y[2]=P2;y[3]+=np.random.default_rng(int(P2)*7+k).uniform(-60,60)*(k>0)
        try:q=F.solve(y,0,(4,0),14)
        except Exception:continue
        if b is None or q[0]<b[0]:b=q
    return P2,(b[0],np.round(b[1],3)) if b else None
if __name__=='__main__':
    with Pool(2) as p:
        for P,q in p.imap(g,[120,140,155,170,178,185,192,200,215,235,260,300]):print(f'start {P} d: chi2 {q[0]:.0f} at P2 {q[1][2]:.2f} d, m3/pair {q[1][6]:.3f}',flush=True)
