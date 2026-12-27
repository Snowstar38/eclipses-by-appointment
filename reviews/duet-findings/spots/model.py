"""What the lean of an eclipse should be, per unit slope of the starspot wave, for stars that turn the way they are circled.
Two thousand random spotted stars (one to six dark spots, 5-20 degrees across, limb-darkened, spin axis upright on the orbit) are turned and crossed by a dark companion of k times their radius at impact parameter b, and the
eclipse is fitted as measure.py does.  slope = change of the whole star's light per radian of turning.  The ratio lean/slope is negative for a star turning the way its companion moves, positive for one turning against it.
Writes model.csv (k, b, ratio with the clock known, ratio with the shift free, their correlations; spots within 60 degrees of the equator) and prints the same for other spot latitudes and for leaning axes.
Run from the repository root:  python3 reviews/duet-findings/spots/model.py > reviews/duet-findings/spots/model-output.txt   (40 s)"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';N=101;g=np.linspace(-1,1,N);X,Y=np.meshgrid(g,g);r2=X**2+Y**2;I=r2<1;x=X[I].astype('f4');y=Y[I].astype('f4');mu=np.sqrt(1-r2[I]).astype('f4');L0=1-.4*(1-mu)-.25*(1-mu)**2
def stars(n,lo=0,hi=60,lean=0,seed=3):
    """lean = angle (degrees) on the sky between the spin axis and the orbit's; returns faces and slopes"""
    rng=np.random.default_rng(seed);c,s=np.cos(np.radians(lean)),np.sin(np.radians(lean));xs,ys=c*x+s*y,-s*x+c*y;B=np.empty((n,len(x)),'f4');S=np.empty(n)
    for i in range(n):
        m=rng.integers(1,7);la=np.arcsin(rng.uniform(np.sin(np.radians(lo)),np.sin(np.radians(hi)),m))*rng.choice([-1,1],m);l=rng.uniform(0,2*np.pi,m);ra=np.radians(rng.uniform(5,20,m)/2);co=rng.uniform(.2,.8,m)
        def f(d):
            Z=np.ones(len(x),'f4')
            for a,q,r,k in zip(la,l+d,ra,co): Z=np.where(np.cos(a)*np.sin(q)*xs+np.sin(a)*ys+np.cos(a)*np.cos(q)*mu>np.cos(r),1-k,Z)
            return Z*L0
        B[i]=f(0);S[i]=(f(.1).sum()-f(-.1).sum())/.2/B[i].sum()
    return B,S
def ratio(B,S,k,b):
    U=np.sqrt((1+k)**2-b*b);u=np.linspace(-1.02,1.02,61);M=np.array([(x-v*U)**2+(y-b)**2<k*k for v in u]).astype('f4');T=M@L0/L0.sum();d=T.max();T=T/d;dT=np.gradient(T,u);Q=(M@B.T)/B.sum(1)/d
    E=np.c_[T,dT,T*u];f=np.linalg.lstsq(E,Q,rcond=None)[0];c=np.linalg.lstsq(E[:,[0,2]],Q,rcond=None)[0];o=[]
    for a in(c[1]/c[0],f[2]/f[0]): o+=[(a*S).sum()/(S*S).sum(),np.corrcoef(a,S)[0,1]]
    return o
if __name__=='__main__':
    B,S=stars(2000);R=[(k,b)+tuple(ratio(B,S,k,b)) for k in(.1,.15,.2,.3,.4,.5,.7,.85,1.,1.3) for b in(0,.2,.4,.6,.8,.95)]
    t=pd.DataFrame(R,columns=['k','b','ratio','corr','ratio_free','corr_free']).round(3);t.to_csv(H+'model.csv',index=False,lineterminator='\n');print(t.pivot(index='k',columns='b',values='ratio').to_string());print('\nmedian ratio, clock known %.2f, shift free %.2f'%(t.ratio.median(),t.ratio_free.median()))
    print('\nother stars (k, b): ratio with the clock known')
    KB=((.2,.2),(.2,.6),(.5,.2),(.5,.6),(1.,.4))
    for n,a in(('spots 0-60 deg, 700 stars',{}),('spots 0-20 deg',dict(hi=20)),('spots 20-40 deg',dict(lo=20,hi=40)),('spots 40-60 deg',dict(lo=40)),('spots 60-85 deg',dict(lo=60,hi=85)),('axis leaning 30 deg',dict(lean=30)),('axis leaning 60 deg',dict(lean=60)),('axis leaning 90 deg',dict(lean=90)),('turning backwards',dict(lean=180))):
        B,S=stars(700,**a);print('  %-26s'%n,'  '.join('(%.1f, %.1f) %+.2f'%(k,b,ratio(B,S,k,b)[0]) for k,b in KB))
