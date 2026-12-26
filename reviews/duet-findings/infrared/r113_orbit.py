"""R113 (TIC 424249116): the eclipses of 2013-2024 in NEOWISE and TESS on Gaia DR4's 2,391-d outer orbit.  The orbit's shape is DR4's (Gaussian, errors x 1.3), its light-travel size k (in units of the photocentre's) is stepped, the line fitted;
then the same with period, eccentricity, argument and periastron all free.  Prints what k asks of the third star's mass and light.
Run from the repository root:  python3 reviews/duet-findings/infrared/r113_orbit.py   > reviews/duet-findings/infrared/r113-orbit-output.txt   (after neo_ltt.py R113)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,math,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from multiprocessing import Pool;from scipy.optimize import minimize,brentq
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);import neo_ltt as L,neo_clock as N
r='R113';x=pd.read_csv(D+'/neo-clock.csv').set_index('row_id').loc[r];P,T0=x.P,x['T0'];ev=L.tess(r,424249116,P);oc=((ev.t-T0-np.round((ev.t-T0)/P)*P)*1440).values;w=ev.err.values;tt=ev.t.values;E=N.load();G,V=L.visits(E[E.row_id==r],P,T0,x.T_h/24,x.d_ir,x.flat);tv=np.array([a for a,_ in V]);NEO=[c for _,c in V]
g=pd.read_csv(D+'/../triples/dr4-older-outer-orbits.csv').set_index('row_id').loc[r];a=g.semi_major_axis/g.parallax*499.005/60*math.sin(math.radians(g.inclination));p0=np.array([g.period,g.eccentricity,math.radians(g.arg_periastron),g.t_periastron+936.875]);pe=1.3*np.array([g.period_error,g.eccentricity_error,math.radians(g.arg_periastron_error),g.t_periastron_error])
yr=lambda t:(t-2400)/365.25
def cost(q,k,free):
    o=p0+q[2:]*pe
    if not 0<=o[1]<.9 or o[0]<700: return 1e6
    f=lambda t:q[0]+q[1]*yr(t)+k*a*L.ltt(t,*o);return (((oc-f(tt))/w)**2).sum()+sum(np.interp(s/1440,G,c) for s,c in zip(f(tv),NEO))+(0 if free else (q[2:]**2).sum())
def best(z):
    k,free,seed=z;rng=np.random.default_rng(seed);b=None
    for j in range(5):
        s=k*a*L.ltt(tt,*p0);c=np.polyfit(yr(tt),oc-s,1);q=np.r_[c[1],c[0],rng.normal(0,.6 if not free else 4,4)]
        for _ in range(3): m=minimize(cost,q,args=(k,free),method='Nelder-Mead',options=dict(maxiter=2500,xatol=1e-3,fatol=1e-3));q=m.x
        if b is None or m.fun<b[0]: b=(m.fun,q)
    return k,free,b
if __name__=='__main__':
    print('DR4: P2 %.0f +- %.0f d, e %.2f +- %.2f, w %.0f, periastron BTJD %.0f, i %.1f, a0 %.3f mas, parallax %.3f: %.2f min of light travel for the photocentre'%(g.period,g.period_error,g.eccentricity,g.eccentricity_error,g.arg_periastron,p0[3],g.inclination,g.semi_major_axis,g.parallax,a));print('TESS sector means, min from the line of TESS alone:',np.round(oc,2),'+-',np.round(w,2),'at',np.round(tt))
    with Pool(3) as p: R=p.map(best,[(k,False,1) for k in np.r_[-3:0:1.,0,1,1.5,2,2.2,2.4,2.6,2.8,3,3.3,3.7,4.2]]+[(k,True,s) for k in(1.5,2.6,4.) for s in(1,2)],chunksize=1)
    F=[(k,b[0]) for k,f,b in R if not f];K=np.array(F);print('chi2 by k:',' '.join('%.1f:%.1f'%v for v in F));i=K[:,0]>.5;c=np.polyfit(K[i][:,0],K[i][:,1],3);kk=np.linspace(1.5,4.2,2701);y=np.interp(kk,K[i][:,0],K[i][:,1]);from scipy.interpolate import CubicSpline;y=CubicSpline(K[i][:,0],K[i][:,1])(kk);j=y.argmin();ok=kk[y<y[j]+1];print('k %.2f (%.2f to %.2f); over no light travel at all: %.1f'%(kk[j],ok[0],ok[-1],K[K[:,0]==0][0,1]-y[j]))
    for k,f,b in R:
        if f: o=p0+b[1][2:]*pe;print('orbit free, k %.1f: chi2 %.1f, P2 %.0f, e %.2f, w %.0f, periastron %.0f'%(k,b[0],o[0],o[1],math.degrees(o[2]),o[3]))
    b=[b for k,f,b in R if not f and k==2.6][0];o=p0+b[1][2:]*pe;f=lambda t,k=2.6:b[1][0]+b[1][1]*yr(t)+k*a*L.ltt(t,*o);q=1+b[1][1]/365.25/1440
    print('visit by visit (BTJD, min from the TESS line: seen, this orbit):',' '.join('%.0f: %+.0f, %+.0f;'%(v,G[c.argmin()]*1440,f(np.array([v]))[0]) for v,c in V if c.min()<-9));print('true period %.6f d (TESS alone %.6f)'%(P*q,P))
    au=lambda k:k*a*60/499.005/math.sin(math.radians(g.inclination));M12=1.66
    for M12 in(1.5,1.66,1.8):
        for k in(ok[0],kk[j],ok[-1]): A=au(k);m=brentq(lambda m:m/(M12+m)*((M12+m)*(g.period/365.25)**2)**(1/3)-A,.01,30);B=m/(M12+m);print('pair %.2f Msun, k %.2f: pair\'s orbit %.2f au, third star %.2f Msun, giving %.0f%% of the light'%(M12,k,A,m,100*B*(1-1/k)))
