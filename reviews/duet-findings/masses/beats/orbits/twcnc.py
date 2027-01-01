"""TW Cancri's hidden star vibrates: are the waves gone in total eclipse, and do they come early and late with the 70.76-d orbit?   LIGHT=cache python3 twcnc.py"""
import glob,os,sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../../';sys.path[:0]=[R+'triples/giants/pairs',R+'triples/tipping',R+'ffi-pixels',R+'novelty']
import inner as I,cut as lk
r='G602772619608485120';ra,de=127.405474,12.455607;P=70.7598;TH=2238.90   # middle of an eclipse that hides the companion
Q=[]
for fn in sorted(glob.glob(I.C+'lc*/*.npz')):
    Z=np.load(fn)
    if r not in Z.files: continue
    a,b,bg,g=I.light(Z[r].astype(float),Z[r+'|xy']);T=Z['t'];T=T+lk.delay(T,ra,de)-lk.delay(T,*Z['cr']);a=a/np.percentile(a,80);ok=bg<np.median(bg)+6*I.mad(bg);Q.append((int(os.path.basename(fn).split('-')[0]),T[ok],a[ok]))
FR=[11.232,17.878,10.992,9.234,11.366,18.862]
# 1. in total eclipse: sines beside a parabola, the flat floor alone
print('wave at 11.232 a day, ppt of all light:')
for s,T,a in Q:
    d=(T-TH+P/2)%P-P/2;k=abs(d)<.50
    if k.sum()>30:
        for nm,kk in(('hidden',k),):
            if kk.sum()<20: continue
            t=T[kk]-T[kk].mean();A=np.c_[np.ones(len(t)),t,t*t,np.cos(2*np.pi*FR[0]*T[kk]),np.sin(2*np.pi*FR[0]*T[kk])];c=np.linalg.lstsq(A,a[kk],rcond=None)[0];z=a[kk]-A@c;e=np.sqrt(z.var()*2/len(t));print('  s%d %s %.2f +- %.2f (%d points)'%(s,nm,1e3*np.hypot(*c[3:]),1e3*e,len(t)))
# 2. the beats
X=[];Y=[];S=[]
for s,T,a in Q:
    d=(T-TH+P/2)%P-P/2;o=abs(d)>1.25;T,a=T[o],a[o];f=(T-TH)/P%1;o=abs(f-.5)*P>1.25;T,a=T[o],a[o]
    for seg in np.split(np.arange(len(T)),np.flatnonzero(np.diff(T)>.3)+1):
        if len(seg)<60: continue
        t=T[seg];n=max(4,int(np.ptp(t)/1.0));u=(t-t.mean())/np.ptp(t)*2;L=np.polynomial.legendre.legvander(u,n);q=np.linalg.qr(L)[0];y=a[seg]-q@(q.T@a[seg]);k=abs(y)<5*I.mad(y);X.append(t[k]);Y.append(y[k]);S.append(np.full(k.sum(),s))
T=np.concatenate(X);Y=np.concatenate(Y);S=np.concatenate(S);tc=2400.
def lag(t,A,B): return (A*np.cos(2*np.pi*(t-TH)/P)+B*np.sin(2*np.pi*(t-TH)/P))/86400.   # A: seconds late when it is behind
def des(F,A,B): x=T-tc-lag(T,A,B);return np.concatenate([[np.cos(2*np.pi*f*x),np.sin(2*np.pi*f*x)] for f in F]).T
F=[]
res=Y.copy()
for f0 in FR:
    g=np.arange(f0-.02,f0+.02,2e-5);p=[abs((res*np.exp(-2j*np.pi*f*(T-tc))).mean()) for f in g];F.append(g[int(np.argmax(p))]);D=des(F,0,0);res=Y-D@np.linalg.lstsq(D,Y,rcond=None)[0]
def solve(A,B,F,it=6):
    F=np.array(F,float)
    for _ in range(it):
        D=des(F,A,B);c=np.linalg.lstsq(D,Y,rcond=None)[0];x=T-tc-lag(T,A,B);J=[2*np.pi*x*(-c[2*i]*np.sin(2*np.pi*f*x)+c[2*i+1]*np.cos(2*np.pi*f*x)) for i,f in enumerate(F)];M=np.c_[D,np.array(J).T];q=np.linalg.lstsq(M,Y,rcond=None)[0];F=F+np.clip(q[len(c):],-2e-4,2e-4)
    D=des(F,A,B);c=np.linalg.lstsq(D,Y,rcond=None)[0];return ((Y-D@c)**2).sum(),F,c
b=(1e9,)
for A in range(-240,241,30):
    for df in np.arange(-3,4)*7e-4:
        v=solve(A,0,np.r_[F[0]+df,F[1:]],3)
        if v[0]<b[0]: b=(v[0],A,v[1])
F=b[2];s2=b[0]/(len(Y)-20);print('start: %d s, waves'%b[1],np.round(F,5),'noise %.2f ppt'%(np.sqrt(s2)*1e3))
for A in range(-240,241,40): print(A,round(solve(A,0,F)[0]/s2-len(Y),1),end=' | ')
g=[(solve(A,B,F,4)[0]/s2,A,B) for A in range(b[1]-60,b[1]+61,15) for B in range(-60,61,20)];m=np.array(g);K=np.c_[np.ones(len(m)),m[:,1],m[:,2],m[:,1]**2,m[:,2]**2,m[:,1]*m[:,2]];c=np.linalg.lstsq(K,m[:,0],rcond=None)[0];H2=np.array([[2*c[3],c[5]],[c[5],2*c[4]]]);x=-np.linalg.solve(H2,c[1:3]);e=np.sqrt(np.diag(np.linalg.inv(H2/2)));print('\nlate when behind %.0f +- %.0f s, out of step %.0f +- %.0f s'%(x[0],e[0],x[1],e[1]))
v=solve(*x,F);print('waves',[(round(f,5),round(1e3*np.hypot(v[2][2*i],v[2][2*i+1]),2)) for i,f in enumerate(v[1])],'chi2 gain over no swing',round(solve(0,0,F)[0]/s2-v[0]/s2,1))
K1,eK=37.595,.592;a1=K1*P*86400/2/np.pi/299792.458;q=x[0]/a1;f=1.0361e-7*K1**3*P;print('giant swings %.0f s, so giant/hidden star = %.3f +- %.3f'%(a1,q,np.hypot(e[0]/a1,q*eK/K1)));M2=f*(1+q)**2;print('hidden star %.2f, giant %.2f Msun'%(M2,M2*q),'errors about %.2f %.2f'%(M2*np.hypot(2*e[0]/a1/(1+q),3*eK/K1),M2*q*np.hypot((1/q+2/(1+q))*e[0]/a1,3*eK/K1)))
# 3. one sector left out at a time
T0_,Y0_,S0_=T,Y,S;O=[]
for s in sorted(set(S0_)):
    k=S0_!=s;T,Y=T0_[k],Y0_[k];g=[(solve(A,0,F,4)[0]/s2,A) for A in range(60,241,30)];p=np.polyfit([x[1] for x in g],[x[0] for x in g],2);O.append(-p[1]/2/p[0]);print('without s%d: %.0f s'%(s,O[-1]))
n=len(O);print('by sectors +- %.0f s'%np.sqrt((n-1)/n*((np.array(O)-np.mean(O))**2).sum()))
