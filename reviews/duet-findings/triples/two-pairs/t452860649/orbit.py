"""TIC 452860649: do the 66-day dips keep a clock of their own, or wobble with the 1.98-d pair?  And the 66-d orbit from its eclipses and DR4's velocities.   python3 orbit.py > orbit-output.txt (30 s)"""
import os,datetime as DT,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';rd=lambda f:np.genfromtxt(H+f,delimiter=',',names=True);D,Bh,V=rd('dips.csv'),rd('behind.csv'),rd('velocities.csv');T=np.loadtxt(H+'template.csv');PB,TB=T[:2];c=T[2:];K=30
B=lambda t:np.c_[np.ones(len(t)),np.cos(2*np.pi*np.outer((t-TB)/PB,np.arange(1,K+1))),np.sin(2*np.pi*np.outer((t-TB)/PB,np.arange(1,K+1)))]
W=[(D,57,2870.80,.9,'main'),(D,77,3398.44,.5,'main'),(D,84,3596.28,.8,'main'),(Bh,17,1788.03,.7,'second'),(Bh,56,2843.27,1.,'second'),(Bh,76,3370.89,1.,'second')];X=[]
for A,s,a,h,_ in W: k=(A['sector']==s)&(abs(A['btjd']-a)<h);X.append((A['btjd'][k]-a,A['light'][k]-B(A['btjd'][k])@c,A['err'][k]))
trap=lambda t,x,w,g:sum(np.clip((w/2-abs(t+h-x))/(g*w)+.5,0,1) for h in(-.007,0,.007))/3
def cost(i,x,w,g): t,y,e=X[i];G=np.c_[np.ones(len(t)),t,trap(t,x,w,g)];z=np.linalg.lstsq(G/e[:,None],y/e,rcond=None)[0];return (((y-G@z)/e)**2).sum(),-z[2]*1e3,len(t)
day=lambda x:(DT.datetime(2014,12,8,12)+DT.timedelta(days=float(x))).strftime('%Y-%m-%d %H:%M')
tm=[]
for kind in('main','second'):       # one shape for the three eclipses of a kind
    I=[i for i,w in enumerate(W) if w[4]==kind];best=None
    for w in np.arange(.14,.44,.02):
        for g in(.2,.35,.5,.65,.8,.95):
            r=[min((cost(i,x,w,g)[0],x) for x in np.arange(-.08,.081,.01)) for i in I];s=sum(a for a,_ in r)
            if best is None or s<best[0]: best=(s,w,g)
    _,w,g=best
    for i in I:
        x=np.arange(-.09,.0901,.002);C=np.array([cost(i,a,w,g)[0] for a in x]);m=C.argmin();s=max(1,C[m]/len(X[i][0]));q=np.polyfit(x[max(m-9,0):m+10],C[max(m-9,0):m+10]/s,2);e=1/np.sqrt(q[0]);tm.append((W[i][1],kind,W[i][2]-q[1]/2/q[0],e,cost(i,x[m],w,g)[1],w*24))
        print('s%d %s eclipse BTJD %.4f +- %.4f, %.1f ppt, %.1f h between half depths, chi2 %.0f for %d; the pair is then at phase %.2f'%(W[i][1],kind,*tm[-1][2:6],C[m],len(X[i][0]),((tm[-1][2]-TB)/PB-.9753)%1))
t=np.array([a[2] for a in tm]);e=np.hypot([a[3] for a in tm],.002);n=np.array([0,8,11,-16,0,8]);S=np.array([0,0,0,1,1,1]);A=np.c_[S==0,S==1,n];N=np.linalg.inv((A/e[:,None]**2).T@A);z=N@(A/e[:,None]**2).T@t;r=t-A@z;P=z[2]
print('one clock: P %.4f +- %.4f d, main %.4f, second %.4f (%.4f of a turn later); left over, minutes:'%(P,N[2,2]**.5,z[0],z[1],((z[1]-z[0])/P)%1),np.round(r*1440,1).tolist(),'+-',np.round(e*1440,1).tolist(),'chi2 %.1f for 3'%((r/e)**2).sum())
ph=np.array([((a-TB)/PB-.9753)%1 for a in t]);w=np.array([np.sin(2*np.pi*ph),np.cos(2*np.pi*ph)]).T;A2=np.c_[A,w*(1-2*S)[:,None]];z2,*_=np.linalg.lstsq(A2/e[:,None],t/e,rcond=None);print('a wobble in step with the 1.98-d pair: %.1f and %.1f min where a member of it would show hours'%tuple(z2[3:]*1440))
print('main eclipses next:',[day(z[0]+k*P) for k in(24,25,26,27)],'second:',[day(z[1]+k*P) for k in(24,25,26)],'UT +- %.0f min'%(24*N[2,2]**.5*1440+5))
def kep(M,e):
    M=(M+np.pi)%(2*np.pi)-np.pi;E=M+e*np.sin(M)
    for _ in range(12): E=E-np.clip((E-e*np.sin(E)-M)/(1-e*np.cos(E)),-.7,.7)
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
Ma=lambda nu,e:(lambda E:E-e*np.sin(E))(2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2)))
dph=((z[1]-z[0])/P)%1;kv=V['clipped']==0;tv,v,ev=V['btjd'][kv],V['rv'][kv],np.hypot(V['err'][kv],2.);R=[]
for es in np.arange(-.6,.601,.005):       # e cos w follows from the phase of the second eclipse for each e sin w
    f=lambda ec:((Ma(-np.pi/2-np.arctan2(es,ec),np.hypot(ec,es))-Ma(np.pi/2-np.arctan2(es,ec),np.hypot(ec,es)))/2/np.pi)%1-dph
    G=np.linspace(-.6,.6,241);F_=np.array([f(x) for x in G]);j=np.flatnonzero((F_[:-1]*F_[1:]<0)&(abs(np.diff(F_))<.3))
    if not len(j): continue
    lo,hi=G[j[0]],G[j[0]+1]
    for _ in range(40): m=(lo+hi)/2;lo,hi=(m,hi) if f(lo)*f(m)>0 else (lo,m)
    ec=lo;e_=np.hypot(ec,es);w_=np.arctan2(es,ec);nu=kep(Ma(np.pi/2-w_,e_)+2*np.pi*(tv-z[0])/P,e_);A3=np.c_[np.ones(len(tv)),np.cos(nu+w_)+e_*np.cos(w_)]/ev[:,None];q=np.linalg.lstsq(A3,v/ev,rcond=None)[0];R.append(((( v/ev-A3@q)**2).sum(),es,ec,e_,np.degrees(w_),q[1],q[0]))
R=np.array(R);p=np.exp(-.5*(R[:,0]-R[:,0].min()));p/=p.sum();mean=lambda x:(p@x,(p@(x-p@x)**2)**.5);g=lambda k:'%.3f +- %.3f'%mean(R[:,k]);K_=mean(R[:,5])[0];e_=mean(R[:,3])[0];fm=1.0361e-7*K_**3*P*(1-e_*e_)**1.5
print('velocities on that clock: chi2 %.1f for %d; e'%(R[:,0].min(),len(tv)-3),g(3),'omega',g(4),'e cos w',g(2),'e sin w',g(1),'K1',g(5),'; mass function %.4f'%fm)
for M1 in(1.2,1.4,1.6,1.8):
    m=.5
    for _ in range(60): m=(fm*(M1+m)**2)**(1/3)
    print('  if the bright star weighs %.1f, its companion %.2f Msun'%(M1,m))
