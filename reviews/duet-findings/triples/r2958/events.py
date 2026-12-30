"""R2958 (TIC 54871511): the middle, length and depth of every TESS eclipse, sectors 8 to 99.  python3 events.py -> events.csv (network, 1 min)"""
import sys,os,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../masses/beats/orbits']
import light as L
from scipy.optimize import least_squares
Z=L.all_light(54871511,130.639366,-6.593058)
P,T=6.98393319,1526.413
def shape(t,p): t0,h,w,d,c1,c2=p;x=np.abs(t-t0);y=np.clip((h-x)/max(w,1e-3),0,1);return (1-d*y)
E=[]
for s,(x,f) in sorted(Z.items()):
    f=f/np.median(f)
    for j,off in ((0,0.),(1,.500332*P)):
        for k in range(int((x[0]-T-off)/P)-1,int((x[-1]-T-off)/P)+2):
            c=T+off+k*P;q=abs(x-c)<.3
            if q.sum()<20 or (abs(x[q]-c)<.08).sum()<4 or (x[q]<c-.12).sum()<4 or (x[q]>c+.12).sum()<4: continue
            t,y=x[q],f[q];dt=np.median(np.diff(x))
            def m(p):
                tt=(t[:,None]+np.linspace(-1/3,1/3,3)*dt).ravel();b=shape(tt,p).reshape(-1,3).mean(1);u=t-c;A=np.c_[b,b*u,b*u*u];g=np.linalg.lstsq(A,y,rcond=None)[0];return A@g-y
            z=least_squares(m,[c,.09,.07,.28 if j==0 else .15,0,0],bounds=([c-.05,.05,.01,.02,-1,-1],[c+.05,.13,.13,.6,1,1]),x_scale=[.005,.01,.01,.05,1,1]);r=z.fun;C=np.linalg.pinv(z.jac.T@z.jac)*r.var();E.append(dict(s=s,j=j,k=k,t=z.x[0],et=max(np.sqrt(C[0,0]),1e-4),h=2*z.x[1]*24,eh=48*np.sqrt(C[1,1]),d=z.x[3]*1e3,ed=1e3*np.sqrt(C[3,3])))
e=pd.DataFrame(E);print(e.round(4).to_string());e.round(7).to_csv(H+'events.csv',index=False,lineterminator='\n')
