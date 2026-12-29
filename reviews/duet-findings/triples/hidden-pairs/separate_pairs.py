"""Six stars of the hidden-pair rows whose light holds a second eclipsing pair, or one more set of dips: do the extra eclipses keep a strict beat (a second, separate pair) or wander with the hidden pair's turns (a crossing), and do the two clocks swing against each other (one bound system)?
python3 separate_pairs.py  (1 min once second_clocks.py has fetched the light; R5954's sector 111 comes from full-frame cubes) -> separate-pairs-output.txt"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from second_clocks import *
from scipy.optimize import least_squares
D={**light('hidden-pairs'),**light('more-hidden-pairs')};SHOW=print
def dip(T,y,x,P,E,w=.45,dep=.05,dur=.3,mask=.05):
    """trapezoid middle of a lone dip, the pair's own eclipses left out"""
    T=np.asarray(T,float);y=np.asarray(y,float);o=(abs(T-x)<w)&np.isfinite(y)&(y>0);h=((T-E)/P+.25)%.5-.25;o&=(abs(h)*P>mask)|(abs(T-x)<dur*.4);t,v=T[o],y[o]/np.median(y[o])
    f=lambda p:1+p[4]+p[5]*(t-x)-p[1]*np.clip((p[2]/2-abs(t-p[0]))/(p[2]/2*(1-np.clip(p[3],0,.95))),0,1)-v
    r=least_squares(f,[x,dep,dur,.1,0,0]);J=np.linalg.pinv(r.jac.T@r.jac)*(r.fun**2).sum()/(len(t)-6);return r.x[0],J[0,0]**.5,r.x[1],r.x[2]*24
def beat(t,L,P0,**k):
    q=d.loc[t];M=[]
    for s,x in L: M.append((s,*dip(*D[t][s],x,q.period_days,q.epoch_btjd,**k)))
    m=np.array(M);n=np.round((m[:,1]-m[0,1])/P0);w=1/np.hypot(m[:,2],.5/1440);A=np.c_[np.ones(len(n)),n];c=np.linalg.lstsq(A*w[:,None],m[:,1]*w,rcond=None)[0];r=(m[:,1]-A@c)*1440
    print(f'{d.review_id[t]} TIC {t}: hidden pair {q.period_days:.5f} d; extra eclipse every {c[1]:.5f} d from BTJD {c[0]:.4f}')
    for a,z in zip(M,r): print(f"   s{a[0]}  BTJD {a[1]:.4f} +- {a[2]*1440:.1f} min, depth {a[3]:.4f}, {a[4]:.1f} h, off the beat {z:+.1f} min, pair's phase {((a[1]-q.epoch_btjd)/q.period_days)%1:.3f}")
    return c
def pull(t,P1,E1,P2,E2,half=False):
    """per sector: joint fit of the two folded templates, each with a free shift"""
    X=[];S0=[(s+j/10,(np.asarray(T)[i::1][lo],np.asarray(y)[lo])) for s,(T,y) in sorted(D[t].items()) for i in(0,) for j,lo in(enumerate((np.asarray(T)<np.mean(T),np.asarray(T)>=np.mean(T))) if half else ((0,np.ones(len(T),bool)),))]
    for s,(T,y) in S0:
        T=np.asarray(T,float);y=np.asarray(y,float);o=np.isfinite(y)&(y>0)&np.isfinite(T);T,y=T[o],y[o]/np.median(y[o]);y=y/trend(T,y,2.,60);o=y<1.03;T,y=T[o],y[o]
        if 1.48*np.median(abs(np.diff(y)))/1.41<.02: X.append((s,T,y))
    N=120;sh={(s,k):0. for s,*_ in X for k in(0,1)};PP=((P1,E1),(P2,E2));tm=[np.ones(N),np.ones(N)];xx=(np.arange(N)+.5)/N
    f=lambda k,T,dt:np.interp(((T-dt-PP[k][1])/PP[k][0])%1,np.r_[xx[-1]-1,xx,xx[0]+1],np.r_[tm[k][-1],tm[k],tm[k][0]])
    err={}
    for it in range(8):
        for k in(0,1):
            p=np.concatenate([((T-sh[s,k]-PP[k][1])/PP[k][0])%1 for s,T,y in X]);r=np.concatenate([y/f(1-k,T,sh[s,1-k]) for s,T,y in X]);j=(p*N).astype(int);tm[k]=np.array([np.median(r[j==i]) if (j==i).sum()>3 else 1. for i in range(N)]);tm[k]/=np.median(tm[k]);z=np.convolve(np.r_[tm[k][-1],tm[k],tm[k][0]],[.2,.6,.2],'valid');tm[k]=np.where(abs(tm[k]-1)<.0008,1,z)
        for s,T,y in X:
            for k in(0,1):
                r=y/f(1-k,T,sh[s,1-k]);G=np.arange(-.04,.0401,.001);c=np.array([np.minimum((r-f(k,T,g))**2,(5*1.48*np.median(abs(r-1)))**2).sum() for g in G]);i=np.clip(c.argmin(),2,len(G)-3);q=np.polyfit(G[i-2:i+3],c[i-2:i+3],2);v=c.min()/len(T);sh[s,k]=-q[1]/2/q[0] if q[0]>0 else 0;err[s,k]=np.sqrt(v/max(q[0],1e-9))
        for k in(0,1):
            w=np.array([1/err[s,k]**2 for s,*_ in X]);m=np.array([sh[s,k] for s,*_ in X]);t0=np.array([np.mean(T) for s,T,y in X]);C=np.polyfit(t0,m,1,w=np.sqrt(w)) if len(X)>2 else [0,0]
            for (s,*_),q in zip(X,t0): sh[s,k]-=np.polyval(C,q)
    print(d.review_id[t],t,'depths',[round(1-x.min(),4) for x in tm])
    for s,T,y in X: print(' ',s,round(np.mean(T),1),*[f"{sh[s,k]*1440:7.2f}+-{err[s,k]*1440:.2f}" for k in(0,1)])
    return tm

if __name__=='__main__':
    import psf;t=125296456;q=d.loc[t]
    D[t][111]=psf.star(str(t),111,q.ra_deg,q.dec_deg,30)
    T,y=D[t][111];T=np.asarray(T,float);y=np.asarray(y,float);o=np.isfinite(y)&(y>0);T,y=T[o],y[o]/np.median(y[o]);y=y/trend(T,y,3.,60);p=((T-q.epoch_btjd)/q.period_days+.25)%1;j=(p*90).astype(int);u=abs(T-4377.)>.3
    m=np.array([np.median(y[u&(j==i)]) if (u&(j==i)).sum()>1 else 1. for i in range(90)]);D[t][111]=(T,y-np.interp(p*90-.5,np.arange(-1,91),np.r_[m[-1],m,m[0]])+1)   # that dip falls on the pair's own eclipse, taken off first
    beat(t,((7,1494.156),(34,2248.128),(61,2979.928),(88,3711.727),(111,4376.999)),22.176,w=.22,dep=.12,dur=.2,mask=0)
    beat(198187377,((14,1694.66),(58,2909.717),(81,3517.242)),607.527)
    beat(370274336,((18,1805.33),(58,2895.18),(85,3615.29),(85,3634.76)),19.4618,dep=.1,dur=.25)
    beat(370274336,((18,1810.76),(58,2900.6),(85,3620.72)),19.4618,dep=.1,dur=.35)
    q=d.loc[463751409];print('R6509 TIC 463751409: double dips outside the 2.41307-d eclipses')
    for s,x in((9,1548.48),(9,1549.1),(36,2290.27),(36,2290.8),(63,3031.2),(63,3031.8)):
        try: m=dip(*D[463751409][s],x,q.period_days,q.epoch_btjd,w=.28,dur=.25)
        except Exception as e: print(s,x,e);continue
        print(f"   s{s}  BTJD {m[0]:.3f}, depth {m[2]:.3f}, {m[3]:.1f} h, {spot(463751409,s,x,5):.2f} pixel from the star")
    T,y=D[463751409][90];o=np.isfinite(y)&(np.asarray(T)>3770.3);print(f"   s90  no pair of dips from BTJD 3770.3 to {np.asarray(T)[o].max():.1f}, where a fourth passage would fall near 3772.4")
    print("clocks of both pairs, minutes, a straight line taken out of each (pair 1 | pair 2):")
    for t,P2,E2 in((122124665,3.08526,1631.224),(463778512,2.2365652,1631.617),(231398160,1.250293,1492.353),(407060024,1.856902,1765.747)): q=d.loc[t];pull(t,q.period_days,q.epoch_btjd,P2,E2)
    print('the same by half sectors:');q=d.loc[122124665];pull(122124665,q.period_days,q.epoch_btjd,3.08526,1631.224,True)
