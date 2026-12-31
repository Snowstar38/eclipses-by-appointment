"""R611 (TIC 176048490): every main and second eclipse in seven sectors of full-frame light, each kind timed with one shape, set against a steady clock.
python3 fetch.py first (cutouts, 1 min, network).   python3 times.py > times-output.txt   -> times.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../../triples/tipping',H+'../../ffi-pixels',H+'../../novelty']
import numpy as np,pandas as pd,cut as lk
P,T0=12.77337645,2973.25954728;ra,de=121.39147,-20.041116;C2=os.path.expanduser('~/.cache/duet-tipping/')
S=(7,34,61,88,109,110,111);L={}
for s in S:
    t,y,c,bg,xy,_=lk.lc(f'{C2}176048490-{s}.npz',ra,de,cad=10.);z=np.load(f'{C2}176048490-{s}.npz');ex=max(np.median(np.diff(z['t'])),10/1440);L[s]=(t,y/np.median(y),ex)
def trap(t,c,w,g,ex): return np.mean([np.clip((w/2-abs(t+k*ex-c))/(g*w),0,1) for k in(-.4,-.2,0,.2,.4)],0)
def solve(t,y,c,w,g,ex):
    A=np.c_[np.ones(len(t)),t-c,(t-c)**2,-trap(t,c,w,g,ex)];q=np.linalg.lstsq(A,y,rcond=None)[0];r=y-A@q;return (r*r).sum(),q[3],r
W=[]
for kind,ph,w0 in(('main',0,.22),('second',.3683,.15)):
    E=[]
    for s in S:
        t,y,ex=L[s]
        for n in range(int((t[0]-T0)/P-ph)-1,int((t[-1]-T0)/P-ph)+2):
            c=T0+(n+ph)*P;i=abs(t-c)<.55
            if (abs(t[i]-c)<.1).sum()<.75*.2/ex or (t[i]<c-.15).sum()<.15/ex or (t[i]>c+.15).sum()<.15/ex: continue
            E.append((s,n,t[i],y[i],ex,c))
    # shape: shared w,g; time of each on a grid, twice round
    best=None
    for w in np.arange(w0-.05,w0+.06,.01):
        for g in(.05,.15,.25,.3,.35,.4,.5):
            q=0
            for s,n,t,y,ex,c in E:
                sg=1.48*np.median(abs(np.diff(y,2)))/6**.5;q+=min(solve(t,y,c+d,w,g,ex)[0] for d in(np.arange(-.008,.0081,.002) if kind=='main' else np.arange(-.02,.021,.005)))/sg**2
            if best is None or q<best[0]: best=(q,w,g)
    _,w,g=best;print(kind,'length %.2f h, slope share %.2f'%(w*24,g))
    for s,n,t,y,ex,c in E:
        G=np.arange(-.03,.0301,.0005);Q=np.array([solve(t,y,c+d,w,g,ex)[0] for d in G]);k=Q.argmin();sg=np.sqrt(Q[k]/(len(t)-7));k=min(max(k,3),len(G)-4);p=np.polyfit(G[k-3:k+4],Q[k-3:k+4]/sg**2,2);W.append((kind,s,n,c-p[1]/2/p[0],1/np.sqrt(max(p[0],1e-9)),1e3*solve(t,y,c-p[1]/2/p[0],w,g,ex)[1]))
if __name__!='__main__': W=W
d=pd.DataFrame(W,columns='kind s n t e ppt'.split());d.to_csv(H+'times.csv',index=False)
A=np.c_[d.n,(d.kind=='main')*1.,(d.kind=='second')*1.];fl=np.hypot(d.e,.0002);q,cv=np.linalg.lstsq(A/fl.values[:,None],d['t']/fl,rcond=None)[0],np.linalg.inv((A/fl.values[:,None]).T@(A/fl.values[:,None]));r=d['t']-A@q;d['oc']=r*1440;d['emin']=d.e*1440
print(d.round(4).to_string());print('chi2',((r/fl)**2).sum(),len(d)-3,'P',q[0],cv[0,0]**.5,'T0',q[1],'phase2',(q[2]-q[1])/q[0],np.sqrt(cv[1,1]+cv[2,2])/q[0])
m=d.kind=='main';pp=[np.linalg.lstsq(np.c_[np.ones(k.sum()),d.n[k]]/fl[k].values[:,None],d['t'][k]/fl[k],rcond=None)[0] for k in(m,~m)];print('periods apart: main %.6f second %.6f'%(pp[0][1],pp[1][1]))
