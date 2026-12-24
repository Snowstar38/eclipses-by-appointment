"""Does any long-orbit addition's eclipse change length or depth between TESS epochs? Raw full-frame pixels, one method for every sector.
For each star with two or more whole reference eclipses under 16 h (times.csv) the 11x11 cube cutout around each is background-subtracted
and summed in 1, 3x3 and 5x5 pixels; 30-min bins, one trapezoid flat fraction per star, each eclipse its own centre, T14, depth and
linear baseline. Reduced chi2 of T14 (1.5% floor) and of the 3x3 depth (6% floor, for apertures that dilute differently) about
constants. `deficit` columns are the lost flux in e-/s, which dilution cannot change. Then R3761's two epochs against a tilt: the overlap of two discs
that gives each depth, over companion radii, and the T14 ratio it predicts. Writes tilt-check.csv.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/tilt_check.py > reviews/duet-findings/long-orbits/tilt-check-output.txt
Needs numpy, pandas, scipy, astropy. About 25 min (450 cutouts from MAST's bucket, cached in ~/.cache/long-orbits-pixels)."""
import sys,os,glob,numpy as np,pandas as pd
from multiprocessing import Pool
from scipy.optimize import least_squares,brentq
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.join(HERE,'..','..','..');CACHE=os.path.expanduser('~/.cache/long-orbits-pixels');os.makedirs(CACHE,exist_ok=True)
sys.path[:0]=[HERE,os.path.join(HERE,'..','timing')];_a,sys.argv=sys.argv,[sys.argv[0]]
import cube_retime as CR
from cube_retime import FW,X,TC,E
import retime as RT
sys.argv=_a
h=pd.read_csv(os.path.join(ROOT,'reviews','2026-12-23-long-appointments','host-stars.csv')).set_index('tic')
h['ruwe']=h.gaia_dr3.map(pd.read_csv(os.path.join(HERE,'gaia-dr3-rows.csv')).set_index('source_id').ruwe)
d=pd.read_csv(os.path.join(HERE,'times.csv'));d=d[(d.kind=='reference')&(d.whole==1)&(d.T_h<16)&(d.err_min<30)];d=d[d.groupby('tic').tic.transform('size')>1]
def pixels(r):
    tic,s,c,T,cyc=r;p=os.path.join(CACHE,f'tl_{tic}_{s}_{cyc}.npz')
    if os.path.exists(p): return (tic,s,cyc,'have')
    try:
        ra,de=h.ra_deg[tic],h.dec_deg[tic];loc=FW.locate(s,ra,de)
        if not loc: return (tic,s,cyc,'none')
        cam,ccd,col,row=loc[0];L=X.layout(s,cam,ccd);c0,r0=int(round(col))-X.H,int(round(row))-X.H;cube=X.cutout(L,r0,c0)
        LL=TC.layout(L['url']);tt=TC.times(L['url'],LL);t=(tt['TSTART']+tt['TSTOP'])/2;q=tt.get('DQUALITY',np.zeros(len(t)));w=FW.cube_meta(s,cam,ccd)['wcs'];t=t+(E.bary_delay(t,ra,de)-E.bary_delay(t,w['CRVAL1'],w['CRVAL2']))
        ok=(q==0)&np.isfinite(cube).all(axis=(0,1))&np.isfinite(t)&(np.abs(t-c)<max(.5,1.3*T/24));t=t[ok];cb=cube[:,:,ok];med=np.median(cb,2);fa=med<=np.percentile(med,33);cb=cb-np.median(cb[fa],0);ax,ay=int(round(col-c0)),int(round(row-r0))
        F=[cb[ay-w_:ay+w_+1,ax-w_:ax+w_+1].sum((0,1)) for w_ in(0,1,2)];np.savez(p,t=t,F=np.array(F),cam=cam,ccd=ccd,T=T,c=c);return (tic,s,cyc,'ok')
    except Exception as e: return (tic,s,cyc,repr(e)[:80])
def one(a):
    t,fs=a;ev=[]
    for p in fs:
        s,c_=os.path.basename(p)[:-4].split('_')[-2:];z=np.load(p);x=z['t'];F=z['F'];c=float(z['c']);T=float(z['T'])/24
        if len(x)<15: continue
        b=np.floor(x*48).astype(int);u=np.unique(b);n=np.array([(b==k).sum() for k in u]);u=u[n>=max(1,.5*np.median(n))]
        X=np.array([x[b==k].mean() for k in u]);Y=np.array([[np.median(f[b==k]) for k in u] for f in F])
        if ((X>c-T/2)&(X<c+T/2)).sum()<.8*T*48 or (X<c-T/2-.02).sum()<4 or (X>c+T/2+.02).sum()<4: continue
        ev.append((int(s),c,X,Y,int(z['cam']),T))
    if len(ev)<2: return []
    T0=ev[0][5];B=[np.median(e[3][1]) for e in ev]
    if min(B)<=0: return []
    sg=[max(1e-5,1.4826*np.median(np.abs(np.diff(e[3][1]/b)))/2**.5) for e,b in zip(ev,B)]
    res=lambda p:np.concatenate([RT.fit1(e[2],e[3][1]/b,1,np.exp(p[0]),1/(1+np.exp(-p[1])),e[1]+p[2+i],1)[1]/sg[i] for i,(e,b) in enumerate(zip(ev,B))])
    try:q=least_squares(res,np.r_[np.log(T0),0.,np.zeros(len(ev))],loss='soft_l1',x_scale=np.r_[.05,.5,np.full(len(ev),.02)],max_nfev=60)
    except Exception: return []
    fr=1/(1+np.exp(-q.x[1]));o=[]
    for i,(e,b) in enumerate(zip(ev,B)):
        y=e[3][1]/b;z=least_squares(lambda p:np.r_[RT.fit1(e[2],y,1,np.exp(p[0]),fr,e[1]+p[1],1)[1]/sg[i]],[q.x[0],q.x[2+i]],loss='soft_l1',x_scale=.02)
        C=np.linalg.inv(z.jac.T@z.jac)*max(1,z.fun.var());Tm=np.exp(z.x[0]);D=[]
        for w in range(3):
            p,r=RT.fit1(e[2],e[3][w],1,Tm,fr,e[1]+z.x[1],1);D.append((p[0],p[1],r.std()/max(1,(np.abs(e[2]-e[1])<Tm/2).sum())**.5*1.5))
        o.append(dict(review_id=h.review_id[t],tic=t,sector=e[0],cam=e[4],btjd=e[1]+z.x[1],T14_h=Tm*24,eT14_h=Tm*24*C[0,0]**.5,depth_ppt=D[1][0]/D[1][1]*1e3,edepth=D[1][2]/D[1][1]*1e3,deficit1=D[0][0],deficit9=D[1][0],deficit25=D[2][0],base1=D[0][1],base9=D[1][1],base25=D[2][1],flat=fr))
    return o
def ov(d,k): return 0. if d>=1+k else np.pi*k*k if d<=1-k else k*k*np.arccos((d*d+k*k-1)/(2*d*k))+np.arccos((d*d+1-k*k)/(2*d))-.5*np.sqrt((-d+k+1)*(d+k-1)*(d-k+1)*(d+1+k))
if __name__=='__main__':
    with Pool(16) as p: st=p.map(pixels,[(int(r.tic),int(r.sector),r.btjd,r.T_h,int(r.cycle)) for r in d.itertuples()],chunksize=1)
    G={}
    for p in sorted(glob.glob(os.path.join(CACHE,'tl_*.npz'))): G.setdefault(int(os.path.basename(p).split('_')[1]),[]).append(p)
    with Pool(4) as p: o=pd.DataFrame(sum(p.map(one,G.items()),[]))
    o.round(5).to_csv(os.path.join(HERE,'tilt-check.csv'),index=False);R=[]
    for t,g in o.groupby('tic'):
        e=np.hypot(g.eT14_h,.015*g.T14_h);w=1/e**2;m=(w*g.T14_h).sum()/w.sum();cT=(w*(g.T14_h-m)**2).sum()/(len(g)-1)
        ed=np.hypot(g.edepth,.06*g.depth_ppt);w=1/ed**2;m=(w*g.depth_ppt).sum()/w.sum();cD=(w*(g.depth_ppt-m)**2).sum()/(len(g)-1)
        R.append((g.review_id.iloc[0],t,len(g),h.period_days[t],h.ruwe[t],cT,cD,' '.join(f'{int(a)}:{b:.2f}({c:.2f})/{d:.1f}({f:.1f})' for a,b,c,d,f in zip(g.btjd,g.T14_h,g.eT14_h,g.depth_ppt,g.edepth))))
    print(len(R),'stars,',len(o),'eclipses; reduced chi2 of T14 and depth; then BTJD:T14(err)/depth(err)')
    print('T14 above 4:',sum(r[5]>4 for r in R),' depth above 4:',sum(r[6]>4 for r in R),' median',np.round(np.median([r[5] for r in R]),2),np.round(np.median([r[6] for r in R]),2))
    for r in sorted(R,key=lambda r:-max(r[5],r[6])): print(f'  {r[0]} TIC {r[1]} P {r[3]:.2f} RUWE {r[4]:.1f}  T14 {r[5]:.1f} depth {r[6]:.1f}  {r[7]}')
    g=o[o.review_id=='R3761'].sort_values('btjd');D=g.depth_ppt.values/1e3;print('\nR3761 lost flux e-/s in 1, 9, 25 pixels:',g[['deficit1','deficit9','deficit25']].round(1).values.tolist(),'baseline',g[['base1','base9','base25']].round(0).values.tolist())
    print(f'T14 ratio seen {g.T14_h.iloc[-1]/g.T14_h.iloc[0]:.3f} +- {np.hypot(g.eT14_h.iloc[-1],g.eT14_h.iloc[0])/g.T14_h.iloc[0]:.3f}')
    for k in np.arange(.21,.72,.1):
        b=[brentq(lambda x:ov(x,k)/np.pi-q,max(1e-6,1-k),1+k-1e-9) for q in(D[0],D[-1])];print(f'  companion radius {k:.2f} R1: impact parameter {b[0]:.3f} -> {b[1]:.3f} R1, T14 ratio predicted {np.sqrt(((1+k)**2-b[1]**2)/((1+k)**2-b[0]**2)):.3f}')
