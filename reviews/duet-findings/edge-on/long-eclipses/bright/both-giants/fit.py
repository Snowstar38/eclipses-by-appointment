"""Gaia DR4 3152548429541899264 (G 11.72, RA 106.9555, Dec +5.1821): two red giants that hide each other in turn.  Two darkened discs on one orbit, the three eclipses of TESS's sectors 7, 33 and 87 together.
python3 fit.py fetch   pixels (network)    python3 fit.py light   light.csv      python3 fit.py   the fit (40 s)"""
import os;os.environ['OMP_NUM_THREADS']='2'
import sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../../../masses/beats/giants/hidden');import afari as A
A.C=C=os.path.expanduser('~/.cache/duet-both-giants/');A.RA,A.DE=106.955506,5.182055;CUT={7:(1491,1502),33:(2201,2216.5),87:(3679.0,3690)}
a_=sys.argv[1] if len(sys.argv)>1 else ''
if a_=='fetch': [A.fetch(s) for s in CUT];sys.exit()
if a_=='light':
    o=open(H+'light.csv','w');o.write('sector,btjd,light\n')
    for s,(a,b) in CUT.items():
        t,y=A.summed(s,2.3);k=(t>a)&(t<b);t,y=A.steps(t[k],y[k],max(1,round(1/24/np.median(np.diff(t)))));y=y/np.median(y);o.writelines(f'{s},{u:.5f},{v:.6f}\n' for u,v in zip(t,y))
    sys.exit()
D=np.genfromtxt(H+'light.csv',delimiter=',',names=True);S=D['sector'];t=D['btjd'];y=D['light'];rng=np.random.default_rng(4);K,Ke=36.815,.871
def model(p,full=False):
    T0,P,ph,r1,k,ci,l2,u1,u2,l3=p;x=((t-T0)/P+.25)%1-.25;prior=((u1-.6)/.1)**2+((u2-.55)/.1)**2+(max(0,l3-.02)/.03)**2+(min(0,l3)/.005)**2;m=np.ones(len(t))
    th=2*np.pi*x;d=np.sqrt(np.sin(th)**2+np.cos(th)**2*ci*ci);w=abs(x)<.2;m[w]-=(1-l3)*l2*A.hid(d[w],r1,r1*k,u2)        # small one behind
    th=2*np.pi*(x-.5-ph);d=np.sqrt(np.sin(th)**2+np.cos(th)**2*ci*ci);w=abs(x-.5-ph)<.2;m[w]-=(1-l3)*(1-l2)*A.hid(d[w],r1*k,r1,u1)   # small one in front
    ch=prior;R=np.zeros(len(t))
    for s in CUT:
        q=S==s;v=t[q]-t[q].mean();B=np.stack([v**j for j in range(3 if s!=7 else 2)],1)*m[q][:,None];R[q]=y[q]-B@np.linalg.lstsq(B,y[q],rcond=None)[0];ch+=(R[q]**2).sum()/SIG[s]**2
    return (ch,R,m) if full else ch
SIG={s:1.5e-3 for s in CUT};lo=np.array([0,0,-.05,.05,.1,0,.05,0,0,-.01]);hi=np.array([9e9,99,.05,.4,.9,.4,.6,1,1,.2])
def walk(x,n,st):
    cx=model(x);out=[];best=(cx,x);cov=np.diag((st*.3)**2)
    for j in range(n):
        if j in(n//6,n//3,n//2): cov=np.cov(np.array(out[j//2:]).T)*.4+np.diag((st*1e-3)**2)
        z=rng.multivariate_normal(x,cov);z[5]=abs(z[5]);cy=model(z) if ((z>=lo)&(z<=hi)).all() else 1e99
        if np.log(rng.random())<(cx-cy)/2: x,cx=z,cy
        if cx<best[0]: best=(cx,x)
        out.append(x)
    return best,np.array(out)
x=np.array([2207.712,84.229,0.,.21,.43,.05,.27,.6,.55,.02]);st=np.array([.01,.002,.0005,.004,.01,.02,.005,.05,.05,.01])
for n in(4000,4000): b,_=walk(x,n,st);x=b[1];R=model(x,True)[1];SIG={s:R[S==s].std() for s in CUT}
b,ch=walk(x,16000,st);ch=ch[6000:];c,R,m=model(b[1],True);g=lambda v:f'{np.median(v):.4f} +- {(np.percentile(v,84)-np.percentile(v,16))/2:.4f}'
print('left over, ppm:',{s:round(R[S==s].std()*1e6) for s in CUT},'points',len(t))
for n,v in zip('mid(small_one_behind) period half_turn_off r1/a r2/r1 cos_i light2 u1 u2 other_light'.split(),ch.T): print(f'  {n:24s}',g(v))
P,r1,k,ci,l2=ch[:,1],ch[:,3],ch[:,4],ch[:,5],ch[:,6];KK=rng.normal(K,Ke,len(ch));inc=np.degrees(np.arccos(ci));print('tilt',g(inc),'  surface brightness small over big',g(l2/(1-l2)/k**2*(1-.6/3)/(1-.55/3)))
for cf,w in((1,"Gaia's K1 as it stands"),(.93,'K1 held down 7% by the other star\'s lines')):
    a1=KK/cf*P*86400/2/np.pi/np.sqrt(1-ci**2)/6.957e5
    for q in(1.,1.05):
        a=a1*(1+q);M=(a/215.032)**3/(P/365.25)**2;m2=M/(1+q);r=r1*a;s=r*k;print(f'  {w}, big one {q} times as heavy:',f'{np.median(m2*q):.2f} and {np.median(m2):.2f} +- {m2.std():.2f} Msun, {np.median(r):.1f} and {np.median(s):.1f} +- {s.std():.1f} Rsun, log g {np.median(4.438+np.log10(m2*q/r**2)):.2f} and {np.median(4.438+np.log10(m2/s**2)):.2f}')
import datetime;Dt=lambda v:(datetime.datetime(2000,1,1,12)+datetime.timedelta(days=v+5455)).strftime('%Y-%m-%d %Hh');T=b[1]
print('small one behind (26%):',', '.join(Dt(T[0]+n*T[1]) for n in range(26,31)),'  in front (15%):',', '.join(Dt(T[0]+(n+.5+T[2])*T[1]) for n in range(26,31)))
np.savetxt(H+'model.csv',np.c_[S,t,y,m],delimiter=',',header='sector,btjd,light,model',comments='',fmt=['%d','%.5f','%.6f','%.6f'])
