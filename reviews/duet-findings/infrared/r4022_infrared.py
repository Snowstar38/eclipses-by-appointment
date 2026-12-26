"""R4022 (TIC 390450232) at 3.4 and 4.6 microns: how much light goes when its companion hides behind the stripped giant (phase 0), and how much of the giant the companion's surroundings cover half an orbit later.
The Roche giant of masses/giants (q, filling, inclination from r4022_occulter.py's free-body fit) with infrared limb darkening; free: a level, gravity darkening, the hidden light's share, the crossing body's half-width and opacity.
Errors from 60 resamplings of the half-yearly visits.   Run from the repository root after neowise.py R4022:  python3 reviews/duet-findings/infrared/r4022_infrared.py > reviews/duet-findings/infrared/r4022-infrared-output.txt"""
import sys,os,json,numpy as np,pandas as pd;D=os.path.dirname(os.path.abspath(__file__));H=os.path.join(D,'..','masses','giants');sys.path.insert(0,H);sys.argv=sys.argv[:1]
import lightcurve as L;from scipy.optimize import least_squares;from scipy.interpolate import RegularGridInterpolator as RG
R=L.R;r=L.s.loc[390450232];LD=(.20,.10);Q,F,I=5.09,.79,89.9;PH=L.PH;RO=np.array([.063,.10,.15,.2,.25,.3,.35,.4,.45]);P2=np.linspace(.34,.66,81);YY=np.array([0.,.25,.5,.75])
def cross(y,ro):
    r_=R.surface(Q,F*R.lobe(Q));x,yy,z=r_*R.L,r_*R.M_,r_*R.N;d3=((1-x)**2+yy**2+z**2)**1.5
    gx=-x/r_**3+Q*((1-x)/d3-1)+(1+Q)*x;gy=-yy/r_**3-Q*yy/d3+(1+Q)*yy;gz=-z/r_**3-Q*z/d3;g=np.sqrt(gx*gx+gy*gy+gz*gz);nx,ny,nz=-gx/g,-gy/g,-gz/g;dA=r_*r_/np.clip(nx*R.L+ny*R.M_+nz*R.N,.05,1);W=(g/g.mean())**y;s_,c_=np.sin(np.radians(I)),np.cos(np.radians(I));o=[]
    for f in P2: a=2*np.pi*(f+.5);ca,sa=np.cos(a),np.sin(a);w=np.clip(nx*s_*ca+ny*s_*sa+nz*c_,0,1);w=dA*W*w*(1-LD[0]*(1-w)-LD[1]*(1-w)**2);X=-x*sa+yy*ca;Y=-x*c_*ca-yy*c_*sa+z*s_;o.append((w*np.clip((ro-np.hypot(X+sa,Y+c_*ca))/.012+.5,0,1)).sum()/w.sum())
    return np.array(o)
BASE=RG((YY,PH),np.array([L.model(Q,F,I,1e-4,0,y,0.,*LD) for y in YY]));C=RG((RO,P2),np.array([cross(.3,q) for q in RO]),bounds_error=False,fill_value=0.)
t=np.abs(PH);v=lambda y,s:np.array(L.model(Q,F,I,s,.5,y,0.,*LD));u=v(.25,.063);b0=v(.25,1e-4)
seen=np.where(PH<.25,2*(u-.5*np.array(L.model(Q,F,I,1e-4,0,.25,0.,*LD)))/1.,1.);seen=np.clip(seen,0,1)        # share of the companion in sight near phase 0
def model(p,ph):
    y,l2,ro,op=p[:4];h=np.minimum(ph,1-ph);return (1-l2)*BASE(np.c_[np.full(len(h),np.clip(y,0,.75)),h])*(1-op*C(np.c_[np.full(len(h),ro),ph]))+l2*np.interp(h,PH,seen)
def fit(ph,m,s,p0=(.25,.05,.25,.3),fix=None):
    def res(p):
        if fix is not None: p=np.r_[p[:2],fix]
        k=-2.5*np.log10(model(p,ph));w=1/s;d=m-k;c=np.median(d);return np.r_[np.clip((d-c)*w,-4,4),(p[0]-.25)/.15]
    n=4 if fix is None else 2;b=([0,-.1,.063,0],[.75,.5,.45,1]);z=least_squares(res,p0[:n],bounds=(b[0][:n],b[1][:n]),x_scale=[.1,.02,.05,.1][:n],diff_step=.02);return z.x if fix is None else np.r_[z.x,fix],2*z.cost
def shape(g,k):
    x=globals()[k+'_x'];ph=g.ph.values;m=g[k+'mpro'].values;w=1/np.hypot(g[k+'sigmpro'].values,.012)
    def res(p): d=m+2.5*np.log10(model(np.r_[x[:2],p],ph));return np.clip((d-np.median(d))*w,-4,4)
    z=min((least_squares(res,q,bounds=([.063,0],[.45,1]),x_scale=[.05,.1],diff_step=.02) for q in((.25,.2),(.35,.15),(.15,.4))),key=lambda z:z.cost);return z.x[0],z.x[1],2*z.cost,(res([.063,1.])**2).sum(),int((np.abs(ph-.5)<.12).sum())
e=pd.read_csv(D+'/epochs.csv.gz');e=e[e.row_id=='R4022'];e['ph']=((e.btjd-r['T0'])/r.P)%1;e['vis']=(e.btjd.diff()>60).cumsum();rng=np.random.default_rng(0)
print(f'R4022, P {r.P:.3f} d: {len(e)} exposures on {e.vis.nunique()} visits')
for k in('w1','w2'):
    g=e[e[k+'mpro'].notna()];m=g[k+'mpro'].values;s=np.hypot(g[k+'sigmpro'].values,.012);ph=g.ph.values
    A=[fit(ph,m,s,q) for q in((.25,.05,.25,.3),(.25,.05,.35,.2),(.25,.05,.12,.8))];x,c=min(A,key=lambda a:a[1]);x1,c1=fit(ph,m,s,fix=np.array([.063,1.]));x2,c2=fit(ph,m,s,fix=np.array([.292,.13]));B=[];V=g.vis.unique();ix={v:np.flatnonzero(g.vis.values==v) for v in V}
    for _ in range(60): i=np.concatenate([ix[v] for v in rng.choice(V,len(V))]);B.append(fit(ph[i],m[i],s[i],x)[0])
    d=np.std(B,0);print(f'{k}: n {len(m)}; hidden light {x[1]:.3f} +- {d[1]:.3f} of all, crossing body half-width {x[2]:.2f} +- {d[2]:.2f} a, opacity {x[3]:.2f} +- {d[3]:.2f} (deepest cover {x[3]*C([[x[2],.5]])[0]:.3f}), gravity darkening {x[0]:.2f}; chi2 {c:.0f}; star alone crossing {c1:.0f} (hidden {x1[1]:.3f}); the TESS body (0.29, 0.13) {c2:.0f} (hidden {x2[1]:.3f})')
    q=np.array(B)[:,1];globals()[k+'_x']=x;bb=np.linspace(0,1,26);print('   phase: seen, model (mmag, from their level at quadrature)');M=-2.5*np.log10(model(x,ph));z=np.median(m-M);print('   '+'  '.join(f'{(l+h)/2:.2f}: {1e3*np.median((m-z)[w]):.0f} {1e3*np.median(M[w]):.0f}' for l,h in zip(bb[:-1],bb[1:]) for w in[(ph>=l)&(ph<h)] if w.sum()>4))
from scipy.constants import h,c,k as kb
pl=lambda T,l:1/(np.exp(h*c/(l*1e-6*kb*T))-1);T1=4400
for T2 in(6500,8000,10000): f=.133/.867;print(f'a bare star of {T2} K giving 0.133 of TESS\'s light beside a {T1}-K giant would give',' '.join(f'{l} um {f*q/(1+f*q):.3f}' for l in(3.35,4.6) for q in[pl(T2,l)/pl(T1,l)/(pl(T2,.79)/pl(T1,.79))]))
a=e.dropna(subset=['w1mpro','w2mpro']);col=1e3*(a.w1mpro-a.w2mpro);z=np.minimum(a.ph,1-a.ph);print('\ncolour W1 - W2 (mmag):',end=' ')
for nm,q in(('companion hidden',z<.03),('its flanks, 0.05-0.12',(z>.05)&(z<.12)),('quadratures',(z>.15)&(z<.35)),('companion in front',z>.46)): k=col[q];print(f'{nm} {k.median():.0f} +- {1.25*k.std()/len(k)**.5:.0f} ({len(k)}, {a.vis[q].nunique()} visits)',end='; ')
print()
print('\nthe crossing, caught only in 2014-2018 (before TESS), hidden light and gravity darkening held at the values above')
for lo,hi in((-500,1500),):
    o=[]
    for k in('w1','w2'): g=e[e[k+'mpro'].notna()&e.btjd.between(lo,hi)];o.append((k,)+shape(g,k))
    print(f'  BTJD {lo} to {hi}: '+'; '.join(f'{k} half-width {a:.2f}, opacity {b:.2f}, chi2 {c:.0f} against {d:.0f} for the star alone ({n} exposures within 0.12 of the crossing)' for k,a,b,c,d,n in o))
