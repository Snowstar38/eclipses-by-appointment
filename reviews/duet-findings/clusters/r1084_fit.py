"""R1084 (TIC 175385241), an M-dwarf pair in NGC 2451A: both eclipses at 5.5603 d from TESS 2-min data (sectors 34, 35), two limb-darkened spheres.
Radius ratio and light share are held on a grid (the eclipses are partial); each fit gives the radii sum over the orbit and the inclination.
Run:  python3 r1084_fit.py"""
import os,sys,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import spoc,r999_fit as F
from scipy.optimize import least_squares
TIC=175385241;P=5.560262;T0=3695.21515
def load():
    D=[]
    for s,k,t,f,p,q in spoc.allsec(TIC,[34,35]):
        cr=spoc.header(TIC,s)['CROWDSAP'];m=np.isfinite(f)&(q==0);t=t[m];f=f[m]/np.nanmedian(f[m]);n=np.round((t-T0)/(P/2))
        for c in np.unique(n):
            x=t-T0-c*P/2;w=np.abs(x)<.24;o=w&(np.abs(x)>.08)
            if (x[o]<0).sum()<30 or (x[o]>0).sum()<30 or (np.abs(x)<.06).sum()<60: continue
            y=(f[w]/np.polyval(np.polyfit(x[o],f[o],2),x[w])-1)/cr;X=x[w];b=np.floor(X/(1/144.)).astype(int);sd=np.std(y[np.abs(X)>.08])
            D+=[(int(c)%2,c,X[b==j].mean(),y[b==j].mean(),sd/np.sqrt((b==j).sum())) for j in np.unique(b) if (b==j).sum()>=3]
    return np.array(D)
def lost(d,Rb,Rf): return F.lost(d,Rb,Rf,.2,.4)          # TESS limb darkening of an M3 dwarf
def model(p,D,k):
    rs,ci,f2,t1,t2=p[:5];r1=rs/(1+k);r2=rs-r1;out=np.zeros(len(D))
    for kind,t in ((0,t1),(1,t2)):
        m=D[:,0]==kind;th=2*np.pi*(D[m,2]-t)/P;d=np.sqrt(np.sin(th)**2+(ci*np.cos(th))**2)
        out[m]=-(1-f2)*lost(d,r1,r2) if kind==0 else -f2*lost(d,r2,r1)
    return out
if __name__=='__main__':
    D=load();print(len(D),'points;',len(set(D[:,1])),'eclipses')
    for k in (.6,.7,.8,.9,1.0):
        best=None
        for rs in (.13,.16):
            for x in (.5,.75,.9):
                q=least_squares(lambda p:(D[:,3]-model(p,D,k))/D[:,4],[rs,x*rs,.45,0,-.014],bounds=([.05,0,.02,-.05,-.06],[.4,.4,.8,.05,.05]),x_scale=[.01,.01,.05,.002,.002])
                if best is None or q.cost<best.cost: best=q
        p=best.x;s=2*best.cost/(len(D)-5);C=np.linalg.pinv(best.jac.T@best.jac)*s;e=np.sqrt(np.diag(C))
        J=p[2]/(1-p[2])/k**2
        print('k %.1f chi2 %.0f/%d | (R1+R2)/a %.4f+-%.4f i %.2f+-%.2f f2 %.3f+-%.3f J %.2f | interval %.1f+-%.1f min off half, e cos w %+.5f | (R1+R2)/Mtot^(1/3) %.3f'%(k,2*best.cost,len(D)-5,p[0],e[0],np.degrees(np.arccos(p[1])),np.degrees(e[1]),p[2],e[2],J,(p[4]-p[3])*1440,np.hypot(e[3],e[4])*1440,np.pi/2*(p[4]-p[3])/P,p[0]*4.2083*P**(2/3)))
