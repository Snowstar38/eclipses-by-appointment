"""Where the second rhythms of batch294-periods.csv and tglc-periods.csv that the review leaves unexplained come from: every pixel of 11 x 11 full-frame cut-outs, its own running median (1.2 d) taken off, is regressed on the fold of the star's light; the image of the slopes is the light that dips.  Its centre is a Gaussian's, set against the star's catalogue position.
Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/place_new.py > reviews/duet-findings/second-eclipsers/place-new-output.txt"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';D=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,D+'../triples/compact')
import numpy as np,pandas as pd,psf;from multiprocessing import Pool;from scipy.optimize import least_squares
H=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');Q=pd.concat([pd.read_csv(D+f) for f in('batch294-periods.csv','tglc-periods.csv')]).set_index('row_id')
from tess_stars2px import tess_stars2px_function_entry as X
def one(a):
    r,s=a;P=Q.P2[r]
    try: z=psf.frames(r,s,H.ra_deg[r],H.dec_deg[r])
    except Exception as e: return r,s,None
    c,t,q=z['c'].astype(float),z['t'],z['q'].astype(int);k=((q&~4096)==0)&np.isfinite(c).all((0,1))&np.isfinite(t);c,t=c[:,:,k],t[k];g=np.floor(t*48).astype(int);i=np.unique(g,return_inverse=True)[1];n=np.bincount(i);t=np.bincount(i,t)/n;c=np.stack([np.bincount(i,c[y,x])/n for y in range(11) for x in range(11)]);c-=np.median(c[np.median(c,1)<=np.percentile(np.median(c,1),25)],0)
    f=lambda v:v-pd.Series(v).rolling(57,center=True,min_periods=15).median().values;c=np.array([f(v) for v in c]);x0,y0=float(z['x']),float(z['y']);Y,X_=np.mgrid[:11,:11];ap=((np.abs(X_-round(x0))<2)&(np.abs(Y-round(y0))<2)).ravel();y=c[ap].sum(0);ok=np.abs(y)<6*1.48*np.median(np.abs(y))
    n=max(12,int(P*24));ph=((t/P)%1*n).astype(int);fold=np.array([np.median(y[ok&(ph==j)]) if (ok&(ph==j)).any() else 0 for j in range(n)]);m=fold[ph];im=((c[:,ok]*m[ok]).sum(1)/(m[ok]**2).sum()).reshape(11,11)
    j=np.unravel_index(np.argmax(im),im.shape);u=(np.abs(Y-j[0])<3)&(np.abs(X_-j[1])<3);F=lambda p:(p[0]*np.exp(-((Y[u]-p[1])**2+(X_[u]-p[2])**2)/2/p[3]**2)+p[4]-im[u])/im[j];p=least_squares(F,[im[j],*j,.8,0],loss='soft_l1',f_scale=.05).x
    return r,s,float(np.hypot(p[1]-y0,p[2]-x0)),p[2]-x0,p[1]-y0,im[j]/(1.48*np.median(np.abs(im-np.median(im)))),im[ap.reshape(11,11)].sum()
if __name__=='__main__':
    J=[]
    for r in ('R4920','R4850','R4971','R4848','R4903','R4923','R4096','R4891','R4092','R4781','R3945'): S=sorted({int(s) for s in X(0,H.ra_deg[r],H.dec_deg[r])[3] if s<99});J+=[(r,s) for s in S[-4:]]
    with Pool(8) as p:
        for z in p.map(one,J): print(z[0],'P2 %.4f d, sector %d:'%(Q.P2[z[0]],z[1]),'no cube' if z[2] is None else 'the dips lie %.2f px from the star (dx %+.2f, dy %+.2f), peak %.0f times the image\'s noise'%z[2:6],flush=True)
