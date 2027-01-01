"""Both ways round on one set of errors, from several weight ratios, each way begun from the best fit and its mirror.   python3 both_ways.py STAR k k k ..."""
import joint as J,pickle,numpy as np,sys
k=sys.argv[1];KK=[float(x) for x in sys.argv[2:]];G=pickle.load(open(J.C+k+'-lm.pkl','rb'));g=[g for g in G if g[0]==0][0]
def go(a):
    w,k0=a;b=g[2].copy();b[11]+=np.pi*w;s=J.Star(k);s.tin=b[4];s.LO,s.HI=s.lims();s.way(w);s.sig[:]=g[4];s.keep[:]=g[5];s.tr=g[3];s.basis(g[2]);r=(1+k0)/(1+b[0]);b[0]=k0;b[12:15]*=r**.5;x,c,A=J.lm(s,b,40,tol=.05);p=s.phys(x);m=s.chi(x,True);r=m[4]**2;return w,k0,c,s.prior(x),p,x,{int(q):round(float(r[s.sec==q].sum())) for q in np.unique(s.sec)}
if __name__=='__main__':
    with J.Pool(4) as p: R=p.map(go,[(w,k) for w in(0,1) for k in KK],chunksize=1)
    pickle.dump(R,open(J.C+k+'-ways.pkl','wb'))
    for w,k0,c,pr,p,x,q in sorted(R,key=lambda r:r[2]): print('way',w,'from %.2f'%k0,'chi2 %.1f (prior %.1f)'%(c,pr),'k %.3f M %.2f %.2f %.2f R %.2f %.3f %.3f cio %.4f cii %.4f dO %.2f Te %.3f us %.2f'%(x[0],*p[:3],*p[12:15],x[9],x[10],x[11],x[6],x[18]),q)
