"""Light of a faint star from the full-frame cubes: a Gaussian star, a level and a slope fitted to 5 x 5 pixels of every frame (the width and a shift of up to 0.3 pixel chosen once a sector).  Imported by events.py and ../r4920_photodyn.py; cut-outs are kept in ~/.cache/duet-psf."""
import os,sys,numpy as np;D=os.path.dirname(os.path.abspath(__file__))+'/';CK=os.path.expanduser('~/.cache/duet-psf/');os.makedirs(CK,exist_ok=True)
def frames(name,s,ra,de):
    f=f'{CK}{name}_{s}.npz'
    if not os.path.exists(f):
        sys.path[:0]=[D+'../../'+d for d in('timing','ffi-pixels','novelty')]+[D+'../../../2026-12-19-dr4-fold-review/scripts']
        import ffi_wcs as FW,pix as X,eclib as E,tess_cube as TC
        cam,ccd,col,row=FW.locate(s,ra,de)[0];L=X.layout(s,cam,ccd);c0,r0=int(round(col))-X.H,int(round(row))-X.H;c=X.cutout(L,r0,c0);T=TC.times(L['url'],TC.layout(L['url']));t=(T['TSTART']+T['TSTOP'])/2;q=T.get('DQUALITY',np.zeros(len(t)));w=FW.cube_meta(s,cam,ccd)['wcs']
        np.savez(f,t=t+E.bary_delay(t,ra,de)-E.bary_delay(t,w['CRVAL1'],w['CRVAL2']),q=q,c=c.astype('f4'),x=col-c0,y=row-r0)
    return np.load(f)
def star(name,s,ra,de,m=10):
    """times and light (over its median) in bins of m minutes"""
    z=frames(name,s,ra,de);c,t,q=z['c'].astype(float),z['t'],z['q'].astype(int);x0,y0=float(z['x']),float(z['y']);ok=((q&~4096)==0)&np.isfinite(c).all((0,1))&np.isfinite(t);c,t=c[:,:,ok],t[ok];Y,X=np.mgrid[:c.shape[0],:c.shape[1]]
    if np.median(np.diff(t))*1440<.8*m: g=np.floor(t*1440/m).astype(int);i=np.unique(g,return_inverse=True)[1];n=np.bincount(i);c=np.stack([np.bincount(i,c[a,b])/n for a in range(c.shape[0]) for b in range(c.shape[1])]).reshape(*c.shape[:2],-1);t=np.bincount(i,t)/n
    M=(np.abs(X-x0)<3)&(np.abs(Y-y0)<3);md=np.median(c,2)[M];b=None
    for sg in np.arange(.6,1.3,.05):
        for dx in(-.3,-.15,0,.15,.3):
            for dy in(-.3,-.15,0,.15,.3):
                a=np.c_[np.exp(-((X-x0-dx)**2+(Y-y0-dy)**2)/2/sg**2)[M],np.ones(M.sum()),(X-x0)[M],(Y-y0)[M]];p,r=np.linalg.lstsq(a,md,rcond=None)[:2]
                if p[0]>0 and(b is None or r[0]<b[0]): b=(r[0],a)
    if b is None: A3=(np.abs(X-round(x0))<2)&(np.abs(Y-round(y0))<2);K=np.median(c,2);y=c[A3].sum(0)-A3.sum()*np.median(c[K<=np.percentile(K,33)],0)          # a brighter star's wings: 3 x 3 pixels instead
    else: y=(np.linalg.pinv(b[1])@c[M])[0]
    return t,y/np.median(y)
