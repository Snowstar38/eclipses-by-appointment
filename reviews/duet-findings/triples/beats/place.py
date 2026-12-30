"""Where on the pixels do the waves come from?  Each wave's strength in every pixel of the full-frame cubes, and its middle against the star's place, for the stars that beats.py and masses/beats weigh.  python3 place.py -> place-output.txt (1 min; cut-outs in ~/.cache/duet-psf)"""
import os,sys;D5=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[D5+'../compact']
import psf,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
J=[(177329655,'R8617',(87,111),(5.5623,)),(409651781,'R5705',(39,104),(16.142,14.864,17.49)),(409994972,'R10047',(56,83),(10.864,11.71)),(320605035,'R5543',(57,84),(12.204,19.37)),(197484019,'A192',(56,83),(20.389,19.203,18.936)),(143198335,'A27',(35,61),(17.944,12.426,16.488))]
def one(a):
    import pandas as pd
    t,r,s,fs,ra,de=a
    try: z=psf.frames(str(t),s,ra,de)
    except Exception as e: return f'{r} sector {s}: {str(e)[:60]}'
    c,x,q=z['c'].astype(float),z['t'],z['q'].astype(int);ok=((q&~4096)==0)&np.isfinite(c).all((0,1))&np.isfinite(x);c,x=c[:,:,ok],x[ok];x0,y0=float(z['x']),float(z['y']);h,w,n=c.shape;m=int(.35/np.median(np.diff(x)));y=pd.DataFrame(c.reshape(-1,n).T);y=(y-y.rolling(m,center=True,min_periods=m//2).median()).fillna(0).to_numpy(copy=True);y-=np.median(y,1)[:,None];S=1.48*np.median(abs(y),0);y=np.clip(y,-6*S,6*S);g=np.linspace(-.02,.02,9);M=(np.abs(np.arange(h)[:,None]-round(y0))<=1)&(np.abs(np.arange(w)-round(x0))<=1);L=y[:,M.ravel()].sum(1);D=np.zeros(h*w)
    for f in fs:
        f=f+g[np.argmax([abs((L*np.exp(-2j*np.pi*(f+u)*x)).sum()) for u in g])];ph=np.exp(-2j*np.pi*f*x);C=(y*ph[:,None]).sum(0)*2/n;D+=(C*np.exp(-1j*np.angle((L*ph).sum()))).real
    D=D.reshape(h,w);X,Y=np.meshgrid(np.arange(w),np.arange(h));k=(abs(X-x0)<4)&(abs(Y-y0)<4);b=None
    for dx in np.arange(-2.5,2.51,.05):
        for dy in np.arange(-2.5,2.51,.05):
            G=np.exp(-((X-x0-dx)**2+(Y-y0-dy)**2)/2/.75**2)[k];v=(G@D[k])**2/(G@G) if G@D[k]>0 else 0
            if b is None or v>b[0]: b=(v,dx,dy)
    rest=np.sqrt(max((D[k]**2).sum()-b[0],0)/(k.sum()-3));e=.75/max(np.sqrt(b[0])/rest,1e-9);return f'{r} sector {s}: waves come from {np.hypot(b[1],b[2]):.2f} pixel from the star (error some {e:.2f}), {np.hypot(b[1],b[2])*21:.0f} arcsec'
if __name__=='__main__':
    O=pd.read_csv(D5+'../../../../catalogue/systems-table.csv',low_memory=False).set_index('row_id');V=[(t,r,s,f,float(O.ra_deg[r]),float(O.dec_deg[r])) for t,r,S,f in J for s in S]+[(195413877,'TIC 195413877',s,(5.735,8.605,11.475),313.95074,39.46557) for s in(56,76)]      # an eclipsing giant with an RR Lyrae star's beat in its light
    with ProcessPoolExecutor(6) as ex: R=list(ex.map(one,V))
    print('\n'.join(R));open(D5+'place-output.txt','w').write('\n'.join(R)+'\n')
