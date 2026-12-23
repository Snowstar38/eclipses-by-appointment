"""R1026: compact_dr4.py's fixed-orbit fit (DR4's outer orbit held, third mass free, best of both omega branches) at six
nodes for two other pair masses, 0.5 + 0.45 and 0.9 + 0.8 Msun.
Run from the repository root:  NFEV=80 python3 reviews/duet-findings/triples/r1026_masses.py > reviews/duet-findings/triples/r1026-masses-output.txt"""
import sys, math, json, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.argv=['compact_dr4.py','R1026','fixed']
import compact_dr4 as C
E=C.E
for m1,m2 in ((0.5,0.45),(0.9,0.8)):
    E.M1,E.M2=m1,m2
    c2,x2=E.two_body()
    row=[]
    for node in (0,60,150,180,210,240):
        best=None
        for br in ('pair','third'):
            n,b,c,x=C.fit_fixed((node,br,x2,None))
            if c is not None and (best is None or c<best[0]): best=(c,x,br)
        row.append('%d: %.1f (m3 %.2f, e1 %.3f)'%(node,best[0],10**best[1][8],best[1][1]**2+best[1][2]**2))
    print('pair %.2f+%.2f two-body %.1f | '%(m1,m2,c2)+'; '.join(row), flush=True)
