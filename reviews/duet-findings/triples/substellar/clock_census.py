"""Faint third star or hidden near-twin?  An astrometric outer orbit gives the same photocentre for a faint star of m3_dark or for a near-twin of the bright star whose light nearly cancels the motion (census.csv: m3_dark, m3_twin); the eclipse clock tells them apart,
since the pair's light travel is k 1 times the photocentre's for a dark body and k_twin (3 to 15) times for a twin.  Every DR4 orbit of significance over 5 with m3_dark under 0.4 Msun whose pair has sector-mean eclipse times (the sweeps' files; r1296-times.csv's cube times) in three or more
stretches: chi2, DR4's P, e, omega, T_p free within their errors and the omega branch free, at k 1 and at k_twin, and the range of |k| within 4 of the best.  Rows where the third body's pull on the pair (dyn_min) passes a third of the dark light travel are left out, as they need a three-body fit.
Then R1150, whose DR4 orbit is known to 0.5%, with that orbit held.  Run from the repository root:  python3 reviews/duet-findings/triples/substellar/clock_census.py > reviews/duet-findings/triples/substellar/clock-census-output.txt   (under a minute, offline; writes clock-census.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
from scipy.optimize import brentq
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..'));import dr4_clock_sweep as S
S.NEP=3;d=pd.read_csv(os.path.join(H,'r1296-times.csv'));d=d[d.light=='cube']
S.T=pd.concat([S.T[S.T.row_id!='R1296'],pd.DataFrame(dict(row_id='R1296',kind='p',sector=d.sector*100+d.cycle%100,btjd=d.btjd,oc=d.oc_line_min,err=d.err_min,src='r1296-times.csv'))])
G=np.array([.4,.6,.8,1,1.25,1.6,2,2.5,3.2,4,5,6.5,8,10,13,17])
def f(r):
    x=S.c.loc[r]
    if not np.isfinite(x.m3_twin): return
    z=S.data(r)
    if z is None or len(z[1])<=z[4].shape[1]: return
    M=x.M12;tw=x.m3_twin/(M+x.m3_twin)*((M+x.m3_twin)*(x.period/365.25)**2)**(1/3)/(x.semi_major_axis/x.parallax);dyn=x.P_pair**2/x.period*x.m3_dark/M/2/np.pi*1440/(1-x.eccentricity**2)**1.5
    if dyn>z[7]/3: return
    y=z[1].oc.values*z[3];line=((y-z[4]@np.linalg.lstsq(z[4],y,rcond=None)[0])**2).sum();g=lambda k:min(S.best(z,k,3).fun,S.best(z,-k,3).fun);v=np.array([g(k) for k in G]);D,W=g(1.),g(tw);ok=G[v<min(v.min(),D,W)+4]
    return dict(row_id=r,tic=x.tic,P_pair=x.P_pair,P2=x.period,significance=x.significance,m3_dark=x.m3_dark,m3_twin=x.m3_twin,k_twin=tw,times=len(y),stretches=z[2],dof=len(y)-z[4].shape[1],chi2_line=line,chi2_dark=D,chi2_twin=W,k_low=ok.min(),k_high=ok.max())
if __name__=='__main__':
    q=S.c[(S.c.m3_dark<.4)&(S.c.significance>5)]
    with Pool(4) as p: R=pd.DataFrame([a for a in p.map(f,q.index.unique(),chunksize=1) if a]).sort_values('m3_dark')
    R['verdict']=np.where(R.chi2_twin-R.chi2_dark>9,'faint',np.where(R.chi2_dark-R.chi2_twin>9,'twin','open'));R.round(4).to_csv(os.path.join(H,'clock-census.csv'),index=False,lineterminator='\n')
    print(len(q),'orbits;',len(R),'rows with times enough:',R.verdict.value_counts().to_dict());print(R.drop(columns='tic').round(2).to_string(index=False))
    z=S.data('R1150');x,g,ep,W,B,c0,se,A=z;s=A*S.shape(g.btjd.values,c0)*W;y=g.oc.values*W;e=lambda k:((y-k*s-B@np.linalg.lstsq(B,y-k*s,rcond=None)[0])**2).sum()
    M=np.c_[B,s];k=np.linalg.lstsq(M,y,rcond=None)[0][-1];a=abs(k)*x.semi_major_axis/x.parallax
    print(f'R1150 on DR4\'s orbit as published: line {e(0):.0f}, dark {min(e(1),e(-1)):.0f}, k {k:.2f} +- {np.linalg.pinv(M.T@M)[-1,-1]**.5:.2f} chi2 {e(k):.1f} for {len(y)-3}; a12 {a:.2f} au')
    for m0 in(1.,1.4,2.): m=brentq(lambda m:m**3/(m0+m)**2-a**3/(x.period/365.25)**2,.01,30);print(f'   pair {m0}: m3 {m:.2f} Msun, light share {(1+1/abs(k))*m/(m0+m):.2f} or {(1-1/abs(k))*m/(m0+m):.2f}')
