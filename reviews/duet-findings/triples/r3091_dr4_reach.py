"""Can an outer orbit near Gaia DR4's 2,057 +- 283 d (R3091, TIC 287148486) make the 20-min swing of its eclipses once
the period, eccentricity, periastron and omega are all free? r3091_ltt.py holds DR4's shape and moves only its phase.
Times: r3091_ltt.py's 'lc+cube' set (primary sector means, 2018.6-2026.3). Model: line + K [sqrt-form light travel of an
eccentric orbit], K signed and linear (K < 0: the pair moves opposite to the photocentre, a luminous third star).
For each outer period the best chi2 is given (a) with e, omega, Tp free (e <= 0.8), (b) with DR4's e, omega and Tp as
Gaussian priors, each at its published error (Tp counted from J2017.5; cycles of the trial period either side). K is turned
into what it asks: third mass at the pair's 1.81 Msun, edge-on. (c) as (b), with K not free but set by a third star
that gives light: m3 0.9-1.4 Msun (r3091_thirdlight.py's 1.1-1.3 and a step either side), the pair opposite the
photocentre; its share of the light then follows from DR4's photocentre size, beta = m3/M + a0/a_rel. Run from the repository root:
  python3 reviews/duet-findings/triples/r3091_dr4_reach.py > reviews/duet-findings/triples/r3091-dr4-reach-output.txt   (1 min)"""
import os,math,numpy as np,pandas as pd
from scipy.optimize import brentq
H=os.path.dirname(os.path.abspath(__file__));D=pd.read_csv(os.path.join(H,'..','timing','r3091-cube-vs-lc.csv'));p=D[D.kind=='pri'].sort_values('sector')
ov=p[p['diff'].notna()];w=1/ov.diff_err**2;off=(w*ov['diff']).sum()/w.sum();oe=(1/w.sum())**.5
l=p[p.lc_oc.notna()];c=p[p.lc_oc.isna()&p.cube_oc.notna()]
t=np.r_[l.lc_btjd,c.btjd];y=np.r_[l.lc_oc,c.cube_oc-off];s=np.hypot(np.r_[l.lc_err,np.hypot(c.cube_err,oe)],.5)
MP=1.81;G=dict(P=(2057.3,283.),e=(.332,.128),om=(342.65,11.4),tp=(936.875+927.43,92.1))
A0=np.column_stack([np.ones_like(t),(t-t.mean())/1000])/s[:,None];Q,_=np.linalg.qr(A0);Y=y/s;Yr=Y-Q@(Q.T@Y)
def kep(M,e):
    E=M+e*np.sin(M)
    for _ in range(30): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return E
def m3(K):   # third mass whose pull puts the pair on an orbit of K minutes, period P
    return lambda P:brentq(lambda m:m/(m+MP)**(2/3)*(P/365.25)**(2/3)*8.3168-abs(K),1e-4,1e3)
es=np.arange(0,.81,.05);oms=np.radians(np.arange(0,360,5));ph=np.arange(0,1,.01)
rows=[];C=[];A0AU=.336
for P in list(range(1500,3001,100))+list(range(3250,6001,250)):
    b=[(1e9,)]*2;bc=(1e9,)
    for e in es:
        M=2*np.pi*((t[None,:]-t.min())/P-ph[:,None]);E=kep(M,e);X=np.cos(E)-e;Z=np.sqrt(1-e*e)*np.sin(E)
        L=(X[:,None,:]*np.sin(oms)[None,:,None]+Z[:,None,:]*np.cos(oms)[None,:,None])/s   # unit: a sin i
        R=L-(L@Q)@Q.T;n=(R*R).sum(-1);d=R@Yr;chi=(Yr@Yr)-d*d/n;K=d/n
        tp=t.min()+ph*P;dt=(tp-G['tp'][0]+P/2)%P-P/2;do=(np.degrees(oms)-G['om'][0]+180)%360-180
        pr=(dt[:,None]/G['tp'][1])**2+(do[None,:]/G['om'][1])**2+((e-G['e'][0])/G['e'][1])**2
        for j,q in enumerate((chi,chi+pr)):
            i=np.unravel_index(q.argmin(),q.shape)
            if q[i]<b[j][0]: b[j]=(q[i],chi[i],e,math.degrees(oms[i[1]]),tp[i[0]],K[i])
        for m in np.arange(.9,1.41,.1):
            k=-m/(m+MP)**(2/3)*(P/365.25)**(2/3)*8.3168;q=chi+n*(K-k)**2+pr;i=np.unravel_index(q.argmin(),q.shape)
            if q[i]<bc[0]: bc=(q[i],q[i]-pr[i],e,math.degrees(oms[i[1]]),tp[i[0]],k,m)
    C.append((P,bc))
    rows.append((P,b))
print(f'{len(t)} primary sector means, line chi2 {Yr@Yr:.0f}; period prior not included')
print('P3 (d) | free e, omega, Tp: chi2 (dof 2), e, omega, K min, m3 | with DR4 e, omega, Tp priors: total, times chi2, e, omega, Tp-DR4 (d), K min, m3')
for P,(a,q) in rows:
    f=lambda K:m3(K)(P)
    print(f'{P:5d} | {a[1]:7.1f} e {a[2]:.2f} om {a[3]:4.0f} K {a[5]:+6.1f} m3 {f(a[5]):6.2f} | {q[0]:7.1f} times {q[1]:7.1f} e {q[2]:.2f} om {q[3]:4.0f} dTp {(q[4]-G["tp"][0]+P/2)%P-P/2:+5.0f} K {q[5]:+6.1f} m3 {f(q[5]):6.2f}')
print('luminous third star: P3 | total, times chi2, e, omega, Tp-DR4, K, m3, implied light share; total with the period prior')
for P,q in C:
    m=q[6];M=m+MP;ar=M**(1/3)*(P/365.25)**(2/3)
    print(f'{P:5d} | {q[0]:7.1f} times {q[1]:7.1f} e {q[2]:.2f} om {q[3]:4.0f} dTp {(q[4]-G["tp"][0]+P/2)%P-P/2:+5.0f} K {q[5]:+6.1f} m3 {m:.1f} beta {m/M+A0AU/ar:.2f}; {q[0]+((P-G["P"][0])/G["P"][1])**2:7.1f}')
