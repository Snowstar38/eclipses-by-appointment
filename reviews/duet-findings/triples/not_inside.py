"""Eclipsing pairs that cannot sit inside the wider orbit Gaia DR4 gives for the same star: the period ratio against the edge of stability, and the pull a third star there would have on the eclipses against the clock that TESS keeps.
Rows: the December 25 and 26 additions whose eclipses keep a period shorter than Gaia's by less than a factor of 6 (or longer), and two stars those reviews hold back, TIC 366507440 and 401926763, whose eclipses are timed here.
Edge: Mardling & Aarseth (2001) with a light third star (0.2 Msun beside 1.6), coplanar.  Pull: rebound, 1.0 + 0.6 Msun, flat, third star 0.2 Msun, 0.6 of Gaia's e or none.
Run from the repository root:  python3 reviews/duet-findings/triples/not_inside.py [times] > reviews/duet-findings/triples/not-inside-output.txt   (times: 1 min, writes not-inside-times.csv; the rest 1 min; needs rebound)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd;from scipy.optimize import least_squares;from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));A=sys.argv[1:];sys.argv=['x']
HELD={366507440:(18.914568,2914.1465,4.1/24),401926763:(13.60187,1455.872,4.8/24)}
def mid(t,y,c,Th):
    k=np.abs(t-c)<1.6*Th
    if k.sum()<12: return None
    t,y=t[k],y[k]/np.median(y[k]);i=np.abs(t-c)<.6*Th
    if i.sum()<4 or (t<c-.6*Th).sum()<2 or (t>c+.6*Th).sum()<2: return None
    c1=t[i][np.argmin(y[i])];f=min((least_squares(lambda v:v[4]+v[5]*(t-c1)-v[1]*np.clip((v[2]/2-np.abs(t-v[0]))/(v[2]/2*v[3]),0,1)-y,[c1,1-y[i].min(),w*Th,g,1,0],bounds=([c1-Th,0,.3*Th,.1,.5,-1],[c1+Th,1,2*Th,1,1.5,1]),loss='soft_l1',f_scale=.005) for w in(.8,1.1) for g in(.5,.95)),key=lambda q:q.cost)
    r=f.fun;e=np.sqrt(np.linalg.pinv(f.jac.T@f.jac)[0,0])*max(1.4826*np.median(np.abs(r)),5e-4);return f.x[0],e,f.x[1],f.x[2]*24
def one(tic):
    import gaia_only_periods as G,cube_light as C;from tess_stars2px import tess_stars2px_function_entry as X
    P,T0,Th=HELD[tic];q=pd.read_csv(H+'/../spherex/held-stars.csv').set_index('tic').loc[tic];L=G.light(tic,q.ra,q.dec);O=[]
    for s in sorted({int(v) for v in X(0,q.ra,q.dec)[3] if 98<v<112}):
        try: v=C.one((str(tic),tic,q.ra,q.dec,s));v and L.append(v)
        except Exception: pass
    for s,t,y in L:
        for n in range(int(np.floor((t[0]-T0)/P)),int(np.ceil((t[-1]-T0)/P))+1):
            m=mid(t,y,T0+n*P,Th) if t[0]<T0+n*P<t[-1] else None
            if m: O.append(dict(tic=tic,sector=s,cycle=n,middle=m[0],err_min=1440*m[1],depth=m[2]))
    return O
def etv(a):
    import rebound;P1,P2,m3,e2,e1,inc,N=a;s=rebound.Simulation();s.units=('days','AU','Msun');m1,m2=1.0,.6;s.add(m=m1);s.add(m=m2,P=P1,e=e1,inc=np.pi/2,omega=.7,f=0);s.add(m=m3,P=P2,e=e2,inc=np.pi/2+np.radians(inc),Omega=0,omega=2.,f=1.);s.move_to_com();s.integrator='ias15';p=s.particles;T=[]
    def x(): return p[1].x-p[0].x
    dt=P1/40;t=0
    def hor(): return p[1].x-p[0].x
    # line of sight = +y..: eclipse when body 2 crosses x=0 with y toward the observer
    last=hor()
    try:
        while len(T)<N:
            s.integrate(s.t+dt);z=hor()
            if last*z<0 and p[1].z*0+(p[1].z-p[0].z)>0:
                a0,b0=s.t-dt,s.t;fa=last
                for _ in range(40):
                    c=(a0+b0)/2;s.integrate(c)
                    if hor()*fa>0: a0=c
                    else: b0=c
                T.append(s.t+(p[0].z*m1+p[1].z*m2)/(m1+m2)*-499.005/86400);s.integrate(b0+dt/50)
                z=hor()
            last=z
    except Exception as e: return a,'thrown out'
    if p[2].orbit(primary=p[0]).e>.95: return a,'thrown out'
    T=np.array(T);n=np.arange(len(T));c=np.polyfit(n,T,1);r=(T-np.polyval(c,n))*1440;return a,f'rms {r.std():.1f} min, range {np.ptp(r):.0f} min, eclipse period {c[0]:.4f}'
def edge(e,q=.125): return (2.8*((1+q)*(1+e)/np.sqrt(1-e))**.4)**1.5/np.sqrt(1+q)      # least P2/P1
if __name__=='__main__':
    if A[:1]==['times']:
        sys.path[:0]=[H+'/../'+k for k in('host-table','long-orbits','timing','ffi-pixels','novelty','spherex')]+[H]
        with ProcessPoolExecutor(2) as ex: pd.DataFrame([v for x in ex.map(one,HELD) for v in x]).round(5).to_csv(H+'/not-inside-times.csv',index=False,lineterminator='\n')
    t=pd.read_csv(H+'/not-inside-times.csv');R=[]
    for b in ('2026-12-25-edge-on-appointments','2026-12-26-wide-appointments'):
        h=pd.read_csv(f'reviews/{b}/host-stars.csv');r=h.dr4_period_days/h.period_days;k=(r<6)&~r.between(.97,1.03)&~r.between(1.95,2.05)&~r.between(.48,.52);e=pd.read_csv(f'reviews/{b}/events/events.csv')
        
        for x in h[k].itertuples():
            v=e[(e.tic==x.tic)&(e.used==1)&e.btjd.notna()&(e.kind=='reference')];n=np.round((v.btjd-x.epoch_btjd)/x.period_days);sc=np.nan
            if len(v)>3: o=v.btjd-np.polyval(np.polyfit(n,v.btjd,1),n);sc=1440*1.4826*np.median(np.abs(o-np.median(o)))
            R.append((x.review_id,x.tic,x.period_days,x.dr4_period_days,x.dr4_e,x.primary_events,sc))
    g=pd.read_csv(H+'/../spherex/held-stars.csv').set_index('tic')
    for k,x in t[t.depth>.09].groupby('tic'):
        w=1/np.hypot(x.err_min,.5);c=np.polyfit(x.cycle,x.middle,1,w=w);o=(x.middle-np.polyval(c,x.cycle))*1440;R.append((f'TIC {k}',k,c[0],g.gaia_period_days[k],np.nan,len(x),np.sqrt(np.average(o**2,weights=w**2))));print(f'TIC {k}: {len(x)} eclipses {x.middle.min():.0f}-{x.middle.max():.0f}, P {c[0]:.6f} d, scatter {R[-1][-1]:.2f} min, median error {x.err_min.median():.2f} min')
    z=pd.DataFrame(R,columns=['row','tic','P','P_gaia','e_gaia','eclipses','scatter_min']);z['ratio']=z.P_gaia/z.P;z['edge_round']=edge(0);z['edge_e']=[edge(e) if e==e else np.nan for e in z.e_gaia]
    J=[(min(r.P,r.P_gaia),max(r.P,r.P_gaia),m,e,0.,0,80) for r in z.itertuples() for m,e in((.2,0.),(.2,.6*(r.e_gaia if r.e_gaia==r.e_gaia else .2)))]
    with ProcessPoolExecutor(4) as ex: Y=[y for _,y in ex.map(etv,J)]
    z['pull_round'],z['pull_e']=Y[::2],Y[1::2];pd.set_option('display.width',250);pd.set_option('display.max_colwidth',70);print(z.sort_values('ratio').round(3).to_string(index=False));z.round(5).to_csv(H+'/not-inside.csv',index=False,lineterminator='\n')
