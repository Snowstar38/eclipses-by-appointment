"""Light of the eight stars from TESS's full-frame cubes, round every main and second eclipse, one aperture of 1.6 px throughout.
python3 cut.py fetch   cutouts into ~/.cache/duet-tipping (4 min, network)      python3 cut.py light   -> light.npz: sector, 0 main or 1 second, eclipse number, BTJD (barycentric at the star), light, error, exposure (d)
TIC 260200526 has an RR Lyrae star's light in the aperture (0.51834 d, some 19 ppt from peak to trough); its shape, a clock that may wander by the week and its size each sector are taken out first."""
import os,sys,glob,re,numpy as np
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../ffi-pixels',H+'../../novelty'];O=os.path.expanduser('~/.cache/duet-tipping/');os.makedirs(O,exist_ok=True)
import ffi_wcs as FW,tess_cube as TC
def earth(t):   # approx barycentric Earth position in light-seconds, t BTJD (good to ~3 s with sun offset ignored)
    n=t+2457000-2451545.0;g=np.radians((357.529+.98560028*n)%360);q=280.459+.98564736*n;L=np.radians((q+1.915*np.sin(g)+.02*np.sin(2*g))%360);R=1.00014-.01671*np.cos(g)-.00014*np.cos(2*g);e=np.radians(23.439);return -499.005*np.array([R*np.cos(L),R*np.sin(L)*np.cos(e),R*np.sin(L)*np.sin(e)])
def delay(t,ra,de): a,d=np.radians(ra),np.radians(de);n=np.array([np.cos(d)*np.cos(a),np.cos(d)*np.sin(a),np.sin(d)]);return n@earth(t)/86400
def lc(fn,ra,de,r=1.6,dx=0,dy=0,cad=30.):
    z=np.load(fn);f=z['f'].astype(float);q=z['q'];t=z['t'];x,y=float(z['x']),float(z['y'])
    B=int(round(cad/(np.median(np.diff(t))*1440)))
    if B>1:
        k=len(t)//B*B;ok=(q==0)&np.isfinite(f).all((0,1));f=np.where(ok,f,np.nan)[:,:,:k].reshape(15,15,-1,B);import warnings;warnings.simplefilter('ignore');g=(ok[:k].reshape(-1,B).sum(1)>=.55*B);f=np.nanmean(f,3)[:,:,g];t=np.array([np.mean(a[b]) if b.any() else np.nan for a,b in zip(t[:k].reshape(-1,B),ok[:k].reshape(-1,B))])[g]
    else: ok=(q==0)&np.isfinite(f).all((0,1));f,t=f[:,:,ok],t[ok]
    t=t+delay(t,ra,de)-delay(t,*z['cr'])
    yy,xx=np.mgrid[:15,:15];R=np.hypot(xx-x,yy-y);m=np.median(f,2);far=(R>4)&(m<np.percentile(m[R>4],40));bg=np.median(f[far],0);c=f-bg;return t,c[np.hypot(xx-x-dx,yy-y-dy)<=r].sum(0),c,bg,(x,y),R
def fetch1(a):
    tic,ra,de,s=a;fn=f'{O}{tic}-{s}.npz'
    if os.path.exists(fn): return s,'have'
    try:
        L=FW.locate(s,ra,de)
        if not L: return s,None
        c,k,x,y=L[0];x0=int(np.clip(round(x)-7,44,2092-15));y0=int(np.clip(round(y)-7,0,2048-15));u=f'{TC.B}tess-s{s:04d}-{c}-{k}-cube.fits';l=TC.layout(u);T=TC.times(u,l);f,_=TC.cutout(u,l,y0,x0,15);w=FW.cube_meta(s,c,k)['wcs'];q=T.get('DQUALITY',T.get('QUALITY'));np.savez(fn,t=(T['TSTART']+T['TSTOP'])/2,q=q,f=f,x=x-x0,y=y-y0,cam=c,ccd=k,cr=[w['CRVAL1'],w['CRVAL2']]);return s,(c,k,round(x),round(y),f.shape[2])
    except Exception as e: return s,'ERR '+repr(e)[:80]
# tic: ra, dec, P, T0 (main), phase of second, half window (d), cadence (min)
DPH={34040424:(1372.6,(.560-.512)/(3918.07-1372.6))}      # second eclipse's phase drifts
STAR={336750115:(334.77692,64.725409,26.5362,20.240,.5265,.75,30),304275486:(275.604086,-68.755095,20.155157,5.0445,.4213,.55,30),260200526:(224.920905,-70.446042,10.384505,7.7239,.5345,.5,20),
 34040424:(358.817805,-27.861579,20.856371,6.2528,.512,.62,30),219205407:(92.833895,-51.466615,6.125314,4.2521,.4976,.32,10),120602501:(337.686861,40.003739,14.86282,6.832,.3144,.4,10),317868165:(110.525423,.632304,12.269883,2.70,.5,.4,10),
 127662305:(217.819344,-43.828171,14.178407,.401519,.5645,.55,10),251113774:(94.942043,-4.509907,8.928426,4.727,.5,.45,10)}
def one(a):
    tic,fn=a;ra,de,P,T0,ph,H,cad=STAR[tic];s=int(re.findall(r'-(\d+)\.',fn)[0]);t,f,c,bg,xy,R=lc(fn,ra,de,cad=cad);ex=np.median(np.diff(t));cad_=max(ex,1/1440);m=np.median(bg);ok=bg<m+8*1.48*np.median(abs(bg-m))+30;t,f=t[ok],f[ok]/np.median(f);O=[]
    if len(t)<50: return O
    sg=1.48*np.median(abs(np.diff(f)))/2**.5
    for k,p in((0,0.),(1,ph)):
        for n in range(int((t[0]-T0)/P-p)-1,int((t[-1]-T0)/P-p)+2):
            tc=T0+(n+p)*P;tc+=(P*DPH[tic][1]*(tc-DPH[tic][0]) if k and tic in DPH else 0);i=abs(t-tc)<H
            if (t[i]<tc-.4*H).sum()<.25*H/cad_ or (t[i]>tc+.4*H).sum()<.25*H/cad_ or (abs(t[i]-tc)<.4*H).sum()<.4*H/cad_: continue
            o=i&(abs(t-tc)>.6*H);q=np.polyfit(t[o]-tc,f[o],1);y=f[i]/np.polyval(q,t[i]-tc);O.append(np.c_[np.full(i.sum(),s),np.full(i.sum(),k),np.full(i.sum(),n),t[i],y,np.full(i.sum(),max(sg,1.0*np.std(y[abs(t[i]-tc)>.6*H]))),np.full(i.sum(),ex)])
    return O
def pulses(w):
    """the RR Lyrae star's pulses out of TIC 260200526's windows"""
    tic=260200526;ra,de,P,T0,ph,_,_=STAR[tic];X=[];f0=1.929224
    for fn in sorted(glob.glob(f'{O}{tic}-*.npz')):
        s=int(re.findall(r'-(\d+)\.',fn)[0]);t,f,c,bg,_,_=lc(fn,ra,de,cad=10);m=np.median(bg);a=((t-T0)/P+.5)%1-.5;b=((t-T0)/P-ph+.5)%1-.5;ok=(bg<m+6*1.48*np.median(abs(bg-m))+30)&(abs(a)*P>.17)&(abs(b)*P>.17);t,f=t[ok],f[ok];y=f/np.array([np.median(f[abs(t-x)<1.2]) for x in t])-1;q=6*1.48*np.median(abs(y));X.append(np.c_[np.full(len(t),s),t,np.clip(y,-q,q)])
    s,t,y=np.concatenate(X).T;A=lambda t,K:np.concatenate([[np.cos(2*np.pi*k*f0*t),np.sin(2*np.pi*k*f0*t)] for k in range(1,K+1)]).T;g=np.floor((t-t.min())/7).astype(int);u=np.unique(g);sh=np.zeros(len(u))
    for _ in range(6):
        c=np.linalg.lstsq(A(t-sh[np.searchsorted(u,g)],8),y,rcond=None)[0];C=[]
        for v in u:
            k=g==v
            if k.sum()<150: C.append((np.nan,0));continue
            G=np.arange(-40,40.1,.5)/1440;Z=np.array([((y[k]-A(t[k]-x,8)@c)**2).sum() for x in G]);j=np.clip(Z.argmin(),2,len(G)-3);q=np.polyfit(G[j-2:j+3]-G[j],Z[j-2:j+3],2);C.append((t[k].mean(),G[j]-q[1]/2/q[0]))
        C=np.array(C);sh=np.clip(C[:,1],-.03,.03)
    C=C[np.isfinite(C[:,0])];sh=lambda x:np.interp(x,*C.T);c=np.linalg.lstsq(A(t-sh(t),14),y,rcond=None)[0];w=w.copy()
    for v in np.unique(w[:,0]): k=s==v;m=A(t[k]-sh(t[k]),14)@c;i=w[:,0]==v;x=w[i,3];w[i,4]-=(m@y[k])/(m@m)*sum(A(x+a*w[i,6]/3-sh(x),14)@c for a in(-1,0,1))/3
    for v in np.unique(w[:,:3],axis=0):
        i=np.flatnonzero((w[:,:3]==v).all(1));tc=T0+(v[2]+(ph if v[1] else 0))*P;o=abs(w[i,3]-tc)>.22
        if o.sum()>=8: q=np.polyfit(w[i][o,3]-tc,w[i][o,4],1);w[i,4]/=np.polyval(q,w[i,3]-tc);r=w[i][o,4]-1;w[i,5]=max(1.48*np.median(abs(np.diff(r)))/2**.5,1.48*np.median(abs(r)))
    return w
def thin(d):
    """TIC 219205407: its main eclipses and one in five of the windows where a second one would fall"""
    _,_,P,T0,ph,_,_=STAR[219205407];k=d[:,1]==0;tc=T0+(d[:,2]+d[:,1]*ph)*P;e=d[(k&(abs(d[:,3]-tc)<.17))|(~k&(abs(d[:,3]-tc)<.12)&(d[:,2]%5==0))];g=np.unique(e[:,:3],axis=0,return_inverse=True)[1].ravel();return e[np.bincount(g)[g]>12]
if __name__=='__main__':
    if sys.argv[1]=='fetch':
        with ThreadPoolExecutor(48) as p:
            for r in p.map(fetch1,[(t,v[0],v[1],s) for t,v in STAR.items() for s in range(1,112)]):
                if r[1]: print(*r,flush=True)
    else:
        Z=dict(np.load(H+'light.npz')) if os.path.exists(H+'light.npz') else {}
        for t in ([int(v) for v in sys.argv[2:]] or STAR):
            with Pool(4) as p: d=np.concatenate([x for y in p.map(one,[(t,f) for f in sorted(glob.glob(f'{O}{t}-*.npz'))]) for x in y])
            Z[str(t)]=pulses(d) if t==260200526 else thin(d) if t==219205407 else d;print(t,len(Z[str(t)]))
        np.savez_compressed(H+'light.npz',**{k:v.round(7) for k,v in Z.items()})
