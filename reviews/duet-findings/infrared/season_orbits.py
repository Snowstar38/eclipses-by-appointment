"""R113 and R1364: outer orbits from three clocks at once, TESS's sectors, NEOWISE's exposures of 2014-2024 and the house's ASAS-SN eclipse times by season, 2015-2026 (asassn-seasons.csv, minutes late on the TESS line of neo-clock.csv; Earthshine).
A Kepler orbit's light travel and a line are fitted with the outer period held at each value of a grid; for R113 also with Gaia DR4's orbit as a prior (errors x 1.3).  ASAS-SN's times get a 3-min floor.
Run from the repository root:  python3 reviews/duet-findings/infrared/season_orbits.py R113 R1364   (after neo_ltt.py on both; prints season-orbits-output.txt; about 40 s a row on 4 cores)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,math,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from multiprocessing import Pool;from scipy.optimize import minimize,brentq
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);import neo_ltt as L,neo_clock as N
TIC=dict(R113=424249116,R1364=404355030);M12=dict(R113=1.66,R1364=1.6);yr=lambda t:(t-2400)/365.25;Q={}
def load(r):
    x=pd.read_csv(D+'/neo-clock.csv').set_index('row_id').loc[r];P,T0=x.P,x['T0'];ev=L.tess(r,TIC[r],P,T0);E=N.load();G,V=L.visits(E[E.row_id==r],P,T0,x.T_h/24,x.d_ir,x.flat);a=pd.read_csv(D+'/asassn-seasons.csv');a=a[a.row_id==r]
    q=dict(tt=ev.t.values,oc=((ev.t-T0-np.round((ev.t-T0)/P)*P)*1440).values,w=ev.err.values,G=G,tv=np.array([v for v,_ in V]),V=[c for _,c in V],ta=((a.year-2014.9356)*365.25).values,oa=a.oc_min.values,ea=np.hypot(a.err_min.values,3))
    if r=='R113': g=pd.read_csv(D+'/../triples/dr4-older-outer-orbits.csv').set_index('row_id').loc[r];q['p0']=np.array([g.period,g.eccentricity,math.radians(g.arg_periastron),g.t_periastron+936.875]);q['pe']=1.3*np.array([g.period_error,g.eccentricity_error,math.radians(g.arg_periastron_error),g.t_periastron_error])
    return q
def cost(u,s,gaia,parts=False):
    c0,c1,K,P,e,w,Tp=u
    if not 0<=e<.95 or not 600<P<40000: return 1e7
    f=lambda t:c0+c1*yr(t)+K*L.ltt(t,P,e,w,Tp);v=[(((s['oc']-f(s['tt']))/s['w'])**2).sum(),sum(np.interp(a/1440,s['G'],c) for a,c in zip(f(s['tv']),s['V'])),(((s['oa']-f(s['ta']))/s['ea'])**2).sum()]
    if gaia: v.append((((np.array([P,e,w,Tp])-s['p0'])/s['pe'])**2).sum())
    return v if parts else sum(v)
def go(a):
    r,P0,seed,gaia=a;s=load(r);rng=np.random.default_rng(seed);b=None
    for j in range(8):
        if gaia: f=lambda u:cost(u,s,True);u=np.r_[0,0,30,s['p0']]+rng.normal(size=7)*np.array([2,1,8,200,.05,.3,60])
        else: f=lambda u:cost(np.r_[u[:3],P0,u[3:]],s,False);u=np.array([0,0,rng.uniform(15,60),rng.uniform(.05,.8),rng.uniform(0,6.28),rng.uniform(-.5,.5)*P0])
        for _ in range(3): m=minimize(f,u,method='Nelder-Mead',options=dict(maxiter=2000,xatol=1e-3,fatol=1e-3));u=m.x
        if b is None or m.fun<b[0]: b=(m.fun,u if gaia else np.r_[u[:3],P0,u[3:]])
    return r,P0,gaia,b
if __name__=='__main__':
    R=sys.argv[1:] or list(TIC);J=[(r,P0,k,False) for r in R for P0 in(1900,2391,2700,3000,3300,3700,4200,5000,6500,9000,13000) for k in(1,2)]+[('R113',0,k,True) for k in(1,2) if 'R113' in R]
    with Pool(4) as p: O=p.map(go,J,chunksize=1)
    for r in R:
        s=load(r);print(r,'one straight clock: chi2 TESS %.1f, NEOWISE %.1f, ASAS-SN %.1f'%tuple(cost(np.array([0,0,0,3e3,.1,0,0]),s,False,True)));B={}
        for q in O:
            if q[0]==r and ((q[1],q[2]) not in B or q[3][0]<B[(q[1],q[2])][0]): B[(q[1],q[2])]=q[3]
        for (P0,g),(c,u) in B.items():
            K=abs(u[2]);w=(math.degrees(u[5])+(180 if u[2]<0 else 0))%360;au=K*60/499.005;M=M12[r];m=brentq(lambda m:m/(M+m)*((M+m)*(u[3]/365.25)**2)**(1/3)-au,.001,300);f=lambda y:u[0]+u[1]*yr(y)+u[2]*L.ltt(y,*u[3:]);F=[f(np.array([(y-2014.9356)*365.25]))[0] for y in(2027.5,2029.5,2031.5)]
            print('  %s P2 %5.0f d: chi2 %.1f (%s); half swing %.1f min, e %.2f, w %.0f; third body at least %.2f Msun beside %.1f; minutes late in 2027.5, 2029.5, 2031.5: %s'%('DR4 as prior,' if g else 'free,',u[3],c,', '.join('%.1f'%v for v in cost(u,s,g,True)),K,u[4],w,m,M,' '.join('%+.0f'%v for v in F)))
