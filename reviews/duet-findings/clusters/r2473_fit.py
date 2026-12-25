"""R2473 (TIC 308538095) in NGC 2516: Gaia DR4's SB1 orbit and one grazing eclipse per orbit in QLP (sectors 31-95), with M1 and both radii free or on the models at 138 Myr.
Run:  python3 r2473_fit.py"""
import os,sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','long-orbits')];import qlp,r999_fit as F
from scipy.optimize import least_squares,brentq
TIC=308538095;P=11.691987733;T0=2729.8004478;K1,K1E=48.65,1.27;E,EE=.1135,.0242;W,WE=149.1,14.2
def load():
    D=[]
    for s,(t,f) in qlp.allsec(TIC,range(56,99)).items():
        f=f/np.nanmedian(f);n=np.round((t-T0)/P)
        for c in np.unique(n):
            x=t-T0-c*P;w=np.abs(x)<.25;o=w&(np.abs(x)>.08)
            if (x[o]<0).sum()<30 or (x[o]>0).sum()<30 or (np.abs(x)<.06).sum()<20: continue
            y=f[w]/np.polyval(np.polyfit(x[o],f[o],2),x[w])-1;D.append(np.c_[x[w],y])
    n=len(D);D=np.concatenate(D);b=np.floor(D[:,0]/(1/288.)).astype(int);u=np.unique(b);sd=1.4826*np.median(np.abs(D[np.abs(D[:,0])>.08,1]))
    print(n,'eclipses');return np.array([(D[b==j,0].mean(),np.median(D[b==j,1]),1.25*sd/np.sqrt((b==j).sum())) for j in u if (b==j).sum()>5])
def m2(m1,k,e,si): 
    f=1.036149e-7*k**3*P*(1-e*e)**1.5/si**3;return brentq(lambda m:m**3/(m1+m)**2-f,.05,3)
def model(p,x):
    m1,r1,r2,ci,e,w,k,dt,f2=p;si=np.sqrt(1-ci*ci);a=4.2083*P**(2/3)*(m1+m2(m1,k,e,si))**(1/3);w=np.radians(w)
    return -(1-f2)*F.lost(F.track(x-dt,a,e,w,ci,1)if 1 else 0,r1,r2,.27,.25)
F_P=F.P
if __name__=='__main__':
    F.P=P;D=load();c=(1.17,.05);m=np.abs(D[:,0])<.2;D=D[m]
    for name,rp in (('radii free (R1 1.12+-0.10, R2 0.75+-0.10)',(1.12,.10,.75,.10)),('radii on the 138-Myr models',(1.12,.03,.75,.03))):
        def res(p): return np.r_[(D[:,1]-model(p,D[:,0]))/np.maximum(D[:,2],2e-4),(p[0]-c[0])/c[1],(p[1]-rp[0])/rp[1],(p[2]-rp[2])/rp[3],(p[4]-E)/EE,(p[5]-W)/WE,(p[6]-K1)/K1E,(p[8]-.16)/.04]
        best=None
        for ci in (.045,.055,.065):
            q=least_squares(res,[1.17,rp[0],rp[2],ci,E,W,K1,0,.16],x_scale=[.05,.05,.05,.003,.02,10,1,.002,.03],bounds=([.9,.7,.4,0,0,60,40,-.02,.02],[1.5,1.6,1.1,.15,.25,240,57,.02,.4]))
            if best is None or q.cost<best.cost: best=q
        p=best.x;er=np.sqrt(np.diag(np.linalg.pinv(best.jac.T@best.jac)));si=np.sqrt(1-p[3]**2);M2=m2(p[0],p[6],p[4],si);a=4.2083*P**(2/3)*(p[0]+M2)**(1/3)
        chi=2*best.cost;w=np.radians(p[5]);r=lambda s:a*(1-p[4]**2)/(1+s*p[4]*np.sin(w))
        print(name,'| chi2 %.0f for %d points | M1 %.2f R1 %.3f+-%.3f M2 %.2f R2 %.3f+-%.3f i %.2f+-%.2f e %.3f w %.0f K %.1f'%(chi,len(D),p[0],p[1],er[1],M2,p[2],er[2],np.degrees(np.arccos(p[3])),np.degrees(er[3]),p[4],p[5],p[6]))
        print('   closest approach / radii sum: seen eclipse %.3f, the other %.3f'%(r(1)*p[3]/(p[1]+p[2]),r(-1)*p[3]/(p[1]+p[2])))
