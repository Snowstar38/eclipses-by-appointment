"""Heartbeats of giants on Gaia DR4's stretched orbits, in ZTF's light: the tide swells at closest approach, and Gaia's velocities say beforehand when and in what shape.
The equilibrium tide of a companion on a Keplerian orbit gives light S (1 - 3 sin^2 i sin^2(nu + w)) / (r/a)^3 (Kumar et al. 1995); S and sin^2 i are free, e, w, T_p are Gaia's within their errors.
Steps, from the repository root (python3 reviews/duet-findings/faint-giants/heartbeat_giants.py <step>):
  pool     DR4 orbits with e > 0.15 at 4 sigma, omega to 20 deg, 50-1,200 d, and a foretold tide over 0.4% at periastron or BP - RP > 2.6: heartbeat-pool.csv.gz;  light   ZTF, into ~/.cache/duet-ztf-giants
  search   the tide's share of the variance on Gaia's orbit, and with periastron moved by 1/4, 1/2 and 3/4 of an orbit as a control: heartbeat-search.csv.gz
  fit      the ones that pass, e, w, T_p, P free within Gaia's errors: heartbeat-fits.csv;  stats   heartbeat-output.txt;  expect   who should beat: heartbeat-expected.csv.gz;  checks   lag and dust;  sheet <png> [first]   48 of them folded;  show   heartbeat-giants.png"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor
import dark_partners as D
H=D.H;C=D.C;POOL=H+'heartbeat-pool.csv.gz'
def pool():
    d=D.export();d=d[(d.dec>-29)&(d.eccentricity>.15)&(d.eccentricity_error<.1)&(d.eccentricity>4*d.eccentricity_error)&(d.arg_periastron_error<20)&(d.period>50)&(d.period<1200)];d['amp']=1.5*(d.M2/1.4)*(d.R1/d.a/(1-d.eccentricity))**3;k=d[(d.amp>.004)|(d.bp_rp>2.6)]
    k[['source_id','ra','dec','g','bp_rp','period','period_error','t_periastron','t_periastron_error','eccentricity','eccentricity_error','arg_periastron','arg_periastron_error','k1','k1_error','fm','amp','R1','a','parallax']].round(6).to_csv(POOL,index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print(len(k))
def light():
    import ztf_fast as F;k=pd.read_csv(POOL);have=set().union(*[set(pd.read_parquet(z,columns=['source_id']).source_id) for z in glob.glob(C+'g*.parquet')]);F.fetch(k[~k.source_id.isin(have)].sort_values('ra')[['source_id','ra','dec']].reset_index(drop=True),'gh',3)
def orbit(t,P,Tp,e):
    M=2*np.pi*((t-Tp)/P%1);E=M+e*np.sin(M)
    for _ in range(12): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2)),1-e*np.cos(E)
def series(q): return {b:(t,y) for b,t,y,_ in D.bands(q,None) if len(t)>=60}
def base(t): return np.c_[np.ones(len(t)),(t-t.mean())/1000,((t-t.mean())/1000)**2]
def clean(t,y):
    X=base(t);u=np.ones(len(t),bool)
    for _ in range(3): c=np.linalg.lstsq(X[u],y[u],rcond=None)[0];r=y-X@c;s=1.4826*np.median(np.abs(r[u]));u=np.abs(r)<6*s
    return np.clip(r,-6*s,6*s)
def tide(t,P,Tp,e,w): nu,r=orbit(t,P,Tp,e);return np.c_[r**-3,np.sin(nu+w)**2/r**3]
def two(X,y):
    """least squares for S (x0 - k x1) with S > 0 and 0 <= k <= 3, about a mean: S, k, chi2"""
    Z=X-X.mean(0);y=y-y.mean();c=np.linalg.lstsq(Z,y,rcond=None)[0];b=(0,0,np.sum(y*y))
    for k in([-c[1]/c[0]] if c[0]>0 and 0<=-c[1]<=3*c[0] else [0,3]):
        v=Z[:,0]-k*Z[:,1];S=v@y/(v@v)
        if S>0: q=np.sum((y-S*v)**2);b=min(b,(S,k,q),key=lambda z:z[2])
    return b
def look(a):
    i,r,q=a;B={b:(t,clean(t,y)) for b,(t,y) in series(q).items()};o=dict(source_id=int(i))
    if 'r' not in B: return None
    P,Tp,e,w=r['period'],r['t_periastron']+936.875,r['eccentricity'],np.radians(r['arg_periastron']);dT,dw=r['t_periastron_error'],np.radians(r['arg_periastron_error'])
    for b,(t,y) in B.items(): o['n_'+b]=len(t);o['sd_'+b]=np.std(y);o['cover_'+b]=np.ptp(t)/P
    for n,f in(('0',0),('1',.25),('2',.5),('3',.75)):
        best=(9,)
        for x in(-1.4,-.7,0,.7,1.4):
            for z in(-1.4,0,1.4):      # e and T_p, w move together: T_p and w shifts nearly cancel where e is small
                for de in(-1,0,1):
                    c={b:two(tide(t,P,Tp+f*P+x*dT,np.clip(e+de*r['eccentricity_error'],.05,.9),w+(x+z*.4)*dw),y) for b,(t,y) in B.items()};s=np.mean([v[2]/np.sum((B[b][1]-B[b][1].mean())**2) for b,v in c.items()])
                    if s<best[0]: best=(s,c)
        o['ev'+n]=1-best[0]
        if n=='0':
            for b,v in best[1].items(): o['S_'+b],o['k_'+b]=v[0],v[1]
    return o
def lights(ids):
    z=pd.concat([x[x.source_id.isin(ids)] for x in map(pd.read_parquet,sorted(glob.glob(C+'g*.parquet')))]).drop_duplicates(['source_id','band','t','mag']);return {i:g for i,g in z.groupby('source_id')}
def search():
    p=pd.read_csv(POOL).set_index('source_id',drop=False);Z=lights(p.index)
    with ProcessPoolExecutor(4) as ex: o=pd.DataFrame([x for x in ex.map(look,[(i,p.loc[i].to_dict(),q) for i,q in Z.items()],chunksize=16) if x]).set_index('source_id')
    o=o.join(p[['g','bp_rp','period','eccentricity','fm','amp']]);o.round(5).to_csv(H+'heartbeat-search.csv.gz',lineterminator='\n',compression=dict(method='gzip',mtime=0));print(len(p),'asked',len(o),'with light');k=picked(o,True)
def picked(o,say=False):
    """explains 12% of the variance and twice what it does at the three wrong places, on enough light round the orbit"""
    ok=(o.n_r>=80)&(o.cover_r>1.5);E=o[['ev0','ev1','ev2','ev3']];n={}
    for c in E: R=E.drop(columns=c).max(axis=1);n[c]=ok&(E[c]>.12)&(E[c]>2*R)&(E[c]-R>.08)
    if say: print('pass at Gaia\'s place',int(n['ev0'].sum()),', at the three wrong ones',[int(n[c].sum()) for c in('ev1','ev2','ev3')])
    return o[n['ev0']]
def full(a):
    """e, w, T_p, P free within Gaia's errors (Gaussian), S and k = 3 sin^2 i a band's own and common"""
    from scipy.optimize import least_squares
    i,r,q=a;B=series(q);sg={};P0,e0,w0=r['period'],r['eccentricity'],np.radians(r['arg_periastron']);T0=r['t_periastron']+936.875;E=[r['period_error'],r['t_periastron_error'],r['eccentricity_error'],np.radians(r['arg_periastron_error'])];tm=np.mean(B['r'][0]);n0=round((tm-T0)/P0)
    B={b:(t[g],y[g]) for b,(t,y) in B.items() for g in[np.abs(clean(t,y))<5.9*1.4826*np.median(np.abs(clean(t,y)))]}
    def par(x): P=P0+x[0]*E[0];return P,T0+x[1]*E[1]+n0*0,float(np.clip(e0+x[2]*E[2],.02,.95)),w0+x[3]*E[3]
    def curve(x,b):
        t,y=B[b];X=tide(t,*par(x));v=X[:,0]-x[4]*X[:,1];Z=np.c_[v,base(t)];c=np.linalg.lstsq(Z,y,rcond=None)[0];return Z,c,y-Z@c
    for b in B: sg[b]=1.4826*np.median(np.abs(clean(*B[b])))
    def res(x): return np.concatenate([x[:4]]+[curve(x,b)[2]/sg[b] for b in B])
    best=None
    for rep in range(2):
        L=[least_squares(res,best.x if best is not None else [0,0,0,0,k],bounds=([-4]*4+[0],[4]*4+[3]),loss='soft_l1',diff_step=.02,max_nfev=60) for k in((1.5,2.8) if best is None else (0,))];best=min(L,key=lambda v:v.cost)
        for b in B: d=curve(best.x,b)[2];sg[b]=1.4826*np.median(np.abs(d))
    x=best.x;P,T,e,w=par(x);J=np.linalg.pinv(best.jac.T@best.jac);o=dict(source_id=int(i),P=P,P_err=E[0]*np.sqrt(J[0,0]),Tp=T,Tp_err=E[1]*np.sqrt(J[1,1]),e=e,e_err=E[2]*np.sqrt(J[2,2]),w=np.degrees(w)%360,w_err=np.degrees(E[3])*np.sqrt(J[3,3]),pull=np.abs(x[:4]).max(),pull2=np.sum(x[:4]**2),sin2i=x[4]/3,sin2i_err=np.sqrt(J[4,4])/3)
    for b in B:
        Z,c,d=curve(x,b);u=np.abs(d)<4*sg[b];o['S_'+b]=c[0];o['eS_'+b]=sg[b]*np.sqrt(np.linalg.pinv(Z[u].T@Z[u])[0,0]);m=Z[:,0]*c[0];o['swing_'+b]=np.ptp(m);o['sc_'+b]=sg[b];t,y=B[b];f=y-Z[:,1:]@c[1:];y0=clean(t,y);o['ev_'+b]=1-np.var(np.clip(d,-5*sg[b],5*sg[b]))/np.var(np.clip(f,-5*np.std(f),5*np.std(f)))
    t=q[q.band=='r'].t.values;n=np.floor(np.unique(np.floor(t-.2)));ph=((n-T)/P+.5)%1-.5;c=np.round((n-T)/P);k=np.abs(ph)<.12;o['n_peri']=k.sum();o['passages']=sum(np.sum(k&(c==v))>=4 for v in np.unique(c))
    return o
def fit():
    import infrared_tides as I
    from concurrent.futures import ThreadPoolExecutor
    o=pd.read_csv(H+'heartbeat-search.csv.gz').set_index('source_id');k=picked(o);p=pd.read_csv(POOL).set_index('source_id').loc[k.index];Z=lights(k.index);c=C+'heartbeat-tic.csv'
    with ProcessPoolExecutor(4) as ex: F=pd.DataFrame([x for x in ex.map(full,[(i,p.loc[i].to_dict(),q) for i,q in Z.items()],chunksize=4) if x]).set_index('source_id')
    h=pd.read_csv(c) if os.path.exists(c) else pd.DataFrame(columns=['source_id']);need=p[~p.index.isin(h.source_id)].reset_index()
    if len(need):
        with ThreadPoolExecutor(24) as ex: h=pd.concat([h]+[x for x in ex.map(D.tic_try,need[['source_id','ra','dec','g']].itertuples(index=False,name=None)) if x is not None]);h.to_csv(c,index=False)
    F=F.join(p[['ra','dec','g','bp_rp','period','eccentricity','k1','k1_error','fm','parallax','amp']]).join(k[['ev0','ev1','ev2','ev3']]).join(h.astype({'source_id':'int64'}).drop_duplicates('source_id').set_index('source_id'))
    AK=(.918*(F.Hmag-F.w2mag-.05)).clip(lower=0);F['T']=np.interp(F.Jmag-F.Kmag-1.5*AK,D.JK[::-1],D.TG[::-1]);MK=F.Kmag-AK-5*np.log10(1000/F.parallax)+5;F['R_light']=np.sqrt(10**(-.4*(MK+np.interp(F['T'],D.TG,D.BCK)-4.74)))*(5772/F['T'])**2
    # the radius the tide needs, for a giant of 1.2 Msun
    m=1.2;fm=1.0361e-7*(1-F.e**2)**1.5*F.k1**3*F.P;s=np.sqrt(F.sin2i.clip(.05,1));m2=fm/s**3+.5
    for _ in range(80): m2=np.cbrt(fm/s**3*(m+m2)**2)
    F['m2']=m2;F['a']=np.cbrt(.0002959122*(m+m2)*F.P**2/4/np.pi**2)*215.032;A=np.array([.1*(15+I.limb('r',t))*(1+I.response('r',t,.075))/(3-I.limb('r',t)) for t in F['T']]);F['R_tide']=F.a*np.cbrt(F.S_r/A/(m2/m));F['fill_peri']=F.R_tide/(F.a*(1-F.e)*D.lobe(m2/m))
    F.sort_values('period').round(5).to_csv(H+'heartbeat-fits.csv',lineterminator='\n');print(len(F),'fitted')
def good(f):
    """cool giants whose beat stands 8 sigma in red, whose orbit stays within 3.5 errors of Gaia's, and that no list here has eclipsing"""
    e=set(pd.read_csv(H+'wide-giants-found.csv').source_id)|set(pd.read_csv(H+'close-giants-eclipsers.csv').source_id);return f[(f['T']<5600)&(f.S_r>8*f.eS_r)&(f.pull<3.5)&(f.ev_r>.15)&(f.n_peri>=12)&(f.passages>=2)&~f.index.isin(e)&f.R_tide.notna()&~f.index.isin(NOT)]
def expect():
    """what the tide should do for all of them: the radius from 2MASS K, the dust and the parallax, times the 0.83 that the beats ask for, a giant of 1.2 Msun, sin^2 i = 2/3 (TIC magnitudes in the cache, heartbeat-tic-all.csv): heartbeat-expected.csv.gz"""
    import infrared_tides as I
    o=pd.read_csv(H+'heartbeat-search.csv.gz').set_index('source_id');p=pd.read_csv(POOL).set_index('source_id').loc[o.index];c=C+'heartbeat-tic-all.csv'
    if not os.path.exists(c):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(24) as ex: pd.concat([x for x in ex.map(D.tic_try,p.reset_index()[['source_id','ra','dec','g']].itertuples(index=False,name=None)) if x is not None]).to_csv(c,index=False)
    h=pd.read_csv(c).drop_duplicates('source_id').set_index('source_id');d=o[['n_r','cover_r','sd_r','ev0','ev1','ev2','ev3']].join(p[['period','eccentricity','arg_periastron','k1','fm','parallax','bp_rp']]).join(h[['Jmag','Hmag','Kmag','w2mag']])
    AK=(.918*(d.Hmag-d.w2mag-.05)).clip(lower=0);d['T']=np.interp(d.Jmag-d.Kmag-1.5*AK,D.JK[::-1],D.TG[::-1]);MK=d.Kmag-AK-5*np.log10(1000/d.parallax)+5;d['R']=np.sqrt(10**(-.4*(MK+np.interp(d['T'],D.TG,D.BCK)-4.74)))*(5772/d['T'])**2;m=1.2;y=d.fm/(2/3)**1.5;m2=y+.5
    for _ in range(80): m2=np.cbrt(y*(m+m2)**2)
    d['a']=np.cbrt(.0002959122*(m+m2)*d.period**2/4/np.pi**2)*215.032;A=np.array([.1*(15+I.limb('r',t))*(1+I.response('r',t,.075))/(3-I.limb('r',t)) for t in d['T']]);S=A*(m2/m)*(.83*d.R/d.a)**3;d['fill']=.83*d.R/(d.a*(1-d.eccentricity)*D.lobe(m2/m))
    t=np.arange(400)/400;d['foretold']=[x*np.std((lambda X:X[:,0]-2*X[:,1])(tide(t,1.,0.,e,np.radians(w)))) for x,e,w in zip(S,d.eccentricity,d.arg_periastron)];d['ev_foretold']=d.foretold**2/d.sd_r**2
    n=pd.read_csv(H+'heartbeat-fits.csv').set_index('source_id');d['beats']=d.index.isin(good(n).index);u=d[d.R.notna()&(d['T']<5600)&(d.n_r>=80)&(d.cover_r>1.5)];d[['period','eccentricity','T','R','fill','sd_r','foretold','ev_foretold','ev0','beats']].round(5).to_csv(H+'heartbeat-expected.csv.gz',lineterminator='\n',compression=dict(method='gzip',mtime=0));print(len(u),'cool giants with light enough')
    for lo,hi in((0,.01),(.01,.03),(.03,.06),(.06,.12),(.12,.25),(.25,.5),(.5,99)): k=u[(u.ev_foretold>=lo)&(u.ev_foretold<hi)];print(f'  foretold share of the variation {lo}-{hi}: {len(k)} giants, {int(k.beats.sum())} beat, {k.beats.mean():.2f}')
    for lo,hi in((0,.3),(.3,.5),(.5,.6),(.6,.7),(.7,.8),(.8,.9),(.9,1),(1,1.2),(1.2,99)): k=u[(u.fill>=lo)&(u.fill<hi)];print(f'  lobe filled at closest approach {lo}-{hi}: {len(k)} giants, {int(k.beats.sum())} beat, {k.beats.mean():.2f}')
def checks():
    """does the light lag Gaia's orbit, and do the beats throw off dust? (TIC magnitudes of the 172 and of 500 giants alike but silent: heartbeat-dust.csv)"""
    k=good(pd.read_csv(H+'heartbeat-fits.csv').set_index('source_id'));p=pd.read_csv(POOL).set_index('source_id');q=p.loc[k.index];d=k.Tp-(q.t_periastron+936.875);w=1/q.t_periastron_error**2;print(f'closest approach in light minus Gaia: {np.average(d,weights=w):.2f} +- {1/np.sqrt(w.sum()):.2f} d')
    t=pd.read_csv(H+'heartbeat-dust.csv').set_index('source_id').join(p[['parallax']]);t['x']=t.Kmag-t.w3mag;A=(.918*(t.Hmag-t.w2mag-.05)).clip(lower=0);M=t.Kmag-A-5*np.log10(1000/t.parallax)+5;X=np.c_[np.ones(len(t)),M,M**2,A];c=(~t.beats&t.x.notna()&np.isfinite(X).all(axis=1)).values;u=c.copy();mad=lambda r:1.4826*np.median(abs(r-np.median(r)))
    for _ in range(5): r=(t.x-X@np.linalg.lstsq(X[u],t.x[u],rcond=None)[0]).values;u=c&(abs(r)<3*mad(r[c]))
    b=(t.beats&np.isfinite(r)).values;print(f'K - W3 over like giants: {np.median(r[b]):.3f} +- {1.25*mad(r[b])/np.sqrt(b.sum()):.3f} mag, scatter of those {mad(r[c]):.3f}; over 0.15 mag {int((r[b]>.15).sum())} of {b.sum()} against {int((r[c]>.15).sum())} of {c.sum()}')
NOT={4509946493828752128:'pulsator',2022250136926658176:'pulsator',2164219868560392064:'noise',4515843105989529088:'noise',2053942524470182528:'no light at closest approach',4078654605356306048:'little light at closest approach'}      # by eye, folded
def sheet(out,n0=0):
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;f=pd.read_csv(H+'heartbeat-fits.csv').set_index('source_id');k=good(f).sort_values('P').iloc[int(n0):int(n0)+48];Z=lights(k.index);fig,ax=plt.subplots(6,8,figsize=(30,17))
    for a,(i,r) in zip(ax.flat,k.iterrows()): panel(a,r,Z[i]);a.set_title(f'{i} {r.P:.0f}d e{r.e:.2f} ev{r.ev_r:.2f} p{r.pull:.1f}',fontsize=8.5)
    fig.tight_layout();fig.savefig(out,dpi=50)
def panel(a,r,q,ms=2.2):
    lo=1
    for j,(b,(t,y)) in enumerate(sorted(series(q).items())):
        X=tide(t,r.P,r.Tp,r.e,np.radians(r.w));v=X[:,0]-3*r.sin2i*X[:,1];Z=np.c_[v,base(t)];u=np.ones(len(t),bool)
        for _ in range(3): c=np.linalg.lstsq(Z[u],y[u],rcond=None)[0];d=y-Z@c;u=np.abs(d)<4*1.4826*np.median(np.abs(d[u]))
        f=(y-Z[:,2:]@c[2:])/c[1]-.35*j;ph=((t-r.Tp)/r.P+.5)%1-.5;a.plot(ph[u],f[u],'.',c=dict(g='#2a7f4f',r='#b5352c')[b],ms=ms);h=np.linspace(-.5,.5,300);X=tide(r.Tp+h*r.P,r.P,r.Tp,r.e,np.radians(r.w));m=1+c[0]/c[1]*(X[:,0]-3*r.sin2i*X[:,1])-.35*j;a.plot(h,m,'k-',lw=1.1);lo=min(lo,m.min())
    a.set_ylim(lo-.08,1.3);a.set_yticks([]);a.spines[['top','right','left']].set_visible(False)
def show():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;plt.rcParams.update({'font.size':10.5});f=pd.read_csv(H+'heartbeat-fits.csv').set_index('source_id');k=good(f);q=k[(k.ev_r>.35)&(k.passages>=3)].copy();q['c']=pd.qcut(q.P,11,labels=False);S=q.sort_values('swing_r',ascending=False).groupby('c').head(1).sort_values('P');Z=lights(S.index)
    fig,ax=plt.subplots(3,4,figsize=(16,10))
    for a,(i,r) in zip(ax.flat,S.iterrows()): panel(a,r,Z[i],3);a.set_title(f'{r.P:.0f} d, e {r.e:.2f}',loc='left',fontsize=11.5)
    for a in ax[-1,:3]: a.set_xlabel('orbit from closest approach')
    a=ax.flat[-1];a.plot([8,400],[8,400],'-',c='#888',lw=1.2);a.plot(k.R_light,k.R_tide,'o',c='#3b6fb6',ms=5.5,mec='white',mew=.6);a.set_xscale('log');a.set_yscale('log');a.set_xlim(12,350);a.set_ylim(12,350);T=[20,50,100,200]
    for x in(a.xaxis,a.yaxis): x.set_major_locator(matplotlib.ticker.FixedLocator(T));x.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v,_:f'{v:g}'));x.set_minor_locator(matplotlib.ticker.NullLocator())
    a.set_xlabel('radius from the light (R☉)');a.set_ylabel('radius the tide needs (R☉)');a.set_title(f'{len(k)} giants',loc='left',fontsize=11.5);a.spines[['top','right']].set_visible(False)
    fig.tight_layout();fig.savefig(H+'heartbeat-giants.png',dpi=90)
def stats():
    o=pd.read_csv(H+'heartbeat-search.csv.gz').set_index('source_id');print(len(pd.read_csv(POOL)),'asked,',len(o),'with light');picked(o,True);f=pd.read_csv(H+'heartbeat-fits.csv').set_index('source_id');k=good(f);print(len(f),'fitted,',len(k),'good; solid (a fifth of the variance, three passages)',int(((k.ev_r>.2)&(k.passages>=3)).sum()));q=lambda v:np.percentile(v,[5,16,50,84,95]).round(2)
    print('periods',q(k.P),'over 500 d',int((k.P>500).sum()),'over 1,000 d',int((k.P>1000).sum()),'; swing in red',q(k.swing_r),'over 0.1',int((k.swing_r>.1).sum()));x=k.R_tide/k.R_light;print('radius from the tide over that from the light',q(x),'correlation of the logs',round(np.log(k.R_tide).corr(np.log(k.R_light)),2))
    print('share of the Roche lobe filled at closest approach, by the tide',q(k.fill_peri),'by the light',q(k.fill_peri/x),'and at the mean distance, by the light',q(k.fill_peri/x*(1-k.e)));print('mean square pull of P, T_p, e, w on Gaia\'s errors',round(k.pull2.mean()/4,2));print('green over red',q((k.S_g/k.S_r).dropna()));n=np.ceil((4402.5-k.Tp)/k.P);k=k.assign(next=[(pd.Timestamp('2000-01-01 12:00')+pd.Timedelta(days=x+2457000-2451545)).strftime('%Y-%m-%d') for x in k.Tp+n*k.P],next_err=np.hypot(k.Tp_err,n*k.P_err));print('radii of the giants',q(k.R_light),'temperatures',q(k['T']),'partners at 1.2 Msun giants',q(k.m2))
    pd.set_option('display.width',250);print(k.sort_values('swing_r',ascending=False)[['g','P','P_err','e','e_err','w','swing_g','swing_r','passages','next','next_err','sin2i','T','R_light','R_tide','fill_peri','m2','fm','pull']].round(3).to_string())
if __name__=='__main__': globals()[sys.argv[1]](*sys.argv[2:])
