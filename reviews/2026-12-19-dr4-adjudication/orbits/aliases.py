"""Refit four sparse ground systems after the single-dip solutions failed."""
from physical import write
from astropy.io import fits
from scipy.optimize import least_squares
import numpy as np
from pathlib import Path

# Approximate windows from visual inspection of individual sectors. For each
# family of eclipses assign cycle numbers independently of the trial ephemeris.
windows={
 '104878765':[(19,1830.47,-27,0),(59,2920.87,0,0),(86,3647.81,18,0)],
 '129685882':[(18,1793.925,-1,1),(18,1797.975,0,0),(18,1807.18,0,1),(18,1811.23,1,0),
             (58,2884.949,82,0),(58,2898.204,83,0),(58,2907.41,83,1)],
 '220144004':[(6,1476.41,0,0),(6,1482.697,0,1),(87,3667.92,197,1),(87,3672.726,198,0),(87,3683.811,199,0)],
 '207079645':[(1,1350.475,0,0),(28,2078.026,15,0),(68,3157,37,1),(95,3884.552,52,1),(105,4224.078,59,1)]}

def measure(t,sector,center,n,k):
    path=Path('qlp',t)
    if sector==105:
        data=fits.getdata(path/'cut105.fits')
        cube=data['FLUX'].astype(float)
        flux=cube[:,2:5,2:5].sum((1,2))-9*np.nanmedian(cube,(1,2))
    else:
        data=fits.getdata(path/f's{sector:04d}.fits')
        flux=data['SAP_FLUX'].astype(float)
    x=data['TIME']-center
    keep=(data['QUALITY']==0)&np.isfinite(x+flux)&(abs(x)<.60)
    x=x[keep]
    y=flux[keep]/np.median(flux[keep&(abs(data['TIME']-center)>.32)])
    dt=np.median(np.diff(x))
    grid=x[:,None]+np.linspace(-.45,.45,10)*dt
    def residual(b):
        off,h,r,dep,b0,b1=b
        v=np.clip((h-np.abs(grid-off))/(h*r),0,1).mean(1)
        return y-(b0+b1*x-dep*v)
    b=[0,.14,.75,min(.6,1-min(y)),1,0]
    fit=least_squares(residual,b,bounds=([-.07,.055,.15,.04,.85,-.2],[.07,.31,1,.75,1.15,.2]),loss='soft_l1',f_scale=.012)
    off,h,r,dep,b0,b1=fit.x
    assert np.sum(abs(x-off)<h)>=4
    partial=min(x-off)>=-h or max(x-off)<=h
    assert not partial or (t=="104878765" and sector==19)
    e=np.sqrt(np.linalg.inv(fit.jac.T@fit.jac)[0,0]*np.sum(fit.fun**2)/(len(x)-6))
    return dict(tic=t,sector=sector,cycle=n,secondary=k,btjd=center+off,partial=int(partial),err_d=max(.003 if partial else .0004,e),
                duration_h=h*48,depth_ppt=1000*dep,n=len(x),scatter_ppt=1000*np.std(fit.fun))

def fit_clock(t,rows):
    X=np.array([[1,r['cycle'],r['secondary']] for r in rows],float)
    if not any(X[:,2]):X=X[:,:2]
    times=np.array([r['btjd'] for r in rows])
    w=np.array([r['err_d']**-2 for r in rows])
    C=np.linalg.inv(X.T@(w[:,None]*X))
    b=C@(X.T@(w*times))
    res=times-X@b
    for r,y in zip(rows,res):r['resid_min']=y*1440
    err=np.sqrt(np.diag(C)*max(1,sum(w*res**2)/(len(rows)-len(b))))
    prim=[r for r in rows if not r['secondary']]
    sec=[r for r in rows if r['secondary']]
    return dict(tic=t,period_days=b[1],period_err_days=err[1],epoch_btjd=b[0],epoch_err=err[0],primary_events=len(prim),
                sectors='|'.join(str(s) for s in sorted({r['sector'] for r in prim})),
                depth_ppt=np.median([r['depth_ppt'] for r in prim]),duration_h=np.median([r['duration_h'] for r in prim]),
                secondary_phase=b[2]/b[1] if sec else None,secondary_depth_ppt=np.median([r['depth_ppt'] for r in sec]) if sec else None,
                timing_rms_min=np.mean(res**2)**.5*1440)

if __name__=='__main__':
    rows=[]
    fits_out=[]
    for t in windows:
        q=[measure(t,*job) for job in windows[t]]
        fits_out.append(fit_clock(t,q))
        rows.extend(q)
    write('alias-events.csv',rows)
    write('alias-clocks.csv',fits_out)
