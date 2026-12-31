"""TIC 452860649's light in seven sectors (full-frame cubes, 1.6-pixel aperture, 30-min steps), the pair's eclipses timed four laps at a time and the three long dips cut out.   python3 light.py > light-output.txt (1 min, network)
-> dips.csv (sector, BTJD, light with the slow drift off), times.csv, template.csv"""
import os,sys,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../tipping',H+'../../../ffi-pixels',H+'../../../novelty'];import cut as lk
TIC,ra,de=452860649,338.65411,52.40008;S=(16,17,56,57,76,77,84);DIPS=((57,2870.80),(77,3398.44),(84,3596.28));K=30;BAD={57:(2850,2867.5),77:(3398.95,3405.3),84:(3597.4,3599.4),16:(1700,1752)};L={}
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(7) as p: list(p.map(lk.fetch1,[(TIC,ra,de,s) for s in S]))
def flat(t,y,hold):     # slow drift: running median of 1.5 d over the light outside the dips and the pair's eclipses
    return np.array([np.polyval(np.polyfit(t[k]-a,y[k],1),0) if (k:=hold&(abs(t-a)<.8)).sum()>12 else np.nan for a in t])
P=1.98182;T0=2870.968
def ecl(t,f=1.): d=((t-T0)/P*2+.5)%1-.5;return abs(d)*P/2<.095*f
for s in S:
    t,y,c,bg,*_=lk.lc(os.path.expanduser(f'~/.cache/duet-tipping/{TIC}-{s}.npz'),ra,de,cad=30.);y=y/np.median(y);ok=np.isfinite(y)
    if s in BAD: ok&=~((t>BAD[s][0])&(t<BAD[s][1]))
    dip=np.zeros(len(t),bool)
    for a,b in DIPS: dip|=abs(t-b)<.42
    h=ok&~dip&~ecl(t)
    for _ in range(3): f=flat(t,y,h);r=y/f-1;h&=~(abs(r)>4*1.48*np.nanmedian(abs(r[h])))
    L[s]=(t,y/f,ok&np.isfinite(f),dip,1.48*np.nanmedian(abs(r[h])))
B=lambda t,P,T0:np.c_[np.ones(len(t)),np.cos(2*np.pi*np.outer((t-T0)/P,np.arange(1,K+1))),np.sin(2*np.pi*np.outer((t-T0)/P,np.arange(1,K+1)))]
def fold(P,sh=None):
    X,Y,W=[],[],[]
    for s,(t,f,ok,dip,e) in L.items(): k=ok&~dip&(abs(f-1)<.03);X.append(t[k]-(0 if sh is None else sh(t[k])));Y.append(f[k]);W.append(np.full(k.sum(),1/e))
    X,Y,W=map(np.concatenate,(X,Y,W));A=B(X,P,T0)*W[:,None];c=np.linalg.solve(A.T@A+np.diag(np.r_[0,np.tile(np.arange(1,K+1)**2,2)])*30,A.T@(Y*W));return (((Y*W)-A@c)**2).sum(),c,len(Y)
G=np.arange(1.98172,1.98192,4e-6);X2=[fold(p)[0] for p in G];P=G[int(np.argmin(X2))]
for _ in range(3):
    x2,c,n=fold(P);O=[]
    for s,(t,f,ok,dip,e) in L.items():
        k=ok&~dip&(abs(f-1)<.03);x,y=t[k],f[k];g=np.minimum(((x-x.min())/7.9273).astype(int),2)
        for v in np.unique(g):
            j=g==v
            if ecl(x[j]).sum()<8: continue
            D=np.arange(-.02,.0201,.001);Q=np.array([((y[j]-B(x[j]-d,P,T0)@c)**2).sum()/e**2 for d in D]);m=int(np.clip(Q.argmin(),3,len(D)-4));q=np.polyfit(D[m-3:m+4]-D[m],Q[m-3:m+4],2);O.append((s,x[j][ecl(x[j])].mean(),D[m]-q[1]/2/q[0],1/np.sqrt(max(q[0],1))*max(1,np.sqrt(Q.min()/j.sum()))))
    O=np.array(O);w=1/O[:,3]**2;A=np.c_[np.ones(len(O)),O[:,1]-3000];z=np.linalg.lstsq(A*w[:,None]**.5,O[:,2]*w**.5,rcond=None)[0];T0+=z[0]+z[1]*(T0-3000);P*=1+z[1]
x2,c,n=fold(P);g=np.arange(0,1,.002);m=B(T0+g*P,P,T0)@c
print('pair: P %.6f T0 %.4f; chi2 %.0f for %d; deepest at phase %.3f (%.1f ppt), the other half %.3f (%.1f ppt)'%(P,T0,x2,n,g[m.argmin()],1e3*(1-m.min()),g[125:375][m[125:375].argmin()],1e3*(1-m[125:375].min())));[print('  s%d %.2f %+6.0f +- %.0f s'%(a,b,d*86400,e*86400)) for a,b,d,e in O]
np.savetxt(H+'times.csv',O,delimiter=',',fmt=['%d','%.4f','%.6f','%.6f'],header='sector,btjd,shift_d,err_d',comments='');np.savetxt(H+'template.csv',np.r_[[P,T0],c],fmt='%.10g')
R=[]
for s,a in DIPS:
    t,f,ok,dip,e=L[s];k=ok&(abs(t-a)<1.1);R+=[(s,x,y,e) for x,y in zip(t[k],f[k])]
R=np.array(R);np.savetxt(H+'dips.csv',R,delimiter=',',fmt=['%d','%.5f','%.6f','%.6f'],header='sector,btjd,light,err',comments='')
for s,a in DIPS:
    k=R[:,0]==s;q=1-R[k,2]-(1-B(R[k,1],P,T0)@c);x=R[k,1];i=abs(x-a)<.45;print('dip s%d: centre of the lost light %.3f, deepest %.1f ppt, area %.2f ppt d'%(s,(x[i]*q[i]).sum()/q[i].sum(),1e3*q[i].max(),1e3*np.trapezoid(q[i],x[i])))
# is there light lost when the pair passes behind?  every lap, the rest of the light in 6-h bins under -2.5 ppt
for s,(t,f,ok,dip,e) in L.items():
    k=ok&~dip;r=1e3*(f[k]-B(t[k],P,T0)@c);b=np.round(t[k]*4)/4;print('  s%d noise %.1f ppt; low 6-h bins:'%(s,e*1e3),[(float(u),round(float(np.mean(r[b==u])),1)) for u in np.unique(b) if (b==u).sum()>5 and np.mean(r[b==u])<-1.3])
W=[]
for s,a in((17,1787.4),(56,2843.3),(76,3370.95)):
    t,f,ok,dip,e=L[s];k=ok&(abs(t-a)<1.6);W+=[(s,x,y,e) for x,y in zip(t[k],f[k])]
np.savetxt(H+'behind.csv',np.array(W),delimiter=',',fmt=['%d','%.5f','%.6f','%.6f'],header='sector,btjd,light,err',comments='')
X=np.concatenate([(((t-T0)/P)%1)[ok&~dip&(abs(f-1)<.03)&~((abs(t-2843.3)<.6)|(abs(t-3370.95)<.6)|(abs(t-1787.9)<.8))] for t,f,ok,dip,e in L.values()]);Y=np.concatenate([f[ok&~dip&(abs(f-1)<.03)&~((abs(t-2843.3)<.6)|(abs(t-3370.95)<.6)|(abs(t-1787.9)<.8))] for t,f,ok,dip,e in L.values()]);b=(X*200).astype(int)
np.savetxt(H+'fold.csv',[(X[b==j].mean(),Y[b==j].mean(),Y[b==j].std()/(b==j).sum()**.5) for j in range(200)],delimiter=',',fmt='%.6f',header='phase,light,err',comments='')
