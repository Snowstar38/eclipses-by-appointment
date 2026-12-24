"""R839 (TIC 85144540, a Gaia SB1 of e 0.48): the primary of the tabled clock and the eclipse the table lacks, each fitted with a trapezoid on a quadratic baseline (unflagged QLP SAP flux), and the e cos omega and e sin omega they give.
Run from the repository root:  python3 reviews/duet-findings/host-table/r839_secondary.py > reviews/duet-findings/host-table/r839-secondary-output.txt"""
import os,sys,numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','long-orbits'));import qlp
P,T0=41.39311111,2586.1744;R=[]
for s in(20,47,60,74):
    p=qlp.get(85144540,s)
    if not p: print('sector',s,'no light curve');continue
    d=fits.open(p)[1].data;t,f,q=d['TIME'],d['SAP_FLUX'],d['QUALITY'];k=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[k],f[k]/np.median(f[k])
    for lab,ph in(('primary',0.),('second',.3655)):
        for n in range(-30,40):
            c=T0+(n+ph)*P;k=np.abs(t-c)<.9
            if k.sum()<60 or not((t[k]<c-.4).any() and (t[k]>c+.4).any()): continue
            x,y=t[k]-c,f[k];sd=1.48*np.median(np.abs(np.diff(y)))/1.41
            def F(p,full=False): m=1-p[1]*np.clip((p[2]-np.abs(x-p[0]))/(p[2]*p[3]),0,1);A=np.c_[np.ones_like(x),x,x*x]*m[:,None];b,*_=np.linalg.lstsq(A,y,rcond=None);return (y-A@b)/sd
            z=least_squares(F,[0,.02,.15,.6],bounds=([-.4,0,.04,.05],[.4,.9,.4,1]),x_scale=[.02,.01,.03,.2]);e=np.sqrt(np.diag(np.linalg.pinv(z.jac.T@z.jac))*max(1,2*z.cost/k.sum()));R.append((lab,s,n,c+z.x[0],e[0],z.x[1],e[1],z.x[2],e[2]));print('sector %d %s: BTJD %.4f +- %.4f, depth %.1f +- %.1f ppt, %.2f +- %.2f h'%(s,lab,c+z.x[0],e[0],1e3*z.x[1],1e3*e[1],48*z.x[2],48*e[2]))
a=[r for r in R if r[0]=='primary' and r[5]>.004];b=[r for r in R if r[0]=='second' and r[5]>.004]
if a and b:
    N=[r[2] for r in a];c=np.polyfit(N,[r[3] for r in a],1) if len(set(N))>1 else (P,a[0][3]-P*N[0]);ph=((b[0][3]-c[1])/c[0])%1;D1,D2=np.mean([r[7] for r in a]),np.mean([r[7] for r in b]);print('period from the primaries %.5f d; second eclipse at phase %.4f: e cos omega %.3f; length ratio %.2f, e sin omega about %.2f (central eclipses)'%(c[0],ph,np.pi/2*(ph-.5),D2/D1,(D2-D1)/(D2+D1)))
