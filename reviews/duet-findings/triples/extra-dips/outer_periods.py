"""R1767 (TIC 260381057) and R2964 (TIC 62321464): the extra dips' own shapes, and the outer periods TESS's coverage leaves.
Each dip in unflagged QLP SAP flux gets a trapezoid on a straight line. For R1767, whose two dips are alike, outer periods (interval/n) that would put a further dip of the same kind in covered, unflagged light are ruled out (the pair's own orbit may move a dip by up to 0.35 d).
For R2964, Gaia DR4's outer orbit (dr4-outer-ltte.csv) gives the passages expected near the dip.
Run from the repository root:  python3 reviews/duet-findings/triples/extra-dips/outer_periods.py > reviews/duet-findings/triples/extra-dips/outer-periods-output.txt"""
import os,sys,glob,math,numpy as np,pandas as pd
from scipy.optimize import least_squares
from astropy.io import fits
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','second-eclipsers'));import search as S
def light(tic):
    D={}
    for p in sorted(glob.glob(f'{S.qlp.CACHE}/{tic:016d}_*.fits')):
        s=int(p.split('_')[-2]);d=fits.open(p)[1].data;t=d['TIME'];f=d['SAP_FLUX'].astype(float);k=np.isfinite(t)&np.isfinite(f)&(d['QUALITY']==0)
        if s not in D: D[s]=(t[k],f[k]/np.median(f[k]))
    return D
trap=lambda t,p:1-p[2]*np.clip((p[1]/2-np.abs(t-p[0]))/np.maximum(p[1]/2*p[3],1e-4),0,1)
def dip(t,f,c,a,b,w):
    k=(t>c-a)&(t<c+b);x,y=t[k],f[k];s=1.48*np.median(np.abs(np.diff(y)))/1.41;r=lambda p:(y-trap(x,p)*(p[4]+p[5]*(x-c)))/s;q=min((least_squares(r,[c,w,.05,g,1,0],bounds=([c-.15,.05,0,.05,.9,-1],[c+.15,1,.5,1,1.1,1]),x_scale=[.01,.02,.01,.1,.01,.01]) for g in(.3,.8)),key=lambda q:q.cost);e=np.sqrt(np.diag(np.linalg.pinv(q.jac.T@q.jac))*max(1,2*q.cost/len(x)));return q.x,e
D=light(260381057);C=[]
for s,c,a,b in ((59,2912.64,.6,.33),(73,3307.18,.6,.6)): p,e=dip(*D[s],c,a,b,.2);C.append(p[0]);print(f'R1767 sector {s}: BTJD {p[0]:.4f} +- {e[0]:.4f}, depth {1e3*p[2]:.1f} +- {1e3*e[2]:.1f} ppt, {24*p[1]:.2f} +- {24*e[1]:.2f} h long, ingress {p[3]:.2f} of the half length')
tt=np.concatenate([D[s][0] for s in D]);own=S.ephem()[260381057];I=C[1]-C[0];ok=[]
for n in range(1,40):
    P=I/n;hit=False
    for k in range(-800//int(P+1)*2-60,120):
        c=C[0]+k*P
        if min(abs(c-C[0]),abs(c-C[1]))<.01 or not tt.min()-1<c<tt.max()+1: continue
        g=np.arange(c-.35,c+.351,.02);cov=np.mean([np.min(np.abs(tt-z))<.02 for z in g])
        if cov>.95: hit=True;break
    if not hit: ok.append(P)
print(f'interval {I:.4f} d; outer periods with no further dip due in covered light, over 3 times the pair\'s:',' '.join(f'{p:.2f}' for p in ok if p>10.5))
D=light(62321464);p,e=dip(*D[45],2530.48,.8,.2,.33);print(f'R2964 sector 45: BTJD {p[0]:.4f} +- {e[0]:.4f}, depth {1e3*p[2]:.1f} +- {1e3*e[2]:.1f} ppt, {24*p[1]:.2f} +- {24*e[1]:.2f} h long, ingress {p[3]:.2f} of the half length')
r=pd.read_csv(os.path.join(H,'..','dr4-outer-ltte.csv')).set_index('row_id').loc['R2964'];ec,P=r.e,r.P_out
for w in (r.omega,r.omega+180):
    nu=math.radians(90-w);nu=math.atan2(math.sin(nu),math.cos(nu));E=2*math.atan(math.sqrt((1-ec)/(1+ec))*math.tan(nu/2));t=r.t_peri_btjd+P*(E-ec*math.sin(E))/2/math.pi;c=t+round((p[0]-t)/P)*P;print(f'  Gaia DR4 (P {P:.3f} d, e {ec:.3f}, i {r.i:.1f}): a passage at BTJD {c:.1f}, {p[0]-c:+.1f} d from the dip')
