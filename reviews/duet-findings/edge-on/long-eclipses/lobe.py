"""Gaia DR3 1868957875022150528 (RA 317.4084, Dec +38.2127, G 12.5): a star that fills its Roche lobe hides a hot one every 36 days.   python3 lobe.py
Mesh of the big star on its equipotential (gravity and limb darkening), a round hot star; each sector keeps its own scale, slope and neighbours' light."""
import os,sys,json,numpy as np
os.environ.setdefault('MINE',os.path.expanduser('~/.cache/duet-giantlight/'));os.environ.setdefault('ALSO',os.path.expanduser('~/.cache/duet-longlight/'))
import longfit as L,eclfit as E   # the light of rows.py must be fetched
R='G1868957875022150528'
nt,npf=34,68;th=(np.arange(nt)+.5)*np.pi/nt;ph=(np.arange(npf)+.5)*2*np.pi/npf;TH,PH=[v.ravel() for v in np.meshgrid(th,ph,indexing='ij')]
DX,DY,DZ=np.sin(TH)*np.cos(PH),np.sin(TH)*np.sin(PH),np.cos(TH);dOm=np.sin(TH)*np.pi/nt*2*np.pi/npf
def pot(r,Q,x=None,z=None): x=DX if x is None else x;z=DZ if z is None else z;return 1/r+Q*(1/np.sqrt(1-2*x*r+r*r)-x*r)+.5*(1+Q)*r*r*(1-z*z)
def surface(q,fill):
    Q=1/q;a,b=.02,.95
    f=lambda s:-1/s**2+Q*(1/(1-s)**2-1)+(1+Q)*s
    for _ in range(60):
        m=(a+b)/2
        if f(m)<0: a=m
        else: b=m
    xl=a;OL=pot(xl,Q,1.,0.);O=OL if fill>=1 else pot(xl*fill,Q,1.,0.);lo=np.full(len(DX),1e-3);hi=np.full(len(DX),xl*min(fill,1.)*1.0001)
    for _ in range(45):
        m=(lo+hi)/2;k=pot(m,Q)>O;lo=np.where(k,m,lo);hi=np.where(k,hi,m)
    r=(lo+hi)/2;X,Y,Z=r*DX,r*DY,r*DZ;d3=((1-X)**2+Y*Y+Z*Z)**1.5;gx=-X/r**3+Q*((1-X)/d3-1)+(1+Q)*X;gy=-Y/r**3-Q*Y/d3+(1+Q)*Y;gz=-Z/r**3-Q*Z/d3;g=np.sqrt(gx**2+gy**2+gz**2);n=-np.array([gx,gy,gz])/g;cosb=(n[0]*DX+n[1]*DY+n[2]*DZ);return np.array([X,Y,Z]),n,g,r*r*dOm/cosb,(3*(r**3*dOm).sum()/3/4/np.pi)**(1/3)
def curve(p,phase,beta=.45,u=(.5,.2)):
    """light of both stars; phase 0 = the hot star hidden.  beta: light in TESS's band goes as gravity to this power"""
    q,inc,rh,lh,fill,refl=p;S,n,g,dA,rv=surface(q,fill);I0=(g/g.mean())**beta;hs=np.array([1-S[0],-S[1],-S[2]]);dh=np.sqrt((hs**2).sum(0));mu0=np.clip((n*hs).sum(0)/dh,0,1);I0=I0+refl*mu0/dh**2*.1
    si,ci=np.sin(inc),np.cos(inc);o=np.array([-np.cos(2*np.pi*phase)*si,np.sin(2*np.pi*phase)*si,np.full(len(phase),ci)])   # towards us: at phase 0 the big star is in front
    mu=o.T@n;V=mu>0;m=np.where(V,mu,0);w=I0*dA*m*(1-u[0]*(1-m)-u[1]*(1-m)**2);e1=np.array([np.sin(2*np.pi*phase),np.cos(2*np.pi*phase),0*phase]);e2=np.cross(o.T,e1.T).T
    px=e1.T@S;py=e2.T@S;hx,hy=e1[0],e2[0];zh=o[0];F=np.zeros(len(phase));H=np.full(len(phase),lh)
    d2=(px-hx[:,None])**2+(py-hy[:,None])**2;front=zh>0
    soft=np.clip((np.sqrt(d2)-rh)/.008+.5,0,1);w=np.where(front[:,None],w*soft,w);F=w.sum(1)
    # the hot star behind: share of its disc outside the big star's outline
    sh=(~front)&(np.hypot(hx,hy)<.5)
    if sh.any():
        an=np.linspace(0,2*np.pi,49)[:-1];rr=np.sqrt((np.arange(8)+.5)/8);gx=(rr[:,None]*np.cos(an)).ravel()*rh;gy=(rr[:,None]*np.sin(an)).ravel()*rh
        for i in np.flatnonzero(sh):
            a=np.arctan2(py[i],px[i]);rho=np.hypot(px[i],py[i]);b=((a+np.pi)/2/np.pi*72).astype(int)%72;lim=np.zeros(72);np.maximum.at(lim,b,rho);x,y=gx+hx[i],gy+hy[i];at=(np.arctan2(y,x)+np.pi)/2/np.pi*72-.5;j=np.floor(at).astype(int);fr=at-j;l=lim[j%72]*(1-fr)+lim[(j+1)%72]*fr;H[i]=lh*np.clip((np.hypot(x,y)-l)/.006+.5,0,1).mean()
    big=F[~front].max() if (~front).any() else F.max();return F/F0(p,beta,u)*(1-lh)+H,rv
_c={}
def F0(p,beta,u):
    k=(round(p[0],7),round(p[1],7),round(p[4],7),round(p[5],7))
    if k not in _c:
        q,inc,rh,lh,fill,refl=p;S,n,g,dA,rv=surface(q,fill);I0=(g/g.mean())**beta;o=np.array([0,np.sin(inc),np.cos(inc)]);m=np.clip(n.T@o,0,None);_c.clear();_c[k]=(I0*dA*m*(1-u[0]*(1-m)-u[1]*(1-m)**2)).sum()
    return _c[k]
def data():
    O=[]
    for s in('15-1-1','56-2-2','75-4-4','76-4-3','82-2-1','83-2-2'):
        Z=np.load(L.C+'lc1/'+s+'.npz');a,b,bg,g=L.light(Z[R].astype(float),Z[R+'|xy']);t=Z['t'];t=t+E.L_delay(t.mean(),R,Z['cr']);k=bg<np.median(bg)+6*L.rstd(bg)+30;O.append((t[k][::2],a[k][::2]/np.median(a)))
    return O
def res(x,D,full=False,**kw):
    P,T0=x[:2];p=x[2:];r=[];B=[];g=np.linspace(-.5,.5,301);g=np.sort(np.r_[g,np.linspace(-.06,.06,121)]);m,rv=curve(p,g,**kw)
    for t,y in D:
        f=np.interp(((t-T0)/P+.5)%1-.5,g,m);A=np.c_[f,np.ones(len(t)),t-t.mean()];c=np.linalg.lstsq(A,y,rcond=None)[0]
        if c[1]<0: c=np.r_[np.linalg.lstsq(A[:,[0,2]],y,rcond=None)[0][:1],0.,np.linalg.lstsq(A[:,[0,2]],y,rcond=None)[0][1:]]
        r.append((y-A@c)/.0025);B.append(c[1]/(c[0]+c[1]))
    return (np.concatenate(r),B,rv) if full else np.concatenate(r)
def lm(x,D,st,LO,HI,it=25,**kw):
    lam=.01;r=res(x,D,**kw);c=r@r
    for _ in range(it):
        J=np.array([(res(x+np.eye(len(x))[i]*st[i],D,**kw)-r)/st[i] for i in range(len(x))]).T;A=J.T@J;g=J.T@r;dn=0
        for _ in range(6):
            y=np.clip(x-np.linalg.solve(A+lam*np.diag(np.diag(A)+1e-9),g),LO,HI);r2=res(y,D,**kw)
            if r2@r2<c: dn=c-r2@r2;x,r,c=y,r2,r2@r2;lam=max(lam/5,1e-8);break
            lam*=6
        if dn<1e-3*c/10: break
    return x,c,np.sqrt(np.diag(np.linalg.pinv(A)))
ST=np.array([1e-4,.003,.002,.003,.0007,.003,.004,.05]);LO=np.array([35.9,3546,.02,1.2,.01,.2,.6,0]);HI=np.array([36.05,3549,.6,1.5708,.12,.9,1.,8.])
def run(a):
    q,i,kw=a;D=data();x=np.array([35.9685,T00,q,i,.055,.56,.995,.5]);return (*lm(x,D,ST,LO,HI,**kw),a)
T00=3547.864
if __name__=='__main__':
    from multiprocessing import Pool
    J=[(q,i,{}) for q in(.06,.1,.18) for i in(1.5,1.40)]
    with Pool(4) as p: X=sorted(p.map(run,J),key=lambda v:v[1])
    for x,c,e,a in X: print('chi2 %.0f'%c,' '.join('%.4f'%v for v in x),a[:2])
    x,c,e,a=X[0];r,B,rv=res(x,data(),True);s=np.sqrt(c/len(r));print('n',len(r),'rms ppt %.2f'%(2.5*np.sqrt(np.mean(r**2))));print('errors',' '.join('%.4f'%v for v in e*s*2));print('neighbours',np.round(B,3),'volume radius %.4f'%rv);json.dump(list(x),open('lobe.json','w'))
    # how much rests on the gravity darkening and the limb: fits with other laws
    J=[(q0,1.53,k) for k in(dict(beta=.25),dict(beta=.35),dict(beta=.6),dict(u=(.6,.2))) for q0 in(.117,)]
    with Pool(4) as p:
        for x,c,e,a in p.map(run,J): print('with',a[2],'chi2 %.0f'%c,'q %.3f i %.1f r_hot %.4f light %.3f fill %.3f'%(x[2],np.degrees(x[3]),x[4],x[5],x[6]),'volume radius %.4f'%surface(x[2],x[6])[4])
