"""The fit's misfit along the weight ratio k (giant over pair), everything else free, one set of errors.   python3 profile.py STAR way k0 k1 n"""
import joint as J,pickle,numpy as np,sys
k,w=sys.argv[1],int(sys.argv[2]);KK=np.linspace(float(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]));g=[g for g in pickle.load(open(J.C+k+'-lm.pkl','rb')) if g[0]==w][0];b=g[2]
def go(a):
    way,ks=a;s=J.Star(k);s.tin=b[4];s.LO,s.HI=s.lims();s.way(w);s.sig[:]=g[4];s.keep[:]=g[5];s.tr=g[3];s.basis(b);pr=s.prior;R=[];x=b.copy()
    for k0 in ks:
        r=(1+k0)/(1+x[0]);x[0]=k0;x[12:15]*=r**(.67 if not s.S.get('Rlum') else .4);s.prior=lambda y,k0=k0:pr(y)+((y[0]-k0)/.0005)**2
        x,c,A=J.lm(s,x,25,tol=.05);p=s.phys(x);R.append((k0,c,p[0],p[1],p[2],p[12],p[13],p[14],p[7],x[2],x[15]))
    return R
if __name__=='__main__':
    i=int(abs(KK-b[0]).argmin())
    with J.Pool(4) as p: R=sorted(x for r in p.map(go,[(0,KK[i:][::2]),(0,KK[i:][1::2]),(0,KK[:i][::-1][::2]),(0,KK[:i][::-1][1::2])]) for x in r)
    m=min(r[1] for r in R)
    for r in R: print('k %.3f  dchi2 %6.1f  M %.2f %.3f %.3f  R %.2f %.3f %.3f  e %.4f fb %.3f pairlight %.4f'%(r[0],r[1]-m,*r[2:]))
