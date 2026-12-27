"""Gaia DR3 2009208966914852096 (TIC 318522357), a tide-stretched giant with a partner of about 3 Msun whose light is not found: the masses from its light curve itself.
With the id of a giant that hides its partner (wide-giants-found.csv) and 'quick', the same fit on a star whose partner's light is known: dark-one-controls.txt.  It finds a third to a tenth of that light, so the shares it gives are to be read as low.
ellc's Roche giant in ZTF g and r and NEOWISE W1 and W2, a steady share of partner's light free in each of g, r and the infrared, with Gaia DR4's K1 and period, and the giant's radius from 2MASS K, the distance and a temperature (the mean of J - K's and GSP-Phot's) +- 200 K as priors.
emcee over giant mass, inclination, radius, K1, temperature, three light shares, gravity-darkening scale, phase shift.  Then the least chi2 with the partner dark, one main-sequence star, two equal ones.
Run from the repository root:  python3 reviews/duet-findings/faint-giants/dark_one.py [id] [quick] > reviews/duet-findings/faint-giants/dark-one-output.txt   (after dark_partners.py light; writes dark-one.png)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,ellc;from multiprocessing import Pool;import dark_partners as D
from scipy.optimize import minimize
ID=int(sys.argv[1]) if len(sys.argv)>1 else 2009208966914852096
s=pd.read_csv(D.H+'dark-partners-sample.csv').set_index('source_id',drop=False);r=s.loc[ID];P,T0=D.clock(r);D0=0;D.MS=D.stars();FM=r.fm;e=0 if r.eccentricity<.06 else r.eccentricity
z=pd.concat([x[x.source_id==ID] for x in map(pd.read_parquet,D.glob.glob(D.C+'g*.parquet'))]).drop_duplicates(['band','t','mag']);w=pd.read_csv(D.C+'dark-wise.csv',dtype=dict(row_id='int64'));w=w[w.row_id==ID]
F_=pd.read_csv(D.H+'wide-giants-found.csv').set_index('source_id');ECL=ID in F_.index
if ECL: P,T0,D0=F_.loc[ID,['P','mid_btjd','T14_d']]
LAM=dict(g=(.476,.85),r=(.642,.72),w1=(3.35,.2),w2=(4.6,.17));B=[(b,t,y) for b,t,y,_ in D.bands(z,w)];x=D.bands(z,w.assign(w1mpro=w.w2mpro));B+=[('w2',t,y) for b,t,y,_ in x if b=='w1']
if ECL: B=[(b,t[k],y[k]) for b,t,y in B for k in [(np.abs((t-T0+P/2)%P-P/2)>.55*D0)&(np.abs((t-T0)%P-P/2)>.55*D0)]]
TP=np.mean([v for v in(np.clip(np.interp(r.Jmag-r.Kmag-1.5*max(.918*(r.Hmag-r.w2mag-.05),0),D.JK[::-1],D.TG[::-1]),3700,5300),r.teff_gspphot) if v==v])
A=.918*(r.Hmag-r.w2mag-.05);MK=r.Kmag-A-5*np.log10(1000/r.parallax)+5;eD=1/r.parallax_over_error
rad=lambda T:np.sqrt(10**(-.4*(MK+np.interp(T,D.TG,D.BCK)-4.74)))*(5772/T)**2
g0=np.linspace(0,.5,26)
def curves(p):
    m,ci,lr,K,T,lg,lR,lw,gd,dT=p;inc=np.degrees(np.arccos(ci));y=FM*(K/r.k1)**3/np.sin(np.radians(inc))**3;m2=y+1
    for _ in range(60): m2=np.cbrt(y*(m+m2)**2)
    a=np.cbrt(.0002959122*(m+m2)*P*P/4/np.pi**2)*215.032;q=m2/m;R=np.exp(lr);f=R/a/D.lobe(q)
    if f>.9995 or (ci<(R+1.7*m2**.6)/a)!=ECL: return None
    O={}
    for b,_,_ in B:
        l,u=LAM[b];x=1.4388e4/(l*T);v=ellc.lc(g0+.5,radius_1=R/a*.999,radius_2=1e-3,sbratio=0,incl=inc,q=q,gdc_1=x/(1-np.exp(-x))*.08*gd,ld_1='lin',ldc_1=u,shape_1='roche',shape_2='sphere',grid_1='default',grid_2='very_sparse',verbose=0)
        if not np.isfinite(v).all(): return None
        h=dict(g=lg,r=lR).get(b,lw);O[b]=(v/v.mean()+h)/(1+h)
    return m2,f,O
SIG={}
def chi(p,share=None):
    """share: None = light shares free; 0 = dark; 1 = main-sequence star of the partner's mass; 2 = two of half of it"""
    m,ci,lr,K,T,lg,lR,lw,gd,dT=p
    if not(.15<m<8 and 0<ci<.98 and 3600<T<5400 and 0<=lg<8 and 0<=lR<8 and 0<=lw<4 and .3<gd<2 and abs(dT)<.08): return 1e9
    p=list(p)
    if share is not None:
        if share==0: p[5:8]=[0,0,0]
        else:
            y=FM*(K/r.k1)**3/(1-ci*ci)**1.5;m2=y+1
            for _ in range(60): m2=np.cbrt(y*(m+m2)**2)
            a=D.single(m2/share);G=D.gr(MK+np.interp(T,D.TG,D.VK),np.interp(T,D.TG,D.BV),MK);p[5:8]=[share*10**(-.4*(a[k]-G[k])) for k in('g','r','w')]
    c=curves(p)
    if c is None: return 1e9
    x=((lr-np.log(rad(T)))/np.hypot(.08,eD))**2+((K-r.k1)/r.k1_error)**2+((T-TP)/200)**2+((gd-1)/.25)**2
    for b,t,y in B:
        ph=((t-T0)/P-dT)%1;M=np.interp(np.minimum(ph,1-ph),g0,c[2][b]);k=y/M;n=np.average(k);R=k/n-1;S=SIG.get(b,.03);x+=np.sum(np.where(np.abs(R/S)<3,(R/S)**2,6*np.abs(R/S)-9))+2*len(t)*np.log(S/.03)*0
    return x
lnp=lambda p:-.5*chi(p) if chi(p)<1e8 else -np.inf
def lp(p): c=chi(p);return -.5*c-np.log(np.clip(p[0],1e-3,None)) if c<1e8 else -np.inf
def best(a):
    share,p=a;z=minimize(chi,p,args=(share,),method='Nelder-Mead',options=dict(maxfev=1500,adaptive=True,initial_simplex=None));return share,z.fun,z.x
R_=rad(TP);P0=[np.r_[m,ci,np.log(rl*R_),r.k1,TP,.05,.05,.05,1,0] for m in(.4,.6,.9,1.3,1.9,2.8) for rl in(.8,.9,1.) for ci in((.05,.2) if ECL else (.33,.4,.5,.6))]
NS=6000
if __name__=='__main__':
    import emcee
    P0=sorted([p for p in P0 if chi(p)<1e8],key=chi);P0=P0[:1]+P0[1::max(1,len(P0)//5)][:4];p=P0[0]
    for _ in range(2):      # the scatter of each band about a first fit is its error
        c=curves(p)
        for b,t,y in B: ph=((t-T0)/P-p[9])%1;k=y/np.interp(np.minimum(ph,1-ph),g0,c[2][b]);SIG[b]=1.4826*np.median(np.abs(k/np.median(k)-1))
        p=min((best((None,p)),),key=lambda v:v[1])[2]
    with Pool(4) as pool:
        Z=pool.map(best,[(sh,q) for sh in(None,0,1,2) for q in P0+[p]],chunksize=1);Q=[v[2] for v in Z];Z+=pool.map(best,[(sh,q) for sh in(None,0,1,2) for q in sorted([q*np.r_[np.ones(5),(sh is None or 1)*np.ones(3),1,1] for q in Q],key=lambda q:chi(q,sh))[:3]],chunksize=1);print(f'Gaia {ID}, {P:.2f} d, mass function {FM:.2f}, T prior {TP:.0f} K: {sum(len(t) for _,t,_ in B)} nights and visits; scatter',{b:round(float(v),3) for b,v in SIG.items()})
        for sh,n in((None,'free light'),(0,'dark'),(1,'one main-sequence star'),(2,'two equal ones')): v=min((v for v in Z if v[0]==sh),key=lambda v:v[1]);print(f'  chi2 {v[1]:8.1f}  {n}: giant {v[2][0]:.2f} Msun, inclination {np.degrees(np.arccos(v[2][1])):.0f}, R {np.exp(v[2][2]):.1f}, partner {curves(v[2])[0] if curves(v[2]) else np.nan:.2f}'+(', its light over the giant\'s in g, r, infrared '+' '.join(f'{u:.2f}' for u in v[2][5:8]) if sh is None else ''))
        if ECL: x=F_.loc[ID];print(f'  seen in eclipse: {x.dg/(1-x.dg):.2f} in g, {x.dr/(1-x.dr):.2f} in r')
        if 'quick' in sys.argv: sys.exit()
        p=min((v for v in Z if v[0] is None),key=lambda v:v[1])[2];c=curves(p);b2=[]
        for b,t,y in B:      # how much the scatter of ten-day means exceeds that of independent nights
            ph=((t-T0)/P-p[9])%1;k=y/np.interp(np.minimum(ph,1-ph),g0,c[2][b]);k=k/np.median(k)-1;n=np.floor(t/10);u=[(k[n==v].mean(),(n==v).sum()) for v in np.unique(n) if (n==v).sum()>2]
            if len(u)>8: b2.append(np.mean([m*m*c_ for m,c_ in u])/np.mean(k[np.abs(k)<4*SIG[b]]**2))
        print('  ten-day means scatter',np.round(np.sqrt(b2),2),'times as much as independent nights would: the errors are widened by their mean for the chain, which lowers each difference of chi2 above by',round(float(np.mean(b2)),1));[SIG.__setitem__(b,SIG[b]*np.sqrt(np.mean(b2))) for b in list(SIG)];g=np.random.default_rng(1);W=[];np.random.seed(1)
        while len(W)<40:
            q=p*(1+.02*g.standard_normal(10))+np.r_[0,0,0,0,0,.02,.02,.02,0,.002]*np.abs(g.standard_normal(10))
            if np.isfinite(lp(q)): W.append(q)
        E=emcee.EnsembleSampler(40,10,lp,pool=pool);E.run_mcmc(np.array(W),NS);F=E.get_chain(discard=NS//3,thin=10,flat=True)
    m2=np.array([curves(q)[:2] for q in F[::6]]);print('autocorrelation, steps',E.get_autocorr_time(quiet=True).round(0).max())
    for n,v in(('giant, Msun',F[:,0]),('partner, Msun',m2[:,0]),('lobe share',m2[:,1]),('radius, Rsun',np.exp(F[:,2])),('inclination',np.degrees(np.arccos(F[:,1]))),('partner light over giant, g',F[:,5]),('r',F[:,6]),('3.4-4.6 um',F[:,7])): print(f'  {n:28s}',np.percentile(v,[2.5,16,50,84,97.5]).round(3))
    print('  partner under 3.0 Msun:',(m2[:,0]<3).mean().round(4),' under 2.5:',(m2[:,0]<2.5).mean().round(4))
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;plt.rcParams.update({'font.size':11});c=curves(p);f,a=plt.subplots(figsize=(9,6));C=dict(g='#2a7f4f',r='#b5352c',w1='#6b4ea0',w2='#8c7a2f')
    for k,(b,t,y) in enumerate(B):
        ph=((t-T0)/P-p[9]+.25)%1-.25;q=ph%1;M=np.interp(np.minimum(q,1-q),g0,c[2][b]);n=np.median(y/M);a.plot(ph,y/n-.33*k,'.',c=C[b],ms=5);x=np.linspace(-.25,.75,300);u=x%1;a.plot(x,np.interp(np.minimum(u,1-u),g0,c[2][b])-.33*k,'k-',lw=1.2);a.text(.76,1-.33*k,dict(g='green',r='red',w1='3.4 μm',w2='4.6 μm')[b],color=C[b],va='center')
    a.set_xlim(-.26,.86);a.set_yticks([]);a.set_xlabel('phase (0 = giant in front, 0.5 = its partner in front)');a.set_ylabel('light (shifted band by band)');a.spines[['top','right','left']].set_visible(False);a.set_title(f'A giant pulled out of shape every {P:.1f} days by a partner whose light is not seen',loc='left');f.tight_layout();f.savefig(D.H+'dark-one.png',dpi=110) if ID==2009208966914852096 else None
