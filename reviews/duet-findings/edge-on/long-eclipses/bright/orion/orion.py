"""Gaia DR4 3216723629017271424 (G 6.28, RA 82.9320, Dec -3.2165): the two week-long eclipses of TESS's sectors 32 (the smaller star behind) and 98 (in front), fitted as two darkened discs on Gaia's orbit.
python3 orion.py fetch   pixels to ~/.cache/duet-orion (network)     python3 orion.py light   light.npz      python3 orion.py   the fit (1 min)"""
import os;os.environ['OMP_NUM_THREADS']='2'
import sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../../../masses/beats/giants/hidden');import afari as A
RA,DE=82.931971,-3.216491;P0,tp,e,w,K,Ke=146.270846,-72.027507+936.875,.21009,np.radians(270.653),31.742,.208;A.C=C=os.path.expanduser('~/.cache/duet-orion/');A.RA,A.DE=RA,DE
a_=sys.argv[1] if len(sys.argv)>1 else '';CUT={32:(2174.6,2194),98:(3999.5,4022)}
if a_=='fetch': [A.fetch(s) for s in CUT];sys.exit()
if a_=='light':
    o={}
    for s in CUT: t,y=A.summed(s,7);t,y=A.steps(t,y,max(1,round(1/24/np.median(np.diff(t)))));o[f't{s}'],o[f'y{s}']=t,y/np.median(y)
    z=np.load(C+'32.npz');yy,xx=np.mgrid[:21,:21];f=z['f'];ok=z['q']==0;d=f[:,:,ok&(abs(z['t']-2190)<1.5)].mean(2)-f[:,:,ok&(abs(z['t']-2181.5)<1.5)].mean(2);s=f[:,:,ok&(abs(z['t']-2190)<1.5)].mean(2);s=s-np.percentile(s,10)
    np.savez_compressed(H+'light.npz',lost=d.astype('f4'),light=s.astype('f4'),x0=z['x'],y0=z['y'],**o);sys.exit()
L=np.load(H+'light.npz');yy,xx=np.mgrid[:21,:21];r=np.hypot(xx-L['x0'],yy-L['y0'])
print('share of the light that goes missing in sector 32, by distance from the star:','  '.join(f'{q} px {L["lost"][r<q].sum()/L["light"][r<q].sum():.4f}' for q in(1.5,2.5,3.5,4.5,6.5)))
D={}
for s,(a,b) in CUT.items(): k=(L[f't{s}']>a)&(L[f't{s}']<b);D[s]=(L[f't{s}'][k],L[f'y{s}'][k])
ecc=lambda nu:2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2))
nub=-np.pi/2-w;E0=ecc(nub);M0=E0-e*np.sin(E0)
def where(t,Tc,P,i):
    M=M0+2*np.pi*(t-Tc)/P;M=(M+np.pi)%(2*np.pi)-np.pi;x=M+0
    for _ in range(25): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(x/2),np.sqrt(1-e)*np.cos(x/2));R=(1-e*e)/(1+e*np.cos(nu));return R*np.sqrt(np.clip(1-(np.sin(nu+w)*np.sin(i))**2,0,None))
rng=np.random.default_rng(2);SIG={32:6e-4,98:6e-4}
def model(p,full=False):   # middle behind, its later fellow in front (a date of its own), sizes, tilt, light share, edges
    Tc,sh,r1,k,ci,l2,u1,u2=p;i=np.arccos(ci);ch=((u1-.65)/.1)**2+((u2-.55)/.1)**2;Q={}
    for s,(t,y) in D.items():
        m=1-l2*A.hid(where(t,Tc,P0,i),r1,r1*k,u2) if s==32 else 1-(1-l2)*A.hid(where(t-sh,Tc,P0,i),r1*k,r1,u1);v=(t-t.mean())/10;B=np.stack([v**j for j in range(DEG+1)],1)*m[:,None];q=y-B@np.linalg.lstsq(B,y,rcond=None)[0];ch+=((q/SIG[s])**2).sum();Q[s]=(t,y,m,q)
    return (ch,Q) if full else ch
def walk(x,n,st):
    cx=model(x);out=[];best=(cx,x);cov=np.diag((st*.3)**2)
    for j in range(n):
        if j in(n//6,n//3,n//2): cov=np.cov(np.array(out[j//2:]).T)*.45+np.diag((st*1e-3)**2)
        z=rng.multivariate_normal(x,cov);z[4]=abs(z[4]);cy=model(z) if .01<z[3]<.9 and .05<z[2]<.4 and z[4]<.3 and 0<min(z[6:]) and max(z[6:])<1 else 1e99
        if np.log(rng.random())<(cx-cy)/2: x,cx=z,cy
        if cx<best[0]: best=(cx,x)
        out.append(x)
    return best,np.array(out)
g=lambda x:f'{np.median(x):.4f} +- {(np.percentile(x,84)-np.percentile(x,16))/2:.4f}'
if __name__=='__main__':
  for DEG in(3,5):
    SIG={32:6e-4,98:6e-4};st=np.array([.01,.05,.003,.01,.01,.001,.05,.05]);b=(0,np.array([2181.59,.0,.19,.25,.08,.09,.65,.55]))
    for n in(2500,2500): b,_=walk(b[1],n,st);SIG={s:q[3].std() for s,q in model(b[1],True)[1].items()}
    b,ch=walk(b[1],9000,st);ch=ch[3500:];print(f'\nbaseline of degree {DEG}: left over, ppm',{s:round(v*1e6) for s,v in SIG.items()},'points',{s:len(v[0]) for s,v in D.items()})
    for n,v in zip('middle_behind front_late_by_d r1/a r2/r1 cos_i light2 u1 u2'.split(),ch.T): print(f'  {n:16s}',g(v))
    r1,k,ci,l2=ch[:,2],ch[:,3],ch[:,4],ch[:,5];print('  tilt',g(np.degrees(np.arccos(ci))),' same area, small over big',g(l2/(1-l2)/k**2*(1-ch[:,6]/3)/(1-ch[:,7]/3)))
    a1=rng.normal(K,Ke,len(ch))*P0*86400*np.sqrt(1-e*e)/2/np.pi/np.sqrt(1-ci**2)/6.957e5
    for cf in(1,.96):
        for q in(1.,1.05):
            a=a1/cf*(1+q);M=(a/215.032)**3/(P0/365.25)**2;m2=M/(1+q);R=r1*a;S=R*k;print(f'  K1/{cf}, big one {q} times as heavy: {np.median(q*m2):.2f} and {np.median(m2):.2f} +- {m2.std():.2f} Msun, {np.median(R):.1f} +- {R.std():.1f} and {np.median(S):.1f} +- {S.std():.1f} Rsun, log g {np.median(4.438+np.log10(q*m2/R**2)):.2f} and {np.median(4.438+np.log10(m2/S**2)):.2f}')
  import datetime;U=lambda v:(datetime.datetime(2000,1,1,12)+datetime.timedelta(days=v+5455)).strftime('%Y-%m-%d %Hh');Tb=b[1][0];nf=np.pi/2-w;F=Tb+b[1][1]+P0*(((ecc(nf)-e*np.sin(ecc(nf))-M0)/2/np.pi)%1)
  print('\nbehind:',', '.join(U(Tb+P0*n) for n in range(15,21)),'  in front:',', '.join(U(F+P0*n) for n in range(14,20)),f'  (front middle seen {F+12*P0:.2f})')
