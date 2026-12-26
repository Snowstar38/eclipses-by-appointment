"""Light-travel orbits with nothing taken from Gaia: a row's TESS eclipse times and NEOWISE's eclipses, exposure by exposure (neo_ltt.py), on a line plus a Kepler orbit whose period is stepped.
Prints the best chi2 at each outer period, its size (half the peak-to-peak light travel, min), eccentricity and periastron, and the least mass of the third body for a pair of the given mass.
Run from the repository root:  python3 reviews/duet-findings/infrared/neo_orbit.py R1364 1.6   (row, the pair's mass in Msun; about 1 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,math,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from multiprocessing import Pool;from scipy.optimize import minimize,brentq
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);import neo_ltt as L,neo_clock as N
r,M12=sys.argv[1],float(sys.argv[2]);x=pd.read_csv(D+'/neo-clock.csv').set_index('row_id').loc[r];P,T0=x.P,x['T0'];ev=L.tess(r,int(N.num(L.C.tic[r])),P,T0);oc=((ev.t-T0-np.round((ev.t-T0)/P)*P)*1440).values;w=np.hypot(ev.err.values,float(os.environ.get('SCATTER',0)));tt=ev.t.values
E=pd.concat([pd.read_csv(f) for f in [D+'/neo-ltt-epochs.csv.gz'] if os.path.exists(f)] or [N.load()]);E=E[E.row_id==r];G,V=L.visits(E,P,T0,x.T_h/24,x.d_ir,x.flat);tv=np.array([a for a,_ in V]);NEO=[c for _,c in V];yr=lambda t:(t-2400)/365.25;lo=NEO and sum(c.min() for c in NEO)
def cost(q,P3):
    a,b,K,h,k,M=q;e=math.hypot(h,k)
    if e>.92: return 1e5
    wo=math.atan2(k,h);f=lambda t:a+b*yr(t)+K*L.ltt(t,P3,e,wo,2400-M*P3);return (((oc-f(tt))/w)**2).sum()+sum(np.interp(s/1440,G,c) for s,c in zip(f(tv),NEO))
def best(a):
    P3,seed=a;rng=np.random.default_rng(seed);B=None
    for j in range(14):
        q=np.r_[np.median(oc),0,rng.uniform(5,60),rng.normal(0,.3,2),rng.random()]
        for n in(400,900): m=minimize(cost,q,args=(P3,),method='Nelder-Mead',options=dict(maxiter=n,xatol=1e-3,fatol=1e-2,initial_simplex=np.vstack([q]+[q+np.eye(6)[i]*s for i,s in enumerate((10,5,15,.2,.2,.15))])));q=m.x
        if B is None or m.fun<B[0]: B=(m.fun,q)
    q=B[1];m=minimize(cost,q,args=(P3,),method='Nelder-Mead',options=dict(maxiter=3000,xatol=1e-4,fatol=1e-3));return P3,min((m.fun,m.x),B,key=lambda v:v[0])
def m3(K,P3): A=abs(K)*60/499.005;return brentq(lambda m:m/(M12+m)*((M12+m)*(P3/365.25)**2)**(1/3)-A,1e-3,1e3)
if __name__=='__main__':
    line=min((minimize(lambda q:cost(np.r_[q,0,0,0,0],3000.),[np.median(oc),s],method='Nelder-Mead') for s in(-10,0,10)),key=lambda m:m.fun);print(r,'P %.6f, %d TESS sector means (BTJD %.0f to %.0f), %d NEOWISE visits; chi2 of a line %.1f, of the best shift for each visit %.1f'%(P,len(tt),tt.min(),tt.max(),len(V),line.fun,lo))
    g=np.exp(np.linspace(math.log(float(os.environ.get('P_LO',900))),math.log(9000),int(os.environ.get('NP',18))))
    with Pool(int(os.environ.get('CORES',3))) as p: R=p.map(best,[(a,i) for i,a in enumerate(g)],chunksize=1)
    for P3,(c,q) in R: print('  %5.0f d: chi2 %7.1f, half swing %5.1f min, e %.2f, w %4.0f, periastron BTJD %.0f, period %.7f d, third body >= %.2f Msun'%(P3,c,abs(q[2]),math.hypot(q[3],q[4]),math.degrees(math.atan2(q[4],q[3]))+(180 if q[2]<0 else 0),2400-q[5]*P3,P*(1+q[1]/365.25/1440),m3(q[2],P3)))
    P3,(c,q)=min(R,key=lambda v:v[1][0]);f=lambda t:q[0]+q[1]*yr(t)+q[2]*L.ltt(t,P3,math.hypot(q[3],q[4]),math.atan2(q[4],q[3]),2400-q[5]*P3);print('best, visit by visit (seen, orbit):',' '.join('%.0f: %+.0f, %+.0f;'%(v,G[c.argmin()]*1440,f(np.array([v]))[0]) for v,c in V if c.min()<-9));print('TESS (seen, orbit):',' '.join('%.0f: %+.1f, %+.1f;'%v for v in zip(tt,oc,f(tt))))
