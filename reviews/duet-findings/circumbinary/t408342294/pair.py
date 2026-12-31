"""The two stars alone: every main and second eclipse of sectors 19-86, fitted -> pair.json, pair-output.txt.   python3 pair.py"""
from model import *;TR0=T0+round((TR-T0)/P)*P
X=[]
for s in S:
    t,y,c,bg,xy,_=light(s,10.,2.6);ex=np.median(np.diff(t));y=y/np.median(y);sg=1.48*np.median(abs(np.diff(y,2)))/6**.5
    for k,p in((0,0.),(1,PS)):
        for n in range(int((t[0]-T0)/P-p)-1,int((t[-1]-T0)/P-p)+2):
            tc=T0+(n+p)*P;i=abs(t-tc)<.32
            if ((t[i]<tc-.13).sum()<6) or ((t[i]>tc+.13).sum()<6) or (abs(t[i]-tc)<.1).sum()<4 or (abs(t[i]-tc)<.12).sum()<.8*.24/ex: continue
            X.append((s,k,n,t[i],y[i],np.full(i.sum(),max(sg,1.5e-4)),np.full(i.sum(),ex)))
j=sorted(range(len(X)),key=lambda i:X[i][3][0]);X=[X[i] for i in j];T=np.concatenate([x[3] for x in X]);Y=np.concatenate([x[4] for x in X]);SG=np.concatenate([x[5] for x in X]);EX=np.concatenate([x[6] for x in X]);W=np.concatenate([np.full(len(x[3]),i) for i,x in enumerate(X)])
Q=[]
for i in range(len(X)): k=W==i;z=T[k]-T[k].mean();Q.append((np.flatnonzero(k),np.linalg.qr(np.c_[np.ones(k.sum()),z,z*z]/SG[k][:,None])[0]))
o=np.argsort(T);M1=1.2
def bodies(q):
    P_,T_,ec,es,R1,R2,ci,L2,u1,v1,u2,M2=q;e=np.hypot(ec,es);return np.array([M1,M2]),(P_,e,np.arctan2(es,ec),np.arccos(ci),0.,T_),np.array([R1,R2]),L2,np.array([u1,v1,u2,0.])
def resid(q):
    m,inn,R,Lt,u=bodies(q);f=np.empty(len(T));f[o]=light_of(m,state(m,inn),T[o],EX[o],R,Lt,u);r=(Y/f)/SG
    for k,B in Q:
        r[k]-=B@(B.T@r[k]);d=(1-f[k])/SG[k];d-=B@(B.T@d);r[k]-=d*np.clip((d@r[k])/(d@d+1/.02**2),-.05,.05)      # each eclipse's depth may be out by some 2% (neighbours, the sky taken off)
    return r
def lm(f,q,st,pri=None,it=12,say=False):
    q=np.array(q,float);st=np.array(st,float);F=lambda q:np.r_[f(q),[] if pri is None else [(q[i]-a)/b for i,a,b in pri]];r=F(q);c=r@r;l=1e-2
    for n in range(it):
        J=np.array([(F(q+d)-F(q-d))/(2*s) for s,d in zip(st,np.diag(st))]).T;A=J.T@J;g=J.T@r;ok=False
        for _ in range(8):
            d=np.linalg.solve(A+l*np.diag(np.diag(A)),-g);z=F(q+d);cz=z@z
            if np.isfinite(cz) and cz<c: ok=True;break
            l*=6
        if not ok: break
        dc=c-cz;q=q+d;r=z;c=cz;l/=8
        if say: print(n,round(c,1),q.round(5))
        if dc<.05: break
    return q,c,np.linalg.inv(A)
N='P T0 ecosw esinw R1 R2 cosi L2 u1 v1 u2 M2'.split();PR=[(10,.4,.15),(11,.49,.04)]
if __name__=='__main__':
    L=[];say=lambda *a:(L.append(' '.join(map(str,a))),print(*a))
    say(len(X),'eclipses,',len(T),'points');w0=.0556
    B=None
    for es in(0.,.1,-.1):
        r=lm(resid,[P,TR0,w0,es,1.33,.52,.02,.014,.22,.18,.4,.49],[1e-5,1e-4,1e-4,1e-3,3e-3,3e-3,1e-3,1e-4,.02,.02,.05,.02],PR,20);print(es,r[1],r[0].round(4))
        if B is None or r[1]<B[1]: B=r
    q,c,C=B;C*=c/(len(T)-3*len(X)-8);say('chi2 %.0f for %d'%(c,len(T)-3*len(X)-8))
    for n,a,e in zip(N,q,np.sqrt(np.diag(C))): say('%-6s %.6f +- %.6f'%(n,a,e))
    json.dump(dict(zip(N,q)),open(H+'pair.json','w'),indent=1);open(H+'pair-output.txt','w').write('\n'.join(L)+'\n')
