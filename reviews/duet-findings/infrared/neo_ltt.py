"""NEOWISE's eclipses of 2014-2024 joined to TESS's: does one clock run through both, and if not, does the light travel of Gaia DR4's outer orbit mend it?
TESS times come from timing/ruwe_all_sectors.py (cached in ~/.cache/duet-neo-ltt), with sector-to-sector noise of FLOOR min added; NEOWISE enters exposure by exposure through the trapezoid of neo_clock.py, visit by visit (chi2 capped at 16 a point).
Models: a line; a line and a parabola; a line and DR4's outer orbit (its period, eccentricity, argument and periastron with Gaussian freedom, its size free and of either sign: k is the eclipsing pair's light-travel size over the photocentre's).
Run from the repository root:  python3 reviews/duet-findings/infrared/neo_ltt.py R113 ...   (writes neo-ltt.csv; about 30 s a new row)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,math,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from scipy.optimize import least_squares
D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D,os.path.join(D,'..','timing')];import neo_clock as N;K=os.path.expanduser('~/.cache/duet-neo-ltt');FLOOR=.5
C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id')
def tess(r,tic,P,T0=None):
    """Times of the eclipse that falls nearest the clock's zero, one mean a sector (QLP's known clock faults taken off)."""
    p=f'{K}/{r}.csv'
    if not os.path.exists(p):
        import ruwe_all_sectors as A,time_offsets as TO;os.makedirs(K,exist_ok=True);ev,_=A.run(r,tic,P)
        if ev is None: return None
        ev=ev[ev.best].copy();c=C.loc[r]
        for i in ev.index[ev['product']=='qlp']: ev.loc[i,'btjd']-=float(np.ravel(TO.correction_min(int(ev.sector[i]),float(ev.btjd[i]),float(c.ra_deg),float(c.dec_deg),tic=tic))[0])/1440
        ev.to_csv(p,index=False)
    ev=pd.read_csv(p);O=[]
    if T0 is not None and ev.kind.nunique()>1: off={k:np.median(np.abs(((g.btjd-T0)/P+.5)%1-.5)) for k,g in ev.groupby('kind')};ev=ev[ev.kind==min(off,key=off.get)]
    elif 'kind' in ev: ev=ev[ev.kind==ev.kind.iloc[0]]
    for v,g in ev.groupby('sector'):
        n=np.round((g.btjd-g.btjd.iloc[0])/P);q=(g.btjd-n*P)*1440;m=q.median();sd=max(1.4826*np.median(np.abs(q-m)),g.err_min.median());h=np.abs(q-m)<5*sd;i=len(g)//2;O.append((v,g.btjd.iloc[i]-(q.iloc[i]-q[h].mean())/1440,np.hypot(sd/math.sqrt(h.sum()),FLOOR),int(h.sum())))
    return pd.DataFrame(O,columns=['sector','t','err','n'])
def ltt(t,P,e,w,Tp):
    M=2*np.pi*(t-Tp)/P;E=M+e*np.sin(M)
    for _ in range(30): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return (1-e*e)/(1+e*np.cos(nu))*np.sin(nu+w)
def visits(e,P,T0,T,d,f):
    """chi2 against the shift in minutes, for each NEOWISE visit that comes near an eclipse."""
    t,y,s=N.light(e);n=max(1.4826*np.median(np.abs(y)),.006);s=s*max(1,n/np.median(s));lim=min(.3*P,.6);G=np.arange(-lim,lim,.004);v=np.cumsum(np.r_[True,np.diff(t)>20]);O=[]
    for g in np.unique(v):
        k=v==g;x=((t[k][None]-T0-G[:,None]+.5*P)%P)-.5*P;c=np.minimum(((y[k][None]-d*N.trap(x,T,f))/s[k][None])**2,16).sum(1)
        if np.ptp(c)>4: O.append((t[k].mean(),c-np.minimum((y[k]/s[k])**2,16).sum()))
    return G,O
def main(rows,quiet=False):
    z=pd.read_csv(D+'/neo-clock.csv').set_index('row_id');W=pd.concat([pd.read_csv(f'{D}/../triples/dr4-{k}-outer-orbits.csv') for k in('older','additions')]).drop_duplicates('row_id').set_index('row_id');E=N.load();out=[]
    for r in rows:
        x=z.loc[r];P,T0=x.P,x['T0'];ev=tess(r,int(N.num(C.tic[r])),P,T0)
        if ev is None or len(ev)<2: print(r,'no TESS times');continue
        n=np.round((ev.t-T0)/P);oc=((ev.t-T0-n*P)*1440).values;w=ev.err.values;tt=ev.t.values;G,V=visits(E[E.row_id==r],P,T0,x.T_h/24,x.d_ir,x.flat);tv=np.array([a for a,_ in V])
        neo=lambda f:np.array([np.interp(q/1440,G,c) for q,(_,c) in zip(f(tv),V)])
        def solve(fun,X0,pri=None):
            def cost(q): f=lambda t:fun(q,t);return ((oc-f(tt))/w).clip(-8,8)**2 @ np.ones(len(tt))+neo(f).sum()+(0 if pri is None else (pri(q)**2).sum())
            from scipy.optimize import minimize;b=None
            for x0 in X0:
                q=np.array(x0,float)
                for _ in range(2): m=minimize(cost,q,method='Nelder-Mead',options=dict(maxiter=700,xatol=1e-4,fatol=1e-3,initial_simplex=np.vstack([q]+[q+np.eye(len(q))[i]*STEP[i] for i in range(len(q))])));q=m.x
                if b is None or m.fun<b.fun: b=m
            return b
        yr=lambda t:(t-2400)/365.25;s0=np.polyfit(yr(tt),oc,1,w=1/w) if np.ptp(tt)>60 else [0,np.median(oc)]
        STEP=[3,1,1,.3,.05,.1,100.];L=solve(lambda q,t:q[0]+q[1]*yr(t),[(s0[1],s0[0]+a) for a in(-6,-2,0,2,6)]);Q=solve(lambda q,t:q[0]+q[1]*yr(t)+q[2]*yr(t)**2,[(L.x[0],L.x[1],0),(s0[1],s0[0],1.),(s0[1],s0[0],-1.)]);f0=neo(lambda t:0*t).sum()
        o=dict(row_id=r,n_tess=len(tt),tess_from=tt.min(),tess_to=tt.max(),visits=len(V),line=L.fun-neo(lambda t:L.x[0]+L.x[1]*yr(t)).sum(),line_neo=neo(lambda t:L.x[0]+L.x[1]*yr(t)).sum(),best_neo=sum(c.min() for _,c in V),dchi_parabola=L.fun-Q.fun,parabola=Q.x[2])
        if r in W.index:
            g=W.loc[r];a=g.semi_major_axis/g.parallax*499.005/60*math.sin(math.radians(g.inclination));wo=math.radians(g.arg_periastron);p0=np.array([g.period,g.eccentricity,wo,g.t_periastron+936.875]);pe=np.array([g.period_error,g.eccentricity_error,math.radians(max(g.arg_periastron_error,1)),g.t_periastron_error])*1.3
            fun=lambda q,t:q[0]+q[1]*yr(t)+q[2]*a*ltt(t,p0[0]+q[3]*pe[0]*0+q[6],min(max(p0[1]+q[4],0),.95),p0[2]+q[5],p0[3]+q[3]*pe[3]);STEP=[3,1,.7,.5,.05,.1,float(pe[0])]
            H=solve(fun,[(s0[1],s0[0]+b,c,0,0,0,0) for b in(-3,3) for c in(-2.,2.)],lambda q:np.array([q[3],q[4]/pe[1],q[5]/pe[2],q[6]/pe[0]]));o.update(dchi_dr4=L.fun-H.fun,k=H.x[2],a_min=a,P2=g.period,e2=g.eccentricity,neo_dr4=neo(lambda t:fun(H.x,t)).sum(),tess_dr4=(((oc-fun(H.x,tt))/w)**2).sum())
        o['tess_oc']=' '.join('%.0f:%+.1f'%(q,v) for q,v in zip(tt,oc));o['neo_shifts']=' '.join('%.0f:%+.0f'%(q,G[c.argmin()]*1440) for q,c in V if c.min()<-9);o['line_x']=' '.join('%.3f'%v for v in L.x);out.append(o)
        if not quiet: print({k:(round(v,2) if isinstance(v,float) else v) for k,v in o.items()},flush=True)
    return pd.DataFrame(out)
if __name__=='__main__':
    from multiprocessing import Pool
    def job(r):
        try: return main([r])
        except Exception as ex: print(r,'failed:',repr(ex)[:150],flush=True);return None
    with Pool(int(os.environ.get('NP','2'))) as q: o=[x for x in q.imap_unordered(job,sys.argv[1:]) if x is not None and len(x)]
    p=D+'/neo-ltt.csv';o=pd.concat(([pd.read_csv(p)] if os.path.exists(p) else [])+o).drop_duplicates('row_id',keep='last');o.sort_values('row_id').round(4).to_csv(p,index=False,lineterminator='\n')
