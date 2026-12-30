"""Do R9607's two small stars pass in front of its bright one, and behind it?  300 solutions drawn from the fit's own errors (turning.py, best family), DR4's orbit in the prior; each passage of 2018-2029: the chance of a dip over 0.5%, its depth and its middle.   python3 crossing.py > crossing-output.txt"""
import sys;sys.argv=['turning.py','x'];import turning as T,numpy as np,json;from concurrent.futures import ProcessPoolExecutor
S=T.S;k='R9607';q0=np.array(next(iter(json.load(open(T.D+'solutions.json'))[k].values()))[1]);from weigh import day
def setup():
    X=S.Star(k);r0=X.res(q0);n=len(q0);J=np.empty((len(r0),n));st=T.S.CLASSES[k].sc*.02
    for i in range(n): p=q0.copy();p[i]+=st[i];J[:,i]=(X.res(p)-r0)/st[i]
    C=np.linalg.pinv(J.T@J);return X,C,(r0**2).sum()
def one(a):
    s,C,c0=a;g=np.random.default_rng(s);X=S.Star(k);out=[]
    p=q0.copy();c=c0;L=np.linalg.cholesky(C+np.diag(1e-14*np.ones(len(q0))))
    for i in range(420):      # a short Metropolis walk from the best fit
        z=p+L@g.normal(size=len(p))*.42
        if (z<T.S.CLASSES[k].LO).any() or (z>T.S.CLASSES[k].HI).any(): continue
        x=(X.res(z)**2).sum()
        if np.log(g.random())<(c-x)/2: p,c=z,x
        if i>120 and i%12==0:
            Y=S.Star(k);W=S.path(p,Y.TE,1000.,5300.,Y.h)
            for n in range(int((1300-p[10])//p[9]),int((5100-p[10])//p[9])+1):
                for fr in(True,False):
                    try: tc=T.S.M.conj(p,*W,Y.h,p[10]+n*p[9]+(0 if fr else .5*p[9]),fr)
                    except Exception: continue
                    if not 1350<tc<5100: continue
                    t=np.arange(tc-3,tc+3,.02);l=np.array([[np.hypot(*(m[j,:2]-m[0,:2])) for j in(1,2)] for m in(T.S.M.at(*W,Y.h,u) for u in t)]);h=np.array([T.S.M.hid(a_,p[3],p[3+j],.4)*(1-p[6]*(1+p[7])) if fr else T.S.M.hid(a_,p[3+j],p[3],.4)*(p[6] if j==1 else p[6]*p[7]) for r in l for j,a_ in((1,r[0]),(2,r[1]))]).reshape(-1,2).sum(1);i_=h.argmax();out.append((round(tc/20),fr,100*h[i_]*p[8],t[i_],tc,c))
    return out
if __name__=='__main__':
    X,C,c0=setup();print('best chi2 %.1f'%c0)
    with ProcessPoolExecutor(4) as e: R=[y for x in e.map(one,[(s,C,c0) for s in range(4)]) for y in x]
    R.sort(key=lambda r:r[4]);G=[[R[0]]]
    for r in R[1:]: G.append([r]) if r[4]-G[-1][-1][4]>60 else G[-1].append(r)
    print('chi2 of the draws %.0f to %.0f'%(min(r[5] for r in R),max(r[5] for r in R)))
    for g in G:
        d=np.array([x[2] for x in g]);t=np.array([x[3] for x in g]);u=d>.5;print('%s pair %-8s line-up %s: %3.0f%% of %d draws dip over 0.5%%'%('BTJD %.0f'%np.median([x[4] for x in g]),'in front' if g[0][1] else 'behind',day(np.median([x[4] for x in g]))[:10],100*u.mean(),len(d))+('; depth %.1f%% (%.1f to %.1f), middle %s +- %.1f h'%(*np.quantile(d[u],[.5,.16,.84]),day(np.median(t[u]))[:16],24*t[u].std()) if u.sum()>3 else ''))
