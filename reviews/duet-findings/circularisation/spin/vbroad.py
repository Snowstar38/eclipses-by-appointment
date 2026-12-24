"""Gaia DR4's line broadening (vbroad, house pull: spin-vbroad-dr4.csv) against the spot periods of spin.csv: do the lines of the slowly turning hosts say so too?
On each star the lines should be 50.6 R1 / Prot km/s wide (R1 in Rsun, edge-on). The locked hosts, whose period is the orbit's either way, set how vbroad reads; for the slow ones the ratio of vbroad to
50.6 R1 / P (the orbit's period) should then sit lower by the spots' own lag if the star turns with its spots, and level with the locked ones if it is locked and the spots mislead.
vbroad under 10 km/s is near the spectrograph's floor and left out by the expected value, not by the measured one. R1: Gaia's (spin.csv), and the eclipse shape's (masses/companions).
Run from the repository root:  python3 reviews/duet-findings/circularisation/spin/vbroad.py > reviews/duet-findings/circularisation/spin/vbroad-output.txt"""
import os,numpy as np,pandas as pd
from scipy.stats import mannwhitneyu,spearmanr
H=os.path.dirname(os.path.abspath(__file__));q=pd.read_csv(os.path.join(H,'spin.csv')).merge(pd.read_csv(os.path.join(H,'spin-vbroad-dr4.csv'))[['row_id','vbroad','vbroad_error']],on='row_id');c=pd.read_csv(os.path.join(H,'..','..','masses','companions','companions.csv'))[['row_id','R1_ratio','b','lg_e']]
q=q.merge(c,on='row_id',how='left');q=q[(q.vbroad>0)&q.x.between(.85,1.45)&(q.gaia_eccentricity<.1)];q['Rs']=q.R1*q.R1_ratio;G=np.random.default_rng(1);print(f'{len(q)} near-circular hosts with vbroad, {(q.x>1.06).sum()} slow; median vbroad error {(q.vbroad_error/q.vbroad).median():.2f}')
med=lambda v:(np.median(v),np.std([np.median(G.choice(v,len(v))) for _ in range(1000)]))
for lab,R in(('Gaia radii',q.R1),('eclipse-shape radii',q.Rs)):
    for vmin in(8,10,14):
        k=q[(50.6*R/q.P>vmin)&R.notna()].copy();r=R[k.index];k['o']=k.vbroad/(50.6*r/k.P);k['s']=k.vbroad/(50.6*r/k.Prot);L,S=k[k.x<=1.06],k[k.x>1.06]
        if len(S)<4: print(f'{lab}, expected over {vmin} km/s: {len(L)} locked, {len(S)} slow, too few');continue
        a,b,d,e=med(L.o.values),med(S.o.values),med(S.s.values),np.median(S.x);w=lambda z:(np.sum(np.log(z.o)/((z.vbroad_error/z.vbroad)**2+.15**2))/np.sum(1/((z.vbroad_error/z.vbroad)**2+.15**2)),np.sum(1/((z.vbroad_error/z.vbroad)**2+.15**2))**-.5);l,t=w(L),w(S)
        print(f'{lab}, expected over {vmin} km/s: locked {len(L)}, vbroad over the orbit\'s speed {a[0]:.2f} +- {a[1]:.2f} (scatter {1.4826*np.median(abs(L.o-a[0])):.2f}); slow {len(S)}: over the orbit\'s {b[0]:.2f} +- {b[1]:.2f}, over the spots\' {d[0]:.2f} +- {d[1]:.2f}; slow over locked {b[0]/a[0]:.2f} (weighted means {np.exp(t[0]-l[0]):.2f} +- {np.exp(t[0]-l[0])*np.hypot(l[1],t[1]):.2f}), spots say {1/e:.2f}; Mann-Whitney p {mannwhitneyu(S.o,L.o,alternative="less")[1]:.3f}')
k=q[50.6*q.R1/q.P>8];print('all: vbroad against 50.6 R1/Prot, Spearman %.2f (p %.0e, n %d)'%(*spearmanr(k.vbroad,k.R1/k.Prot),len(k)))
k=q[(q.x>1.06)].sort_values('P');print('slow hosts: row, P, Prot/P, R1, orbit\'s speed, spots\' speed, vbroad +- error, spot amplitude, sectors')
for r in k.itertuples(): print(f'  {r.row_id} {r.P:.2f} {r.x:.2f} {r.R1:.2f} {50.6*r.R1/r.P:.0f} {50.6*r.R1/r.Prot:.0f} {r.vbroad:.0f} +- {r.vbroad_error:.0f} {1e3*r.amp:.1f} ppt {r.n_sectors}')
k=q[(50.6*q.R1/q.P>8)&(q.x>1.06)];m=(k.vbroad-50.6*k.R1/k.Prot*.91)/np.hypot(k.vbroad_error,.15*k.vbroad);print(f'slow hosts expected over 8 km/s whose lines are wider than their spots allow by over 2 sigma (15% floor, 0.91 scale): {(m>2).sum()} of {len(k)}: '+', '.join(k.row_id[m>2]))
j=q[(50.6*q.R1/q.P>8)&(q.x<=1.06)];m=(j.vbroad-50.6*j.R1/j.Prot*.91)/np.hypot(j.vbroad_error,.15*j.vbroad);print(f'locked: {(m>2).sum()} of {len(j)}: '+', '.join(j.row_id[m>2]))
