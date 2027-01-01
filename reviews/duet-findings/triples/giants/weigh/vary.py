"""How far the answer moves when the reading of the light is changed.   python3 vary.py STAR way"""
import joint as J,sys,pickle,numpy as np
k,w=sys.argv[1],int(sys.argv[2])
V={'as fitted':{},'aperture 1.3 px':dict(ap=1.3),'aperture 2.2 px':dict(ap=2.2),'trend knots x0.7':'k.7','trend knots x1.5':'k1.5','errors without red noise':'w'}
for s in J.ST[k].get('drop',[]): V['without sector %d'%s]=dict(skip=[s])
def go(a):
    n,v=a;S=J.ST[k]
    if isinstance(v,dict): S.update(v)
    elif v[0]=='k': S['knot']*=float(v[1:]);S['wide']={q:x*float(v[1:]) for q,x in S['wide'].items()}
    b=pickle.load(open(J.C+k+'-mc%d.pkl'%w,'rb'))[1][:-1];s=J.init(k);s.way(w);t0=b[s.NM.index('tin')];s.tin=t0;s.LO,s.HI=s.lims();s.way(w);J.settle(s,b)
    x=b
    for _ in range(3):
        x,c,A=J.lm(s,x,12);J.settle(s,x)
        if v=='w':
            r=s.chi(x,True)[4]*s.sig
            for q in np.unique(s.sec): i=s.sec==q;s.sig[i]=1.48*np.median(abs(r[i]))
            s.basis(x)
    p=s.phys(x);return '%-26s M %.2f %.2f %.2f  R %.2f %.3f %.3f  ratio %.3f  e %.4f  pair light %.4f  chi2 %.0f for %d'%(n,*p[:3],*p[12:15],x[0],p[7],x[15],s.chi(x),s.keep.sum())
if __name__=='__main__':
    with J.Pool(4) as p:
        for r in p.imap(go,V.items(),chunksize=1): print(r,flush=True)
