"""R1692's solutions, fitted to TESS alone, against the ZTF DR23 points that fell inside the pair's eclipses (2018-2024); none of them is in the fit.
Run: python3 reviews/duet-findings/triples/r1692_ztf.py > reviews/duet-findings/triples/r1692-ztf-output.txt   (writes r1692-ztf.csv the first time)"""
import os,sys,json,numpy as np
import switch_photodyn as S
A=S.A;f=os.path.join(S.H,'r1692-ztf.csv')
if not os.path.exists(f):
    sys.path.insert(0,os.path.join(S.H,'..','ztf'));import ztf_lc;O=[]
    for q in ztf_lc.lightcurves(70.685208,20.504194):
        for t,m,e in zip(q['t'],q['mag'],q['err']): O.append((q['objectid']%10**9,'gr'.index(q['filter']),t+69.2/86400,m,e))
    np.savetxt(f,sorted(O,key=lambda o:o[2]),fmt=['%d','%d','%.5f','%.4f','%.4f'],delimiter=',',header='object,band_0g_1r,btjd,mag,err',comments='')
D=np.loadtxt(f,delimiter=',',skiprows=1);D=D[np.argsort(D[:,2])];S.setup('R1692');Z=[(q['chi2'],np.array(q['x'])) for q in json.load(open(os.path.join(S.H,'r1692-solutions-tess.json')))]
t=D[:,2];S.BACK=A.T0R-t.min()+30;S.FWD=max(S.FWD,t.max()-A.T0R+30)
F=np.array([S.flux(x,t) for _,x in Z]);out=(F>.9995).all(0);y=np.zeros(len(t));sg=np.zeros(len(t))
for o in np.unique(D[:,0]):
    k=D[:,0]==o;m=np.array([np.median(D[k&out&(np.abs(t-u)<200),3]) if (k&out&(np.abs(t-u)<200)).sum()>4 else np.median(D[k&out,3]) for u in t[k]]);y[k]=10**(-.4*(D[k,3]-m));sg[k]=1.4826*np.median(np.abs(y[k&out]-1))
print('%d points, scatter outside eclipse g %.3f r %.3f'%(len(t),np.median(sg[D[:,1]==0]),np.median(sg[D[:,1]==1])))
far=out&(np.abs(y-1)>5*sg);print('points 5 sigma low or high outside every solution\'s eclipses: %d'%far.sum(),['%.2f %s %.2f'%(a,'gr'[int(b)],c) for a,b,c in zip(t[far],D[far,1],y[far])])
print('in eclipse in some solution (BTJD, band, flux seen, flux foretold by each):')
for i in np.where(~out)[0]: print('  %.4f %s %s  %.3f +- %.3f   %s'%(t[i],S.iso(t[i]),'gr'[int(D[i,1])],y[i],sg[i],' '.join('%.3f'%v for v in F[:,i])))
k=~out;e=np.hypot(sg,.02)
print('chi2 of these %d points: no eclipse %.1f; %s'%(k.sum(),(((y-1)/e)[k]**2).sum(),'; '.join('solution %d (tilt %.0f) %.1f'%(j+1,S.tilt(x),(((y-F[j])/e)[k]**2).sum()) for j,(_,x) in enumerate(Z))))
# what a pair with no third star makes of the same TESS light, and then of these points
from scipy.optimize import least_squares
S.GAIA=False;S.use('R1692');S.TE,S.DE=.001,.03;x=Z[0][1].copy();lo,hi=S.LO.copy(),S.HI.copy();lo[11],hi[11]=.05,.0501;lo[5],hi[5]=1890,1900;lo[7]=lo[8]=-1e-3;hi[7]=hi[8]=1e-3;x[11],x[5],x[7],x[8]=.05005,1895,0,0
q=least_squares(S.resid,np.clip(x,lo+1e-7,hi-1e-7),bounds=(lo,hi),x_scale=S.XS,max_nfev=40);f=S.flux(q.x,t);print('pair alone: chi2 of the TESS light %.0f for %d points; of the ZTF points in eclipse %.0f'%(2*q.cost,len(S.T),(((y-f)/e)[k|(f<.9995)]**2).sum()))
if len(sys.argv)>1 and sys.argv[1]=='refit':
    """The TESS light, Gaia DR4's orbit and the ZTF points together: r1692-solutions.json."""
    from multiprocessing import Pool
    S.GAIA=True;w=(np.abs(((t-Z[0][1][1])/42.72+.5)%1-.5)<.02)|(np.abs(((t-Z[0][1][1])/42.72-.0045)%1-.5)<.02)
    def job(x):
        g=lambda p:np.r_[S.resid(p),np.clip((y[w]-S.flux(p,t[w]))/e[w],-6,6)]
        q=least_squares(g,np.clip(x,S.LO+1e-6,S.HI-1e-6),bounds=(S.LO,S.HI),x_scale=S.XS,max_nfev=30);r=S.resid(q.x);return 2*q.cost,(r**2).sum(),q.x.tolist()
    C=os.path.expanduser('~/.cache/duet-switch/R1692-light.json');P=[x for _,x in json.load(open(C))]+[x.tolist() for _,x in Z];rng=np.random.default_rng(5);X=[np.array(p) for p in P]+[np.array(P[i%len(P)])*(1+rng.normal(0,.01,20)*(np.arange(20)>8)) for i in range(20)]
    with Pool(4) as p: R=sorted(p.map(job,X,chunksize=1))
    K=[]
    for c,b,x in R:
        if c<R[0][0]+30 and all(abs(S.tilt(x)-S.tilt(z[2]))>1 or (x[4]-90)*(z[2][4]-90)<0 for z in K): K.append((c,b,x))
    json.dump([dict(chi2=c,x=x) for c,b,x in K],open(os.path.join(S.H,'r1692-solutions.json'),'w'));json.dump(dict(names=S.NM,x=K[0][2],chi2=K[0][0],points=len(S.T)+int(w.sum()),gaia=True,rv=False),open(os.path.join(S.H,'switch-R1692.json'),'w'))
    print('with the %d ZTF points near conjunctions in the fit:'%w.sum())
    for c,b,x in K: print('  chi2 %.1f (TESS and Gaia %.1f)  tilt %.1f  i1 %.2f  m1 m2 m3 %.2f %.2f %.2f  R %.2f %.2f'%(c,b,S.tilt(x),x[4],x[12],x[13],x[11],x[14],x[15]))
