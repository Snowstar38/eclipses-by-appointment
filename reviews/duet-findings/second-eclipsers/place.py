"""Where the second signal comes from: full-frame-image cutouts (17 x 17 pixels) of up to three sectors per candidate in refined.csv.
Every pixel's light, with the row's own eclipses cut out and a 1.2-d running median taken off, is regressed on the second signal's fold from the target aperture's neighbourhood (the box between its mid-eclipse and out-of-eclipse phases);
the image of the slopes is the light that dims. Its centre (a 2-D Gaussian on the 7 x 7 pixels about its peak within 6 pixels) is compared with the centre of the same fit to the row's own eclipse image where the sector holds one, else with the target's catalogue position.
Writes placement.csv and images.npz.  Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/place.py"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,warnings,numpy as np,pandas as pd
from multiprocessing import Pool
from scipy.optimize import least_squares
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','ffi-pixels'),os.path.join(H,'..','novelty')]
import search as S,tess_cube as TC,ffi_wcs as W
h=8;SZ=2*h+1
def gauss(im,rc,rad=6.):
    yy,xx=np.mgrid[:SZ,:SZ];g=im.copy();g[np.hypot(yy-rc[0],xx-rc[1])>rad]=-np.inf;j=np.unravel_index(np.argmax(g),g.shape);k=(np.abs(yy-j[0])<=3)&(np.abs(xx-j[1])<=3)
    f=lambda p:(p[0]*np.exp(-((yy[k]-p[1])**2+(xx[k]-p[2])**2)/2/p[3]**2)+p[4]-im[k])/max(im[j],1e-9)
    q=least_squares(f,[im[j],*j,.9,0],loss='soft_l1',f_scale=.05);return q.x[1],q.x[2],q.x[3],q.x[0]
def med(y,t,ok):
    out=np.empty_like(y)
    for i in range(y.shape[0]): out[i]=S.rmed(t,y[i],ok)
    return out
def one(a):
    r,s,own=a
    try:
        cam,ccd,col,row=W.locate(s,own['ra'],own['dec'])[0];r0,c0=int(round(row))-h,int(round(col))-h;url=f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits';L=TC.layout(url);fl,_=TC.cutout(url,L,r0,c0,SZ);d=TC.times(url,L)
        t=(d['TSTART']+d['TSTOP'])/2;q=d.get('DQUALITY',d.get('QUALITY'));f=fl.astype(float);ok=(q==0)&np.isfinite(f).all(axis=(0,1))&(t>0);t=t[ok];f=f[:,:,ok].reshape(SZ*SZ,-1)
        if s>55: n=len(t)//9*9;t=t[:n].reshape(-1,9).mean(1);f=f[:,:n].reshape(SZ*SZ,-1,9).mean(2)      # 30-min bins
        elif s>26: n=len(t)//3*3;t=t[:n].reshape(-1,3).mean(1);f=f[:,:n].reshape(SZ*SZ,-1,3).mean(2)
        f=f-np.percentile(f,8,axis=0);rc=(row-r0,col-c0);me=S.mask(t,own['P'],own['T0'],own['dur'],own['ps']);g=np.diff(t)>.4;ed=np.zeros(len(t),bool)
        for e in np.r_[t[0],t[1:][g],t[:-1][g],t[-1]]: ed|=np.abs(t-e)<.3
        ph=((t-r['T2'])/r['P2']+.5)%1-.5;w=r['w2'];ok=~me&~ed;i=ok&(np.abs(ph)<w*.3);o=ok&(np.abs(ph)>w*.75)&((np.abs(np.abs(ph)-.5)>w*.75)|(r['w2']>.3))
        z=f-med(f,t,ok&(np.abs(ph)>w*.6));diff=(z[:,o].mean(1)-z[:,i].mean(1)).reshape(SZ,SZ);err=(z[:,o].std(1)*np.sqrt(1/i.sum()+1/o.sum())).reshape(SZ,SZ);mean=f[:,ok].mean(1).reshape(SZ,SZ)
        y,x,sg,A=gauss(diff,rc);p=(int(np.clip(round(y),0,SZ-1)),int(np.clip(round(x),0,SZ-1)));sn=diff[p]/err[p]
        ph1=((t-own['T0'])/own['P']+.5)%1-.5;hw=.25*(own['dur'] if own['dur']==own['dur'] else 4)/24;i1=~ed&(np.abs(ph1*own['P'])<hw);o1=~me&~ed;res=dict(oy=np.nan,ox=np.nan,own_sn=np.nan);ref=rc
        if i1.sum()>=2:
            z1=f-med(f,t,~me&~ed);d1=(z1[:,o1].mean(1)-z1[:,i1].mean(1)).reshape(SZ,SZ);e1=(z1[:,o1].std(1)/np.sqrt(i1.sum())).reshape(SZ,SZ);oy,ox,_,_=gauss(d1,rc,3.);p1=(int(np.clip(round(oy),0,SZ-1)),int(np.clip(round(ox),0,SZ-1)));sn1=d1[p1]/e1[p1]
            res=dict(oy=oy-rc[0],ox=ox-rc[1],own_sn=sn1);
            if sn1>8: ref=(oy,ox)
        yy,xx=np.mgrid[:SZ,:SZ];ap=np.hypot(yy-rc[0],xx-rc[1])<=1.6
        return dict(row_id=r['row_id'],sector=s,P2=r['P2'],sn=sn,dy=y-rc[0],dx=x-rc[1],off_px=np.hypot(y-rc[0],x-rc[1]),off_own=np.hypot(y-ref[0],x-ref[1]) if ref is not rc else np.nan,sig=sg,ap_ppt=1e3*diff[ap].sum()/mean[ap].sum(),peak_ppt=1e3*diff[p]/mean[p],**res),diff
    except Exception as ex: return dict(row_id=r['row_id'],sector=s,note=repr(ex)[:80]),None
if __name__=='__main__':
    c=pd.read_csv(os.path.join(H,'refined.csv'));c=c[c.cand];E=S.ephem();J=[]
    for r in c.to_dict('records'):
        P,T0,du,ps=E[int(r['tic'])];own=dict(P=P,T0=T0,dur=du,ps=ps,ra=S.C.ra_deg[r['row_id']],dec=S.C.dec_deg[r['row_id']]);J+=[(r,int(s),own) for s in str(r['sectors']).split()[-3:]]
    with Pool(12) as p: R=p.map(one,J,chunksize=1)
    d=pd.DataFrame([a for a,_ in R]).round(4);d.to_csv(os.path.join(H,'placement.csv'),index=False);np.savez_compressed(os.path.join(H,'images.npz'),**{f"{a['row_id']}_{a['sector']}":b.astype(np.float32) for a,b in R if b is not None});print(len(d),'star-sectors,',d.sn.notna().sum() if 'sn' in d else 0,'placed')
