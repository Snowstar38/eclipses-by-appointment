"""Does the partner's weight count in the hold on a red giant's spin?  h = (R/a)(M2/M1)^(1/3); h cubed is the height of the partner's tide over the giant's radius.
Steps, from the repository root (python3 reviews/duet-findings/spots/hold.py <step>):
  sample  the giants of 2.5-16 Rsun on round orbits not read before (hold-sample.csv);  light  ZTF into ~/.cache/duet-ztf-giants (7 min);  waves  hold-waves.csv
  stats   the test of hold-sealed.md, hold.csv, hold-output.txt;  show  hold.png;  edges  the same edge for the orbits' roundness, hold-edges-output.txt;  sunlike  the same for Sun-like stars, hold-sunlike-output.txt;  recipe  hold-recipe-output.txt (needs cosmic-popsynth)"""
import sys,glob,io,contextlib,numpy as np,pandas as pd,lock as K;from concurrent.futures import ProcessPoolExecutor;from scipy.special import expit
T,G,H=K.T,K.G,K.H;ED=(.06,.1,.11,.12,.13,.14,.15,.16,.4)
def table():
    d=K.table();m=np.linspace(.01,20,8000);d['q']=np.interp(1.0361e-7*d.k1**3*d.period*(1-d.eccentricity**2)**1.5,(m*np.pi/4)**3/(1.2+m)**2,m)/1.2;d['h']=d.x*d.q**(1/3);return d
def sample():
    d=table();have=set().union(*[set(pd.read_parquet(z,columns=['source_id']).source_id) for z in glob.glob(G.D.C+'g*.parquet') if '/gw' not in z])
    n=d[((d.eccentricity<.1)|((d.eccentricity<.15)&(d.eccentricity<2*d.eccentricity_error)))&(d.dec>-29)&~d.index.isin(have)&d.R.between(2.5,16)&d.period.between(10,250)&d.x.between(.09,.4)&d.h.between(.06,.2)];n.reset_index()[['source_id','ra','dec']].to_csv(H+'hold-sample.csv',**T.SB);print(len(n))
def light():
    import ztf_fast as Z;Z.fetch(pd.read_csv(H+'hold-sample.csv').sort_values('ra').reset_index(drop=True),'gw',4)
def waves():
    O=[]
    for z in sorted(glob.glob(G.D.C+'gw*.parquet')):
        with ProcessPoolExecutor(4) as ex: O+=[r for r in ex.map(G.one,[(int(i),q) for i,q in pd.read_parquet(z).groupby('source_id')],chunksize=8) if r]
    pd.DataFrame(O).drop_duplicates('source_id').sort_values('source_id').round(5).to_csv(H+'hold-waves.csv',**T.SB);print(len(O))
def read():
    """steady waves of round-orbit giants of 2.5-45 Rsun, as in lock.py; new = opened after the test was written down"""
    n=pd.read_csv(H+'hold-waves.csv').assign(new=True);o=pd.concat([pd.read_csv(f) for f in(H+'lock-waves.csv',T.F+'giant-waves.csv.gz',T.GW)]).assign(new=False);w=pd.concat([o,n]).drop_duplicates('source_id').set_index('source_id').join(table()[['g','bp_rp','period','eccentricity','eccentricity_error','k1','R','x','q','h']],how='inner');w=w[(w.eccentricity<.1)|((w.eccentricity<.15)&(w.eccentricity<2*w.eccentricity_error))];w['ratio']=w.wave/w.period
    k=w[(w.share>.15)&(w.next_share<.6*w.share)&((w.peak_g/w.wave-1).abs()<.05)&((w.peak_r/w.wave-1).abs()<.05)&~w.wave.between(28.6,30.6)&(w.wave<300)&(np.minimum(abs(2*w.ratio-1),abs(3*w.ratio-1))>=.03)&w.x.between(.09,.4)&w.R.between(2.5,45)].copy();k['held']=k.ratio.between(.95,1.05);return w,k
def recipe():
    """the usual tide recipe (Hurley, Tout & Pols 2002, in COSMIC) for 75 round pairs up the giant branch: from which h does the giant turn within 5% of its orbit?"""
    sys.path.insert(0,H+'../old-stars');import tracks as Q;from cosmic.sample.initialbinarytable import InitialBinaryTable as I;from cosmic.evolve import Evolve
    m,q,p=map(np.array,zip(*[(m,q,p) for m in(1.,1.2,1.5) for q in(.13,.25,.4,.6,.9) for p in(16,22,30,42,60)]));n=len(m)
    d=Evolve.evolve(initialbinarytable=I.InitialBinaries(m1=m,m2=m*q,porb=p*1.,ecc=[0.]*n,tphysf=[13800.]*n,kstar1=[1]*n,kstar2=[0 if a*c<.7 else 1 for a,c in zip(m,q)],metallicity=[.014]*n),BSEDict=Q.B,dtp=2.,nproc=4)[1]
    d=d[(d.kstar_1==3)&d.rad_1.between(2.5,17)].copy();d['h']=d.rad_1/d.sep*(d.mass_2/d.mass_1)**(1/3);d['r']=2*np.pi/d.omega_spin_1*365.25/d.porb;o=[]
    for M in(1.,1.2,1.5):
        g=d[abs(d.mass0_1-M)<.02];t=[]
        for _,s in g.groupby('bin_num'):
            f=s[~s.r.between(.95,1.05)];t.append(max(f.h.max(),s.h.min()) if len(f) else np.nan)
        o.append(f'{M} Msun: held for good from h (16, 50, 84%, by pair; pairs held at first sight left out) {np.nanpercentile(t,[16,50,84]).round(3).tolist()}, {int(np.isfinite(t).sum())} of {len(t)} pairs')
    open(H+'hold-recipe-output.txt','w').write('\n'.join(o)+'\n');print('\n'.join(o))
def lnl(b,z,c): p=expit(b[0]+np.log(z[c]).values@b[1:]);return np.where(z.held,np.log(p+1e-12),np.log(1-p+1e-12)).sum()
def fit(z,c):
    """logistic curve in the logarithms of c, by Newton's steps (a whisper of ridge keeps clean splits finite)"""
    X=np.c_[np.ones(len(z)),np.log(z[c].values)];m=X[:,1:].mean(0);X[:,1:]-=m;y=z.held.values*1.;b=np.zeros(X.shape[1]);L=np.eye(len(b))*1e-3
    f=lambda b:-np.sum(y*(X@b)-np.logaddexp(0,X@b))+b@L@b/2
    for _ in range(100):
        p=expit(X@b);s=np.linalg.solve(X.T@(X*(p*(1-p))[:,None])+L,X.T@(y-p)-L@b);t=1.
        while f(b+t*s)>f(b)+1e-12 and t>1e-6: t/=2
        b=b+t*s
        if abs(t*s).max()<1e-9: break
    b[0]-=b[1:]@m;return b
def stats():
    w,k=read();k[['new','g','R','period','eccentricity','x','q','h','wave','ratio','share','held']].sort_values('h').round(4).to_csv(H+'hold.csv',lineterminator='\n');o,n=k[~k.new&(k.R<9)],k[k.new];cnt=lambda z:f'{int(z.held.sum())}/{len(z)}'
    print(int(w.new.sum()),'new giants with light;',len(n),'steady waves\nheld (spin within 5% of the orbit) by h')
    for nm,z in(('first 72, under 9 Rsun',o),('new, under 9',n[n.R<9]),('new, 9-16',n[n.R>=9]),('new, all',n)): print(f'   {nm}: '+'  '.join(f'{a}-{b}: {cnt(z[z.h.between(a,b)])}' for a,b in zip(ED,ED[1:])),'| under 0.12',cnt(z[z.h<.12]),'over 0.14',cnt(z[z.h>.14]))
    print('curves fixed on the first 72, ln L on the new: '+'  '.join(f"{c} {lnl(fit(o,[c]),n,[c]):.1f}" for c in('x','h')),' flat share %.1f'%lnl(np.r_[np.log(o.held.mean()/(1-o.held.mean())),0],n,['x']))
    for nm,z in(('under 9',n[n.R<9]),('9-16',n[n.R>=9])): print(f'   {nm}: '+'  '.join(f"{c} {lnl(fit(o,[c]),z,[c]):.1f}" for c in('x','h')))
    print('where they disagree, new: R/a > 0.15 and h < 0.12',cnt(n[(n.x>.15)&(n.h<.12)]),'  R/a < 0.14 and h > 0.14',cnt(n[(n.x<.14)&(n.h>.14)]));rng=np.random.default_rng(1)
    for nm,z in(('new',n),('all',pd.concat([o,n]))):
        b=fit(z,['x','q']);B=np.array([(lambda v:v[1]/v[2])(fit(z.iloc[rng.integers(0,len(z),len(z))],['x','q'])) for _ in range(2000)]);c=fit(z,['h']);print(f"{nm}: slopes ln(R/a) {b[1]:.1f}, ln(M2/M1) {b[2]:.1f}, ratio {b[1]/b[2]:.2f} (95% {np.percentile(B,2.5):.2f}-{np.percentile(B,97.5):.2f}); half held at h {np.exp(-c[0]/c[1]):.3f}, slope {c[1]:.1f}; ln L x {lnl(fit(z,['x']),z,['x']):.1f} q {lnl(fit(z,['q']),z,['q']):.1f} h {lnl(c,z,['h']):.1f} x,q {lnl(b,z,['x','q']):.1f} h,R {lnl(fit(z,['h','R']),z,['h','R']):.1f} h,period {lnl(fit(z,['h','period']),z,['h','period']):.1f}")
    L=lambda t,c:lnl(fit(t,c),t,c)
    for nm,z in(('under 9',n[n.R<9]),('9-16',n[n.R>=9]),('all',n)):
        s=z.sort_values('x');P=[]
        for _ in range(400):
            q=s.q.values.copy()
            for i in range(0,len(q),12): q[i:i+12]=rng.permutation(q[i:i+12])
            P.append(L(s.assign(h=s.x*q**(1/3)),['h']))
        print(f"new, {nm}, curves fitted freely: ln L x {L(z,['x']):.1f}, h {L(z,['h']):.1f}; with the partners' weights shuffled among twelve of like R/a, 400 times: h at best {max(P):.1f}, median {np.median(P):.1f}")
    z=pd.concat([o,n]);print('spin over orbit by h, all (count, 16, 50, 84%); share between 1.05 and 1.5')
    for a,b in zip(ED,ED[1:]): s=z[z.h.between(a,b)];f=s[~s.held];print(f'   {a}-{b}: {len(s)}',s.ratio.quantile([.16,.5,.84]).round(2).tolist(),'free only',f.ratio.quantile([.16,.5,.84]).round(2).tolist(),int(f.ratio.between(1.05,1.5).sum()),'of',len(f),'; held, median %.4f'%s[s.held].ratio.median() if s.held.any() else '')
    from scipy.stats import spearmanr;f=z[~z.held]
    for nm,Q in(('month',29.53),('year',365.25)):
        A=lambda w:int((abs(np.array([abs(1/f.period-1/Q),1/f.period+1/Q])*w-1)<.04).any(0).sum());c=[A(rng.permutation(f.wave.values)) for _ in range(500)];print(f'free spins that could be the orbit mirrored by the {nm}: {A(f.wave.values)} of {len(f)}, by chance {np.mean(c):.1f} +- {np.std(c):.1f}')
    for c in('period','R','h'): print('free ones: spin against',c,'rho %.2f, chance %.3f'%spearmanr(f[c],f.wave))
    for a,b in((2.5,5),(5,7),(7,9),(9,12),(12,16)): s=f[f.R.between(a,b)];print(f'   {a}-{b} Rsun: {len(s)} free, spin',s.wave.quantile([.16,.5,.84]).round(0).tolist(),'orbit',s.period.quantile([.16,.5,.84]).round(0).tolist())
def edges():
    """the height of tide at which orbits are round, beside that at which spins are held; a share of orbits is round from birth (floor)"""
    from scipy.optimize import minimize
    d=table();_,k=read();k=k[k.new|(k.R<9)];s=d[d.R.between(2.5,16)&d.period.between(15,90)&(d.eccentricity_error<.04)&d.h.between(.03,.25)&d.x.between(.04,.4)];rng=np.random.default_rng(3);o=[]
    def F(z,y,c,st=None):
        X=np.c_[np.ones(len(z)),np.log(z[c].values)];y=np.asarray(y)*1.
        def L(b):
            m=expit(X@b[:-1]);a=expit(b[-1]);p=np.clip(a+(1-a)*m,1e-12,1-1e-12);g=y/p-(1-y)/(1-p);return -(y*np.log(p)+(1-y)*np.log(1-p)).sum(),-np.r_[X.T@(g*(1-a)*m*(1-m)),(g*(1-m)).sum()*a*(1-a)]
        return min((minimize(L,b,jac=True,method='BFGS') for b in([st] if st is not None else [np.r_[2*t,np.full(len(c),t/len(c)),-2] for t in(6.,12.,20.)])),key=lambda r:r.fun)
    def E(z,y): r=F(z,y,['h']);y=np.asarray(y);B=[(lambda b:np.exp(-b[0]/b[1]))(F(z.iloc[i],y[i],['h'],r.x).x) for i in(rng.integers(0,len(z),len(z)) for _ in range(200))];return f'{np.exp(-r.x[0]/r.x[1]):.3f} (68% {np.percentile(B,16):.3f}-{np.percentile(B,84):.3f}), {len(z)} giants, floor {expit(r.x[2]):.2f}'
    for a,b in((2.5,16),(2.5,9),(9,16)):
        z=s[s.R.between(a,b)];t=k[k.R.between(a,b)];o+=[f'{a}-{b} Rsun, h at which half are   round (e < 0.1): {E(z,z.eccentricity<.1)}',f'                              round (e < 0.07): {E(z,z.eccentricity<.07)}',f'                              held in spin: {E(t,t.held)}']
    r={c:F(s,s.eccentricity<.1,list(c)) for c in(('x',),('h',),('x','q'))};b=r['x','q'].x;o.append('round orbits, ln L: '+'  '.join(f"{','.join(c)} {-v.fun:.1f}" for c,v in r.items())+f'; slopes ln(R/a) {b[1]:.1f}, ln(M2/M1) {b[2]:.1f}, ratio {b[1]/b[2]:.2f}')
    o.append('share round (e < 0.1) by h: '+'  '.join(f'{u}-{v}: {int((q.eccentricity<.1).sum())}/{len(q)}' for u,v in zip((.03,)+ED,ED) for q in[s[s.h.between(u,v)]]))
    x,q=.15,.7;r=3*q*q*x**6/.12/(10.5*q*(1+q)*x**8);o.append(f'by the usual tide (Hut 1981; gyration 0.12, R/a 0.15, M2/M1 0.7) the spin is caught {r:.0f} times faster than the orbit is rounded: edges a factor {r**(1/8):.2f}-{r**(1/6):.2f} apart in h')
    open(H+'hold-edges-output.txt','w').write('\n'.join(o)+'\n');print('\n'.join(o))
def sunlike():
    """the same number for the Sun-like hosts of circularisation/spin/spin.csv (TESS; cooler than 6,700 K; round within Gaia's errors)"""
    d=pd.read_csv(H+'../circularisation/spin/spin.csv');d=d[(d.Teff<6700)&~d.x.between(.45,.55)&((d.gaia_eccentricity<.1)|(d.gaia_eccentricity<2*d.e_err))].assign(q=lambda t:t.m2/t.m1,X=lambda t:1/t.a_R1,held=lambda t:t.x.between(.95,1.05)).drop(columns='x').rename(columns=dict(X='x'));d['h']=d.x*d.q**(1/3);rng=np.random.default_rng(5);D=(.02,.05,.06,.07,.08,.1,.12,.3)
    b,c=fit(d,['h']),fit(d,['x','q']);S=[d.iloc[rng.integers(0,len(d),len(d))] for _ in range(2000)];e=[np.exp(-v[0]/v[1]) for v in(fit(z,['h']) for z in S)];r=[v[1]/v[2] for v in(fit(z,['x','q']) for z in S)]
    o=f"{len(d)} Sun-like hosts; spin within 5% of the orbit by h: "+'  '.join(f'{u}-{v}: {int(z.held.sum())}/{len(z)}' for u,v in zip(D,D[1:]) for z in[d[d.h.between(u,v)]])+f"\nhalf held at h {np.exp(-b[0]/b[1]):.3f} (68% {np.percentile(e,16):.3f}-{np.percentile(e,84):.3f}); slopes ln(R/a) {c[1]:.1f}, ln(M2/M1) {c[2]:.1f}, ratio {c[1]/c[2]:.1f} (68% {np.percentile(r,16):.1f}-{np.percentile(r,84):.1f}); ln L "+'  '.join(f"{','.join(k)} {lnl(fit(d,k),d,k):.1f}" for k in(['x'],['h'],['x','q'],['h','P']))
    open(H+'hold-sunlike-output.txt','w').write(o+'\n');print(o)
def show():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;plt.rcParams.update({'font.size':12,'axes.edgecolor':'#999','xtick.color':'#444','ytick.color':'#444','axes.labelcolor':'#222'})
    _,k=read();k=k[k.new|(k.R<9)];fig,ax=plt.subplots(1,2,figsize=(13,5.8),gridspec_kw=dict(wspace=.2));u=k[~k.held];l=k[k.held];a=ax[0]
    a.plot(l.x,l.q,'o',ms=5.5,c='#3b6fb6',mec='white',mew=.6,label='turns once an orbit');a.plot(u.x,u.q,'o',ms=5.5,c='white',mec='#c4622d',mew=1.4,label='turns at its own rate');x=np.linspace(.09,.4,99);c=fit(k,['h']);a.plot(x,(np.exp(-c[0]/c[1])/x)**3,c='#333',lw=1.8)
    a.set(xscale='log',yscale='log',xlim=(.088,.3),ylim=(.08,2.5),xlabel="giant's radius ÷ distance to its partner",ylabel="partner's weight ÷ giant's");a.set_xticks([.1,.15,.2,.3],['0.1','0.15','0.2','0.3']);a.set_xticks([],minor=True);a.set_yticks([.1,.2,.5,1,2],['0.1','0.2','0.5','1','2']);a.set_yticks([],minor=True);a.text(.112,1.95,'the tide is equally high along this line',color='#333',fontsize=11);a.legend(loc='lower left',frameon=False,fontsize=11);a.set_title('Which partners hold a giant',loc='left',fontsize=13)
    a=ax[1];a.axhline(1,c='#333',lw=1.2);a.plot(k.h**3*100,k.ratio,'o',ms=5,c='#3b6fb6',mec='white',mew=.5);v=u;a.plot(v.h**3*100,v.ratio,'o',ms=5.5,c='white',mec='#c4622d',mew=1.4);a.set(xscale='log',yscale='log',xlabel="height of the tide, % of the giant's radius",ylabel='time to turn once ÷ time to orbit once',ylim=(.4,7),xlim=(.03,2));a.set_xticks([.05,.1,.2,.5,1,2],['0.05','0.1','0.2','0.5','1','2']);a.set_xticks([],minor=True);a.set_yticks([.5,1,2,5],['0.5','1','2','5']);a.set_yticks([],minor=True);a.set_title('Spin against the height of the tide',loc='left',fontsize=13)
    for a in ax: a.spines[['top','right']].set_visible(False)
    fig.savefig(H+'hold.png',dpi=90,bbox_inches='tight')
if __name__=='__main__':
    if sys.argv[1]=='stats':
        x=io.StringIO()
        with contextlib.redirect_stdout(x): stats()
        open(H+'hold-output.txt','w').write(x.getvalue());print(x.getvalue())
    else: globals()[sys.argv[1]]()
