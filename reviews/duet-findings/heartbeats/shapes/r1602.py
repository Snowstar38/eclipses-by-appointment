"""R1602 (TIC 343729156): do its shortening eclipses follow from its orbit turning at the rate its tide shows? -> r1602-output.txt, r1602.csv, r1602.svg (1 min; fetches missing sectors)
A dark disc crosses a limb-darkened one; size of orbit, companion and tilt fixed in time; only omega moves. e and omega come from the tide's shape, not from the eclipses."""
import shapes as K,turning as U,numpy as np,pandas as pd,sys
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import least_squares
h=K.h;r='R1602';q=U.p.loc[r];P,T0,e0=q.P,q['T0'],q.e;f_=open(K.H+'r1602-output.txt','w')
def say(*a): print(*a,flush=True);print(*a,file=f_)
with ThreadPoolExecutor(9) as p: list(p.map(h.lk.fetch1,h.loc(r)))
L=h.sect(r,cad=10);yr=np.array([2020+(v[1].mean()-1842.5)/365.25 for v in L]);sec=[v[0] for v in L]
# omega from the tide, sector by sector, and e with it
def tide(e): 
    U.p.loc[r,'e']=e;return U.one(r)
d=tide(e0);w=np.array([[float(x) for x in v.split(':')[1].split('+-')] for v in d['sectors'].split()]);A=np.c_[yr*0+1,yr-2022]/w[:,1:];C=np.linalg.inv(A.T@A);c=C@A.T@(w[:,0]/w[:,1]);sc=max(1,(((w[:,0]-np.c_[yr*0+1,yr-2022]@c)/w[:,1])**2).sum()/(len(yr)-2))**.5
W0,R0,eR=c[0],c[1],C[1,1]**.5*sc;say(f'omega from the tide alone (e {e0}):',d['sectors'],f'\n  {W0:.1f} +- {C[0,0]**.5*sc:.1f} deg in 2022.0, turning {R0:.2f} +- {eR:.2f} deg a year, once round in {360/R0:.0f} yr')
# eclipse profiles: tide, parabola per orbit taken off
E=[]
for j,(s,t,f,_) in enumerate(L):
    f=1e3*(f/np.median(f)-1);x=((t-T0)/P+.5)%1-.5;V=np.c_[K.cols(x,e0,np.radians(W0+R0*(yr[j]-2022)),1e-9)[0][:,1:],np.cos(4*np.pi*x),np.sin(4*np.pi*x),np.cos(6*np.pi*x),np.sin(6*np.pi*x)];u=(t-t.mean())/13;g=np.searchsorted(np.flatnonzero(np.diff(t)>.4)+1,np.arange(len(t)),side='right');B=[]
    for v in np.unique(g):
        k=g==v
        if k.sum()>100: z=np.zeros((len(t),3));z[k]=np.c_[u[k]**0,u[k],u[k]**2];B.append(z)
    V=np.hstack([V]+B);k=(abs(x)*P*24>1.55)&V[:,-3*len(B):].any(1)
    for _ in range(4): c=np.linalg.lstsq(V[k],f[k],rcond=None)[0];z=f-V@c;sd=1.48*np.median(abs(z[k]));k=k&(abs(z)<4*sd)
    i=(abs(x)*P*24<2.4)&V[:,-3*len(B):].any(1);hh=x[i]*P*24;y=z[i]
    for a in np.arange(-2.4,2.41,.15):
        m=abs(hh-a)<.075
        if m.sum()>2: E.append((j,hh[m].mean(),np.median(y[m]),max(1.25*sd/m.sum()**.5,1.85*np.median(abs(y[m]-np.median(y[m])))/m.sum()**.5,.2)))
B=np.array(E);si=B[:,0].astype(int);X,G=np.polynomial.legendre.leggauss(40);n=len(L);ex=np.array([max(np.median(np.diff(v[1])),10/1440) for v in L])[si]*24
def hid(d,k,u=.4):
    o=np.zeros(len(d));lo=np.maximum(d-k,0);g=(lo<1)&(d<1+k);d,lo=d[g],lo[g];mh=np.sqrt(1-lo**2)[:,None];mu=.5*mh*(X+1);rr=np.sqrt(1-mu*mu);I=(1-u*(1-mu))*mu;D=d[:,None];c=np.clip((rr*rr+D*D-k*k)/(2*rr*np.maximum(D,1e-9)),-1,1);o[g]=(.5*mh*G*I*np.where(rr+D<=k,np.pi,np.where(D>=rr+k,0,np.arccos(c)))).sum(1)/np.pi/(.5-u/6);return o
def near(w,e=e0): return (1-e*e)/(1+e*np.sin(np.radians(w)))
def lc(a,k,b,w,hrs):     # a orbit/star, b miss at the centre (star radii) and w omega, per bin
    v=2*np.pi*a/P/24*(1+e0*np.sin(np.radians(w)))/np.sqrt(1-e0*e0);return -1e3*sum(hid(np.hypot(b,v*(hrs+u*ex)),k) for u in(-.33,0,.33))/3
def res(p,kind):
    a,k=p[:2];y=yr[si]-2022
    if kind=='turning': w=W0+R0*y;b=p[2]*near(w)
    elif kind=='rate free': w=W0+p[-1]*y;b=p[2]*near(w)
    elif kind=='still': w=W0+0*y;b=p[2]*near(w)
    else: w=W0+0*y;b=p[-n:][si]
    z=B[:,2]-lc(a,k,b,w,B[:,1]-p[3:3+n][si]);
    for s in range(n):
        i=si==s;M=np.c_[np.ones(i.sum()),B[i,1]]/B[i,3:4];z[i]-=np.c_[np.ones(i.sum()),B[i,1]]@np.linalg.lstsq(M,z[i]/B[i,3],rcond=None)[0]
    return z/B[:,3]
F={}
for kind in('still','turning','rate free','tilt free each sector'):
    best=None
    for k in(.18,.3,.5):
        for a in(4.,5.,6.):
            b=(1+k)*.85;x0=np.r_[a,k,b/near(W0),np.zeros(n)]+0.;x0=np.r_[x0,3.] if kind=='rate free' else np.r_[x0,np.full(n,b)] if kind.startswith('tilt') else x0;lo=np.r_[2,.05,.2,np.full(n,-.4)];hi=np.r_[12,1.2,3.5,np.full(n,.4)]
            if kind=='rate free': lo,hi=np.r_[lo,-5],np.r_[hi,15]
            if kind.startswith('tilt'): lo,hi=np.r_[lo,np.full(n,.2)],np.r_[hi,np.full(n,2.2)]
            try: o=least_squares(lambda p:res(p,kind),x0,bounds=(lo,hi),x_scale=np.r_[.3,.02,.05,np.full(n,.02),np.full(len(x0)-3-n,.05 if kind.startswith('tilt') else 1)],max_nfev=60)
            except Exception as ex_: continue
            if best is None or o.cost<best.cost: best=o
    F[kind]=best;p=best.x;J=np.array([(res(p+v,kind)-res(p-v,kind))/2e-3 for v in 1e-3*np.eye(len(p))]).T;cv=np.linalg.pinv(J.T@J);x2=2*best.cost;red=x2/(len(B)-3*n-3)
    say(f'{kind}: chi2 {x2:.0f} for {len(B)} points; orbit {p[0]:.2f} star radii (density {p[0]**3*.01342/P**2:.2f} Suns), companion {p[1]:.2f}, miss {p[2]*near(W0):.3f} star radii in 2022'+(f'; rate {p[-1]:.2f} +- {cv[-1,-1]**.5*max(1,red)**.5:.2f} deg a year' if kind=='rate free' else '')+('; miss by sector '+' '.join('%.3f'%v for v in p[-n:]) if kind.startswith('tilt') else ''))
p=F['turning'].x;a,k,ci=p[:3];D=lambda w:1e3*hid(np.array([ci*near(w)]),k)[0]
say('foretold with the orbit turning: '+', '.join(f'{y}: {D(W0+R0*(y-2022)):.0f}' for y in(2012,2016,2019.6,2024.6,2026,2027,2028,2030,2032))+' ppt')
Y=np.arange(1950,2150,.1);D1=np.array([D(W0+R0*(y-2022)) for y in Y]);D2=np.array([D(W0+180+R0*(y-2022)) for y in Y]);seg=lambda D_:[(round(Y[i],0),round(Y[j-1],0)) for i,j in zip(np.flatnonzero(np.diff(np.r_[0,D_>.3])>0),np.r_[np.flatnonzero(np.diff(np.r_[0,D_>.3,0])<0)])]
say('main eclipses on (over 0.3 ppt), years:',*seg(D1),'| second eclipses possible:',*seg(D2),'(years beyond this decade scale with the rate, 13% good)')
pd.DataFrame(dict(sector=sec,year=yr.round(2),omega=w[:,0],omega_err=w[:,1],depth_turning=[round(D(W0+R0*(y-2022)),1) for y in yr],miss_free=F['tilt free each sector'].x[-n:].round(3),miss_turning=(ci*near(W0+R0*(yr-2022))).round(3))).to_csv(K.H+'r1602.csv',index=False)
print(open(K.H+'r1602.csv').read())
# eclipse times: a straight clock, plus the orbit's turning (nothing free), plus light travel on Gaia's outer orbit (1,984.5 d, e 0.533; size, angle and date free)
Q=pd.read_csv(K.H+'../../timing/etv-sweep-band20-sectors.csv');c=list(Q.columns);Q=Q[(Q[c[0]]=='R1602')&(Q.iloc[:,2]=='pri')];t=Q.iloc[:,5].astype(float).values;y=Q.iloc[:,6].astype(float).values;s=np.hypot(Q.iloc[:,7].astype(float).values,.2);ww=lambda t:np.radians(W0+R0*((t-1842.5)/365.25-2))
E2=lambda w:-P*1440*e0*np.cos(w)/np.pi   # mid-eclipse against a steady clock as the orbit turns, first order in e
def chi(turn,ltt):
    z=y-(E2(ww(t)) if turn else 0);A=[np.ones(len(t)),(t-2800)/1000];best=(1e9,)
    if not ltt: V=np.c_[tuple(A)]/s[:,None];c=np.linalg.lstsq(V,z/s,rcond=None)[0];return ((z/s-V@c)**2).sum(),0
    for tp in np.arange(0,1984.5,20):
        nu=K.true(2*np.pi*(t-tp)/1984.5,.5329);rr=(1-.5329**2)/(1+.5329*np.cos(nu));V=np.c_[tuple(A+[rr*np.sin(nu),rr*np.cos(nu)])]/s[:,None];c=np.linalg.lstsq(V,z/s,rcond=None)[0];best=min(best,(((z/s-V@c)**2).sum(),np.hypot(c[2],c[3])))
    return best
for tu in(0,1):
    for lt in(0,1): v=chi(tu,lt);say(f'times of {len(t)} sectors: turning {"in" if tu else "out"}, outer orbit {"in" if lt else "out"}: chi2 {v[0]:.1f}'+(f', light travel {v[1]:.1f} min' if lt else ''))
# figure: omega, depth; profiles 2019 and 2024
o=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 400" font-family="Helvetica,Arial,sans-serif" font-size="13" fill="#333"><rect width="900" height="400" fill="#fff"/><text x="50" y="26" font-size="15">Where the orbit points, from the tide (deg)</text><text x="500" y="26" font-size="15">Eclipses: dots TESS, lines what that turning asks for</text>']
x=lambda v:60+(v-2019)*60;yy=lambda v:340-(v-110)*8
for v in(110,120,130,140): o.append(f'<line x1="60" x2="430" y1="{yy(v)}" y2="{yy(v)}" stroke="#e6e6e6"/><text x="52" y="{yy(v)+4}" text-anchor="end">{v}</text>')
for v in range(2019,2026): o.append(f'<text x="{x(v)}" y="365" text-anchor="middle">{v}</text>')
o.append(f'<line x1="{x(2019)}" y1="{yy(W0-3*R0)}" x2="{x(2025)}" y2="{yy(W0+3*R0)}" stroke="#eb6834" stroke-width="2"/>')
for a_,b_ in zip(yr,w): o.append(f'<line x1="{x(a_):.1f}" x2="{x(a_):.1f}" y1="{yy(b_[0]-b_[1]):.1f}" y2="{yy(b_[0]+b_[1]):.1f}" stroke="#2a78d6" stroke-width="2"/><circle cx="{x(a_):.1f}" cy="{yy(b_[0]):.1f}" r="4" fill="#2a78d6"/>')
xe=lambda v:700+v*80;ye=lambda v:70-v*8
for v in(0,-10,-20,-30): o.append(f'<line x1="510" x2="890" y1="{ye(v)}" y2="{ye(v)}" stroke="#e6e6e6"/><text x="504" y="{ye(v)+4}" text-anchor="end">{v/10:.0f}%</text>')
for v in(-2,-1,0,1,2): o.append(f'<text x="{xe(v)}" y="365" text-anchor="middle">{v}</text>')
for ss,cl,nm,lx in(((0,1),'#eb6834','2019',540),((2,3,4),'#1baf7a','2022',620),((7,8),'#2a78d6','2024',700)):
    k=np.isin(si,ss);m=lc(a,p[1],ci*near(W0+R0*(yr[si]-2022)),W0+R0*(yr[si]-2022),B[:,1]-p[3:3+n][si]);z=B[:,2].copy()
    for s_ in ss: i=si==s_;M=np.c_[np.ones(i.sum()),B[i,1]];z[i]-=M@np.linalg.lstsq(M,z[i]-m[i],rcond=None)[0]
    H_=np.arange(-2.4,2.41,.15);pt=[(g_,z[k&(abs(B[:,1]-g_)<.075)].mean(),m[k&(abs(B[:,1]-g_)<.075)].mean()) for g_ in H_ if (k&(abs(B[:,1]-g_)<.075)).any()]
    o.append(f'<polyline fill="none" stroke="{cl}" stroke-width="2" points="'+' '.join(f'{xe(u):.1f},{ye(v):.1f}' for u,_,v in pt)+'"/>');o+=[f'<circle cx="{xe(u):.1f}" cy="{ye(v):.1f}" r="3.4" fill="{cl}"/>' for u,v,_ in pt]+[f'<circle cx="{lx}" cy="345" r="5" fill="{cl}"/><text x="{lx+10}" y="349">{nm}</text>']
o.append('<text x="700" y="388" text-anchor="middle">hours from mid-eclipse</text></svg>');open(K.H+'r1602.svg','w').write('\n'.join(o)+'\n')
