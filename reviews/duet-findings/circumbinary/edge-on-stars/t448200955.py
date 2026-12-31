"""TIC 448200955: its own eclipse every 27.332 d timed, and the 1.794-d eclipses in its light placed on the pixels and matched to Gaia's stars.   python3 t448200955.py > t448200955-output.txt (1 min)
t448200955-neighbours.csv: ../t408342294/neighbours.py 208.94 -70.8212 5846040755804021888"""
import os,sys,datetime as DT,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../';sys.path[:0]=[R+'triples/tipping',R+'ffi-pixels',R+'novelty'];import cut as lk,ffi_wcs as FW
from concurrent.futures import ThreadPoolExecutor
RA,DE,TIC=208.94,-70.8212,448200955;S=(11,38,39,65,99,100,101);P,T0=1.793802,4074.5913;WD=[1619.7425,2357.7081,2385.0413,4052.2958,4079.6288,4106.9589]
with ThreadPoolExecutor(7) as p: list(p.map(lk.fetch1,[(TIC,RA,DE,s) for s in S]))
trap=lambda x,w,g:np.clip((w/2-abs(x))/(g*w)+.5,0,1);N=np.genfromtxt(H+'t448200955-neighbours.csv',delimiter=',',names=True);NM=[l.split(',')[3] for l in open(H+'t448200955-neighbours.csv')][1:];Q=np.zeros(len(N));C=[];W=[];m=0
for s in S:
    t,y,c,bg,*_=lk.lc(os.path.expanduser(f'~/.cache/duet-tipping/{TIC}-{s}.npz'),RA,DE,cad=30. if s<30 else 10.);ok=bg<np.median(bg)+6*1.48*np.median(abs(bg-np.median(bg)))+20;t,y=t[ok],y[ok];f=y/np.array([np.percentile(y[abs(t-a)<1.],65) for a in t]);k=np.min([abs(t-a) for a in WD],0)>.35;x=t[k];G=np.arange(-.03,.0301,.0005);X=[]
    for d in G: q=(x-T0-d+P/2)%P-P/2;j=abs(q)<.2;A=np.c_[np.ones(j.sum()),trap(q[j],.085,.7)];z=np.linalg.lstsq(A,f[k][j],rcond=None)[0];X.append(((f[k][j]-A@z)**2).sum())
    X=np.array(X);i=int(np.clip(X.argmin(),6,len(G)-7));q=np.polyfit(G[i-6:i+7]-G[i],X[i-6:i+7]/(X[i]/j.sum()),2);C.append((s,x.mean(),G[i]-q[1]/2/q[0],1/q[0]**.5))
    g=f.copy();sh=C[-1][2];q=(t-T0-sh+P/2)%P-P/2;far=k&(abs(q)<.2);z=np.linalg.lstsq(np.c_[np.ones(far.sum()),trap(q[far],.085,.7)],f[far],rcond=None)[0];g=f-z[1]*trap(q,.085,.7)
    for a in WD:
        k=abs(t-a)<.4
        if k.sum()<12: continue
        T=np.arange(-.03,.0301,.0015);X=[]
        for d in T: A=np.c_[np.ones(k.sum()),t[k]-a,trap(t[k]-a-d,.14,.45)];z=np.linalg.lstsq(A,g[k],rcond=None)[0];X.append((((g[k]-A@z)**2).sum(),-z[2]*1e3))
        X=np.array(X);i=int(np.clip(X[:,0].argmin(),5,len(T)-6));q=np.polyfit(T[i-5:i+6]-T[i],X[i-5:i+6,0]/(X[i,0]/k.sum()),2);W.append((s,a+T[i]-q[1]/2/q[0],max(1/max(q[0],1)**.5,.0007),X[i,1]))
    z=np.load(os.path.expanduser(f'~/.cache/duet-tipping/{TIC}-{s}.npz'));f=z['f'].astype(float);t=z['t'];q=(z['q']==0)&np.isfinite(f).all((0,1));f,t=f[:,:,q],t[q];x,y=float(z['x']),float(z['y']);n=np.round((t-T0-sh)/P).astype(int);d=t-T0-sh-n*P;far=np.min([abs(t-a) for a in WD],0)>.35;D=[]
    for u in np.unique(n):
        i,o=far&(n==u)&(abs(d)<.03),far&(n==u)&(abs(d)>.08)&(abs(d)<.25)
        if i.sum()>1 and o.sum()>5: D.append(f[:,:,o].mean(2)-f[:,:,i].mean(2))
    D=np.mean(D,0);yy,xx=np.mgrid[:15,:15];w=np.hypot(xx-x,yy-y)<2.6;D-=np.median(D[~w]);v=np.clip(D,0,None)*w;cx,cy=(v*xx).sum()/v.sum()-x,(v*yy).sum()/v.sum()-y;w_=FW.cube_meta(s,int(z['cam']),int(z['ccd']))['wcs'];x0,y0=FW.sky2pix(w_,RA,DE);o=np.array([FW.sky2pix(w_,RA+r['east_arcsec']/3600/np.cos(np.radians(DE)),DE+r['north_arcsec']/3600) for r in N])-(x0,y0);Q+=((o-(cx,cy))**2).sum(1);m+=1
C=np.array(C);n=np.round((C[:,1]-T0)/P);A=np.c_[np.ones(len(n)),n]/C[:,3][:,None];c=np.linalg.lstsq(A,C[:,2]/C[:,3],rcond=None)[0];print('1.794-d eclipses: P %.6f; off a steady clock, minutes:'%(P+c[1]),[(int(a[0]),round(1440*(a[2]-c[0]-c[1]*b),1),'+- %.1f'%(1440*a[3])) for a,b in zip(C,n)])
W=np.array(W);n=np.round((W[:,1]-W[0,1])/27.33205);A=np.c_[np.ones(len(n)),n]/W[:,2][:,None];c,*_=np.linalg.lstsq(A,(W[:,1]-W[0,1])/W[:,2],rcond=None);er=np.linalg.inv(A.T@A)[1,1]**.5;print('the star\'s own eclipse: P %.5f +- %.5f, epoch %.4f, 3.4 h, depths'%(c[1],er,W[0,1]+c[0]),W[:,3].round(1).tolist(),'ppt; off the clock, minutes:',(1440*(W[:,1]-W[0,1]-c[0]-c[1]*n)).round(1).tolist())
print('next:',[(DT.datetime(2014,12,8,12)+DT.timedelta(days=float(W[0,1]+c[0]+k*c[1]))).strftime('%Y-%m-%d %H:%M') for k in range(102,106)])
print('Gaia stars nearest to the 1.794-d light (rms over %d sectors, pixels):'%m);j=np.argsort(Q);i0=NM.index(str(5846040755804021888))
for i in list(j[:7])+[i0]: print(f'  {(Q[i]/m)**.5:.2f}  {NM[i]}  G {N["phot_g_mean_mag"][i]:.2f}  {N["sep_arcsec"][i]:.1f}" off ({N["east_arcsec"][i]:+.1f}, {N["north_arcsec"][i]:+.1f})')
