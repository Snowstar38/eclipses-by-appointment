"""TIC 178010808's light in sectors 7, 34 and 111 (full-frame cubes, 1.6-pixel aperture, 30- and 10-min steps) -> light.csv, and the pair's eclipses timed three laps at a time -> times.csv.   python3 light.py > light-output.txt (1 min, network)"""
import os,sys,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../tipping',H+'../../ffi-pixels',H+'../../novelty'];import cut as lk
TIC,ra,de=178010808,113.27194,-4.38899;F=1.2110432109478824;REF=2407.1003-1802.5;DIP=1512.718;Z=[]     # Gaia's own frequency
for s in(7,34,111):
    lk.fetch1((TIC,ra,de,s));t,y,c,bg,*_=lk.lc(os.path.expanduser(f'~/.cache/duet-tipping/{TIC}-{s}.npz'),ra,de,cad=30 if s==7 else 10.);ok=bg<np.median(bg)+12*1.48*np.median(abs(bg-np.median(bg)));t,y=t[ok],y[ok]/np.median(y[ok]);Z+=[(s,a,b) for a,b in zip(t,y)]
Z=np.array(Z);np.savetxt(H+'light.csv',Z,delimiter=',',fmt=['%d','%.5f','%.5f'],header='sector,btjd,light',comments='')
K=14;s,t,y=Z.T;keep=abs(t-DIP)>.75;s,t,y=s[keep],t[keep],y[keep]
def B(t,f,K=K): a=2*np.pi*f*t[:,None]*np.arange(1,K+1);return np.c_[np.cos(a),np.sin(a)]
def smear(ex,f): x=np.pi*f*ex*np.arange(1,K+1);return np.tile(np.sin(x)/x,2)
EX={7:30/1440,34:10/1440,111:10/1440};d0=lambda t,k:np.floor((t-t.min())/k).astype(int)
def base(t,k=1.24): b=d0(t,k);b[b==b.max()]=max(b.max()-1,0);u=np.unique(b);return np.concatenate([[(b==v).astype(float),(b==v)*(t-t[b==v].mean())] for v in u]).T
# common template: rounds of folding with chunk shifts
f=F;sh=np.zeros(len(t));Tm={}
for it in range(8):
    X=[];Y=[]
    for q in(34,111): i=s==q;A=B(t[i]-sh[i],f)*smear(EX[q],f);G=base(t[i]);Q=np.linalg.qr(G)[0];X.append(A-Q@(Q.T@A));Y.append(y[i]-Q@(Q.T@y[i]))
    c=np.linalg.lstsq(np.concatenate(X),np.concatenate(Y),rcond=None)[0];O=[]
    for q in(7,34,111):
        i=np.flatnonzero(s==q);g=d0(t[i],1.2387)
        for v in np.unique(g):
            j=i[g==v]
            if len(j)<(20 if q==7 else 70): continue
            T=t[j];G=np.c_[np.ones(len(j)),T-T.mean(),(T-T.mean())**2]
            def x2(d): m=(B(T-d,f)*smear(EX[q],f))@c;A=np.c_[G,m];z,*_=np.linalg.lstsq(A,y[j],rcond=None);r=y[j]-A@z;return (r*r).sum(),z[-1]
            D=np.arange(-.03,.0301,.002)+np.median(sh[j]);V=np.array([x2(d)[0] for d in D]);k=int(np.clip(V.argmin(),1,len(D)-2));d=D[k]
            for h in(.001,.0003,.0001): a,b,e=(x2(d+w)[0] for w in(-h,0,h));d=d+np.clip(h*(a-e)/2/(a-2*b+e+1e-15),-3*h,3*h) if a-2*b+e>0 else d
            w=.001;a,b,e=(x2(d+u)[0] for u in(-w,0,w));er=np.sqrt(b/(len(j)-5)/((a-2*b+e)/w/w/2)) if a-2*b+e>0 else .01;O.append((q,T.mean(),d,er,x2(d)[1]));sh[j]=d
    O=np.array(O)
np.savetxt(H+'times.csv',O,delimiter=',',fmt=['%d','%.4f','%.6f','%.6f','%.4f'],header='sector,btjd,shift_d,err_d,scale',comments='')
print('template on f = %.10f a day; shifts in seconds:'%f);[print('  s%d %.3f %+8.1f +- %5.1f  scale %.3f'%(a,b,c_*86400,e*86400,z)) for a,b,c_,e,z in O]
