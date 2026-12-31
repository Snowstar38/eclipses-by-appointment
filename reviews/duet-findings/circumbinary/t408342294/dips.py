"""Each dip by itself: a dark disc going at a steady speed past the bright star, which moves as the pair turns -> dips.csv, dips-output.txt.   python3 dips.py"""
from pair import *
pj=json.load(open(H+'pair.json'));q0=np.array([pj[n] for n in N]);m,inn,R,L2,u=bodies(q0);st=state(m,inn)
RJ=.10045;RE=.009168
def star1(t):
    """x of the bright star about the pair's centre, Rsun, at times seen"""
    P_,e,w,i,Om,T_=inn;tp=tconj(P_,e,w,T_);f=m[1]/m.sum();return np.array([-f*rel(P_,e,w,i,Om,tp,x,m.sum())[0][0]*RS for x in t])
u1,v1=u[0],u[1]
def lost(d,k):
    o=np.empty(len(d));g=np.linspace(0,1.3,131)
    if (k,) not in C_: C_[(k,)]=np.array([G.hid2(float(z),float(k),u1,v1) for z in g])
    return np.interp(d,g,C_[(k,)],right=0)
C_={};G.hid2.restype=F_;G.hid2.argtypes=[F_]*4
E=((43,2474.762),(59,2914.965),(59,2928.243),(70,3230.995))
def one(s,tc0,sense=1,W_=.45):
    t,y,c,bg,xy,_=light(s,10.);y=y/np.median(y);sg=1.48*np.median(abs(np.diff(y,2)))/6**.5;i=(abs(t-tc0)<W_);ph=fo(t);i&=(abs(ph)>.13)&(abs(fo(t,PS))>.13);t,y=t[i],y[i];B=np.linalg.qr(np.c_[np.ones(len(t)),t-tc0,(t-tc0)**2])[0];xs=star1(t);r0=y-B@(B.T@y);z0=(r0@r0)/sg**2;O=[]
    ks=np.arange(.036,.0701,.001);x0=np.interp(tc0,t,xs)
    from itertools import product
    for tc in np.arange(tc0-.03,tc0+.0301,.004):
        X=np.interp(tc,t,xs)
        for v in np.arange(3,22.1,.4):
            dx=(-sense*v*(t-tc)-(xs-X))/R[0]       # in front, the pair's own way round is towards -x
            for b in np.arange(0,1.0,.05):
                d=np.hypot(dx,b)
                for k in ks:
                    h=lost(d,k)/(1+L2);a=h-B@(B.T@h);z=r0+a;O.append(((z@z)/sg**2,tc,v,b,k))
    return z0,np.array(O),len(t),sg,(t,y,xs,B)
def job(a): s,t,se=a;z0,O,n,sg,_=one(s,t,se);return s,t,se,z0,O,n,sg
if __name__=='__main__':
    L=[];say=lambda *a:(L.append(' '.join(map(str,a))),print(*a));rows=[]
    with ProcessPoolExecutor(4) as p: Z=list(p.map(job,[(s,t,1) for s,t in E]+[(s,t,-1) for s,t in E]))
    Mt=m.sum()
    for s,t,se,z0,O,n,sg in Z:
        g=O[:,0].argmin();w=np.exp(-(O[:,0]-O[g,0])/2/max(1,O[g,0]/(n-7)));w/=w.sum();f=lambda i:(w@O[:,i],np.sqrt(w@(O[:,i]-w@O[:,i])**2));Pc=lambda v:2*np.pi*GM*Mt/(v/RS)**3
        say('BTJD %.3f %s: no dip chi2 %.0f, best %.1f for %d; tc %.4f+-%.4f speed %.1f+-%.1f Rsun/d (circle of %.0f d; best %.0f) b %.2f+-%.2f radius %.4f+-%.4f of star 1 = %.2f+-%.2f RJ; best v %.1f b %.2f k %.3f; pair phase %.3f star 1 moves %+.1f'%(t,'same way' if se>0 else 'backwards',z0,O[g,0],n,*f(1),*f(2),Pc(f(2)[0]),Pc(O[g,2]),*f(3),*f(4),f(4)[0]*R[0]/RJ,f(4)[1]*R[0]/RJ,*O[g,2:],((t-T0)/P)%1,(star1([t-.05])-star1([t+.05]))[0]/.1))
        if se>0: rows.append((s,)+tuple(round(x,4) for i in(1,2,3,4) for x in f(i))+(round(z0-O[g,0],1),n))
    import csv;wr=csv.writer(open(H+'dips.csv','w'),lineterminator='\n');wr.writerow('sector btjd btjd_err speed_rsun_d speed_err b b_err k k_err dchi2 points'.split());wr.writerows(rows);open(H+'dips-output.txt','w').write('\n'.join(L)+'\n')
