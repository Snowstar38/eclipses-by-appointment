"""Gaia DR4 3216723629017271424 (G 6.28, RA 82.9320, Dec -3.2165): the week-long eclipse of TESS's sector 32, its shape and what it says of the two stars.
python3 orion.py fetch   pixels to ~/.cache/duet-orion/32.npz (network)     python3 orion.py light   light.npz      python3 orion.py   the fit (20 s)"""
import os;os.environ['OMP_NUM_THREADS']='2'
import sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../../../masses/beats/giants/hidden');import afari as A
RA,DE=82.931971,-3.216491;P,tp,e,w,K,Ke,plx=146.270846,-72.027507+936.875,.21009,np.radians(270.653),31.742,.208,2.5648;C=os.path.expanduser('~/.cache/duet-orion/')
a_=sys.argv[1] if len(sys.argv)>1 else ''
if a_=='fetch': A.C,A.RA,A.DE=C,RA,DE;A.fetch(32);sys.exit()
if a_=='light':
    A.C=C;t,y=A.summed(32,7);t,y=A.steps(t,y,6);z=np.load(C+'32.npz');yy,xx=np.mgrid[:21,:21];f=z['f'];ok=z['q']==0;d=f[:,:,ok&(abs(z['t']-2190)<1.5)].mean(2)-f[:,:,ok&(abs(z['t']-2181.5)<1.5)].mean(2);s=f[:,:,ok&(abs(z['t']-2190)<1.5)].mean(2);s=s-np.percentile(s,10)
    np.savez_compressed(H+'light.npz',t=t,y=(y/np.median(y)).astype('f8'),lost=d.astype('f4'),light=s.astype('f4'),x0=z['x'],y0=z['y']);sys.exit()
L=np.load(H+'light.npz');t,y=L['t'],L['y'];yy,xx=np.mgrid[:21,:21];r=np.hypot(xx-L['x0'],yy-L['y0'])
print('share of the light that goes missing, by distance from the star:','  '.join(f'{q} px {L["lost"][r<q].sum()/L["light"][r<q].sum():.4f}' for q in(1.5,2.5,3.5,4.5,6.5)))
k=(t>2174.6)&(t<2194);t,y=t[k],y[k];rng=np.random.default_rng(2)
def dist(t,Tc,i):
    nu0=-np.pi/2-w;E0=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu0/2));x=M=E0-e*np.sin(E0)+2*np.pi*(t-Tc)/P
    for _ in range(25): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(x/2),np.sqrt(1-e)*np.cos(x/2));return (1-e*e)/(1+e*np.cos(nu))*np.sqrt(np.clip(1-(np.sin(nu+w)*np.sin(i))**2,0,None))
sig=5e-4
def model(p,full=False):
    Tc,r1,r2,ci,l2=p;h=A.hid(dist(t,Tc,np.arccos(ci)),r1,r2,.4);m=1-l2*h;v=(t-t.mean())/10;B=np.stack([v**j for j in range(DEG+1)],1)*m[:,None];q=y-B@np.linalg.lstsq(B,y,rcond=None)[0];return (((q/sig)**2).sum(),q) if full else ((q/sig)**2).sum()
def walk(x,n,st):
    cx=model(x);out=[];best=(cx,x);cov=np.diag((st*.35)**2)
    for j in range(n):
        if j in(n//4,n//2): cov=np.cov(np.array(out[j//2:]).T)*.6+np.diag((st*1e-3)**2)
        z=rng.multivariate_normal(x,cov);z[3]=abs(z[3]);cy=model(z) if z[2]>.001 and z[3]<.25 else 1e99
        if np.log(rng.random())<(cx-cy)/2: x,cx=z,cy
        if cx<best[0]: best=(cx,x)
        out.append(x)
    return best,np.array(out)
g=lambda x:f'{np.median(x):.3f} +- {(np.percentile(x,84)-np.percentile(x,16))/2:.3f}'
for DEG in(3,5):
    st=np.array([.01,.003,.002,.01,.001]);b,_=walk(np.array([2181.4,.16,.02,.05,.087]),3000,st);sig=model(b[1],True)[1].std();b,ch=walk(b[1],8000,st);ch=ch[4000:];print(f'baseline of degree {DEG}: left over {sig*1e6:.0f} ppm; mid {g(ch[:,0]-2181)} + 2181, r1/a {g(ch[:,1])}, r2/a {g(ch[:,2])}, tilt {g(np.degrees(np.arccos(ch[:,3])))}, depth {g(ch[:,4])}');sig=5e-4
    for k in(1.1,1.3,1.5):
        a1=K*P*86400*np.sqrt(1-e*e)/2/np.pi/np.sqrt(1-ch[:,3]**2)/6.957e5;a=a1*(1+k);M=(a/215.032)**3/(P/365.25)**2;print(f'  if the giant is {k} times its partner: giant',g(M*k/(1+k)),'Msun',g(a*ch[:,1]),'Rsun; hidden',g(M/(1+k)),'Msun',g(a*ch[:,2]),'Rsun')
import datetime
mid=np.median(ch[:,0]);print('next:',', '.join((datetime.datetime(2000,1,1,12)+datetime.timedelta(days=mid+P*n+5455)).strftime('%Y-%m-%d %Hh') for n in range(15,21)),f'(+- {np.hypot(.01*17,.01):.1f} d)')
