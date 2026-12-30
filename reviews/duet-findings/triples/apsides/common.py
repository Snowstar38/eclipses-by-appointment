"""What drift.py, shapes.py and turn.py share: the pairs, their eclipse times, and gravity's rate."""
import os,sys;os.environ['OMP_NUM_THREADS']='1'
H=os.path.dirname(os.path.abspath(__file__))+'/';U_=H+'../';sys.path[:0]=[H,U_,U_+'pull',U_+'turning']
import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
import pull as U
def hosts():
    a=pd.concat([U.hosts().reset_index(),pd.read_csv(U_+'../../2026-12-29-fainter-pairs/host-stars.csv',low_memory=False)]).drop_duplicates('tic').set_index('tic')
    b=pd.read_csv(U_+'two-orbits/eclipsers.csv',dtype={'source_id':str}).drop_duplicates('tic').set_index('tic').drop(columns=['period2','eccentricity2']).join(pd.read_csv(H+'two-orbit-elements.csv').drop(columns='source_id').set_index('tic'));return a,b
def times():
    a=pd.concat([pd.read_csv(U_+f) for f in('pull/times.csv.gz','dark/times-fainter.csv.gz','dark/times-new.csv.gz')]);b=pd.read_csv(U_+'two-orbits/times.csv.gz');return pd.concat([a,b[~b.tic.isin(a.tic)]])
def wide():
    return pd.concat([pd.read_csv(U_+'pull/'+f) for f in('orbits.csv.gz','orbits-fainter.csv.gz')]).sort_values('significance',ascending=False).drop_duplicates('tic').set_index('tic')
def kinds(g):
    """first and second eclipses, odd ones out"""
    q=[g[(g.second==i)&(g.depth>0)&(g.err_d<.02)] for i in(0,1)];return [u[(u.depth>.4*u.depth.median())&(u.depth<2.5*u.depth.median())] for u in q]
def rate(P1,P3,e1,e3,share):
    """how fast gravity turns a small flat inner orbit, radians a year (quadrupole)"""
    return 1.5*np.pi*share*P1/P3**2*np.sqrt(1-e1**2)*(1-e3**2)**-1.5*365.25
def rate_gr(P,M,e): return 6*np.pi*(4.925491e-6*M*2*np.pi/(P*86400))**(2/3)/(1-e*e)*365.25/P
def seconds(g,P):
    """sector by sector: date, minutes by which the second eclipse misses its place between the first ones, error.  Both kinds in one sector, so light travel and camera clocks drop out"""
    a_,b_=kinds(g);O=[]
    for s in sorted(set(a_.sector)&set(b_.sector)):
        a,b=[u[u.sector==s] for u in(a_,b_)];W=[]
        for z in b.itertuples():
            i=a.iloc[abs(a.cycle-z.cycle).to_numpy().argsort()[:2]];w=1/np.hypot(i.err_d,.4/1440)**2
            W.append(((z.btjd-np.average(i.btjd-(i.cycle-z.cycle)*P,weights=w))*1440,np.sqrt(1/w.sum()+z.err_d**2+(.4/1440)**2)*1440,z.btjd))
        W=np.array(W);w=1/W[:,1]**2;O.append((s,np.average(W[:,2],weights=w),np.average(W[:,0],weights=w),max(np.sqrt(1/w.sum()),1.25*np.std(W[:,0])/np.sqrt(len(W)) if len(W)>2 else 0,.5)))
    return np.array(O)
