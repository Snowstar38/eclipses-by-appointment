"""R5935 (TIC 140122288, Gaia DR4 4858371279004216192): the 2.236-d eclipses in all four TESS sectors, their places on the pixels, and their clock against Gaia DR4's 795.4-d orbit with the pair as its unseen companion.
python3 reviews/duet-findings/triples/hidden-pairs/r5935.py     (full-frame cubes from MAST's bucket on the first run, kept in ~/.cache/duet-unseen and ~/.cache/duet-psf)"""
import sys,os;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../edge-on/unseen',H+'../../faint-giants/pairs']
import numpy as np;from scipy.optimize import least_squares;from common import cubes;from bls import detr
T,RA,DE,P0,E0=140122288,57.684163,-36.122245,2.236695,1429.4446
OP,OE,OW,OT,OI=795.389,.62853,np.radians(313.369),588.567,93.54;A=1.15*np.sin(np.radians(OI))*499.005/86400    # Gaia's orbit of the star; the pair's own size of orbit for 1.40 + 1.53 Msun, in days of light
def ltt(t):
    M=2*np.pi*(t-OT)/OP;E=M.copy()
    for _ in range(80): E-=(E-OE*np.sin(E)-M)/(1-OE*np.cos(E))
    n=2*np.arctan2(np.sqrt(1+OE)*np.sin(E/2),np.sqrt(1-OE)*np.cos(E/2));return -A*(1-OE*np.cos(E))*np.sin(n+OW)     # the pair stands opposite the star
def shape(x,d,w,b): return -d*np.clip((w/2-np.abs(x))/b,0,1)
if __name__=='__main__':
    R=cubes([(T,s,RA,DE) for s in(4,105,106,107)],'r5935.pkl');X=[]
    for (t_,s),(t,y) in sorted(R.items()):
        t=t.astype(float);y=y/np.median(y);q=np.abs((t-E0+P0/2)%P0-P0/2)
        for n in range(-10,1300):
            z=E0+n*P0;k=abs(t-z)<.32
            if k.sum()<12 or (abs(t[k]-z)<.05).sum()<2 or t[k].min()>z-.12 or t[k].max()<z+.12: continue
            X.append((n,s,t[k]-z,y[k]))
    off=np.zeros(len(X));S=np.array([x[1] for x in X]);p=[.012,.12,.04]
    for it in range(6):
        O=[]
        for i,(n,s,u,v) in enumerate(X):
            f=lambda a:(v-(a[1]+a[2]*u)*(1+shape(u-a[0],*p)));b=least_squares(f,[off[i],np.median(v),0],x_scale=[.01,.001,.01],loss='soft_l1',f_scale=.002);r=f(b.x);sd=1.48*np.median(abs(r-np.median(r)));J=np.linalg.pinv(b.jac.T@b.jac)[0,0]**.5*max(sd,.0006);O.append((b.x[0],J,sd,b.x))
        off=np.array([o[0] for o in O]);er=np.array([o[1] for o in O]);sd=np.array([o[2] for o in O]);g=(sd<.0035)&(er<.012)&(abs(off-np.median(off))<.08)
        U=np.concatenate([X[i][2]-off[i] for i in np.flatnonzero(g)]);V=np.concatenate([X[i][3]/(O[i][3][1]+O[i][3][2]*X[i][2])-1 for i in np.flatnonzero(g)]);p=least_squares(lambda a:V-shape(U,*a),p,loss='soft_l1',f_scale=.002).x
    n=np.array([x[0] for x in X])[g];t=E0+n*P0+off[g];e=np.hypot(er[g],.0007);s=S[g];print(f'{len(t)} eclipses timed: '+', '.join(f'{(s==k).sum()} in sector {k}' for k in np.unique(s))+f'; depth {100*p[0]:.2f}%, {24*p[1]:.1f} h long')
    for k in np.unique(s):
        q=np.concatenate([X[i][3]/(O[i][3][1]+O[i][3][2]*X[i][2])-1 for i in np.flatnonzero(g) if X[i][1]==k]);u=np.concatenate([X[i][2]-off[i] for i in np.flatnonzero(g) if X[i][1]==k]);m=shape(u,1,p[1],p[2]);print(f'   sector {k}: depth {100*(m*q).sum()/(m*m).sum():.2f}%')
    D=np.array([(X[i][0]%2,(lambda q,m:((m*q).sum()/(m*m).sum(),max(O[i][2],.0006)/(m*m).sum()**.5))(X[i][3]/(O[i][3][1]+O[i][3][2]*X[i][2])-1,shape(X[i][2]-off[i],1,p[1],p[2]))) for i in np.flatnonzero(g)],object)
    for j in(0,1): v,w=np.array([a[1] for a in D if a[0]==j]).T;w=1/(w**2+.0006**2);print(f'   {"odd" if j else "even"} eclipses: {100*(v*w).sum()/w.sum():.3f} +- {100/w.sum()**.5:.3f}%')
    for lab,y in(('steady clock',t),('with Gaia\'s light time, nothing free',t-ltt(t)),('with it reversed',t+ltt(t))):
        w=1/e**2;M=np.vander(n,2);c=np.linalg.lstsq(M/e[:,None],y/e,rcond=None)[0];r=(y-M@c)/e;C=np.linalg.inv((M/e[:,None]).T@(M/e[:,None]));print(f'   {lab}: chi2 {(r**2).sum():.1f} for {len(t)-2}; period {c[0]:.6f} +- {C[0,0]**.5:.7f} d, eclipse at BTJD {c[1]:.4f}')
    print('   the light time Gaia asks for, minutes: '+', '.join(f'sector {k} {1440*ltt(t[s==k]).mean():+.1f}' for k in np.unique(s)))
    for k in(4,105,106,107):
        z=np.load(os.path.expanduser(f'~/.cache/duet-psf/{T}_{k}.npz'));c=z['c'].astype(float);tt=z['t'].astype(float);q=z['q'].astype(int);ok=np.isfinite(c).all((0,1))&((q&~4096)==0);c,tt=c[:,:,ok],tt[ok];D=[];B=[]
        for i in np.flatnonzero(g):
            if X[i][1]!=k: continue
            m0=E0+X[i][0]*P0+off[i];a=abs(tt-m0)<.03;b=(abs(tt-m0)>.09)&(abs(tt-m0)<.2)
            if a.sum()>1 and b.sum()>4: D.append(c[:,:,b].mean(2)-c[:,:,a].mean(2));B.append(c[:,:,b].mean(2))
        d=np.median(D,0);b=np.median(B,0);d-=np.median(d);b-=np.percentile(b,20);Y,Q=np.mgrid[:d.shape[0],:d.shape[1]];m=np.hypot(Q-z['x'],Y-z['y'])<2.1;cen=lambda I:np.array([(I*Q)[m].sum(),(I*Y)[m].sum()])/I[m].sum();v=cen(d)-cen(b);print(f'   sector {k}: the lost light lies ({v[0]:+.2f}, {v[1]:+.2f}) pixel from the star\'s')
