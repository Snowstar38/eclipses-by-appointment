"""Doppler beaming and the tide across the catalogue: does the light of the eclipsed stars rise and fall with the velocity Gaia measured?
Input harmonics.csv (light outside eclipse, sine and cosine terms per row and sector) and masses/companions (K1, M2/M1, a/R1, companion light). Rows with Gaia e under 0.1, without
the lobe-filling pairs of masses/donors. A star coming toward us is brighter by B v/c, B = x e^x/(e^x - 1) for a blackbody at 0.7865 um; with the primary eclipse at phase 0 that is + B K1/c on the sine.
The companion's own beaming (opposite, K2 = K1/q) and light are taken off with its measured second eclipse, or the light-to-q relation of those. The tide is - 1.12 q (R1/a)^3 on the cosine of twice the phase.
Each row: median over sectors. One factor (observed over predicted) per group by maximum likelihood, Student t with 3 degrees of freedom, widths g rms / n^h plus a floor, fitted with it.
Nulls: the sine of twice the phase, and the same fit on periods 0.83 and 1.21 times the orbit's. cont: the TIC's contamination ratio (neighbours' light over the star's) as the house's and these files record it; r is its correction, 1/(1 + cont).
Run from the repository root:  python3 reviews/duet-findings/masses/beaming/beaming.py > reviews/duet-findings/masses/beaming/beaming-output.txt   (1 min)"""
import os,json,glob,numpy as np,pandas as pd
from multiprocessing import Pool
from scipy.optimize import minimize
from scipy.stats import spearmanr,wilcoxon
H=os.path.dirname(os.path.abspath(__file__));C=os.path.join(H,'..','companions');RT=os.path.join(H,'..','..','..')
DON=['A87','R003','R1002','R1862','R3050','R3073','R3077','R3108','R3211','R3282','R3318','R3350','R3362','R3417','R3422','R3440','R3462','R3310','R3415','R3315','R3410']
h=pd.read_csv(os.path.join(H,'harmonics.csv'));d=pd.read_csv(os.path.join(C,'companions.csv')).merge(pd.read_csv(os.path.join(C,'sample.csv')),on=['row_id','tic']);g=h.groupby('row_id')
a=g[['s1','c1','s2','c2','s1a','s1b','rms']].median();a['n']=g.size();d=d.merge(a,on='row_id');mad=lambda x:1.4826*np.median(np.abs(x-np.median(x)))
d=d[(d.gaia_eccentricity<.1)&~d.row_id.isin(DON)&(d.aR>2.5)].copy();d['q']=d.M2/d.M1;xb=lambda T:(1.4388e4/(.7865*T))/(1-np.exp(-1.4388e4/(.7865*T)));V=d.gaia_K1_kms/299792.458*1e6
m=d.sec_depth.notna()&(d.sec_depth>0);L=np.log10(d.sec_depth.where(m)/(1-d.sec_depth.where(m)));c=np.polyfit(np.log10(d.q[m]),L[m],1);d['l2']=np.where(m,10**L,10**np.polyval(c,np.log10(d.q)))
T2=np.interp(d.M2,[.1,.2,.3,.4,.5,.6,.7,.8],[2900,3250,3400,3500,3700,4000,4400,4900]);d['x0']=xb(d.Teff)*V;d['x']=V*(xb(d.Teff)-d.l2*xb(T2)/d.q)/(1+d.l2);d['tide']=1.12*d.q*d.aR**-3./(1+d.l2)*1e6;d['mc2']=-d.c2
F=[os.path.join(H,'..','..',x) for x in('host-table/depth-dilution.csv','host-table/qlp-deblending.csv','gaia-geometry/additions-companion-fits.csv','gaia-geometry/depth-dilution-physics.csv','gaia-geometry/companion-fits.csv')]+[os.path.join(RT,x) for x in('2026-12-20-orbit-recheck/queue.csv','2026-12-20-next-400/queue.csv','2026-11-24-fable-paired-review/fable-inputs/candidates-ffi.csv','2026-11-24-fable-paired-review/fable-inputs/candidates.csv','2026-12-19-dr4-fold-review/host-stars.csv')]
t=pd.concat([pd.read_csv(f,low_memory=False).rename(columns={'tic_contratio':'contratio'})[['tic','contratio']] for f in F]).dropna();d['cont']=d.tic.map(t.drop_duplicates('tic').set_index('tic').contratio)
def nll(p,y,x,r,n): s=np.sqrt(p[1]**2+(p[2]*r)**2/n**np.clip(abs(p[3]),0,1.))+1;z=(y-p[0]*x)/s;return (np.log(s)+2*np.log1p(z*z/3)).sum()
def ml(k):
    y,x,r,n=[np.asarray(v,float) for v in k];b=min((minimize(nll,[.8,60,g,.5],args=(y,x,r,n),method='Nelder-Mead',options=dict(maxiter=3000,xatol=1e-4,fatol=1e-4)) for g in(.15,.5)),key=lambda z:z.fun)
    G=np.random.default_rng(1);B=[]
    for _ in range(60): i=G.integers(0,len(y),len(y));B.append(minimize(nll,b.x,args=(y[i],x[i],r[i],n[i]),method='Nelder-Mead',options=dict(maxiter=500,xatol=1e-3,fatol=1e-2)).x[0])
    return b.x[0],np.std(B)
if __name__=='__main__':
    print(f'{len(d)} rows with e under 0.1 and P 1.3-12 d; predicted beaming {d.x0.median():.0f} ppm (median; {d.x.median():.0f} after the companion\'s light); measured sine term median {d.s1.median():.0f} ppm, {100*(d.s1>0).mean():.0f}% positive (Wilcoxon p {wilcoxon(d.s1)[1]:.0e})')
    print(f'nulls: sine of twice the phase {d.s2.median():+.0f} ppm (p {wilcoxon(d.s2)[1]:.2f}); sine at 0.83 P {d.s1a.median():+.0f} (p {wilcoxon(d.s1a)[1]:.2f}), at 1.21 P {d.s1b.median():+.0f} (p {wilcoxon(d.s1b)[1]:.2f})')
    G=[('all',d),('host over 6,000 K',d[d.Teff>=6000]),('host under 6,000 K',d[d.Teff<6000]),('T under 10.5',d[d.Tmag<10.5]),('T 10.5-11.5',d[d.Tmag.between(10.5,11.5)]),('T over 11.5',d[d.Tmag>11.5]),('P under 5 d',d[d.P<5]),('P 5-12 d',d[d.P>=5]),
       ('M2/M1 under 0.4',d[d.q<.4]),('M2/M1 over 0.4',d[d.q>=.4]),('neighbour light under 3%',d[d.cont<.03]),('neighbour light 3-15%',d[d.cont.between(.03,.15)]),('neighbour light over 15%',d[d.cont>.15]),('over 6,000 K, neighbour light under 10%',d[(d.Teff>=6000)&(d.cont<.1)])]
    J=[k for _,q in G for k in((q.s1,q.x,q.rms,q.n),(q.mc2,q.tide,q.rms,q.n),(q.s2,q.x,q.rms,q.n))]
    with Pool(4) as p: R=p.map(ml,[tuple(np.asarray(v,float) for v in k) for k in J],chunksize=1)
    print('group: rows | beaming over prediction | tide over prediction | null (sine of twice the phase over the beaming prediction)')
    for i,(n,q) in enumerate(G): b,e,z=R[3*i:3*i+3];print(f'  {n}: {len(q)} | {b[0]:.2f} +- {b[1]:.2f} | {e[0]:.2f} +- {e[1]:.2f} | {z[0]:+.2f} +- {z[1]:.2f}')
    print('sine term by predicted size (after companion light): '+'; '.join(f'{lo}-{hi} ppm: median {q.s1.median():.0f} +- {1.25*mad(q.s1)/len(q)**.5:.0f} for {q.x.median():.0f} ({len(q)})' for lo,hi in((0,250),(250,350),(350,450),(450,550),(550,1000)) for q in [d[d.x.between(lo,hi)]]))
    d[['row_id','P','Teff','Tmag','gaia_K1_kms','q','aR','l2','n','rms','x','s1','s2','tide','mc2','c1','cont']].round(4).to_csv(os.path.join(H,'beaming.csv'),index=False,lineterminator='\n')
