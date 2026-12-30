"""Gaia's K1 over the K1 that the eclipses, brightness and tracks ask for, against the companion's share of the light, beside what blended lines should do (blend.py, nothing tuned).
Run from the repository root after fit.py:  python3 reviews/duet-findings/masses/blended-lines/compare.py  ->  compare.csv, output.txt, blended-lines.png (2 min on 4 cores)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import blend as B
from scipy.optimize import minimize
from multiprocessing import Pool
q=pd.read_csv(H+'sample.csv').set_index('row_id');f=pd.read_csv(H+'fits.csv').set_index('row_id');f['orbit']=q.orbit;L=[]
def say(s): print(s,flush=True);L.append(s)
def one(r): x=f.loc[r];k,e,_,_=B.orbit(x.K_true,x.K_other,x.share_rvs,min(x.e,.9),np.radians(x.omega_bright),cool=float(np.clip((5800-min(x.T1,x.T2))/1500,0,1)));return k,e
if __name__=='__main__':
    say(f'{len(q)} rows asked, {len(f)} fitted; Gaia\'s dates say which star is the bright one for {(f.side>0).sum()}, fit neither eclipse for {(f.side<0).sum()}')
    f['y']=f.K_gaia/f.K_true;f['ey']=np.hypot(f.eK/f.K_true,.02);f['S']=f.K_true+f.K_other;ok=(f.chi<6)&(f.eK/f.K_true<.08)&(f.alt<.08)&(f.side>=0)&(f.share_G<.48);d=f[ok&~f.orbit.str.contains('SB2')].copy();two=f[f.orbit.str.contains('SB2')]
    with Pool(4) as P: R=np.array(P.map(one,list(d.index),chunksize=2))
    d['y_model'],d['e_model']=R.T;d.round(4).to_csv(H+'compare.csv',lineterminator='\n');say(f'{len(d)} single-lined pairs with a K1 foretold to 8% or better (fits held at two equal stars by Gaia\'s dates left out)')
    rg=np.random.default_rng(0);BINS=((0,.05),(.05,.1),(.1,.15),(.15,.2),(.2,.3),(.3,.51));M=[]
    say('companion\'s share of the light at 860 nm: Gaia K1 / foretold (median, error); blended lines foretell; Gaia e - eclipse e; blended lines foretell')
    for a,b in BINS:
        k=d[(d.share_rvs>=a)&(d.share_rvs<b)];m=np.median(rg.choice(k.y.values,(2000,len(k))),1).std();M.append((k.share_rvs.median(),k.y.median(),m));say(f'  {a:.2f}-{min(b,.5):.2f}: {len(k):3d} pairs  {k.y.median():.3f} +- {m:.3f};  {k.y_model.median():.3f};  {(k.e_gaia-k.e).median():+.3f};  {(k.e_model-k.e).median():+.3f}')
    y,e,b=d.y.values,d.ey.values,d.share_rvs.values
    def fit(F,p0):
        def nll(p): s=np.hypot(e,np.exp(p[-1]));t=(y-F(p))/s;return np.sum(2.5*np.log(1+t*t/4)+np.log(s))
        return minimize(nll,p0,method='Nelder-Mead',options=dict(maxiter=6000))
    z0=fit(lambda p:p[0]+0*b,[1,-3]);z1=fit(lambda p:p[0]-p[1]*b,[1,.5,-3]);z2=fit(lambda p:p[0]-1+d.y_model.values,[1,-3]);S=[]
    for _ in range(300): i=rg.integers(0,len(y),len(y));y,e,b=d.y.values[i],d.ey.values[i],d.share_rvs.values[i];S.append(fit(lambda p:p[0]-p[1]*b,z1.x).x[:2])
    s=np.std(S,0);say(f'Gaia/foretold = {z1.x[0]:.3f}(+-{s[0]:.3f}) - {z1.x[1]:.2f}(+-{s[1]:.2f}) x share, scatter {np.exp(z1.x[2]):.3f}; better than no slope by {2*(z0.fun-z1.fun):.0f} in -2 ln L; the blended lines with nothing tuned better by {2*(z0.fun-z2.fun):.0f}')
    from scipy.stats import spearmanr;say('rank correlation with the share: %.2f, p %.0e'%spearmanr(d.share_rvs,d.y))
    say('double-lined orbits (each star\'s own line) through the same fit:');say(two[['P','side','chi','share_rvs','K_true','eK','K_gaia','y','alt']].round(3).to_string())
    if os.path.exists(H+'held.csv'):
        h=pd.read_csv(H+'held.csv').set_index('row_id');k=d[(d.share_rvs>.2)].join(h[['cost','K_true']],rsuffix='_held');k['worse']=2*(k.cost_held-k.cost)/k.chi.clip(lower=1);say(f'share over 0.2, the fit held at Gaia\'s K1: worse by over 9 in chi2 for {(k.worse>9).sum()} of {len(k)}, by over 25 for {(k.worse>25).sum()}');say(k[['P','S','share_rvs','K_true','eK','K_gaia','y','y_model','e','e_gaia','e_model','M1','M2','worse']].sort_values('share_rvs').round(3).to_string())
    # Gaia's sky orbit, which owes nothing to velocities
    A=[]
    for p,i in(('dr4-nss-rows.csv','rid'),('stacked/dr4-nss-rows.csv','row_id')): a=pd.read_csv(H+'../../long-orbits/'+p,low_memory=False);a=a[a.solution_type=='AstroSpectroSB1'];A.append(a.set_index(i)[['semi_major_axis','semi_major_axis_error','parallax','inclination']])
    a=pd.concat(A);a=a[~a.index.duplicated()];k=d.join(a,how='inner');T=((k.M1+k.M2)*(k.P/365.25)**2)**(1/3);fr=k.K_true/(k.K_true+k.K_other);k['photocentre']=k.semi_major_axis/k.parallax;k['foretold']=T*(fr-k.share_G);k['ratio']=k.photocentre/k.foretold;k['star_orbit_gaia']=k.K_gaia/k.K_true
    say('orbit of the light on the sky (DR4) over the size that the fitted weights and shares foretell, and the same for Gaia\'s velocity orbit:')
    for u,v in((0,.15),(.15,.51)): m=k[(k.share_rvs>=u)&(k.share_rvs<v)&(k.foretold>0)];say(f'  share {u}-{min(v,.5)}: {len(m)} pairs, sky {m.ratio.median():.2f}, velocities {m.y.median():.2f}: '+', '.join(f'{r} {x.ratio:.2f}+-{np.hypot(x.semi_major_axis_error/x.semi_major_axis,1.5*T[r]*x.e_share/x.foretold):.2f}/{x.y:.2f}' for r,x in m.iterrows()))
    open(H+'output.txt','w').write('\n'.join(L)+'\n')
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    I,G='#2b2b2b','#8a8a8a';plt.rcParams.update({'text.color':I,'axes.labelcolor':I,'xtick.color':G,'ytick.color':G,'axes.edgecolor':'#cccccc','font.size':11});fig,ax=plt.subplots(figsize=(10.5,6.2))
    ax.axhline(1,color='#cccccc',lw=1);ax.errorbar(100*d.share_rvs,d.y,d.ey,fmt='o',ms=6,color='#2a78d6',alpha=.45,elinewidth=.7,mec='white',mew=.8,label=f'{len(d)} eclipsing pairs')
    M=np.array(M);ax.errorbar(100*M[:,0],M[:,1],M[:,2],fmt='s',ms=9,color='#1d4f91',mec='white',mew=1.2,elinewidth=2,zorder=5,label='medians')
    x=np.linspace(0,.47,16);c=[B.orbit(100/2.15,115/2.15,v)[0] for v in x];ax.plot(100*x,c,color='#eb6834',lw=2,label='blended lines at Gaia\'s resolution, nothing tuned\n(lines up to 100 km/s apart)');ax.set_ylim(.5,1.35);ax.set_xlim(-1,52);ax.set_xlabel('companion\'s share of the light (%)');ax.set_ylabel('Gaia\'s velocity swing / the true one');ax.set_title('The brighter the companion, the more Gaia\'s one-line velocities fall short',loc='left',fontsize=13);ax.legend(frameon=False,loc='upper right');ax.spines[['top','right']].set_visible(False);plt.tight_layout();plt.savefig(H+'blended-lines.png',dpi=110)
