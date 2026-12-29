"""R10160 (TIC 428412613): its 2.3575-d pair, whose second eclipse wanders, and a second pair of 6.342 d in the same light.  Each sector's eclipses of each kind are timed together, the other kinds left out.
python3 r10160.py > r10160-output.txt   (QLP light of its five sectors to 98, 1 min the first time)  -> r10160.csv"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
sys.path.insert(0,H+'../../edge-on/unseen')
import numpy as np,pandas as pd,second_sets as S,common as C
P1,T1,P2,T2=2.357519,2893.37969,6.34207,1795.229;trap=S.trap
def when(t,y,n,P,T,w,mask,span):
    """best date near T+jP: a trapezoid, and a sloping curved floor for each eclipse"""
    j=np.round((t-T)/P);x=t-T-j*P;h=2.3*w;ok=(abs(x)<h+.01)&~mask;J=[u for u in np.unique(j[ok]) if (ok&(j==u)&(abs(x)<w)).sum()>4 and (ok&(j==u)&(x<-w)).sum()>2 and (ok&(j==u)&(x>w)).sum()>2]
    if not J: return None
    k=ok&np.isin(j,J);x,f,j=x[k],y[k],j[k];F=np.concatenate([[(j==u)*1.,(j==u)*x] for u in J]).T;B=[]
    for d in np.arange(-span,span+1e-9,.001):
        A=np.c_[F,-trap(x-d,w,.8)];c=np.linalg.lstsq(A,f,rcond=None)[0];B.append((np.clip((f-A@c)/n,-5,5).__pow__(2).sum(),d,c[-1]))
    B=np.array(B);i=B[:,0].argmin();v=max(1,B[i,0]/max(len(x)-F.shape[1]-2,1));q=B[:,0]<B[i,0]+v;return T+np.mean(J)*0+np.round(np.mean(J))*P+B[i,1],max(np.ptp(B[q,1])/2,.0007),B[i,2],len(J),abs(B[i,1])>span-.002
if __name__=='__main__':
    q=pd.read_csv(H+'../../../2026-12-29-fainter-pairs/host-stars.csv',low_memory=False);q=q[q.tic==428412613].rename(columns={'ra_deg':'ra','dec_deg':'dec'});L={}
    for s,(t,y) in C.qlp(q,'r10160-qlp.pkl')[428412613].items(): t,y=np.asarray(t,float),np.asarray(y,float);k=np.isfinite(t*y);t,y=t[k],y[k]/np.median(y[k]);k=y<1.08;t,y=t[k],y[k];L[s]=(t,y,1.48*np.median(abs(np.diff(y)))/1.41)
    R=[];print('sector  BTJD | own pair: main (min off), depth | second eclipse at phase, depth | second pair (min off), depth, eclipses')
    ph2=None
    for s,(t,y,n) in sorted(L.items()):
        n=max(n,.0006);far=lambda P,T,w:abs((t-T+P/2)%P-P/2)<w
        m2=far(P2,T2,.12)
        # the second eclipse's phase: deepest box away from the main one
        g=[]
        for a in np.arange(.3,.75,.005):
            z=when(t,y,n,P1,T1+a*P1,.09,m2|far(P1,T1,.11),.004)
            if z: g.append((z[2],a))
        a=max(g)[1] if g else .6
        s1=when(t,y,n,P1,T1+a*P1,.09,m2|far(P1,T1,.11),.05);m1=when(t,y,n,P1,T1,.11,m2|far(P1,T1+a*P1,.10),.06)
        d2=when(t,y,n,P2,T2,.11,far(P1,T1,.11)|far(P1,T1+a*P1,.10),.06);R.append((s,np.median(t),m1,s1,d2))
    D=[]
    for k,nm,P,T in((2,'1m',P1,T1),(3,'1s',P1,T1),(4,'2m',P2,T2)):
        q=[(r[0],*r[k]) for r in R if r[k] and not r[k][-1]]
        u=np.round((np.array([z[1] for z in q])-T-(.6*P if nm=='1s' else 0))/P);y=np.array([z[1] for z in q]);e=np.array([z[2] for z in q]);p=np.polyfit(u,y,1,w=1/np.hypot(e,.001));o=1440*(y-np.polyval(p,u));print(f'{nm}: P {p[0]:.6f}, straight clock chi2 {((o/1440/np.hypot(e,.0008))**2).sum():.0f} for {len(q)-2}')
        D+=[('R10160',nm,z[0],int(a),round(z[1],4),round(z[2],4),round(z[3],4),z[4],round(b,1)) for z,a,b in zip(q,u,o)]
    D=pd.DataFrame(D,columns='row kind sector turn btjd err depth eclipses off_min'.split());D.to_csv(H+'r10160.csv',index=False)
    for s,b,*_ in R:
        z=D[D.sector==s].set_index('kind');m=z.btjd.get('1m',np.nan);f=((z.btjd.get('1s',np.nan)-m)/P1)%1
        print(f'  s{s:<3d} {b:.0f} | '+' | '.join(f"{k} {z.off_min[k]:+6.1f} +- {1440*z.err[k]:.1f} min, {100*z.depth[k]:.2f}%, {z.eclipses[k]}" if k in z.index else f'{k} -' for k in('1m','1s','2m'))+f' | second eclipse at {f:.3f}')
    # the turning of the 2.36-d orbit: both kinds of eclipse on one ellipse whose long axis turns steadily
    from scipy.optimize import least_squares
    A=D[D.kind!='2m'];ps=A.kind.eq('1s').values;t=A.btjd.values;e_=np.hypot(A.err.values,.0014);N=np.where(ps,np.floor((t-T1)/P1),np.round((t-T1)/P1))
    def mod(p):                                       # mean longitude grows evenly; an eclipse falls where the true one is 90 or 270 deg
        P,T,ec,es,wd=p;w0=np.arctan2(es,ec);e=min(np.hypot(ec,es),.8);w=w0+wd*(t-2700)/365.25;v=np.where(ps,1.5*np.pi,.5*np.pi)-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2));d=(E-e*np.sin(E)-v+np.pi)%(2*np.pi)-np.pi
        return T+P*(N+.5*ps+d/2/np.pi)
    def res(p): return (t-mod(p))/e_
    b=min((least_squares(res,[P1+dp,T1,e0*np.cos(w),e0*np.sin(w),s*.2],x_scale=[1e-5,.01,.05,.05,.05],max_nfev=300) for dp in(0,2e-4,-2e-4) for e0 in(.1,.25,.4) for w in np.arange(0,6.3,.7) for s in(1,-1)),key=lambda z:z.cost)
    c=np.sqrt(np.diag(np.linalg.inv(b.jac.T@b.jac)));f=max(1,(2*b.cost/5)**.5)
    print(f'turning ellipse: chi2 {2*b.cost:.1f} for {len(t)-5}; P {b.x[0]:.6f} d, e {np.hypot(b.x[2],b.x[3]):.3f}, turns {np.degrees(b.x[4]):.1f} +- {np.degrees(f*c[4]):.1f} deg a year, once in {2*np.pi/abs(b.x[4]):.0f} years')
    n=2*np.pi/b.x[0]*365.25;e=np.hypot(b.x[2],b.x[3]);g=(1+1.5*e*e+e**4/8)/(1-e*e)**5
    for m in(1.2,1.6,2.):
        a=(2*m*(b.x[0]/365.25)**2)**(1/3)*215.03;gr=np.degrees(3*n*(2*m*1.4766/(a*695700))/(1-e*e));print(f'  two stars of {m} Msun: relativity {gr:.2f} deg a year; tides at k2 0.005 need radii of {a*(np.radians(np.degrees(abs(b.x[4]))-gr)/(n*2*15*.005*g))**.2:.1f} Rsun each, {(np.radians(np.degrees(abs(b.x[4]))-gr)/(n*2*15*.005*g))**.2:.2f} of the orbit')
