"""How good are Gaia DR4's dates, periods and stretches for wide orbits?  The eclipse clock of a hidden pair shows the same orbit by light's travel time, years after Gaia looked, with nothing of Gaia's in it.
For every pair timed on five visits of TESS or more the orbit is slid along in time and the best shift set against the one Gaia's own errors allow at TESS's epoch; then DR4's shape is set against a round orbit, and against the same shape turned half round (which sky orbits leave open).
Size and sign are free; the third star's pull, where it matters, is that of 0-70% of the mass on a flat orbit, or turned about as a steep one's is.   python3 dates.py  (3 min) -> dates.csv;   python3 dates.py show -> dates-output.txt, dates.png"""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H];import photometry as F
from clock import cols,fit,U
from foretold import times
from concurrent.futures import ProcessPoolExecutor
def one(a):
    r,(R,two)=a;k=np.isfinite(R[:,1:4]).all(1);R,two=R[k],two[k];n,t,e=R[:,1],R[:,2],np.maximum(np.hypot(R[:,3],.4/1440),1e-4);T0=t[len(t)//2];n=n-np.round(np.median(n));c=np.polyfit(n,t-T0,1,w=1/e);y=t-T0-np.polyval(c,n);Z=np.c_[np.ones(len(n)),n]
    if two.std()>0: Z=np.c_[Z,two]
    rr=fit(Z,y,e)[3];e=e*max(1,1.05*np.median(abs(np.diff(rr))));m=Z.shape[1];P=r.period;pc=.1592*r.period_days**2/P*(1-r.eccentricity**2)**-1.5;w0=np.radians(r.arg_periastron);both=pd.isna(r.dr4_K1);PL=(-.3,0,.25,.45,.7) if pc*1440*3*max(r.eccentricity,.1)>1 else (.3,)
    def best(tau,ec=r.eccentricity,w=w0,PP=P,Tp=r.t_periastron_btjd):
        L,Q=cols(t-tau,PP,Tp,ec,w,r.inclination);B=1e9
        if not np.isfinite(L+Q).all(): return B
        for sg in((1,-1) if both else (-1,)):
            for f in PL:
                q=fit(np.c_[Z,sg*L],y-f*pc*Q,e)
                if q[1][m]>0: B=min(B,q[0])
        return B
    G=np.arange(-.5,.5,1/60)*P;C=np.array([best(g) for g in G]);i=C.argmin();g=np.linspace(G[i]-P/60,G[i]+P/60,21);c=np.array([best(v) for v in g]);j=c.argmin();tau,cm=g[j],c[j];sc=max(1,cm/max(len(t)-m-3,1))
    lo=G[(C-cm)/sc<1.];fine=np.linspace(tau-.1*P,tau+.1*P,81);cf=np.array([best(v) for v in fine]);ok=fine[(cf-cm)/sc<1.];st=max((ok.max()-ok.min())/2 if len(ok)>1 else .0013*P,.0013*P)
    if len(lo) and np.ptp(lo)>.3*P: st=np.nan          # two dates as good
    # the shift Gaia's own errors allow: the drawn orbit's delay curve slid onto the nominal one over TESS's years
    x=np.linspace(t.min(),t.max(),160);L0=cols(x,P,r.t_periastron_btjd,r.eccentricity,w0,90.)[0];d=np.gradient(np.nan_to_num(L0),x);rg=np.random.default_rng(2);S=[]
    for _ in range(200):
        z=rg.normal(size=4);w=w0+np.radians(z[0]*r.arg_periastron_error);Tp=r.t_periastron_btjd+(.9*z[0]+.44*z[1])*r.t_periastron_error;L=cols(x,P+z[2]*r.period_error,Tp,float(np.clip(r.eccentricity+z[3]*r.eccentricity_error,0,.95)),w,90.)[0];v=np.c_[np.ones(len(x)),L0,-d]
        if np.isfinite(L+L0).all(): S.append(np.linalg.lstsq(v,L,rcond=None)[0][2])
    if len(S)<50: return
    S=np.array(S);sg=1.4826*np.median(abs(S-np.median(S)))
    circ=min(best(v,0.,0.,P,0.) for v in np.arange(0,1,1/40)*P);half=min(best(v,w=w0+np.pi) for v in np.arange(-.1,.1,.01)*P)      # round orbit at its best date
    return dict(review_id=r.name,tic=int(r.tic),wide_d=P,eccentricity=r.eccentricity,significance=r.significance,solution=r.solution_type,epochs=len(np.unique(np.round(t/60))),times=len(t),chi2_straight=fit(Z,y,e)[0],chi2_gaia=C[30],chi2_best=cm,shift_d=tau,clock_err_d=st,gaia_err_d=sg,chi2_round=circ,scale=sc)
def mix(v):
    """share of clocks on Gaia's date and the factor on Gaia's error, the others falling anywhere in the orbit; errors from 60 resamplings"""
    from scipy.optimize import minimize
    def go(a):
        d,c,g,W=a.T
        def nll(p): f=1/(1+np.exp(-p[0]));s=np.hypot(c,np.exp(p[1])*g);return -np.log(f*np.exp(-.5*(d/s)**2)/s/2.5066+(1-f)/W).sum()
        r=min((minimize(nll,[1.,b],method='Nelder-Mead') for b in(0,1)),key=lambda r:r.fun);return 1/(1+np.exp(-r.x[0])),np.exp(r.x[1])
    a=v[['shift_d','clock_err_d','gaia_err_d','wide_d']].values;b=np.random.default_rng(0);B=np.array([go(a[b.integers(0,len(a),len(a))]) for _ in range(60)]);return (*go(a),B[:,0].std(),*np.quantile(B[:,1],(.16,.84)))
def show():
    x=pd.read_csv(H+'dates.csv');P=x.wide_d;u=x[((x.chi2_straight-x.chi2_best)/x.scale>25)&x.clock_err_d.notna()&(x.clock_err_d/P<.05)&(x.gaia_err_d/P<.1)].copy();u['f']=u.shift_d/u.wide_d;O=[f'{len(x)} pairs timed on five visits or more; {len(u)} whose clocks swing (25 in chi2 at the best date, whatever date that is) and fix one date to 5% of an orbit']
    for nm,v in(('all',u),('velocities and sky',u[u.solution!='Orbital']),('sky alone',u[u.solution=='Orbital']),('sky alone, 30 sigma or better',u[(u.solution=='Orbital')&(u.significance>30)])): a=mix(v);O.append('%-30s %3d: on Gaia\'s date %.0f +- %.0f%%; middle shift %.1f%% of an orbit, %.0f d; Gaia\'s errors x %.1f (%.1f-%.1f)'%(nm,len(v),100*a[0],100*a[2],100*v.f.abs().median(),v.shift_d.abs().median(),a[1],a[3],a[4]))
    w=u[u.f.abs()<.1]
    for lo,hi in((0,.3),(.3,.5),(.5,1)): v=w[(w.eccentricity>lo)&(w.eccentricity<=hi)];g=(v.chi2_round-v.chi2_best)/v.scale;O.append('stretch %.1f-%.1f: %d on the date; a round orbit at its own best date is worse by %.0f in chi2 together, by 9 or more in %d and better by 9 in %d'%(lo,hi,len(v),g.sum(),(g>9).sum(),(g<-9).sum()))
    O.append('off the date by over a tenth of an orbit: %d, of which %d leave Gaia\'s date within 9 in chi2; Gaia\'s date refused by 25: %s'%((u.f.abs()>.1).sum(),((u.f.abs()>.1)&((u.chi2_gaia-u.chi2_best)/u.scale<9)).sum(),' '.join(u[(u.f.abs()>.1)&((u.chi2_gaia-u.chi2_best)/u.scale>25)].review_id)))
    print('\n'.join(O));open(H+'dates-output.txt','w').write('\n'.join(O)+'\n')
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    fig,a=plt.subplots(figsize=(8.4,4),facecolor='#fcfcfb');B=np.linspace(-.5,.5,41);a.hist(u.f,B,color='#2a78d6',rwidth=.88);a.set_xlabel('where the eclipse clock puts the wide orbit, against Gaia (share of an orbit; half a turn at the ends)');a.set_ylabel('hidden pairs');a.set_title(f'{len(u)} swinging eclipse clocks, chosen without asking Gaia',loc='left',fontsize=11);a.set_facecolor('#fcfcfb');a.grid(axis='y',color='#e4e3df',lw=.7);a.set_axisbelow(True);[a.spines[k].set_visible(False) for k in('top','right','left')];a.tick_params(length=0);fig.tight_layout();fig.savefig(H+'dates.png',dpi=110)
if __name__=='__main__':
    if sys.argv[1:]==['show']: show();sys.exit()
    Z=times([H+'../pull/times.csv.gz',H+'times-fainter.csv.gz',H+'times-new.csv.gz']);c=pd.read_csv(H+'clock.csv').set_index('review_id');b=c[['with','against']].min(axis=1);k=c.index[c.epochs>=5];d=F.hosts();d=d.sort_values('significance',ascending=False);d=d[~d.index.duplicated()].loc[k]
    with ProcessPoolExecutor(4) as p: x=pd.DataFrame(v for v in p.map(one,[(r,Z[int(r.tic)]) for _,r in d.iterrows()],chunksize=2) if v)
    x.round(4).to_csv(H+'dates.csv',index=False,lineterminator='\n');print(len(x))
