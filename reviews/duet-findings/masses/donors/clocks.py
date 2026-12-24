"""Eclipse clocks of the lobe-filling pairs, sector by sector: the row's own Roche model (fits/<row>.txt) slid in time over the stacked primary eclipse of each QLP sector (every sector 1-98 but 14, 15, 80, 83, 85,
whose clocks are off; phases within 1.6 half-widths, a free line under each eclipse), and a line through the sector shifts. A parabola and its period change are given where four or more sectors exist.
Run from the repository root:  python3 reviews/duet-findings/masses/donors/clocks.py > reviews/duet-findings/masses/donors/clocks-output.txt   (network, under 1 min; writes clocks.csv)"""
import os,sys,json,numpy as np,pandas as pd
sys.argv=sys.argv[:1];import roche as M
from astropy.io import fits
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from tess_stars2px import tess_stars2px_function_entry as S2P
D=pd.read_csv(os.path.join(M.H,'donors.csv'));I=list(D[D.cls=='lobe-filling'].row_id)+['R3318','R3462','R1225','R2409']
def secs(r): _,_,_,s,*_=S2P(0,float(M.CAT.ra_deg[r]),float(M.CAT.dec_deg[r]));return [int(q) for q in s if q<=98 and q not in(14,15,80,83,85)]
def job(a):
    r,S=a;x=M.W.loc[r];P,T0=x.P,x['T0'];m=np.loadtxt(os.path.join(M.H,'fits',r+'.txt'));ph0,y0=m[:,0],m[:,3];w=float(pd.to_numeric(M.CAT.primary_duration_h[r],errors='coerce'))/48/P;w=max(w if w==w else .04,.025);O=[]
    for s in S:
        p=M.qlp.get(int(x.tic),s)
        try: d=fits.open(p)[1].data
        except Exception: continue
        q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[ok],f[ok];n=np.round((t-T0)/P);ph=(t-T0)/P-n;k=np.abs(ph)<1.6*w;t,f,n,ph=t[k],f[k]/np.median(f),n[k],ph[k];X=[];Y=[]
        E=[(n==c) for c in np.unique(n)];E=[e for e in E if e.sum()>8 and ph[e].min()<-1.2*w and ph[e].max()>1.2*w and np.diff(ph[e]).max()<.3*w]
        if len(E)<2: continue
        g=np.arange(-.03,.0301,.0006)*min(1,3/P)
        c=np.array([[(lambda A,y:((y-A@np.linalg.lstsq(A,y,rcond=None)[0])**2).sum())(np.column_stack([z,z*ph[e]]),f[e]) for e in E for z in [np.interp(ph[e]-h,ph0,y0,period=1)]] for h in g]);T=c.sum(1);j=int(T.argmin())
        if not 0<j<len(g)-1: continue
        cf=np.polyfit(g[j-1:j+2],T[j-1:j+2],2);h=-cf[1]/2/cf[0]
        G=np.random.default_rng(1);B=[]
        for _ in range(100): b=G.integers(0,len(E),len(E));u=c[:,b].sum(1);i=int(u.argmin());B.append(g[i])
        O.append(dict(row_id=r,sector=s,n_ecl=len(E),btjd=float(np.median(t)),shift_min=h*P*1440,err_min=max(float(np.std(B))*P*1440,.15)))
    return O
if __name__=='__main__':
    with ThreadPoolExecutor(8) as p: S=list(p.map(secs,I))
    with ThreadPoolExecutor(60) as p: list(p.map(lambda a:M.qlp.get(*a),[(int(M.W.tic[r]),s) for r,q in zip(I,S) for s in q]))
    with Pool(4) as p: z=pd.DataFrame([o for L in p.map(job,list(zip(I,S)),chunksize=1) for o in L])
    z.round(3).to_csv(os.path.join(M.H,'clocks.csv'),index=False,lineterminator='\n')
    for r in I:
        q=z[z.row_id==r];P=M.W.P[r]
        if len(q)<3: print(f'{r}: {len(q)} sectors');continue
        t=(q.btjd.values-q.btjd.mean())/365.25;e=np.hypot(q.err_min,.5).values;y=q.shift_min.values;F=lambda k:(lambda A:(lambda c:(float((((y-A@c)/e)**2).sum()),c,np.linalg.inv((A/e[:,None]).T@(A/e[:,None]))))(np.linalg.lstsq(A/e[:,None],y/e,rcond=None)[0]))(np.vander(t,k))
        a,c1,_=F(2);s=f'{r}: {len(q)} sectors over {np.ptp(t):.1f} yr, line chi2 {a:.1f}/{len(q)-2}'
        if len(q)>=4: b,c,v=F(3);k=2*c[0]/1440*P/365.25*86400;s+=f'; parabola {b:.1f}, dP/dt {k:+.3f} +- {k/c[0]*v[0,0]**.5 if c[0] else 0:.3f} s/yr'
        print(s+' | '+' '.join(f's{int(u.sector)} {w-np.polyval(c1,x_):+.1f}+-{g:.1f}' for u,w,x_,g in zip(q.itertuples(),y,t,e)))
