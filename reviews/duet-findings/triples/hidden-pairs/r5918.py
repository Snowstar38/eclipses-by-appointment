"""R5918 (TIC 265327788): its two long dips, from full-frame cubes of sectors 39 and 102: where each sits, its depth and widths, and how well its second half mirrors its first (a companion that is itself a pair would spoil the mirror).
Run from the repository root:  python3 reviews/duet-findings/triples/hidden-pairs/r5918.py   > r5918-output.txt   (network, tess-point; also writes r5918.png; under a minute)"""
import os,sys,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../compact');import psf
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
RA,DE=236.06377,-52.720105;g,ax=plt.subplots(1,2,figsize=(12,4.6));C=[]
for a,(s,c0) in zip(ax,((39,2376.98),(102,4135.35))):
    z=psf.frames('R5918',s,RA,DE);c,t,q=z['c'].astype(float),z['t'],z['q'].astype(int);x0,y0=float(z['x']),float(z['y']);ok=((q&~4096)==0)&np.isfinite(c).all((0,1));c,t=c[:,:,ok],t[ok];Y,X=np.mgrid[:c.shape[0],:c.shape[1]];M=(np.abs(X-x0)<3.2)&(np.abs(Y-y0)<3.2)
    d=(np.median(c[:,:,(np.abs(t-c0)>1.25)&(np.abs(t-c0)<1.9)],2)-np.median(c[:,:,np.abs(t-c0)<.35],2))[M];b=(9e99,)
    for dx in np.arange(-1.5,1.51,.05):
        for dy in np.arange(-1.5,1.51,.05):
            A=np.c_[np.exp(-((X-x0-dx)**2+(Y-y0-dy)**2)/.98)[M],np.ones(M.sum())];p,r=np.linalg.lstsq(A,d,rcond=None)[:2]
            if p[0]>0 and r[0]<b[0]: b=(r[0],dx,dy)
    t,y=psf.star('R5918',s,RA,DE,10);k=np.abs(t-c0)<1.9;t,y=t[k],y[k];B=(9e9,)
    for m in np.arange(c0-.15,c0+.15,.004):
        x=t-m;o=(np.abs(x)>1.15)&(np.abs(x)<1.7);v=y/np.polyval(np.polyfit(x[o],y[o],1),x);u=np.arange(.02,1.,.02);r=np.std(np.interp(u,x,v)-np.interp(-u,x,v))
        if r<B[0]: B=(r,m,x,v)
    r,m,x,v=B;D=1-v[np.abs(x)<.06].mean();C.append(m);w=[np.ptp(x[(v<1-h*D)&(np.abs(x)<1.2)]) for h in(.25,.5,.75)]
    print(f'sector {s}: middle BTJD {m:.3f}, depth {D:.3f}, width at 1/4, 1/2, 3/4 of the depth {w[0]:.2f} {w[1]:.2f} {w[2]:.2f} d, halves differ by {r:.4f} (scatter outside {np.std(v[(np.abs(x)>1.2)]):.4f}), offset from the star {b[1]:.2f} {b[2]:.2f} pixel')
    a.plot(x,v,'.',color='#2a78d6',ms=5,label='as seen');a.plot(-x,v,'.',color='#c2410c',ms=3,label='mirrored');a.set_title(f'R5918, sector {s}',fontsize=10);a.set_xlabel('days from the middle');a.legend(fontsize=8)
P=90.0955;print(f'apart {C[1]-C[0]:.3f} d = {(C[1]-C[0])/P:.3f} turns of Gaia\'s orbit; next deep ones about',[str(np.datetime64('2014-12-08T12')+np.timedelta64(int((C[1]+n*P)*24),'h')) for n in(3,4,5)])
plt.tight_layout();plt.savefig(H+'r5918.png',dpi=90)
