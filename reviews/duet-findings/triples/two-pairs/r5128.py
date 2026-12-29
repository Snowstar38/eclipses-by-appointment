"""TIC 258507555 (R5128, G 11.64): two eclipsing pairs on one point of light, 7.7132 d and 0.87067 d.  Gaia DR4 (SB1SB1) reads both the 7.713-d orbit and one of 279.4 d in the bright star's velocities.
Eclipse times of sectors 60 and 73 from the full-frame cubes (3 x 3 pixels), then the 0.87-d pair's clock with and without the light's delay on Gaia's 279-d orbit.  a sin i < 0: the 0.87-d pair moves opposite to the bright star.
Sector 19 is no use: the star sits half a pixel beyond the chip's last column.   python3 reviews/duet-findings/triples/two-pairs/r5128.py > reviews/duet-findings/triples/two-pairs/r5128-output.txt"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,math,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'..',H+'../compact',H+'../pull']
from scipy.optimize import least_squares
import psf
RA,DE=92.7207283,53.3262490;Pp,Pq=7.7132,.8706715
L=[]
for s in(60,73):
    z=psf.frames('258507555',s,RA,DE);c=z['c'].astype(float);t=z['t'];ok=((z['q'].astype(int)&~4096)==0)&np.isfinite(c).all((0,1));c,t=c[:,:,ok],t[ok];x,y=int(round(float(z['x']))),int(round(float(z['y'])))
    bg=np.percentile(c.reshape(-1,c.shape[2]),15,axis=0);f=c[y-1:y+2,x-1:x+2].sum((0,1))-9*bg;m=(t>3286)&(t<3287.6)|(t>3299)&(t<3306.3)|(t>2949.6)&(t<2955.7)|(t<2938);L.append((s,t[~m],(f/np.median(f))[~m]))
def ltt(t,P=279.416,Tp=912.497,e=.0946,w=269.635):   # au of the bright star's distance, in units of a1 sin i
    M=2*np.pi*(t-Tp)/P;E=M+e*np.sin(M)
    for _ in range(8):E=M+e*np.sin(E)
    f=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return (1-e*np.cos(E))*np.sin(f+np.radians(w))
def times(P,T0,h,other):
    ev=[]
    # template from folding with free smooth trapezoid
    for it in range(1):
        out=[]
        for s,t,f in L:
            for k in np.arange(np.ceil((t[0]-T0)/P),(t[-1]-T0)/P):
                x=T0+k*P;m=abs(t-x)<h*2.6
                if (abs(t-x)<h).sum()<h*2/(200/86400)*.8 or ((t>x+h)&m).sum()<8 or ((t<x-h)&m).sum()<8: continue
                if other is not None and abs((x-other[1])/other[0]-np.round((x-other[1])/other[0]))*other[0]<.14+h: continue
                out.append((s,k,x,t[m],f[m]))
        def shape(p,d):
            o=0
            for u in np.linspace(-.4,.4,5)*200/86400:o=o+np.clip((p[1]/2-abs(d+u))/(p[2]*p[1]/2),0,1)
            return 1-p[0]*o/5
        def tim(sh,a):
            s,k,x,t,f=a
            def r(p): m=shape(sh,t-x-p[0]);V=np.c_[m,m*(t-x)];c=np.linalg.lstsq(V,f,rcond=None)[0];return V@c-f
            g=[least_squares(r,[d],x_scale=.002) for d in(-.006,0,.006)];b=min(g,key=lambda q:q.cost);sd=np.sqrt(2*b.cost/(len(t)-3));return b.x[0],sd/np.sqrt((b.jac**2).sum())
        sh=[.05 if P>2 else .015,h*1.6,.5]
        for _ in range(3):
            tt=[tim(sh,a) for a in out]
            def R(p): 
                o=[]
                for a,(d,_) in zip(out,tt):
                    m=shape(p,a[3]-a[2]-d);V=np.c_[m,m*(a[3]-a[2])];c=np.linalg.lstsq(V,a[4],rcond=None)[0];o.append(V@c-a[4])
                return np.concatenate(o)
            sh=least_squares(R,sh,bounds=([.001,h*.3,.05],[.3,h*3,1]),x_scale=[.01,.02,.2]).x
    return sh,np.array([(a[0],a[1],a[2]+d,e) for a,(d,e) in zip(out,tt)])
def fit(ev,name):
    n,t,e=ev[:,1],ev[:,2],ev[:,3];res=[]
    lt=ltt(t)*499.005/86400
    for col,X in(('line',np.c_[np.ones(len(n)),n]),('line+orbit',np.c_[np.ones(len(n)),n,lt])):
        c,*_=np.linalg.lstsq(X/e[:,None],t/e,rcond=None);r=(t-X@c)/e;C=np.linalg.inv((X/e[:,None]).T@(X/e[:,None]));print(name,col,'chi2 %.1f / %d'%((r**2).sum(),len(t)-X.shape[1]),'P %.7f'%c[1],('a sin i = %.3f +- %.3f au'%(c[2],C[2,2]**.5) if X.shape[1]>2 else ''))
if __name__=='__main__':
    shp,a=times(Pp,2948.766,.09,None);print('7.713 d: depth %.3f, %.1f h; times'%(shp[0],shp[1]*24),a[:,2].round(4));fit(a,'7.713 d, primaries')
    shq,b=times(Pq,2948.44,.045,(Pp,2948.766));print('0.871 d: depth %.4f, %.1f h, one time +- %.1f min'%(shq[0],shq[1]*24,b[:,3].mean()*1440));fit(b,'0.871 d, primaries')
    shr,r=times(Pq,2948.44+Pq/2,.045,(Pp,2948.766));print('0.871 d, second eclipses: depth %.4f'%shr[0]);fit(r,'0.871 d, seconds')
    n=np.r_[b[:,1],r[:,1]+.5];t=np.r_[b[:,2],r[:,2]];e=np.r_[b[:,3],r[:,3]]*1.15;k=np.r_[np.zeros(len(b)),np.ones(len(r))];out=[]
    def go(l):
        X=np.c_[1+0*n,n,k] if l is None else np.c_[1+0*n,n,k,l];c=np.linalg.lstsq(X/e[:,None],t/e,rcond=None)[0];C=np.linalg.inv((X/e[:,None]).T@(X/e[:,None]));return (((t-X@c)/e)**2).sum(),c[-1],C[-1,-1]**.5
    q=go(ltt(t)*499.005/86400);print('both kinds: straight chi2 %.1f / %d, on the orbit %.1f, a sin i %.2f +- %.2f au'%(go(None)[0],len(t)-3,*q))
    print('the same with the orbit turned by 45 deg steps (chi2, a sin i):',[tuple(round(float(v),2) for v in go(ltt(t,Tp=912.497+x*279.416/8)*499.005/86400)) for x in range(1,8)])
