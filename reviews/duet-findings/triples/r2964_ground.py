"""R2964 (TIC 62321464): the three-star fits of r2964_photodyn.py carried on with ASAS-SN's V and g light of 2012-2026 (r2964-asassn.csv, the house's reduction of Sky Patrol, flux - 1) beside ZTF's. Points within 2.2 d of a crossing and outside
the pair's own eclipses enter with their stated errors, a floor of 10 ppt and a cap at 4 sigma.
Run from the repository root:  python3 reviews/duet-findings/triples/r2964_ground.py [show|fit|no2022]   (r2964-ground.json, r2964-ground-output.txt; 'fit' takes about 25 min on 4 cores)"""
import sys,json,os,math,numpy as np,pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import r2964_photodyn as M
from multiprocessing import Pool
from scipy.optimize import least_squares
from astropy.time import Time
a=pd.read_csv(os.path.join(HERE,'r2964-asassn.csv'));ph=((a.btjd-M.T0)/M.P0+.5)%1-.5
cr=2530.5+99.46*np.arange(-38,20);a=a[(np.abs(ph*M.P0)>.12)&(np.abs(np.abs(ph)-.5)*M.P0>.1)&(np.abs(a.btjd.values[:,None]-cr[None]).min(1)<2.2)&(a.flux.abs()<.15)]
if 'no2022' in sys.argv: a=a[(a.btjd<2926.4)|(a.btjd>2926.9)]
z=pd.read_csv(os.path.join(HERE,'r2964-ztf.csv'));ph=((z.btjd-M.T0)/M.P0+.5)%1-.5;z=z[(np.abs(ph*M.P0)>.12)&(np.abs(np.abs(ph)-.5)*M.P0>.1)&(np.abs(z.btjd.values[:,None]-cr[None]).min(1)<2.2)&(z.flux.abs()<.12)];M.ZT,M.ZY=z.btjd.values,z.flux.values   # every crossing, on the 99.46-d mean spacing
AT,AY,AE=a.btjd.values,a.flux.values,np.hypot(a.err.values,.010)
U,IX=np.unique(np.round(AT,3),return_inverse=True)
def model(p,T=U):
    """Star 3's light loss at the times T, and which star it hides."""
    X=np.zeros((len(T),9))
    for sg in(1,-1):
        s=M.build(p)
        for i in [i for i in np.argsort(sg*T) if (T[i]>=M.E0)==(sg>0)]:
            s.integrate(T[i]);s.integrate(T[i]-s.particles[0].z/M.CD);b=s.particles;X[i]=[b[0].x,b[0].y,b[0].z,b[1].x,b[1].y,b[1].z,b[2].x,b[2].y,b[2].z]
    Z=X/M.RS/p[14];return -np.where(Z[:,8]<Z[:,2],M.lost(Z[:,6]-Z[:,0],Z[:,7]-Z[:,1],p[16]),0)
def ares(p): r=(AY-model(p)[IX])/AE;return np.sign(r)*np.minimum(np.abs(r),4)
def F(p): return np.concatenate([M.resid(p),M.zres(p),ares(p)])
def solve(v):
    x,n=v;q=least_squares(F,np.clip(x,np.array(M.LO)+1e-6,np.array(M.HI)-1e-6),bounds=(M.LO,M.HI),x_scale=M.XS,max_nfev=n);J=q.jac;C=np.linalg.pinv(J.T@J)*max(1,2*q.cost/(len(q.fun)-17));return list(q.x),float(2*q.cost),list(np.sqrt(np.diag(C)))
if __name__=='__main__':
    js=os.path.join(HERE,'r2964-ground.json')
    if 'fit' in sys.argv or 'no2022' in sys.argv:
        S=json.load(open(js)) if os.path.exists(js) else [r for r in json.load(open(os.path.join(HERE,'r2964-photodyn.json')))['ztf']]
        J=[(r[0],14) for r in S[:4]]
        if len(S)>3 and S[3][1]>S[0][1]+60: x=list(S[0][0]);x[5]+=.02;x[10]=1.5;J[3]=(x,14)
        with Pool(4) as p: S=sorted(p.map(solve,J),key=lambda r:r[1])
        if 'no2022' in sys.argv: js=js.replace('.json','-no2022.json')
        json.dump(S,open(js,'w'))
    S=json.load(open(js));n0=np.sum(np.minimum(np.abs(AY/AE),4)**2);print('%d ASAS-SN points; chi2 %.1f with no crossing'%(len(AT),n0))
    for x,c,e in S:
        z=M.say(x);print('   total with ground light %.1f: ASAS-SN %.1f, ZTF %.1f; M1 %.2f+-%.2f M2 %.3f+-%.3f m3 %.3f+-%.3f Msun; R1 %.2f+-%.2f R3 %.3f+-%.3f Rsun; P2 %.3f+-%.3f e2 %.3f; i2 %.2f+-%.2f i1 %.2f+-%.2f node %+.2f+-%.2f'%(c,(ares(x)**2).sum(),(M.zres(x)**2).sum(),x[12],e[12],x[13],e[13],x[11],e[11],x[14],e[14],x[16]*x[14],e[16]*x[14],x[5],e[5],math.hypot(x[7],x[8]),x[9],e[9],x[4],e[4],x[10],e[10]))
    print('nights (BTJD, band, n, seen ppt, models ppt):');mm=[model(r[0])[IX] for r in S[:3]];d=np.floor(AT-.2)
    for k in np.unique(d):
        i=d==k
        if max(-m[i].mean() for m in mm)>.004 or -AY[i].mean()>.03: w=1/AE[i]**2;print('  %.2f %s %2d  %3.0f +- %2.0f   '%(AT[i].mean(),a.band.values[i][0],i.sum(),-1e3*np.sum(w*AY[i])/w.sum(),1e3/w.sum()**.5),' '.join('%3.0f'%(-1e3*np.sum(w*m[i])/w.sum()) for m in mm))
    with Pool(4) as p: P=p.starmap(M.passages,[(r[0],-3000,12000) for r in S])
    iso=lambda t:Time(t+2457000,format='jd').iso
    print('crossings of 2015-2016 and 2027-2028 on the best fit (BTJD, spread over the two best, miss in R1):');T,Q=P[0]
    for t,q in zip(T,Q):
        if t>4380 and t<4900 or 0<t<500: print('  %.2f (%.2f) %.2f %s'%(t,abs(P[1][0][np.argmin(np.abs(P[1][0]-t))]-t),q,iso(t)[:16]))
    print('seasons of crossings, 2006-2047 (a gap is 400 d or more without one):')
    for (x,c,e),(T,Q) in zip(S,P):
        g=np.where(np.diff(T)>400)[0];print('  chi2 %.1f node %+.1f:'%(c,x[10]),'; '.join('%s to %s'%(iso(a)[:7],iso(b)[:7]) for a,b in zip(T[np.r_[0,g+1]],T[np.r_[g,len(T)-1]])),'; most central',iso(T[np.argmin(np.where(T<6000,Q,9))])[:7])
