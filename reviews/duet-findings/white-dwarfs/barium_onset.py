"""How heavy must a white dwarf be to have fed its neighbour barium?  DESI's barium and strontium (spectra/barium_dwarfs.py's measure) against the partner's weight on Gaia DR4's orbit (barium-orbits.csv.gz, 13,366 dwarfs), the infrared light of the same stars, the metals of the lighter ridge and the hot white dwarfs of spectra/hot-white-dwarfs.csv.
python3 reviews/duet-findings/white-dwarfs/barium_onset.py > reviews/duet-findings/white-dwarfs/barium-onset-output.txt   (30 s; writes barium-onset.png)"""
import os,warnings;warnings.filterwarnings('ignore');import numpy as np,pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm,spearmanr,fisher_exact
from scipy.special import expit
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';G=H+'../spectra/'
D=pd.read_csv(H+'barium-orbits.csv.gz').merge(pd.read_csv(G+'barium-infrared.csv')[['source_id','xK','xW1']].drop_duplicates('source_id'),on='source_id',how='left')
Q=D[(D.eccentricity<.12)&D.feh.between(-1,.3)&D.period.between(60,2800)&(D.snr>12)&D.m2_dark.between(.3,.75)]
def rappaport(P): M=np.linspace(.2,.8,6001);return np.interp(P,1.3e5*M**6.25/(1+4*M**4)**1.5,M)
SH={'one share at every weight':([.5,.5],[-2,-1],lambda p,x,f:expit(p[0]+p[1]*f)),'a smooth rise with weight':([.5,.5,3],[-2,-1,5],lambda p,x,f:expit(p[0]+p[1]*f+p[2]*(x-.6))),'an onset':([.4,.7,.02,.01,1],[-.7,-1,.6,.02,-5],lambda p,x,f:expit(p[4])+expit(p[0]+p[1]*f)*norm.cdf((x-p[2])/max(abs(p[3]),1e-3)))}
def fit(a):
    n,x,y,f,seed=a;d,z,fn=SH[n]
    if seed: k=np.random.default_rng(seed).integers(0,len(x),len(x));x,y,f=x[k],y[k],f[k]
    L=lambda p:-(lambda q:np.where(y,np.log(q),np.log(1-q)).sum())(np.clip(fn(p,x,f),1e-6,1-1e-6))
    for s in(1,.3): r=minimize(L,z,method='Nelder-Mead',options=dict(maxiter=3000,initial_simplex=np.array(z)+np.vstack([np.zeros(len(z)),np.diag(d)*s])));z=list(r.x)
    return r.fun,z
if __name__=='__main__':
    print(len(D),'dwarfs with a DESI spectrum and a DR4 orbit on the sky;',len(Q),'on round orbits (e < 0.12), 60-2,800 d, [Fe/H] -1 to 0.3, orbit good to 8%, partner 0.30-0.75 Msun')
    B=[.3,.38,.44,.48,.52,.55,.57,.59,.61,.63,.65,.68,.72,.8,1.,1.3]
    for n,a,b in(('e under 0.12',0,.12),('e 0.12-0.3',.12,.3),('e over 0.3',.3,1)):
        q=D[D.eccentricity.between(a,b)&D.period.between(100,2500)&(D.snr>10)];print(f'{n}: partner, stars, share with barium over 4 widths, median barium and strontium in widths, G-W1 over the forecast (mag; + = a cool star shines)')
        for lo,hi in zip(B[:-1],B[1:]):
            z=q[q.m2_dark.between(lo,hi)]
            if len(z)>5: w=z.xW1.dropna();print(f'   {lo:.2f}-{hi:.2f} {len(z):5d}  {100*(z.ba>4).mean():5.1f}% ({(z.ba>4).sum()})  {z.ba.median():5.2f} {z.sr.median():5.2f}  '+(f'{w.median():+.3f} +- {1.25*w.std()/len(w)**.5:.3f} ({len(w)})' if len(w)>7 else ''))
    x=Q.m2_dark.values;f=Q.feh.values+.35;y=(Q.ba>4).values;k=Q.m2_tracks.notna().values;s=(Q.snr>30).values
    J=[(n,x,y,f,0) for n in SH]+[('an onset',x,(Q.sr>3).values,f,0),('an onset',Q.m2_tracks.values[k],y[k],f[k],0),('an onset',x[s],y[s],f[s],0)]+[('an onset',x,y,f,i) for i in range(1,61)]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(fit,J,chunksize=2))
    for n,(l,z) in zip(SH,R): print(f'{n:28s} -lnL {l:.1f}')
    e=np.std([z for _,z in R[6:]],0);z=R[2][1];print(f'onset at {z[2]:.3f} +- {e[2]:.3f} Msun, width {abs(z[3]):.3f} +- {e[3]:.3f} (one orbit errs by {1.35*np.median(Q.m2_dark[Q.m2_dark.between(.55,.65)]*np.hypot(1/Q.snr,Q.parallax_error/Q.parallax)[Q.m2_dark.between(.55,.65)]):.3f}); share above it at [Fe/H] -0.35 {expit(z[0]):.2f}, at -0.7 {expit(z[0]-.35*z[1]):.2f}, at 0 {expit(z[0]+.35*z[1]):.2f}')
    for n,(l,z) in zip(('strontium over 3 widths','weights from the tracks','orbits good to 3%'),R[3:6]): print(f'   {n}: onset {z[2]:.3f}, width {abs(z[3]):.3f}')
    for a,b in((60,300),(300,700),(700,1100),(1100,1500),(1500,2800)): p=Q[Q.period.between(a,b)];u,v=(p[p.m2_dark.between(*c)] for c in((.61,.7),(.3,.57)));print(f'   {a}-{b} d: barium in {(u.ba>4).sum()} of {len(u)} with partners of 0.61-0.70, {(v.ba>4).sum()} of {len(v)} under 0.57')
    r=D[(D.eccentricity<.1)&D.period.between(400,900)&(D.snr>12)]
    for c in('m2_dark','m2_tracks'):
        q=r[r[c].between(.36,.51)];d=q[c]-rappaport(q.period);A=np.c_[np.ones(len(q)),q.feh+.4];b=np.linalg.lstsq(A,d,rcond=None)[0];s=np.sqrt(np.linalg.inv(A.T@A)[1,1]*(d-A@b).var());print(f'lighter ridge, {c}: {len(q)} stars, weight at a given period changes by {b[1]:+.3f} +- {s:.3f} Msun a dex of metals (rank {spearmanr(d,q.feh)[0]:.2f}, p {spearmanr(d,q.feh)[1]:.1g}); by [Fe/H]',', '.join('%g to %g: %+.3f (%d)'%(lo,hi,d[q.feh.between(lo,hi)].median(),q.feh.between(lo,hi).sum()) for lo,hi in((-1.5,-.7),(-.7,-.5),(-.5,-.35),(-.35,-.2),(-.2,.5))))
    h=pd.read_csv(G+'hot-white-dwarfs.csv');g=pd.read_csv(G+'barium-galex.csv.gz');g=g[(g.fov_radius<.58)&(g.sep<6)&(g['set']=='wobbling')];q=D[D.source_id.isin(g.source_id)&(D.teff<6400)&(D.snr>12)&D.period.between(60,2800)];q=q.assign(hot=q.source_id.isin(h.source_id))
    print(f'hot white dwarfs (over 15,000 K) among {len(q)} wobbling stars that GALEX saw, by eccentricity and partner');[print(f'   e {a}-{b}: '+', '.join(f'{lo}-{hi}: {q[q.eccentricity.between(a,b)&q.m2_dark.between(lo,hi)].hot.sum()} of {(q.eccentricity.between(a,b)&q.m2_dark.between(lo,hi)).sum()}' for lo,hi in((0,.35),(.35,.5),(.5,.59),(.59,.75),(.75,2)))) for a,b in((0,.1),(.1,.25),(.25,.9))]
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False});F,a=plt.subplots(figsize=(8,5));q=Q[Q.feh.between(-1,.3)];rng=np.random.default_rng(0)
    a.scatter(q.m2_dark[q.ba<=4],q.ba[q.ba<=4].clip(-3,14),s=9,color='#94a3b8',lw=0);a.scatter(q.m2_dark[q.ba>4],q.ba[q.ba>4].clip(-3,14),s=22,color='#15803d',lw=0);a.axvline(R[2][1][2],color='#15803d',ls='--',lw=1.3);a.text(.31,12.6,f'{(q.m2_dark<.57).sum()} stars with a partner under 0.57: {((q.m2_dark<.57)&(q.ba>4)).sum()} rich in barium',color='#475569');a.text(.31,11.6,f'{q.m2_dark.between(.61,.7).sum()} with one of 0.61 to 0.70: {(q.m2_dark.between(.61,.7)&(q.ba>4)).sum()}',color='#15803d');a.set_xlabel('Weight of the unseen partner (Suns)');a.set_ylabel('Barium in the visible star (widths of the ordinary scatter)');plt.tight_layout();plt.savefig(H+'barium-onset.png',dpi=110)
