"""Everything at once: 38 eclipses, three dips and the empty hours, two stars and the smaller body with its own weight -> full.json, full-output.txt.   python3 full.py"""
from photo import *
import pair as PA
from pair import T as TE,Y as YE,SG as SE,EX as XE,Q as QE,o as oE
ME=3.0035e-6
def unpack(p): return p[:12],p[12:19],p[19]
def fr(p,parts=False):
    q,b,mb=unpack(p);m_,inn_,R_,L2_,u_=bodies(q);e=np.hypot(b[1],b[2])
    if e>.45 or not .02<b[6]<.09: return np.full(len(TE)+len(TD)+60,99.)
    M=np.r_[m_,mb*ME];s_=state(M,inn_,[(b[0],e,np.arctan2(b[2],b[1]),np.arccos(np.clip(b[3],-1,1)),b[4],b[5])]);RR=np.r_[R_,b[6]*R_[0]]
    f=np.empty(len(TE));f[oE]=light_of(M,s_,TE[oE],XE[oE],np.r_[R_,1e-6],L2_,u_);r=(YE/f)/SE
    for k,B in QE: r[k]-=B@(B.T@r[k]);d=(1-f[k])/SE[k];d-=B@(B.T@d);r[k]-=d*np.clip((d@r[k])/(d@d+1/.02**2),-.05,.05)
    g=light_of(M,s_,TD,np.full(len(TD),1/144.),RR,L2_,u_);a=0;O=[r]
    for t,y,B,sg in D3: z=y/g[a:a+len(t)];O.append((z-B@(B.T@z))/sg);a+=len(t)
    ex=np.zeros(60);n=0;X=crossings(M,s_,1815.,3664.);info=[]
    for x in X:
        h=x[1]/R_[0]
        if h>1+b[6] or min(abs(x[0]-t) for t in EV[:,0])<.25: continue
        i=abs(FL[:,0]-x[0])<.75*np.sqrt((1+b[6])**2-h*h)*R_[0]/x[2]+.02;z=0
        if i.sum()>=3: l=light_of(M,s_,FL[i,0],np.full(i.sum(),1/48.),RR,L2_,u_)-1;z=(((FL[i,1]-l)**2-FL[i,1]**2)/FL[i,2]**2)[abs(l)<.02].sum()
        info.append((x[0],h,i.sum(),z))
        if n<60: ex[n]=np.sqrt(max(z,0));n+=1
    O.append(ex);return (O,info,X) if parts else np.concatenate(O)
SQ=[1e-6,1e-5,1e-5,3e-4,1e-3,1e-3,5e-4,1e-4,5e-3,1e-2,.03,.01];PRI=[(10,.4,.15),(11,.49,.04),(13,0,.15),(14,0,.15)]
def fit(a):
    p,mfix,it=a;p=np.array(p,float)
    if mfix is None: F=fr;S0=SQ+ST+[2.];x=p
    else: F=lambda x:fr(np.r_[x,mfix]);S0=SQ+ST;x=p[:19]
    best=None
    for _ in range(3):
        try: x,c,C=lm(F,x,S0,PRI,it)
        except Exception as e: print(repr(e));break
        if best is not None and best[0]-c<.3: best=(c,x,C);break
        best=(c,x,C)
    return mfix,best
if __name__=='__main__':
    import time;t0=time.time();b0=np.loadtxt(H+'polish.csv',delimiter=',',skiprows=1)[0,1:];p0=np.r_[q0,b0,0.];r=fr(p0);print('one',time.time()-t0,'start',r@r,flush=True)
    J=[(p0,None,8)]+[(p0,x,8) for x in(0.,30.,-30.)]
    with ProcessPoolExecutor(4) as p: Z=list(p.map(fit,J))
    for mf,b in Z:
        if b: print(mf,'chi2 %.1f'%b[0],b[1].round(5))
    c,x,C=Z[0][1];sd=np.sqrt(np.diag(C));L=[];say=lambda *a:(L.append(' '.join(map(str,a))),print(*a,flush=True));NN=N+'Pb eb_cosw eb_sinw cosi_b node_b T_b k_b mass_earths'.split()
    say('all together: chi2 %.1f for %d points, 20 numbers, %d baselines; weight held at 0: %.1f'%(c,len(TE)+len(TD),3*len(QE)+9,Z[1][1][0]))
    for n,a,e in zip(NN,x,sd): say('%-12s %.6f +- %.6f'%(n,a,e))
    json.dump(dict(p=list(map(float,x)),C=C.tolist(),names=NN,chi2=float(c)),open(H+'full.json','w'));open(H+'full-output.txt','w').write('\n'.join(L)+'\n')
