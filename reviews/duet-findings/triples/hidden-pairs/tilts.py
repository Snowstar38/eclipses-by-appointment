"""How far the wide orbits lean from the eclipsing pairs hidden in them, and which reviewed stars really hold their pair.
Hosts: reviews/2026-12-28-hidden-pairs/decisions.csv (all 4,491 stars with eclipse-like dips) and A. Boubee's list of eclipse clocks that follow DR4's orbit (hosts of his own, `robust`), where the star is in the house's export of
DR4's sky orbits (G < 15, 5,200-6,700 K; $YARD, yardstick.part*.csv.gz) and Gaia's period is over 5 times the eclipses' and not theirs.
Each host is set against the 400 orbits of that export nearest in period, eccentricity, a0/error and partner mass over star mass.  If the pair leans by j from the wide orbit, its chance of eclipsing is a function E_j of the wide orbit's
|cos i|; the likelihood of a host's own |cos i| is E(host) / mean E(its 400), so that whatever Gaia prefers drops out.  E is blurred by the tilt's error, 45 deg / (a0/error).  The pair's eclipse limit is 0.30 P^(-2/3) (P in days).
A star whose dips are a neighbour's has a likelihood of 1 whatever its tilt: that gives the share of a group that holds its pair.
  python3 reviews/duet-findings/triples/hidden-pairs/tilts.py table YARD_DIR BOUBEE_CSV   cuts hosts.csv and hosts.npz (1 min, needs the export)
  python3 reviews/duet-findings/triples/hidden-pairs/tilts.py                             the fits and the figure, from those two files (1 min)"""
import os,sys,glob,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
from scipy.optimize import minimize
H=os.path.dirname(os.path.abspath(__file__))+'/';RV=H+'../../../2026-12-28-hidden-pairs/';J=np.arange(90)+.5;G=np.linspace(0,1,201);rng=np.random.default_rng(0)
BL=np.exp(np.linspace(np.log(.02),np.log(.6),24));SG=np.array([.5,1,2,3,5,8,12])
def ecl(b,n=1500):
    """chance of an eclipse (|cos i| of the pair < b) against the wide orbit's |cos i|, one line per degree of lean"""
    u=np.cos(np.radians(np.arange(90)[:,None]+(np.arange(24)+.5)/24))[:,:,None];s=np.maximum(np.sqrt(1-u*u)*np.sqrt(1-G**2)[None,None],1e-9);return ((np.arccos(np.clip((-b-u*G)/s,-1,1))-np.arccos(np.clip((b-u*G)/s,-1,1)))/np.pi).mean(1)
def blur(E,sig):
    i=np.degrees(np.arcsin(G));z=np.linspace(-2.5,2.5,21);w=np.exp(-z*z/2);w/=w.sum();return sum(ww*np.array([np.interp(np.abs(np.sin(np.radians(i+zz*sig))),G,e) for e in E]) for zz,ww in zip(z,w))
def table(yd,bc):
    from scipy.spatial import cKDTree
    y=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(yd+'/*.gz'))],ignore_index=True);y['snr']=y.a0_mas/y.a0_mas_error;y=y[y.solution_type.isin(['Orbital','AstroSpectroSB1','OrbitalAlternative'])&(y.snr>5)&y.m2_dark.notna()].sort_values('snr').drop_duplicates('source_id',keep='last').reset_index(drop=True)
    y['c']=np.abs(np.cos(np.radians(y.inclination)));y['q']=y.m2_dark/y.m1;F=lambda t:np.c_[np.log(t.period)/.15,t.eccentricity/.12,np.log(t.snr)/.25,np.log(t.q.clip(.02,10))/.25];tr=cKDTree(F(y))
    d=pd.read_csv(RV+'decisions.csv')[['tic','gaia_dr4','review_id','outcome','clock','period_days']].merge(y,left_on='gaia_dr4',right_on='source_id');r=d.period/d.period_days;d=d[(d.clock!='own orbit')&(r>5)]
    b=pd.read_csv(bc);b=b[b.robust.astype(bool)&~b.gaia_dr4_source_id.isin(d.source_id)].merge(y,left_on='gaia_dr4_source_id',right_on='source_id');b['period_days']=b.P_in_d;b=b[b.P_out_d/b.P_in_d>5];b['outcome']='follows DR4 (Boubee)';b['clock']='moves';b['review_id']=''
    c='tic source_id review_id outcome clock period_days period eccentricity snr q c'.split();d=pd.concat([d[c],b[c]],ignore_index=True).rename(columns=dict(period='gaia_period_days',c='cos_i',q='partner_over_star'))
    _,ix=tr.query(F(d.rename(columns=dict(gaia_period_days='period',partner_over_star='q'))),k=401);C=y.c.values[ix];S=y.source_id.values[ix]==d.source_id.values[:,None];T={};N,M,R=[],[],[]
    for i in range(len(d)):
        a=np.abs(np.log(BL/np.clip(.3*d.period_days[i]**(-2/3),.02,.6))).argmin();s=np.abs(np.log(SG/np.clip(45/d.snr[i],.5,12))).argmin()
        if (a,s) not in T: T[a,s]=blur(T.setdefault(a,ecl(BL[a])),SG[s])
        E=T[a,s];cc=C[i][~S[i]];N.append(E[:,int(round(d.cos_i[i]*200))]);M.append(E[:,np.round(cc*200).astype(int)].mean(1));R.append((cc<d.cos_i[i]).mean())
    d['rank_among_400']=R;d['median_cos_i_400']=np.median(C,1);d.round(5).to_csv(H+'hosts.csv',index=False);np.savez_compressed(H+'hosts.npz',N=np.float16(N),M=np.float16(M));print(len(d),'hosts',d.outcome.value_counts().to_dict())
s=np.sin(np.radians(J));iso=s/s.sum();lg=lambda z:1/(1+np.exp(-z))
def ray(g): w=s*np.exp(-.5*(J/g)**2)+1e-300;return w/w.sum()
def peak(m,g): w=np.exp(-.5*((J-m)/g)**2);return w/w.sum()
def W(k,p):
    if k=='every way alike': return iso
    if k=='flat + every way': f=lg(p[0]);return f*ray(np.exp(p[1]))+(1-f)*iso
    if k=='flat + wide': f=lg(p[0]);return f*ray(np.exp(p[1]))+(1-f)*ray(np.exp(np.clip(p[2],2,4.2)))
    e=np.exp(np.r_[0,np.clip(p[:2],-9,9)]);e/=e.sum();a=e[0]*ray(np.exp(p[2]))+e[2]*iso
    return a+e[1]*(ray(np.exp(np.clip(p[3],0,4))) if k=='flat + wide + every way' else peak(p[3],np.exp(np.clip(p[4],.7,2.7))))
ST={'every way alike':[[]],'flat + every way':[[0,1.5]],'flat + wide':[[0,1,3.],[1,.5,3.3]],'flat + wide + every way':[[0,0,1.,2.7],[-1,-1,1,3.2]],'flat + bump + every way':[[-1,-1,1.,m,1.5] for m in(20,30,38,50)]}
def fit(k,N,M):
    g=lambda p:-(np.log(N@W(k,p))-np.log(M@W(k,p))).sum()
    if k=='every way alike': return None,g([])
    r=min((minimize(g,p,method='Nelder-Mead',options=dict(maxiter=2500,xatol=1e-3,fatol=1e-3)) for p in ST[k]),key=lambda r:r.fun);return r.x,r.fun
def share(A):
    f=np.linspace(0,1,1001);L=np.log(f[:,None]*A+1-f[:,None]).sum(1);w=np.exp(L-L.max());c=np.cumsum(w)/w.sum();return f[L.argmax()],f[np.searchsorted(c,.16)],f[np.searchsorted(c,.84)],f[np.searchsorted(c,.025)]
PB=[(0,300),(300,1000),(1000,1e9)]
if __name__=='__main__':
    if len(sys.argv)>2: table(sys.argv[2],sys.argv[3]);sys.exit()
    d=pd.read_csv(H+'hosts.csv');z=np.load(H+'hosts.npz');N,M=z['N'].astype(float),z['M'].astype(float);off=np.degrees(np.arcsin(d.cos_i));o=d.outcome;P=d.gaia_period_days;good=o.isin(['confirmed','already claimed by others']).values;bo=o.str.startswith('follows').values
    print('group, stars, median distance of the wide orbit from edge-on (deg), the same of their 400 likes, mean rank among them (0.5 = no preference)')
    for n in o.unique(): m=(o==n).values;print(f'   {n:42s}{m.sum():5d}  {np.median(off[m]):5.1f}  {np.degrees(np.arcsin(d.median_cos_i_400[m])).median():5.1f}   {d.rank_among_400[m].mean():.3f} +- {.2887/m.sum()**.5:.3f}')
    a=good|bo;print(f'\nleans, {a.sum()} hosts (confirmed, claimed by others, clocks that follow Gaia): ln L over orbits facing every way')
    for k in ST: p,f=fit(k,N[a],M[a]);print(f'   {k:26s}{-f:7.1f}',None if p is None else np.round(p,2).tolist())
    p,f=fit('flat + wide',N[a],M[a]);B=[];
    for _ in range(40): i=rng.choice(np.where(a)[0],a.sum());B.append(fit('flat + wide',N[i],M[i])[0])
    w=[W('flat + wide',q) for q in B];print('   flat + wide: share flat %.2f +- %.2f, width %.1f (%.1f-%.1f) deg, the rest %.0f (%.0f-%.0f) deg; within 15 deg %.2f +- %.2f'%(lg(p[0]),np.std([lg(q[0]) for q in B]),np.exp(p[1]),*np.exp(np.percentile([q[1] for q in B],[16,84])),np.exp(p[2]),*np.exp(np.percentile([min(q[2],4.2) for q in B],[16,84])),W('flat + wide',p)[:15].sum(),np.std([q[:15].sum() for q in w])))
    for lab,x,bins in(('wide orbit',P,PB),('pair',d.period_days,[(0,2),(2,6),(6,99)])):
        for lo,hi in bins:
            m=a&x.between(lo,hi).values;p,f=fit('flat + wide',N[m],M[m]);q=[]
            for _ in range(25): i=rng.choice(np.where(m)[0],m.sum());q.append(W('flat + wide',fit('flat + wide',N[i],M[i])[0])[:15].sum())
            print(f'   {lab} {lo:.0f}-{hi:.0f} d: {m.sum()} hosts, within 15 deg {W("flat + wide",p)[:15].sum():.2f} +- {np.std(q):.2f}')
    print('\nshare of each group that holds its own pair (68% range; 95% lower limit), with the lean law of the confirmed and claimed hosts, or of the 165 whose clocks follow Gaia')
    law=[W('flat + wide',fit('flat + wide',N[good&P.between(*b).values],M[good&P.between(*b).values])[0]) for b in PB];ck=(bo|(d.clock=='moves').values);l2=W('flat + wide',fit('flat + wide',N[ck],M[ck])[0]);kb=np.digitize(P,[300,1000])
    A=np.array([(N[i]@law[kb[i]])/(M[i]@law[kb[i]]) for i in range(len(d))]);A2=(N@l2)/(M@l2);lim=d.tic.map(pd.read_csv(RV+'host-stars.csv').set_index('tic').limitation).fillna('')
    for n,m in [(n,(o==n).values) for n in o.unique() if not n.startswith('follows')]+[('   probable: a star within 4 arcsec could do it',((o=='probable')&lim.str.contains('bright enough')).values),('   probable: any other reason',((o=='probable')&~lim.str.contains('bright enough')).values)]:
        if m.sum()>9: print(f'   {n:48s}{m.sum():5d}  %.2f (%.2f-%.2f; %.2f)   %.2f (%.2f-%.2f; %.2f)'%(*share(A[m]),*share(A2[m])))
    d['odds_from_tilt']=A.round(2);d.to_csv(H+'hosts.csv',index=False)
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    f,x=plt.subplots(1,2,figsize=(11,4));e=np.linspace(0,1,21);k=good
    for m,c,l in((k,'#2a78d6','hold an eclipsing pair (%d)'%k.sum()),(o.str.startswith('the lost').values,'#9a9a94','eclipses are a neighbour\'s (%d)'%o.str.startswith('the lost').sum())): x[0].hist(d.rank_among_400[m],e,density=True,histtype='step',lw=2,color=c,label=l)
    x[0].axhline(1,color='k',lw=.6,ls=':');x[0].set_xlabel('rank of the wide orbit\'s |cos i| among 400 like it (0 = most edge-on)');x[0].set_ylabel('density');x[0].legend(frameon=False)
    for b,l,c in zip(PB,('under 300 d','300-1,000 d','over 1,000 d'),('#1baf7a','#2a78d6','#e87ba4')): v=np.sort(off[a&P.between(*b).values]);x[1].plot(v,np.arange(1,len(v)+1)/len(v),color=c,lw=2,label='wide orbit '+l)
    v=np.linspace(0,90,91);x[1].plot(v,np.sin(np.radians(v)),'k:',lw=.8,label='facing every way');x[1].set_xlabel('wide orbit\'s distance from edge-on (deg)');x[1].set_ylabel('share of hosts within');x[1].legend(frameon=False);plt.tight_layout();plt.savefig(H+'tilts.png',dpi=110)
