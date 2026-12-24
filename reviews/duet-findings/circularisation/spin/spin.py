"""Are the hosts of the eclipsing companions tidally locked? Rotation periods from rotation.csv against the orbits, by orbital period, tidal strength
(M2/M1)^2 (R1/a)^6, companion mass and eccentricity. A sector counts when the Lomb-Scargle peak holds over 0.4 of the variance, the autocorrelation peak is over 0.3 and
the amplitude over 0.8 ppt; a star when two or more sectors agree to 12% and make up 60% of its good ones. A period near half the orbit's is doubled (two spot groups).
M1 from Gaia's temperature and radius (Enoch et al. 2010), M2 from the mass function.
Run from the repository root:  python3 reviews/duet-findings/circularisation/spin/spin.py > reviews/duet-findings/circularisation/spin/spin-output.txt   (writes spin.csv)"""
import os,sys,warnings,numpy as np,pandas as pd,scipy.optimize as so
from scipy.stats import spearmanr,fisher_exact
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','masses','companions'));warnings.filterwarnings('ignore');import relation as R
def stars(nmin=2,pw=.4,h=.3):
    z=pd.read_csv(os.path.join(H,'rotation.csv'));z=z[(z['pow']>pw)&(z.h_acf>h)&(z.amp>8e-4)];o=[]
    for r,k in z.groupby('row_id'):
        u=k.P_acf/k.P_ls;c=np.where(abs(u-1)<.15,k.P_ls,k.P_acf)
        m=np.median(c);g=abs(c/m-1)<.12
        if g.sum()<nmin or g.mean()<.6: continue
        o.append((r,np.median(c[g]),1.4826*np.median(abs(c[g]-np.median(c[g]))),int(g.sum()),k.amp.median()))
    q=pd.DataFrame(o,columns=['row_id','Prot','Prot_scatter','n_sectors','amp']).merge(R.d,on='row_id');q=q[(q.Prot_scatter/q.Prot<.06)&(q.Kf<.12)&(q.R1<3.2)].copy()
    q['x']=q.Prot/q.P;q['x']=np.where(q.x.between(.44,.56),2*q.x,q.x);X=np.log10(q.Teff)-4.1;M=np.ones(len(q))
    for _ in range(20): r=np.log10(M/q.R1**3);M=10**(.458+1.430*X+.329*X**2-.042*r+.067*r**2+.010*r**3)
    F=1.0361e-7*q.gaia_K1_kms**3*q.P*(1-q.e_use**2)**1.5/q.sini.fillna(1)**3;q['m1']=M;q['m2']=[so.brentq(lambda m:m**3/(a+m)**2-f,1e-5,90) for f,a in zip(F,M)];q['q']=q.m2/q.m1;q['a_R1']=4.2083*q.P**(2/3)*(q.m1+q.m2)**(1/3)/q.R1
    q['lP'],q['lq'],q['la']=np.log10(q.P),np.log10(q['q']),np.log10(q.a_R1);q['tide']=2*q.lq-6*q.la;q['slow']=(q.x>1.06)*1;return q
hut=lambda e:(1+7.5*e**2+45/8*e**4+5/16*e**6)/((1+3*e**2+3/8*e**4)*(1-e**2)**1.5)
def logit(w,C):
    A=np.column_stack([np.ones(len(w))]+[(w[c]-w[c].mean()) for c in C]);sd=A.std(0);sd[0]=1;y=w.slow.values;f=lambda i:so.minimize(lambda b:np.logaddexp(0,-(2*y[i]-1)*(A[i]/sd@b)).sum()+.02*(b[1:]**2).sum(),np.zeros(A.shape[1])).x/sd
    b=f(np.arange(len(w)));g=np.random.default_rng(1);B=np.array([f(g.integers(0,len(w),len(w))) for _ in range(200)]);print('  '+' + '.join(C)+f': ln L {-np.logaddexp(0,-(2*y-1)*(A@b)).sum():.1f}; '+', '.join(f'{c} {a:+.2f} +- {s:.2f}' for c,a,s in zip(C,b[1:],B.std(0)[1:])));return b,B
def main(l,q):
    w=q[(q.P<9)&q.x.between(.85,1.45)&(q.m2<1)];c=w[w.e_use<.05];print(f'{l}: {len(w)} hosts with P < 9 d, {w.slow.sum()} slow (rotation over 1.06 orbits)')
    print('  by orbital period: '+', '.join(f'{a}-{b} d {k.slow.sum()}/{len(k)}' for a,b in((1,2.5),(2.5,4),(4,5.5),(5.5,7),(7,9)) for k in[w[w.P.between(a,b)]]))
    e=w.tide.quantile([0,.2,.4,.6,.8,1]).values;print('  by log10 (M2/M1)^2 (R1/a)^6: '+', '.join(f'{a:.1f} to {b:.1f} {k.slow.sum()}/{len(k)}' for a,b in zip(e[:-1],e[1:]) for k in[w[(w.tide>=a)&(w.tide<=b)]]))
    k=w[w.P.between(2.5,7)];print('  at 2.5-7 d by M2/M1: '+', '.join(f'{a}-{b} {z.slow.sum()}/{len(z)}' for a,b in((0,.25),(.25,.4),(.4,.55),(.55,1)) for z in[k[k['q'].between(a,b)]]))
    lo,hi=k[k['q']<.4],k[k['q']>=.4];print(f'  the same split at M2/M1 0.4: {lo.slow.sum()}/{len(lo)} against {hi.slow.sum()}/{len(hi)}, Fisher p {fisher_exact([[lo.slow.sum(),len(lo)-lo.slow.sum()],[hi.slow.sum(),len(hi)-hi.slow.sum()]])[1]:.3f}')
    print(f'  locked hosts: median rotation/orbit {c[c.slow==0].x.median():.4f}, scatter {R.mad(c[c.slow==0].x):.4f}; slow ones {c[c.slow==1].x.median():.3f} (16-84% {c[c.slow==1].x.quantile(.16):.3f}-{c[c.slow==1].x.quantile(.84):.3f})');return w
if __name__=='__main__':
    q=stars();w=main('two sectors or more',q);print('logistic fits of slow against locked (per dex; Teff per 1,000 K)');w=w.assign(T=w.Teff/1e3)
    for C in(['lP'],['la'],['tide'],['lP','lq'],['la','lq'],['tide','T']): b,B=logit(w,C)
    b,B=logit(w,['la','lq']);print(f'  ratio of the a/R1 and M2/M1 coefficients {b[1]/b[2]:.1f} (68% {np.percentile(B[:,1]/B[:,2],16):.1f} to {np.percentile(B[:,1]/B[:,2],84):.1f}); tides ask for -3')
    main('three sectors or more, Lomb-Scargle over 0.5',stars(3,.5,.4))
    k=q[(q.gaia_eccentricity>4*q.e_err)&(q.e_err<.03)&(q.gaia_eccentricity>.07)&q.x.between(.55,1.45)&(q.P<13)].sort_values('gaia_eccentricity').copy();k['x_hut']=1/hut(k.gaia_eccentricity);k['x_over_hut']=k.x/k.x_hut
    print(f'eccentric hosts (e over 0.07 at 4 sigma): {len(k)}; rotation/orbit against e: Spearman {spearmanr(k.x,k.gaia_eccentricity)[0]:.2f}, p {spearmanr(k.x,k.gaia_eccentricity)[1]:.1e}; over Hut\'s pseudo-synchronous period: median {k.x_over_hut.median():.3f}, 16-84% {k.x_over_hut.quantile(.16):.3f}-{k.x_over_hut.quantile(.84):.3f}')
    print(k[['row_id','P','Prot','n_sectors','x','x_hut','x_over_hut','gaia_eccentricity','e_err','m2']].round(3).to_string(index=False))
    z=pd.read_csv(os.path.join(H,'rotation.csv'));z=z[(z['pow']>.4)&(z.h_acf>.3)&(z.amp>8e-4)];z['p']=np.where(abs(z.P_acf/z.P_ls-1)<.15,z.P_ls,z.P_acf);print('hosts under 9 d with six or more agreeing sectors: rotation over orbit by sector')
    for r in q[(q.n_sectors>=6)&(q.P<9)&(q.slow==1)&(q.x<1.45)].sort_values('x').itertuples():
        k=z[(z.row_id==r.row_id)&(abs(z.p/r.Prot-1)<.12)].sort_values('sector');x=k.p/k.P;h=len(x)//2;se=lambda v:1.2533*R.mad(v)/len(v)**.5
        print(f'  {r.row_id} P {r.P:.2f}: {len(x)} sectors, {k.sector.min()}-{k.sector.max()}, median {x.median():.3f}, scatter {R.mad(x):.3f}; first half {x[:h].median():.3f} +- {se(x[:h]):.3f}, second {x[h:].median():.3f} +- {se(x[h:]):.3f}')
    s=q[(q.gaia_eccentricity>.15)&(q.P<7)&abs(q.x-1).lt(.03)];print('Gaia e over 0.15 with a host locked to the orbit within 3%:');print(s[['row_id','P','x','gaia_eccentricity','e_err','m2']].round(3).to_string(index=False))
    q[['row_id','tic','P','Prot','Prot_scatter','n_sectors','amp','x','gaia_eccentricity','e_err','Teff','R1','m1','m2','a_R1','tide']].round(5).to_csv(os.path.join(H,'spin.csv'),index=False,lineterminator='\n')
