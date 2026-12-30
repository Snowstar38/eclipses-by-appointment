"""A192 (TIC 197484019): the hidden companion of a giant vibrates, and its beats give the speed that Gaia cannot measure.  All waves on steady pitches through every TESS sector at once, the companion's light delayed by its orbit.
python3 a192.py light   a192-light.npz again (QLP; y: fast changes, b: the light without them)
python3 a192.py         the fit, sector tests, waves in eclipse, masses and sizes -> a192-output.txt, a192.png (2 min)"""
import os,sys;os.environ['OMP_NUM_THREADS']='4';D7=os.path.dirname(os.path.abspath(__file__))+'/'
import numpy as np
TIC,P,TE,AU=197484019,51.88235,2835.17,499.004784/86400      # period and date of the companion's eclipses
K1,EK1,E,OM=44.052,.442,.0263,213.51                          # the giant's orbit, Gaia DR3 (SB1)
def light():
    sys.path.insert(0,D7+'../../long-orbits');import qlp as Q
    T,Y,B,S=[],[],[],[]
    for s,(x,f) in sorted(Q.allsec(TIC).items()):
        if s in(14,15,80): continue
        f=f/np.median(f);dt=np.median(np.diff(x));h=max(.14,7*dt);y=np.full(len(x),np.nan);b=y.copy()
        for i in range(len(x)):
            q=abs(x-x[i])<h
            if min((q&(x<x[i])).sum(),(q&(x>x[i])).sum())>=max(5,.35*h/dt): b[i]=np.polyfit(x[q]-x[i],f[q],3)[-1];y[i]=f[i]-b[i]
        k=np.isfinite(y);k[k]&=abs(y[k])<5*1.48*np.median(abs(y[k]));T.append(x[k]);Y.append(y[k]);B.append(b[k]);S.append(np.full(k.sum(),s))
    np.savez_compressed(D7+'a192-light.npz',t=np.concatenate(T),y=np.concatenate(Y).astype('f4'),b=np.concatenate(B).astype('f4'),s=np.concatenate(S).astype('i2'))
def orb(t,a,ec=None,es=None,dT=0.):
    """delay in days of the companion, a in au; its eclipse falls when it is farthest"""
    ec,es=(-E*np.cos(np.radians(OM)),-E*np.sin(np.radians(OM))) if ec is None else (ec,es);e=np.hypot(ec,es);w=np.arctan2(es,ec)
    def pos(M):
        u=M.copy()
        for _ in range(12): u=u-(u-e*np.sin(u)-M)/(1-e*np.cos(u))
        return (np.cos(u)-e)*np.sin(w)+np.sqrt(1-e*e)*np.sin(u)*np.cos(w)
    nu=np.pi/2-w;u=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return a*AU*pos(2*np.pi*(t-TE-dT)/P+u-e*np.sin(u))
class Fit:
    def __init__(s,t,y,sec,n=32,a=.25):
        s.t,s.y,s.sec=t,y,sec;s.w=np.empty(len(t))
        for q in np.unique(sec): k=sec==q;s.w[k]=1/np.std(y[k])
        s.F=[];s.a=a;s.fixed=a==0;s.grow(n)
    def cols(s,F,u): p=2*np.pi*np.outer(u,F);return np.cos(p),np.sin(p)
    def solve(s,a,F,it=1,keep=False,**k):
        F=np.array(F,float);u=s.t-3000-orb(s.t,a,**k);n=len(F)
        for i in range(it+1):
            C,S=s.cols(F,u);M=np.c_[C,S]*s.w[:,None];G=M.T@M;c=np.linalg.solve(G,M.T@(s.y*s.w));r=s.y*s.w-M@c
            if i==it: break
            J=2*np.pi*u[:,None]*(c[n:]*C-c[:n]*S)*s.w[:,None];A=np.c_[M,J];F=F+np.clip(np.linalg.solve(A.T@A+1e-9*np.eye(3*n),A.T@r)[2*n:],-2e-4,2e-4)
        return (r@r,F,c,r)
    def grow(s,n):
        h=1/(24*60/2);T0=s.t.min()-1;N=1<<21;fr=np.fft.rfftfreq(N,h);k=(fr>8)&(fr<30)
        while len(s.F)<n:
            r=s.solve(s.a,s.F)[3] if s.F else s.y*s.w;u=s.t-orb(s.t,s.a);A=abs(np.fft.rfft(np.bincount(np.round((u-T0)/h).astype(int),r*s.w,minlength=N)))*k;s.F=list(s.solve(s.a,s.F+[fr[A.argmax()]],2)[1])
            if len(s.F)%8==0 and not getattr(s,'fixed',0): s.a=s.best()[0]
    def best(s,it=2,**k):
        """a from a parabola through chi2; error from the curvature, noise widened as below"""
        A=s.a+np.array([-.04,-.02,0,.02,.04])
        for _ in range(4):
            X=np.array([s.solve(a,s.F,it,**k)[0] for a in A]);c=np.polyfit(A-A[2],X,2);d=np.clip(-c[1]/2/c[0],-.08,.08) if c[0]>0 else .08*np.sign(-c[1]);A=A+d
            if abs(d)<.003: break
        return A[2],abs(c[0])**-.5,X[2]
def main():
    z=np.load(D7+'a192-light.npz');t,y,b,sec=[z[k].astype(float) for k in('t','y','b','s')];L=[];say=lambda *q:(print(*q,flush=True),L.append(' '.join(map(str,q))));ph=(t-TE+P/2)%P-P/2;out=abs(ph)>.75;R={}
    for n in(16,32):
        f=Fit(t[out],y[out],sec[out],n);a,e,x=f.best();f.a=a;x0=f.solve(0,f.F,6)[0];xs=f.solve(-a,f.F,6)[0];r=f.solve(a,f.F,2);m=r[3];v=len(m);red=np.array([m[i:i+15].sum()/np.sqrt(15) for i in range(0,v-15,15)]).std();R[n]=(f,a,e*red)
        say(f'{n} waves: a sin i {a:.4f} +- {e*red:.4f} au (noise in quarter-hours {red:.2f} times white); chi2 {x:.0f} for {v} points, no delay +{x0-x:.0f}, the giant\'s side +{xs-x:.0f}')
    g=Fit(t[out],y[out],sec[out],16,0.);q=g.solve(0,g.F,12)[0];h=R[16];say(f'16 waves picked with no delay and given none: chi2 {q:.0f}, +{q-h[0].solve(h[1],h[0].F,4)[0]:.0f}')
    f,a,e=R[32];r=f.solve(a,f.F,2);A=np.hypot(r[2][:32],r[2][32:])*1e3;say('waves a day: ppt  '+' '.join(f'{q:.4f}:{v:.2f}' for v,q in sorted(zip(A,r[1]),reverse=True)[:16]))
    J=[]
    for s in np.unique(f.sec): k=f.sec!=s;g=object.__new__(Fit);g.t,g.y,g.sec,g.w=f.t[k],f.y[k],f.sec[k],f.w[k];g.F,g.a=list(r[1]),a;J.append(g.best()[0])
    J=np.array(J);je=np.sqrt((len(J)-1)/len(J)*((J-J.mean())**2).sum());say('without one sector at a time: '+' '.join(f'{v:.3f}' for v in J)+f'; error by that {je:.4f}')
    for d in(-.5,.5): f2=f.best(dT=d);say(f'   eclipse date moved {d:+.1f} d: {f2[0]:.4f}, chi2 {f2[2]-r[0]:+.1f}')
    f2=f.best(ec=0.,es=0.);say(f'   round orbit: {f2[0]:.4f}, chi2 {f2[2]-r[0]:+.1f}')
    # the waves inside the eclipse: how strong, against the same waves outside
    A_=np.concatenate(f.cols(r[1],t-3000-orb(t,a)),1)@r[2];ed=np.array([-4,-2.5,-1.5,-.85,-.55,-.3,-.1,.1,.3,.55,.85,1.5,2.5,4]);H=[]
    for lo,hi in zip(ed[:-1],ed[1:]): k=(ph>lo)&(ph<hi);sd=np.std((y-A_)[abs(ph)<4]);v=(A_[k]*y[k]).sum()/(A_[k]**2).sum();H.append(((lo+hi)/2,v,sd/np.sqrt((A_[k]**2).sum())))
    H=np.array(H);H[:,1:]/=np.median(H[abs(H[:,0])>.85,1]);k=abs(H[:,0])<.35;w=H[k,2]**-2.;mid=(H[k,1]*w).sum()/w.sum();em=w.sum()**-.5
    say('strength of the waves by days from the eclipse\'s middle: '+' '.join(f'{x:+.2f}: {v:.2f}+-{q:.2f}' for x,v,q in H));say(f'   within 0.3 d of the middle {mid:.2f} +- {em:.2f}: the vibrating star is the one behind')
    for A2,n in((a,'one pitch a wave through all sectors'),(.256,'week by week, each sector\'s phases free of its neighbours\' beats')):
        K2=A2*365.25/P*29.785/np.sqrt(1-E*E);c=1.0361e-7*P*(1-E*E)**1.5*(K1+K2)**2;say(f'a sin i {A2:.3f} ({n}): companion {K2:.0f} km/s against the giant\'s {K1:.1f}; giant {c*K2:.1f}, companion {c*K1:.1f} Msun')
    # sizes: a 30-hour eclipse that hides 1-mid of the companion's light at its middle; the other eclipse, 0.4%, half of it seen across the giant's darkened edge
    v=(K1+K1*1.15);half=v*30*3600/2/6.957e5;hid=1-mid
    from scipy.optimize import brentq
    def cover(R1,R2,b): x=np.linspace(-1,1,801)[:,None]*R2;q=x.T;i=(x*x+q*q)<R2*R2;return (((x*x+(q-b)**2)<R1*R1)&i).sum()/i.sum()
    for R2 in(1.6,2.0,2.5): R1=brentq(lambda R1:cover(R1,R2,np.sqrt(max(0,(R1+R2)**2-half**2)))-hid,3,60);say(f'   companion of {R2} suns across: giant of {R1:.0f}')
    open(D7+'a192-output.txt','w').write('\n'.join(L)+'\n')
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,3,figsize=(16,4.6));c=('#2a78d6','#eb6834','#1baf7a')
    q=ax[0]
    for s_,cc in zip((56,77,83),c): k=(sec==s_)&(abs(ph)<2);n0=np.polyfit(ph[k&(abs(ph)>.8)],b[k&(abs(ph)>.8)],1);q.plot(ph[k],b[k]/np.polyval(n0,ph[k])*100,'.',ms=2,color=cc,label=f'sector {s_}')
    q.set_xlabel('days from the middle of the eclipse');q.set_ylabel('light (%)');q.set_title('The giant covers its companion for 30 hours',fontsize=10.5);q.legend(frameon=False,markerscale=5,fontsize=8)
    q=ax[1];q.errorbar(H[:,0],H[:,1],H[:,2],fmt='o',color=c[0]);q.axhline(1,color='#888',lw=1);q.set_ylim(0,1.35);q.set_xlabel('days from the middle of the eclipse');q.set_ylabel('strength of the vibrations (1 = outside)');q.set_title('and its vibrations fade with it',fontsize=10.5)
    q=ax[2];X=np.arange(-.3,.4001,.05);Y=[f.solve(v,f.F,4)[0]-r[0] for v in X];q.plot(X,Y,'o-',color=c[0]);q.axvline(-.21,color=c[1],lw=1);q.text(-.205,max(Y)*.9,"the giant's own orbit,\nby Gaia",fontsize=8.5);q.set_xlabel("swing of the beats, au (right: the companion's side)");q.set_ylabel('misfit (chi2 over the best)');q.set_title('Every wave through all sectors: the companion swings',fontsize=10.5)
    for q in ax: q.spines[['top','right']].set_visible(False)
    plt.tight_layout();plt.savefig(D7+'a192.png',dpi=95)
if __name__=='__main__': light() if sys.argv[1:]==['light'] else main()
