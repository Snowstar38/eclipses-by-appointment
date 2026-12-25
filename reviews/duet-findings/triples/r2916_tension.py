"""Where each solution of R2916's light (r2916-solutions.json) pays: the light, the times and depths, Gaia DR4's outer orbit, and the stars.
Run: ST=10 GAIA=1 python3 reviews/duet-findings/triples/r2916_tension.py > reviews/duet-findings/triples/r2916-tension-output.txt"""
import os,json,numpy as np
import switch_photodyn as S
S.setup('R2916');S.use('R2916');S.TE,S.DE=.001,.03;ng=8
for q in json.load(open(os.path.join(S.H,'r2916-solutions.json'))):
    p=np.array(q['x']);r=S.resid(p);n=len(S.T);z=S.prior(p);g=S.gaia(p);t=S.times(p,False);m,f=S.fitted(p)
    print('chi2 %.1f  tilt %.1f deg  m3 %.2f  outer period %.2f d, e %.2f'%(q['chi2'],S.tilt(p),p[11],p[5],np.hypot(p[7],p[8])))
    print('   light %.1f for %d points; sector depth factors %s; all but the light %.1f; eclipse times %.1f and depths %.1f of %d'%((r[:n]**2).sum(),n,' '.join('%.2f'%v for v in f),(r[n:]**2).sum(),(t[0::2]**2).sum(),(t[1::2]**2).sum(),len(t)//2))
    print('   Gaia pulls (periastron time at two dates, then e cos w, e sin w, period, inclination, light centre):',' '.join('%+.1f'%v for v in g),' stars:',' '.join('%+.1f'%v for v in z[:6]))
