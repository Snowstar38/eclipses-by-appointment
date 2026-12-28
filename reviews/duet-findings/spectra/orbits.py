"""Do Gaia DR4's orbits of red giants foretell the velocities DESI measured one to two and a half years after DR4's data end?
Each giant's DESI velocity (mean of its visits, 1-2 usually) against DR4's orbit carried forward, as a mixture of three: the orbit is right; the star stands still; it moves, but not so.
After epochs.py.  Run from the repository root:  python3 reviews/duet-findings/spectra/orbits.py > reviews/duet-findings/spectra/orbits-output.txt   (1 min; writes orbits.csv)"""
import numpy as np,pandas as pd,os,sys
from scipy.optimize import minimize
from scipy.stats import t as T
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);from orbit import shape
E=pd.read_parquet(os.path.expanduser('~/.cache/duet-desi/epochs-cal.parquet'));E=E[E.vcal.notna()&(E.vrad_err<2)&(E.fiberstatus==0)]
g=pd.read_csv(H+'../../2026-12-10-fable51-run107-giants/giants_dr4.csv').drop_duplicates('source_id');g=g[~g.solution_type.str.startswith('Puls')]
MG=E.phot_g_mean_mag+5*np.log10(np.clip(E.parallax,1e-3,None)/100);q=E[(MG<3)&(E.bp_rp>.85)&E.phot_g_mean_mag.between(12.5,15)&(E.parallax>0)&~E.source_id.isin(g.source_id)].drop_duplicates('source_id');r=(q.vcal-q.radial_velocity)
print('ordinary giants, DESI less Gaia (robust, km/s):');fl=[]
for a,b in((12.5,13),(13,13.5),(13.5,14),(14,15)): x=r[q.phot_g_mean_mag.between(a,b)].dropna();fl.append(1.4826*np.median(abs(x-x.median())));print(f'  G {a}-{b}: {fl[-1]:.2f} ({len(x)})')
m=E[['source_id','t','vcal']].merge(g[['source_id','solution_type','g','period','period_error','t_periastron','eccentricity','arg_periastron','k1','k1_error','gamma','significance']],on='source_id');rg=np.random.default_rng(1);t0=m.t_periastron.values+936.875
m['pred']=m.k1*shape(m.t,m.period.values,t0,m.eccentricity.values,m.arg_periastron.values)
m['sp']=np.std([(m.k1+rg.normal(size=len(m))*m.k1_error)*shape(m.t,m.period.values+rg.normal(size=len(m))*m.period_error.values,t0,m.eccentricity.values,m.arg_periastron.values) for _ in range(200)],0);m['seen']=m.vcal-m.gamma
a=m.groupby('source_id').agg(solution_type=('solution_type','first'),g=('g','first'),period=('period','first'),eccentricity=('eccentricity','first'),k1=('k1','first'),significance=('significance','first'),visits=('t','size'),t=('t','mean'),seen=('seen','mean'),foretold=('pred','mean'),foretold_error=('sp','mean'))
off=np.median((a.seen-a.foretold)[a.foretold_error<1]);a['seen']-=off;print(f'\n{len(a)} giants with a DR4 orbit; DESI stands {off:+.2f} km/s from Gaia');u=a[a.foretold_error<.5*a.k1].copy();s=a[a.foretold_error<1.5];R=lambda x:1.4826*np.median(abs(x))
print(f'{len(s)} foretold to 1.5 km/s: seen less foretold {R(s.seen-s.foretold):.2f} km/s, against {R(s.seen-s.seen.median()):.2f} about no orbit at all; seen = {np.polyfit(s.foretold,s.seen,1)[0]:.2f} x foretold')
def comp(q):
    f=np.interp(q.g,[12.7,13.2,13.7,14.5],fl);s=np.hypot(f,q.foretold_error);L=lambda x,s:T.pdf(x/s,4)/s;w=np.hypot(f,.7*q.k1);return tuple(np.asarray(x) for x in(L(q.seen-q.foretold,s),L(q.seen,np.hypot(f,1)),np.exp(-.5*(q.seen/w)**2)/w/2.5066))
def fit(q):
    c=comp(q)
    def f(p): e=np.exp([0,*p]);e/=e.sum();return -np.log(sum(x*y for x,y in zip(e,c))).sum()
    r=min((minimize(f,x,method='Nelder-Mead') for x in([-2,-2],[-4,0],[0,-4])),key=lambda r:r.fun);e=np.exp([0,*r.x]);return e/e.sum()
def say(n,q):
    e=fit(q);b=np.std([fit(q.iloc[rg.integers(0,len(q),len(q))]) for _ in range(40)],0);print(f'  {n:26s}{len(q):4d}   right {e[0]:.2f} +- {b[0]:.2f}   still {e[1]:.2f} +- {b[1]:.2f}   other motion {e[2]:.2f} +- {b[2]:.2f}')
A,B,C=comp(u);print(f'\nshares, from the {len(u)} orbits that foretell to half their K (decisive ten to one: {(A>10*B).sum()} for the orbit, {(B>10*A).sum()} for a still star)');say('all',u)
for k in('SB1','AstroSpectroSB1'): say(k,u[u.solution_type==k])
for c,b in(('significance',[0,8,12,20,40,400]),('period',[10,60,200,500,1000,2000,10000])):
    for x,y in zip(b[:-1],b[1:]): say(f'{c} {x}-{y}',u[(u[c]>=x)&(u[c]<y)])
a['against']='';a.loc[u.index[B>10*A],'against']='still';a.loc[u.index[(C>20*A)&(B<=10*A)],'against']='moves otherwise';x=a[a.against!=''];print(f'\n{len(x)} orbits DESI speaks against:');print(x.round(2).drop(columns='visits').to_string());a.round(3).to_csv(H+'orbits.csv')
