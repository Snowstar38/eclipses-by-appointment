"""R1511's whole eclipses timed one by one on QLP's SAP flux (sectors 17-85, clocks corrected): one trapezoid a kind, a quadratic baseline each.  Writes r1511-events.csv for triples/etv_nbody.py.
Run from the repository root:  python3 reviews/duet-findings/timing/r1511_events.py   (network, seconds)"""
import os,sys,csv,numpy as np;os.environ['OMP_NUM_THREADS']='1'
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','long-orbits')]
import qlp
from time_offsets import correction_min
tic,P,T0,ph,RA,DE=452919476,11.09072,2869.0420,.5985,8.356292,58.608667;L=qlp.allsec(tic);out=[]
def shp(x,dt,T,q): n=max(1,int(round(dt/.0035)));return sum(np.clip((T/2-np.abs(x+((i+.5)/n-.5)*dt))/(T/2*(1-q)),0,1) for i in range(n))/n
for kind,off in(('P',0),('S',ph)):
    W=[]
    for s,(t,f) in L.items():
        dt=np.median(np.diff(t))
        for n in range(int((t[0]-T0)/P)-2,int((t[-1]-T0)/P)+2):
            m=T0+(n+off)*P;k=abs(t-m)<.42;d=t[k]-m
            if (abs(d)<.12).sum()<.24/dt*.8 or (d<-.17).sum()<4 or (d>.17).sum()<4: continue
            y=f[k]/np.median(f[k]);W.append((s,n,d,y,dt,1.4826*np.median(abs(np.diff(y)))/1.41))
    def res(p,full=0):
        o=[(lambda A:(y-A@np.linalg.lstsq(A,y,rcond=None)[0])/e)(np.c_[np.ones(len(x)),x,x*x,-shp(x-p[2+i],dt,*p[:2])]) for i,(s,n,x,y,dt,e) in enumerate(W)];return o if full else np.concatenate(o)
    f=min((least_squares(res,[T,.2]+[d]*len(W),bounds=([.1,0]+[-.12]*len(W),[.5,.95]+[.12]*len(W)),x_scale=[.02,.2]+[.003]*len(W),loss='soft_l1',diff_step=1e-3) for T in(.25,.32) for d in(0,.015,-.015)),key=lambda z:z.cost)
    e=np.sqrt(np.diag(np.linalg.pinv(f.jac.T@f.jac)));R=res(f.x,1);print(kind,'T14 %.2f h'%(f.x[0]*24),2*f.cost/len(f.fun))
    for i,(s,n,x,y,dt,_e) in enumerate(W):
        t=T0+(n+off)*P;cc=correction_min(np.array([s]),np.array([t]),RA,DE,tic=str(tic))[0];out.append(dict(sector=s,kind='pri' if kind=='P' else 'sec',cycle=n,btjd='%.5f'%(t+f.x[2+i]-cc/1440),err_min='%.3f'%(e[2+i]*1440*max(1,np.std(R[i]))),source='QLP'))
w=csv.DictWriter(open(os.path.join(H,'r1511-events.csv'),'w',newline=''),out[0].keys(),lineterminator='\n');w.writeheader();w.writerows(sorted(out,key=lambda q:float(q['btjd'])))
