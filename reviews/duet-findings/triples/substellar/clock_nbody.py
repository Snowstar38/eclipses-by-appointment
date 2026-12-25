"""The census's near-twins (clock_census.py) with the third body's pull on the pair as well as its light travel: three-body integrations (rebound) against each row's primary times.  Pair circular and edge-on, at the masses in ROWS; outer orbit at DR4's inclination, its node on the pair's
or 180 deg from it (other nodes: r1150_heldout.py), both omega branches, DR4's P, e, omega, T_p free within their errors, a line fitted to each run.  For each third mass the least chi2, DR4 terms in: the lowest mass of a row is its dark solution's.  R1296 is run on its cube times and on QLP's (R1296q, sector 55's last left out), R924 on the sweep's light-curve times and on its cube times to 2026 (R924c).
Run from the repository root:  python3 reviews/duet-findings/triples/substellar/clock_nbody.py > reviews/duet-findings/triples/substellar/clock-nbody-output.txt   (offline, about four minutes on four cores; row names as arguments run those rows alone)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,rebound
from scipy.optimize import minimize
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..'));import dr4_clock_sweep as S
S.NEP=3;D=2*np.pi/365.25;AU=499.005/86400
ROWS={'R1150':(.72,.20,(.17,.6,.9)),'R924':(1.15,.25,(.08,.8,1.2)),'R924c':(1.15,.25,(.08,.7,1.2)),'R1532':(1.75,.35,(.12,.7,1.3)),'R1455':(.92,.84,(.05,.08,.11,.15,.3)),'R1677':(1.1,.9,(.15,.25,.35,.5,1.)),'R1296':(1.15,.35,(.07,.5,1.)),'R1296q':(1.15,.35,(.07,.5,1.))}
def load(r):
    x=S.c.loc[r.rstrip('qc')];C=np.array([x.period,x.eccentricity,x.arg_periastron,936.875+x.t_periastron]);E=np.array([x.period_error,x.eccentricity_error,x.arg_periastron_error,x.t_periastron_error])
    if r=='R1455': d=pd.read_csv(os.path.join(H,'r1455-times.csv'));d=d[d.kind=='P'];t,y,e,s=d.btjd.values,d.oc_line_min.values,d.err_min.values,d.sector.values;cov=np.diag(e**2)+.01*(s[:,None]==s[None])
    elif r=='R924c':
        d=pd.read_csv(os.path.join(H,'..','..','timing','untimed-clocks-events.csv'));g=[]
        for a,q in d[(d.row_id=='R924')&(d.kind=='p')].groupby('sector'): v=1/(q.err_min**2+.09);g.append((q.btjd.mean(),(v*q.oc_min).sum()/v.sum(),np.hypot(max(v.sum()**-.5,q.oc_min.std(ddof=1)/len(q)**.5 if len(q)>1 else 0),.5)))
        t,y,e=np.array(g).T;cov=np.diag(e**2)
    elif r.startswith('R1296'):
        d=pd.read_csv(os.path.join(H,'r1296-times.csv'));d=d[(d.light==('QLP' if r[-1]=='q' else 'cube'))&(d.err_min<9)];t,y,e,s=d.btjd.values,d.oc_line_min.values,d.err_min.values,d.sector.values;cov=np.diag(e**2)+.04*(s[:,None]==s[None])
    else: g=S.data(r)[1];g=g[g.kind=='p'];t,y,e=g.btjd.values,g.oc.values,g.err.values;cov=np.diag(e**2+.04)
    P=x.P_pair;T0=t[0];c=np.round((t-T0)/P);W=np.linalg.cholesky(np.linalg.inv(cov)).T;return C,E,np.radians(x.inclination),P,T0,c,y,W,W@np.c_[np.ones(len(c)),c]
def curve(z,p,M,m3,br,om):
    P2,e2,w,Tp=p;P,T0,c=z[3:6];N0=c.min();t0=T0+(N0-.25)*P;x=rebound.Simulation();x.integrator='ias15';x.t=t0*D
    x.add(m=M[0]);x.add(m=M[1],P=P*D,e=0,inc=np.pi/2,Omega=0,omega=0,f=0);x.add(m=m3,P=P2*D,e=e2,inc=z[2],Omega=om,omega=np.radians(w+br),M=2*np.pi*((t0-Tp)/P2%1));x.move_to_com();q=x.particles;o={};sh=0
    for i in np.unique(c-N0):                                                      # body 2 crosses towards +z a quarter orbit on; the predicted moment is mended by Newton steps, following the last shift
        k=np.arange(int(max(o)) if o else 0,int(i)+1,20);
        for j in np.r_[k[1:],int(i)]:
            x.integrate((t0+(j+.25)*P+sh)*D)
            for _ in range(5): x.integrate(x.t-(q[1].x-q[0].x)/(q[1].vx-q[0].vx))
            sh=x.t/D-t0-(j+.25)*P
        o[i]=(sh-q[0].z*AU)*1440
    return np.array([o[a-N0] for a in c])
def chi(p,z,M,m3,br,om):
    if not 0<=p[1]<.85 or abs(p[0]-z[0][0])>6*z[1][0]: return 1e6
    y=z[7]@(z[6]-curve(z,p,M,m3,br,om));v=y-z[8]@np.linalg.lstsq(z[8],y,rcond=None)[0];return v@v+(((p-z[0])/z[1])**2).sum()
def job(a): r,m,b,o,k=a;z=load(r);q=minimize(chi,z[0]+z[1]*np.array(k)*.6,args=(z,ROWS[r][:2],m,b,o),method='Nelder-Mead',options=dict(maxiter=70));return a,q.fun,((q.x-z[0])/z[1]).round(1),len(z[5])-2
if __name__=='__main__':
    rows=sys.argv[1:] or list(ROWS);J=[(r,m,b,o,k) for r in rows for m in ROWS[r][2] for b in(0,180) for o in(0.,np.pi) for k in((0,0,0,0),)]
    with Pool(4) as p: R=p.map(job,J,chunksize=1)
    for r in rows:
        print(f'{r}: pair {ROWS[r][0]} + {ROWS[r][1]} Msun')
        for m in ROWS[r][2]: b=min((q for q in R if q[0][:2]==(r,m)),key=lambda q:q[1]);print(f'   m3 {m:.2f} Msun: chi2 {b[1]:.1f} for {b[3]}; pulls {b[2]}; omega +{b[0][2]}, node {np.degrees(b[0][3]):.0f}')
