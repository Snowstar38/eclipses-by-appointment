"""R1787 (TIC 392882073): the clock of the shallow dips that are not its own 5.92783-d pair's.  QLP SAP flux in sectors 19, 59 and 86, own eclipses cut out, 1.2-d running median off, folded on every period 6.5-7.6 d; then each dip timed alone.
Run from the repository root:  python3 reviews/duet-findings/circumbinary/r1787_second_pair.py"""
import os,sys,numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','long-orbits')];import qlp,dips as D
TIC=392882073;own=D.E[TIC];L=[]
for s in(19,59,86):
    d=fits.open(qlp.get(TIC,s))[1].data;t,f=d['TIME'].astype(float),d['SAP_FLUX'].astype(float);k=np.isfinite(t)&np.isfinite(f)&((d['QUALITY']&~4096)==0);t,f=t[k],f[k]/np.median(f[k]);m=D.mask(t,*own);y=f/D.S.rmed(t,f,~m,1.2)-1
    g=np.diff(t)>.3;ed=np.r_[t[0],t[1:][g],t[:-1][g],t[-1]];ok=~m&np.isfinite(y)&(np.min(np.abs(t[:,None]-ed[None]),1)>.2);t,y=t[ok],y[ok];b=np.floor(t*48);u=np.unique(b);L.append((s,np.array([t[b==x].mean() for x in u]),1e3*np.array([y[b==x].mean() for x in u])))
T=np.concatenate([x[1] for x in L]);Y=np.concatenate([x[2] for x in L]);sd=1.4826*np.median(np.abs(Y-np.median(Y)));T0=1826.66
def score(P,c,w=.11): i=np.abs((T-c+P/2)%P-P/2)<w/2;return -Y[i].sum()/np.sqrt(max(1,i.sum()))/sd
G=np.arange(6.5,7.6,.0002);V=np.array([max(score(P,T0+z) for z in(-.04,0,.04)) for P in G]);i=np.argsort(-V)[:400];print('best folds (d, S/N):',[(round(float(G[j]),4),round(float(V[j]),1)) for j in i[:12]],' median over the range %.1f'%np.median(V),' 6.95-7.15 d aside: max %.1f'%V[np.abs(G-7.056)>.1].max())
P=G[V.argmax()];ev=[]
f=lambda q,t:-q[1]*np.clip((q[2]/2-np.abs(t-q[0]))/(q[2]/2*.6),0,1)
for n in range(-5,275):
    c=T0+n*P;k=np.abs(T-c)<.5
    if (np.abs(T-c)<.06).sum()<4 or k.sum()<20: continue
    q=least_squares(lambda q:(f(q,T[k])+q[3]-Y[k])/sd,[c,10,.13,0],bounds=([c-.12,0,.06,-5],[c+.12,40,.3,5]),x_scale=[.01,1,.01,1]);e=np.sqrt(np.diag(np.linalg.pinv(q.jac.T@q.jac)));ev.append((n,*q.x[:3],e[0],e[1]))
ev=np.array(ev);g=ev[:,2]>3*ev[:,5];p,cv=np.polyfit(ev[g,0],ev[g,1],1,w=1/ev[g,4],cov='unscaled');r=1440*(ev[:,1]-np.polyval(p,ev[:,0]))
print('dips due in clean light:');[print('  cycle %d BTJD %.3f +- %.3f, %.1f +- %.1f ppt, %.1f h, O-C %+.0f min%s'%(a[0],a[1],a[4],a[2],a[5],24*a[3],x,'' if z else ' (not seen at 3 sigma)')) for a,x,z in zip(ev,r,g)]
print('P2 = %.5f +- %.5f d, epoch %.4f'%(p[0],np.sqrt(cv[0,0]),p[1]))
half=score(P,T0+P/2);print('half an orbit away: S/N %.1f'%half,'; deepest elsewhere: ',max((round(float(score(P,T0+z)),1),round(float(z/P),3)) for z in np.arange(.3,P-.3,.03)))
mine=lambda P2:(np.abs((T-T0+P2/2)%P2-P2/2)<.055).sum()
