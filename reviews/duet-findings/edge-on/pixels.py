"""TESS pixels: which place loses the light, up to two sectors a star (15 min)  -> place.parquet"""
import os,sys,warnings;warnings.filterwarnings('ignore');os.environ['OMP_NUM_THREADS']='1'
H=os.path.dirname(os.path.abspath(__file__))+'/../';sys.path[:0]=[H+'second-eclipsers',H+'ffi-pixels',H+'novelty',H+'yield']
import numpy as np,pandas as pd,time;import tess_cube as TC,ffi_wcs as FW;from scipy.optimize import least_squares
W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'));SZ=11
def gauss(im,rc,rad=4.5):
    yy,xx=np.mgrid[:SZ,:SZ];g=im.copy();g[np.hypot(yy-rc[0],xx-rc[1])>rad]=-np.inf;j=np.unravel_index(np.argmax(g),g.shape);k=(abs(yy-j[0])<=2)&(abs(xx-j[1])<=2)
    f=lambda p:(p[0]*np.exp(-((yy[k]-p[1])**2+(xx[k]-p[2])**2)/2/p[3]**2)+p[4]-im[k])/max(im[j],1e-9)
    q=least_squares(f,[im[j],*j,.9,0],loss='soft_l1',f_scale=.05);return q.x[1],q.x[2],abs(q.x[3])
def cube(k):
    s,cam,ccd=k;p=os.path.expanduser('~/.cache/eba-tess/t/');os.makedirs(p,exist_ok=True);p+=f'{s}-{cam}-{ccd}.npz'
    if os.path.exists(p): z=np.load(p);return z['t'],z['q']
    u=f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits';L=TC.layout(u);d=TC.times(u,L);t=(d['TSTART']+d['TSTOP'])/2;q=d.get('DQUALITY',d.get('QUALITY'));np.savez(p,t=t,q=q);return t,q
def PIX(s,cam,ccd,ra,dec): return FW.sky2pix(FW.cube_meta(s,cam,ccd)['wcs'],ra,dec)
def pre(k):
    try: FW.cube_meta(*k);cube(k);return 1
    except Exception as e: return repr(e)[:60]
def one(a):
    t0,s,ra,dec,C,T,cam,ccd=a
    try:
        col,row=PIX(s,cam,ccd,ra,dec);r0,c0=int(round(row))-SZ//2,int(round(col))-SZ//2;u=f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits';L=TC.layout(u);f,_=TC.cutout(u,L,r0,c0,SZ);t,q=cube((s,cam,ccd));f=f.astype(float);k=(q==0)&(t>0)&np.isfinite(f).all(axis=(0,1));t,f=t[k],f[:,:,k];f=f-np.percentile(f.reshape(SZ*SZ,-1),12,axis=0);D=[];B=[];V=[]
        for c in C:
            i=abs(t-c)<.25*T;o=(abs(t-c)>.6*T)&(abs(t-c)<1.6*T+.15);l,r=o&(t<c),o&(t>c)
            if i.sum()<1 or l.sum()<2 or r.sum()<2: continue
            b=(np.median(f[:,:,l],2)+np.median(f[:,:,r],2))/2;D.append(b-np.median(f[:,:,i],2));B.append(b);V.append(f[:,:,o].std(2)/np.sqrt(i.sum()))
        if not D: return dict(tic=t0,sector=s,note='no frames')
        D=np.mean(D,0);B=np.mean(B,0);V=np.sqrt(np.mean(np.square(V),0)/len(C));rc=(row-r0,col-c0);y,x,sg=gauss(D,rc);by,bx,bs=gauss(B,rc,1.8);yy,xx=np.mgrid[:SZ,:SZ];ap=np.hypot(yy-rc[0],xx-rc[1])<1.6;p=(int(np.clip(round(y),0,SZ-1)),int(np.clip(round(x),0,SZ-1)))
        return dict(tic=t0,sector=s,cam=cam,ccd=ccd,n=len(C),dy=y-rc[0],dx=x-rc[1],off=np.hypot(y-rc[0],x-rc[1]),star_off=np.hypot(by-rc[0],bx-rc[1]),sig=sg,sn=D[p]/V[p],ap=D[ap].sum()/B[ap].sum(),peak=D[p]/B[p])
    except Exception as e: return dict(tic=t0,sector=s,note=repr(e)[:80])
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
if __name__=='__main__':
    l=pd.read_parquet(W+'lists.parquet');d=pd.read_parquet(W+'dips.parquet').reset_index(drop=True);l=l[l.eisna()];d=d[d.tic.isin(l.index)]
    from tess_stars2px import tess_stars2px_function_entry as tp
    z=tp(l.index.values,l.ra.values,l.dec.values);CC={(int(a),int(b)):(int(c),int(e)) for a,b,c,e in zip(z[0],z[3],z[4],z[5])};J=[]
    for t,g in d.groupby('tic'):
        S=sorted(g.sector.unique(),key=lambda s:(s>55,s))[:2]
        for s in S:
            if (int(t),int(s)) in CC: J.append((int(t),int(s),l.ra[t],l.dec[t],g[g.sector==s].c.values[:4],max(l.hours[t]/24,.1))+CC[int(t),int(s)])
    K=sorted({(j[1],j[6],j[7]) for j in J});t0=time.time();print(len(J),len(K),flush=True)
    with ThreadPoolExecutor(48) as p: list(p.map(pre,K))
    print('cubes',time.time()-t0,flush=True);O=[]
    with Pool(20) as p:
        for i,x in enumerate(p.imap_unordered(one,J)):
            O.append(x)
            if i%100==99: pd.DataFrame(O).to_parquet(W+'place.parquet');print(i+1,round(time.time()-t0),flush=True)
    pd.DataFrame(O).to_parquet(W+'place.parquet');print('done',time.time()-t0)
