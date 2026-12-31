"""R1058 (TIC 41696319): waves locked to its orbit, and an eclipse that deepens on a steady clock.
python3 r1058.py fetch    cutouts of its eight sectors into ~/.cache/duet-tipping (network)
python3 r1058.py          waves (waves.csv), their place on the pixels, the eclipse's shape by year and its forecast -> output.txt, r1058.svg   (2 min; numpy, scipy)"""
import os,sys,re,glob,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../triples/changers')
import history as h
from scipy.optimize import least_squares
P,T0,F0=3.57811705,1685.2925,.40580;O=[];say=lambda s:(print(s,flush=True),O.append(s));NH=9
if sys.argv[1:]==['fetch']: print(h.grp(h.loc('R1058')));sys.exit()
def basis(t,n=NH): ph=((t-T0)/P+.5)%1-.5;x=(t-t.mean())/13;return ph,np.hstack([np.vander(x,5)]+[g(2*np.pi*j*ph)[:,None] for j in range(1,n+1) for g in(np.cos,np.sin)]+[np.cos(2*np.pi*F0*t)[:,None],np.sin(2*np.pi*F0*t)[:,None]])
L=h.sect('R1058',cad=10);E=[];A=[];R=[]
for s,t,f,_ in L:
    f=1e3*f/np.median(f);ph,V=basis(t);k=abs(ph*P*24)>1.8;w=k.copy()
    for _ in range(5): c,*_=np.linalg.lstsq(V[w],f[w],rcond=None);r=f-V@c;sd=1.48*np.median(abs(r[k]));w=k&(abs(r)<4*sd)
    R.append((s,t[w],r[w],(V[:,5:]@c[5:])[w]));C=np.linalg.inv(V[w].T@V[w])*sd**2*15;A.append([s,t.mean()]+[v for j in range(NH+1) for v in(np.hypot(c[5+2*j],c[6+2*j]),np.sqrt(C[5+2*j,5+2*j]),np.degrees(np.arctan2(c[6+2*j],c[5+2*j])))]);i=abs(ph*P*24)<3.2;E.append((s,ph[i]*P*24,r[i],sd))
import csv
with open(H+'waves.csv','w') as g: q=csv.writer(g,lineterminator='\n');q.writerow(['sector','btjd']+[f'{a}_{b}' for b in [f'h{j}' for j in range(1,NH+1)]+['f0.4058'] for a in('ppt','err','phase_deg')]);q.writerows([[a[0]]+[round(v,3) for v in a[1:]] for a in A])
A=np.array(A);say('waves, ppt (phase of greatest light, degrees of that wave, from mid-eclipse), by sector '+' '.join(f'{int(s)}' for s in A[:,0]))
for j in range(NH+1): say(f'  {"%d per orbit"%(j+1) if j<NH else "0.4058 a day"}: '+' '.join(f'{a:.1f}({p:+.0f})' for a,p in zip(A[:,2+3*j],A[:,4+3*j])))
# are the frequencies whole numbers of the orbit's?  each freed in turn, all sectors together
T=np.concatenate([a[1] for a in R]);Y=np.concatenate([a[2]+a[3] for a in R])
for n in range(2,7):
    G=np.arange(n/P-2.5e-4,n/P+2.5e-4,5e-6);y=Y.copy();ph=2*np.pi*(T-T0)/P;M=np.concatenate([[np.cos(j*ph),np.sin(j*ph)] for j in range(1,NH+1) if j!=n]+[[np.cos(2*np.pi*F0*T),np.sin(2*np.pi*F0*T)]]).T;y-=M@np.linalg.lstsq(M,y,rcond=None)[0];p=np.array([abs(np.exp(-2j*np.pi*g*T)@y) for g in G]);say(f'  wave {n}: strongest at {G[p.argmax()]*P:.4f} turns of the orbit ({2*p.max()/len(y):.2f} ppt steady over 5 yr)')
# place
yy,xx=np.mgrid[:15,:15];q=h.q.loc['R1058']
def loc(D,x,y):
    k=np.hypot(xx-x,yy-y)<5;B=(1e99,)
    for u in np.arange(-3,3.01,.2):
        for v in np.arange(-3,3.01,.2):
            p=np.exp(-((xx-x-u)**2+(yy-y-v)**2)/2/.8**2);a=(p[k]@D[k])/(p[k]@p[k]);z=((D[k]-a*p[k])**2).sum();B=min(B,(z,u,v))
    return np.array(B[1:])
Z=[]
for fn in glob.glob(h.lk.O+'41696319-*.npz'):
    t,f,c,bg,(x,y),Rr=h.lk.lc(fn,q.ra_deg,q.dec_deg,cad=30);ph,V=basis(t,7);d=abs(ph*P*24);V=np.c_[V,d<.7,(d>=.7)&(d<1.6)];ok=bg<np.median(bg)+6*1.48*np.median(abs(bg-np.median(bg)))+30;C=np.linalg.lstsq(V[ok],c[:,:,ok].reshape(225,-1).T,rcond=None)[0].reshape(-1,15,15);s0=loc(np.median(c,2),x,y);near=Rr<=1.6;z=[loc(-C[21],x,y)-s0]
    for j in(2,3,4,5): a,b=C[3+2*j],C[4+2*j];g=np.arctan2(b[near].sum(),a[near].sum());z.append(loc(a*np.cos(g)+b*np.sin(g),x,y)-s0)
    Z.append(z)
m=np.mean(Z,0);say('place on the pixels, off the star, mean of 8 sectors: eclipse %.2f px; waves 2-5 '%np.hypot(*m[0])+', '.join('%.2f'%np.hypot(*v) for v in m[1:])+' px')
# eclipse
X,W=np.polynomial.legendre.leggauss(40)
def hid(d,k,u=.35):
    o=np.zeros(len(d));lo=np.maximum(d-k,0);g=(lo<1)&(d<1+k);d,lo=d[g],lo[g];mh=np.sqrt(1-lo**2)[:,None];mu=.5*mh*(X+1);r=np.sqrt(1-mu*mu);I=(1-u*(1-mu))*mu;D=d[:,None];c=np.clip((r*r+D*D-k*k)/(2*r*np.maximum(D,1e-9)),-1,1);o[g]=(.5*mh*W*I*np.where(r+D<=k,np.pi,np.where(D>=r+k,0,np.arccos(c)))).sum(1)/np.pi/(.5-u/6);return o
B=np.array([(j,x[i].mean(),np.median(y[i]),max(1.25*sd/i.sum()**.5,1.85*np.median(abs(y[i]-np.median(y[i])))/i.sum()**.5,.25)) for j,(s,x,y,sd) in enumerate(E) for g in np.arange(-3,3.01,.2) if (i:=abs(x-g)<.1).sum()>=3]);si=B[:,0].astype(int);yr=2015+(A[:,1]-23.5)/365.25
def model(p,line):
    b=(p[2]+p[3]*(yr-2022))[si] if line else p[2:10][si];tc=p[10:18][si];v=2*np.pi*p[0]/P/24;return -1e3*sum(hid(np.hypot(b,v*(B[:,1]+u-tc)),p[1]) for u in(-.056,0,.056))/3
def res(p,line):
    r=B[:,2]-model(p,line);w=1/B[:,3]**2
    for s in range(8): i=si==s;r[i]-=(w[i]*r[i]).sum()/w[i].sum()
    return r/B[:,3]
for line in(0,1):
    z=np.zeros(8);b0=np.r_[1.03,-.015,z[:6]] if line else np.linspace(1.07,.99,8);o=min((least_squares(lambda p:res(p,line),np.r_[a,k,b0,z],bounds=(np.r_[2,.05,np.r_[.3,-.2,z[:6]-1] if line else z+.2,z-.3],np.r_[15,.7,np.r_[1.6,.2,z[:6]+1] if line else z+1.6,z+.3]),x_scale=np.r_[.3,.01,z+.02,z+.02],max_nfev=80) for a in(5.,7.) for k in(.15,.25)),key=lambda o:o.cost);p=o.x
    say(f'eclipse, a dark disc crossing a limb-darkened one, {"tilt on a straight line in time" if line else "tilt free in each sector"}: chi2 {2*o.cost:.0f} for {len(B)}; orbit {p[0]:.2f} star radii (density {p[0]**3*.01342/P**2:.2f} Suns), companion {p[1]:.2f} of the star; '+(f'{np.degrees(p[3]/p[0]):.3f} deg a year' if line else 'miss of the centres in star radii '+' '.join('%.3f'%v for v in p[2:10])+'; mid-eclipse off the steady clock, min '+' '.join('%+.1f'%(60*v) for v in p[10:18])))
J=np.array([(res(p+np.eye(18)[i]*e,1)-res(p-np.eye(18)[i]*e,1))/2/e for i in(0,1,2,3) for e in[1e-4]]).T;C=np.linalg.inv(J.T@J);g=np.random.default_rng(1).multivariate_normal(p[:4],C,400);dep=lambda q,y:1e3*hid(np.array([abs(q[2]+q[3]*(y-2022))]),q[1])[0]
say('slope %.4f +- %.4f star radii a year; depth foretold if it goes on: '%(p[3],C[3,3]**.5)+', '.join(f'{y}: {dep(p,y):.0f} ({np.percentile([dep(q,y) for q in g if q[1]>.02],16):.0f}-{np.percentile([dep(q,y) for q in g if q[1]>.02],84):.0f}) ppt' for y in(2016,2019.6,2024.6,2027.0,2028,2030)))
say('first graze about %.0f'%(2022+(1+p[1]-p[2])/p[3]))
# figure
W_,H_=900,430;o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_} {H_}" font-family="Helvetica,Arial,sans-serif" font-size="13" fill="#333"><rect width="{W_}" height="{H_}" fill="#fff"/>','<text x="60" y="30" font-size="15">The light through one orbit, 2024</text>','<text x="560" y="30" font-size="15">The eclipse, 2019 to 2024</text>']
xs=lambda v:60+(v+.5)*430;ys=lambda v:200-v*7.5
for v in(-20,-10,0,10): o.append(f'<line x1="60" x2="490" y1="{ys(v)}" y2="{ys(v)}" stroke="#e6e6e6"/><text x="52" y="{ys(v)+4}" text-anchor="end">{v/10:+.0f}%</text>')
for v in(-.5,-.25,0,.25,.5): o.append(f'<text x="{xs(v)}" y="385" text-anchor="middle">{v:+.2f}</text>')
fo=[]
for s,t,f,_ in L[-3:]:
    ph,V=basis(t);f=1e3*f/np.median(f);k=abs(ph*P*24)>1.8;c,*_=np.linalg.lstsq(V[k],f[k],rcond=None);fo.append(np.c_[ph,f-V[:,:5]@c[:5]-V[:,-2:]@c[-2:]])
fo=np.concatenate(fo)
for g in np.arange(-.5,.5,.01): i=(fo[:,0]>=g)&(fo[:,0]<g+.01);o.append(f'<circle cx="{xs(g+.005):.1f}" cy="{ys(np.median(fo[i,1])):.1f}" r="3" fill="#2a78d6"/>')
o.append('<text x="275" y="410" text-anchor="middle">turns of the 3.578-day orbit from mid-eclipse</text>');xe=lambda v:720+v*50;ye=lambda v:80+v*12
for v in(0,10,20): o.append(f'<line x1="560" x2="880" y1="{ye(v)}" y2="{ye(v)}" stroke="#e6e6e6"/><text x="552" y="{ye(v)+4}" text-anchor="end">{-v/10:.0f}%</text>')
for v in(-3,-2,-1,0,1,2,3): o.append(f'<text x="{xe(v)}" y="385" text-anchor="middle">{v}</text>')
for ss,c,n in(((0,1),'#9ec5f4','2019'),((2,),'#5598e7','2021'),((3,4),'#256abf','2022'),((5,6,7),'#0d366b','2024')):
    gx=np.arange(-3,3.01,.2);pt=[(g,np.average(B[i,2],weights=1/B[i,3]**2)) for g in gx if (i:=np.isin(si,ss)&(abs(B[:,1]-g)<.11)).any()];o.append(f'<polyline fill="none" stroke="{c}" stroke-width="2" points="'+' '.join(f'{xe(a):.1f},{ye(-b):.1f}' for a,b in pt)+f'"/>');j=('2019','2021','2022','2024').index(n);o+= [f'<circle cx="{580+j*75}" cy="355" r="5" fill="{c}"/>',f'<text x="{590+j*75}" y="359">{n}</text>']
o.append('<text x="720" y="410" text-anchor="middle">hours from mid-eclipse</text></svg>');open(H+'r1058.svg','w').write('\n'.join(o))
open(H+'output.txt','w').write('\n'.join(O)+'\n')
