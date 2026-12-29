"""Two bound pairs feel two things: light travel round the shared orbit moves their clocks opposite ways, and each pair's pull lengthens the other's period near closest approach, which moves both clocks the same way, by the square of each pair's period.
Both follow from one orbit (P, e, omega, date) and two masses; each kind of eclipse keeps a straight clock of its own. One plane, seen edge on.
python3 pull.py ROW [ROW ...]   (under a minute a star on 4 processes)
python3 pull.py control        the pull with the wrong sign for R8998 and R8789, and Gaia's orbit for R8789, R8795, R8866 and R8635 (1 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np;from multiprocessing import Pool;from scipy.optimize import least_squares
import mutual as M
LO,HI=.6,4.                                                         # mass of a pair, Msun
def model(S,q,PP,pull=True,parts=False):
    lp,e,w,T,m1,m2=q;P=np.exp(lp);t,one=S[0],S[1];a=(M_:=m1+m2)**(1/3)*(P/365.25)**(2/3)*8.317
    m=2*np.pi*((t-T)/P%1);E=m+e*np.sin(m)
    for _ in range(15): E=E-(E-e*np.sin(E)-m)/(1-e*np.cos(E))
    v=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));v=v%(2*np.pi)
    L=a*(1-e*e)/(1+e*np.cos(v))*np.sin(v+w);D=1440/(2*np.pi*P)*(1-e*e)**-1.5*(v-m+e*np.sin(v))
    l=np.where(one,m2/M_*L,-m1/M_*L);d=np.where(one,m2/M_*PP[0]**2*D,m1/M_*PP[1]**2*D);return (l,d) if parts else l+d*pull
def res(q,S,PP,pull):
    y,s,B=S[2],S[3],S[4];r=(y-model(S,q,PP,pull))/s;A=B/s[:,None];return r-A@np.linalg.lstsq(A,r,rcond=None)[0]
def straight(S): A=S[4]/S[3][:,None];y=S[2]/S[3];return ((y-A@np.linalg.lstsq(A,y,rcond=None)[0])**2).sum()
def run(a):
    S,PP,pull,q0,fix=a;lo=np.array([q0[0]-.02,0,-20,q0[3]-9000,LO,LO]);hi=np.array([q0[0]+.02,.8,20,q0[3]+9000,HI,HI])
    if fix: lo[0],hi[0]=q0[0]-1e-3,q0[0]+1e-3;lo[1],hi[1]=max(q0[1]-fix,0),q0[1]+fix
    try: r=least_squares(res,q0,args=(S,PP,pull),bounds=(lo,hi),x_scale=[.01,.1,.5,50,.3,.3],max_nfev=30)
    except Exception: return 1e9,q0
    return 2*r.cost,r.x
def search(row,pull,pool,P=None,e=None,fix=0):
    S=M.setup(row);d=M.D[M.D.row==row];PP=[np.polyfit(d[d.kind==k].turn,d[d.kind==k].btjd,1)[0] for k in('1m','2m')];rng=np.random.default_rng(3);J=[]
    G=[P] if P else np.exp(np.arange(np.log(150),np.log(4000),.04))
    for p in G:
        for i in range(160 if P else 26): J.append((S,PP,pull,np.array([np.log(p),e if P else rng.uniform(.03,.7),rng.uniform(0,6.28),rng.uniform(0,p)+1500,rng.uniform(1,3.5),rng.uniform(1,3.5)]),fix))
    return S,PP,sorted(pool.map(run,J,chunksize=20),key=lambda z:z[0])
def show(S,PP,R,n=6):
    O=[]
    for c,q in R:
        if all(abs(q[0]-o[1][0])>.03 for o in O): O.append((c,q))
        if len(O)==n: break
    for c,q in O:
        l,d=model(S,q,PP,parts=True);o=S[1];g=lambda x:np.ptp(x)/2 if len(x) else 0
        print(f'    chi2 {c:6.1f}  P {np.exp(q[0]):6.0f} d  e {q[1]:.2f}  masses {q[4]:.1f} + {q[5]:.1f}  light +-{g(l[o]):.0f}/{g(l[~o]):.0f} min  pull +-{g(d[o]):.0f}/{g(d[~o]):.0f} min')
if __name__=='__main__':
    with Pool(4) as p:
        if sys.argv[1:]==['control']:
            for row in('R8998','R8789'): S,PP,R=search(row,-1,p);print(f'{row}, control: pull with the wrong sign');show(S,PP,R,1)
            for row,P,e in(('R8789',1005.76,.259),('R8795',2094.8,.343),('R8866',1071.66,.096),('R8635',1330.06,.666)): S,PP,R=search(row,True,p,P,e,.08);print(f"{row} on Gaia's period, e within 0.08 of Gaia's ({len(S[0])} times, {S[4].shape[1]} clock numbers, straight clocks chi2 {straight(S):.0f})");show(S,PP,R,1)
            sys.exit()
        for row in sys.argv[1:]:
            for pull in(False,True):
                S,PP,R=search(row,pull,p);print(f"{row} ({len(S[0])} times, {S[4].shape[1]} clock numbers): {'light travel and pull' if pull else 'light travel alone'}");show(S,PP,R,6 if pull else 2)
