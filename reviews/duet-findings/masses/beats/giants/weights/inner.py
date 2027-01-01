"""A second swing in the beats: does the vibrating star itself circle something closer?   python3 inner.py 1835916382386929536 > inner-output.txt   (1 min; the light caches of beats.py)
All waves ask for one swing in time; then each wave alone, each sector left out, and a hump tied to TESS's own sectors, which an instrument could make."""
import beats as T,sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');np.set_printoptions(legacy='1.25')
g=sys.argv[1];D=T.get();o=T.rows().loc[g];k0=pd.read_csv(T.H+'beats.csv',dtype={'gaia_dr4':str}).set_index('gaia_dr4').ratio[g]
S=T.Star(D[g],o);f=S.extract(30,k0,70);f,k,c,r,X,V=S.solve(f,k0,it=10,freek=True);m=len(f);am=np.hypot(c[:m],c[m:]);x=S.t+k*S.z-S.tm;ph=2*np.pi*np.outer(x,f);att=np.sinc(np.outer(S.tx,f));C=np.cos(ph)*att;Q=np.sin(ph)*att;G=(-Q*c[:m]+C*c[m:])*2*np.pi;sw=np.sqrt(S.w)[:,None];B=np.c_[C,Q,G*x[:,None],(G*f).sum(1)*S.z]*sw;DD=G*f*sw;y=r*sw[:,0];one=DD.sum(1)
def fit(A,i=slice(None)):
    b=B[i];b=b[:,(b**2).sum(0)>1e-9*(B**2).sum(0)];q=np.linalg.qr(b)[0];A=A[i]-q@(q.T@A[i]);v=y[i]-q@(q.T@y[i]);N=A.T@A;d=np.linalg.solve(N,A.T@v);red=(v**2).sum()/len(v);return d*86400,np.sqrt(np.diag(np.linalg.inv(N))*red)*86400,d@(A.T@v)/red
cs=lambda Dj,P:np.c_[Dj*np.cos(2*np.pi*(S.t-S.tm)/P),Dj*np.sin(2*np.pi*(S.t-S.tm)/P)]
q=np.linalg.qr(B)[0];v=y-q@(q.T@y);red=(v**2).sum()/len(v);F=np.arange(1/100.,1/5.,.1/S.span);O=[]
for w in F: A=cs(one,1/w);A=A-q@(q.T@A);d=np.linalg.solve(A.T@A,A.T@v);O.append((d@(A.T@v)/red,np.hypot(*d)*86400))
O=np.array(O);pk=sorted([i for i in range(1,len(F)-1) if O[i,0]>O[i-1,0] and O[i,0]>=O[i+1,0]],key=lambda i:-O[i,0])
print('Gaia DR4',g,m,'waves, sectors',np.unique(S.s).tolist());print('best periods (d), gain in chi2 over the scatter, swing (s):');[print('  %.3f  %.1f  %.1f'%(1/F[i],*O[i])) for i in pk[:12]]
far=[i for i in pk if not 18<1/F[i]<36];print('best outside 18-36 d: %.3f d, gain %.1f'%(1/F[far[0]],O[far[0],0]));P=1/F[pk[0]];d,e,gn=fit(cs(one,P));print('at %.2f d: %.1f +- %.1f s'%(P,np.hypot(*d),e.mean()));print('each wave alone (a day, ppt): cos, sin, error (s)')
for j in np.argsort(-am)[:9]: a,b,_=fit(cs(DD[:,j],P));print('  %.4f %.3f: %6.1f %6.1f +- %.1f'%(f[j],am[j]*1e3,*a,b.mean()))
for s in np.unique(S.s): a,b,h=fit(cs(one,P),S.s!=s);print('  without sector %d: %.1f %.1f, gain %.1f'%(s,*a,h))
mid=np.zeros(len(S.t))
for s in np.unique(S.s): i=S.s==s;t=S.t[i];u=(t-(t.min()+t.max())/2)/13.;mid[i]=u*u-1/3
a,b,h=fit((one*mid)[:,None]);print('one and the same hump in every sector instead: %.0f +- %.0f s, gain %.1f'%(a[0],b[0],h))
M=float(sys.argv[2]) if len(sys.argv)>2 else 2.99;at=(M*(P/365.25)**2)**(1/3)*499.005;print('a hidden pair of %.2f suns on this orbit spans %.0f s, so the unseen star weighs at least %.2f and the vibrating one at most %.2f'%(M,at,M*np.hypot(*d)/at,M*(1-np.hypot(*d)/at)))
