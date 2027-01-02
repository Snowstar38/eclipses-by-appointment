"""V1375 Orionis's clock from Hipparcos (1990-93) and ASAS-3 (2001-09), with TESS's eclipse of November 2020 as the start and orion.py's two discs as the shape.   python3 old_light.py > old-light-output.txt   (20 s)
hipparcos.csv, asas3.csv: the nights as Fable pulled them.  The depth is free in each colour; the giant's own flicker goes into the errors, a night at a time."""
import numpy as np,orion as R,datetime
i=np.radians(81.67);r1,r2=.2078,.2078*.2005;T0=2181.590
g=np.linspace(-7,7,561)
def prof(front): z=R.where(g,0. if not front else 0.,R.P0,i);return z
def sky(t,Tc,P): return R.where(t,Tc,P,i)
def behind(t,P): z=sky(t,T0,P);h=R.A.hid(z,r1,r2,.38);u=((t-T0)/P+.5)%1-.5;return np.where(abs(u)<.06,h,0)
FM=4008.968
def front(t,P):
    u=((t-FM)/P+.5)%1-.5;x=abs(u*P);return np.where(x<7,np.interp(x,np.linspace(0,7,281),F0),0)   # the same discs half a turn later, at the distance of that crossing
m=np.linspace(0,7,281);nf=np.pi/2-R.w;E=R.ecc(nf);off=((E-R.e*np.sin(E)-R.M0)/2/np.pi)%1*R.P0;F0=R.A.hid(R.where(m+off,0.,R.P0,i),r2,r1,.47)*0+R.A.hid(R.where(m+off,0.,R.P0,i),r1,r2,.47);F0=F0/F0.max()
def load():
    h=np.loadtxt(R.H+'hipparcos.csv',delimiter=',',skiprows=1);h=h[h[:,3]<=2];a=[l.split(',') for l in open(R.H+'asas3.csv').read().split()[1:]];S=np.array([int(x[0]) for x in a]);t=np.array([float(x[1]) for x in a]);v=np.array([float(x[2]) for x in a])
    for s in np.unique(S): v[S==s]-=np.median(v[S==s])
    return (h[:,0]-17000,(h[:,1]-np.median(h[:,1]))),(t-7000,v)
def nights(t,y,gap):
    n=np.cumsum(np.r_[1,np.diff(t)>gap]);return np.array([(t[n==k].mean(),np.median(y[n==k]),(n==k).sum()) for k in np.unique(n)])
if __name__=='__main__':
    H,A=load();H=nights(*H,.5);o=np.argsort(A[0]);A=nights(A[0][o],A[1][o],.5);ok=(A[:,0]<-4900)|(A[:,0]>-4770);A=A[ok]   # one season of 2001 is saturated throughout
    print(len(H),'Hipparcos nights,',len(A),'ASAS-3 nights')
    G=np.arange(146.20,146.42,.002)
    def chi(D,sg,nu):
        C=[];X=[]
        for P in G:
            b,f=behind(D[:,0],P),front(D[:,0],P);M=np.c_[b,f,np.ones(len(D))];w=np.full(len(D),1/sg**2)
            for _ in range(8): N=M.T@(M*w[:,None])+np.diag([1e-3,1e-3,0]);c=np.linalg.solve(N,M.T@(w*D[:,1]));r=D[:,1]-M@c;w=1/sg**2/(1+(r/sg)**2/nu)*(1+1/nu)
            C.append((nu+1)*np.log1p((r/sg)**2/nu).sum());X.append(c)
        return np.array(C),np.array(X)
    for nm,D,sg,nu in(('Hipparcos',H,.013,6),('ASAS-3',A,.035,3)):
        C,X=chi(D,sg,nu);j=C.argmin();k=G[C-C[j]<1];b,f=behind(D[:,0],G[j]),front(D[:,0],G[j]);print(f'{nm}: period {G[j]:.3f} ({k[0]:.3f} to {k[-1]:.3f}), chi2 there {C[j]:.1f}; on Gaia\'s 146.271 {np.interp(146.271,G,C):.1f}, on 146.301 {np.interp(146.301,G,C):.1f}, no eclipse {((nu+1)*np.log1p(((D[:,1]-np.median(D[:,1]))/sg)**2/nu)).sum():.1f}; depths behind {1e3*X[j][0]:.0f} and in front {1e3*X[j][1]:.0f} mmag; nights in eclipse {(b>.1).sum()} and {(f>.1).sum()}')
        if nm=='Hipparcos':
            C1=C
            for t,y,n in D:
                if behind(np.array([t]),G[j])[0]>.02 or front(np.array([t]),G[j])[0]>.02 or y>.012: u=((t-T0)/G[j]+.5)%1-.5;print(f'   night {t+17000:.2f} ({n:.0f} visits) {1e3*y:+.0f} mmag, {u*G[j]:+.2f} d from the middle behind, foretold {1e3*(X[j][0]*behind(np.array([t]),G[j])[0]+X[j][1]*front(np.array([t]),G[j])[0]):.0f}')
        else: C=C+C1;j=C.argmin();k=G[C-C[j]<1];k4=G[C-C[j]<4];best=(G[j],(k[-1]-k[0])/2);print(f'both: {G[j]:.3f} ({k[0]:.3f} to {k[-1]:.3f}; two errors {k4[0]:.3f} to {k4[-1]:.3f})')
    U=lambda v:(datetime.datetime(2000,1,1,12)+datetime.timedelta(days=v+5455)).strftime('%Y-%m-%d %Hh');P=best[0]
    print('behind:',', '.join(U(T0+P*n) for n in range(16,19)),' in front:',', '.join(U(FM+P*n) for n in range(3,6)))
