"""What the accepted solutions of tilt.py foretell: the next eclipses, and when they began and end.   python3 predict.py ROW ... """
import sys,json,ctypes,datetime as DT,numpy as np,tilt as T
day=lambda x:(DT.datetime(2014,12,8,12)+DT.timedelta(days=float(x))).strftime('%Y-%m-%d %H:%M')
def passes(s,x,to,f=1.):
    m=np.empty(3);st=np.empty(18);R=np.empty(3);L=np.empty(4);x=np.ascontiguousarray(x,float);T.Lb.stl_(ctypes.byref(s.d),T.p_(x),T.p_(m),T.p_(st),T.p_(R),T.p_(L));n=int(abs(to-s.Ec)/s.P*2.6)+50;o=np.empty((n,3));k=T.Lb.passes(T.p_(m),T.p_(st),T.cd(s.Ec+s.off),T.cd(s.d.h*f),T.cd(to),n,T.p_(o));o=o[:k];return o[:,0],o[:,1]/R[:2].sum(),(o[:,2]>0).astype(int),R,L
if __name__=='__main__':
    for r in sys.argv[1:]:
        s=T.S(r);A=[np.array(x) for x in json.load(open(T.H+f'tilt-{r}.json'))];c=np.array([s.chi(x)[0] for x in A]);i=np.argsort(c);scale=c[i[0]]/len(s.t);keep=[A[j] for j in i if c[j]<c[i[0]]+25*max(scale,1)];print(r,len(keep),'solutions kept; best chi2 %.0f for %d points'%(c[i[0]],len(s.t)));N={0:[],1:[]}
        for x in keep:
            out=[]
            F=passes(s,x,T.np.float64(32000.)) ;B=passes(s,x,-32000.);P3=np.exp(x[5]);e3=np.hypot(x[7],x[8])
            for k in(0,1):
                t,g=F[0][F[2]==k],F[1][F[2]==k];tb,gb=B[0][B[2]==k],B[1][B[2]==k];last=t[np.flatnonzero(g>1)[0]-1] if (g>1).any() else np.inf;first=tb[np.flatnonzero(gb>1)[0]-1] if (gb>1).any() else -np.inf
                nx=t[t>4406][:2];N[k].append(nx);out.append('%s: %s to %s, gap next %.2f'%('main' if k==0 else 'second','%.1f'%(2014.936+first/365.25) if np.isfinite(first) else 'before 1927','%.1f'%(2014.936+last/365.25) if np.isfinite(last) else 'after 2102',g[t>4406][0]))
            cc=s.chi(x)[0];i1,i3=np.arccos(x[11]),np.arccos(x[9]);lean=np.degrees(np.arccos(np.cos(i1)*np.cos(i3)+np.sin(i1)*np.sin(i3)*np.cos(x[10])));print('  P3 %6.0f d, m3/pair %.3f, e %.3f, e3 %.2f, lean %3.0f, chi2 %.0f | '%(P3,np.exp(x[4]),np.hypot(x[2],x[3]),e3,lean,cc)+' | '.join(out))
        for k in(0,1):
            z=np.array([v[:2] for v in N[k] if len(v)>1]);print('  next',('main','second')[k],[day(np.median(z[:,j]))+' (%.1f h either way)'%(np.ptp(z[:,j])*12) for j in range(z.shape[1])])
