"""A Bootis (HD 125351, Gaia DR4 1480869955902288512, G 4.53): the edge of an eclipse at the very end of TESS's sector 23, what it says of the hidden star, and the next ones.
python3 aboo.py light   aboo.npz, from search.py's cache     python3 aboo.py > aboo-output.txt"""
import os,sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';N='1480869955902288512-23'
if sys.argv[1:]==['light']:
    from search import lc,C
    t,y,m=lc(C+f'lc/{N}.npz');z=np.load(C+f'lc/{N}.npz');f=z['f'];A=f[:,:,t>1954.35].mean(2);B=f[:,:,(t>1952.5)&(t<1953.9)].mean(2);np.savez_compressed(H+'aboo.npz',t=t,y=y,lost=(B-A).astype('f4'),light=(B-np.percentile(B,10)).astype('f4'),x=z['x'],y0=z['y']);sys.exit()
Z=np.load(H+'aboo.npz');t,y=Z['t'],Z['y'];rng=np.random.default_rng(1)
yy,xx=np.mgrid[:45,:45];r=np.hypot(xx-Z['x'],yy-Z['y0']);print('share of the light lost, by distance from the star:','  '.join(f'{q} px {Z["lost"][r<q].sum()/Z["light"][r<q].sum():.4f}' for q in(3,5,8,12,18)))
c=slice(int(round(float(Z['x'])))-3,int(round(float(Z['x'])))+4);print('the same by row (light in thousands : loss in hundreds):',' '.join(f'{a/1e3:.0f}:{b/1e2:.0f}' for a,b in zip(Z['light'][:,c].sum(1)[10:40],Z['lost'][:,c].sum(1)[10:40])))
# the edge: a straight limb passing over a darkened disc
k=t>1951.5;t,y=t[k],y[k];s=np.linspace(-1,1,2001);h=np.sqrt(1-s*s)*(1-.35*(1-np.pi/4*np.sqrt(1-s*s)));cum=np.cumsum(h);cum/=cum[-1]
def model(p):
    tm,d,L=p;fr=np.interp((t-tm)/(d/2),s,cum,left=0,right=1);B=np.stack([np.ones(len(t)),t-t.mean()],1)*(1-L*fr)[:,None];q=y-B@np.linalg.lstsq(B,y,rcond=None)[0];return q
p=np.array([1954.15,.27,.0096]);st=np.array([.01,.03,.0002]);sg=model(p).std();ch=[];cx=(model(p)**2).sum()/sg**2;tau=6   # the giant's own flicker is slow: errors widened by its 6-h memory
for j in range(20000):
    z=p+rng.normal(size=3)*st*.8;cz=(model(z)**2).sum()/sg**2 if z[1]>.02 else 1e99
    if np.log(rng.random())<(cx-cz)/2/tau: p,cx=z,cz
    ch.append(p)
ch=np.array(ch[4000:]);g=lambda x:f'{np.mean(x):.4f} +- {np.std(x):.4f}';print('middle of the edge',g(ch[:,0]),' length',g(ch[:,1]),'d  depth',g(ch[:,2]),f' left over {model(ch.mean(0)).std()*1e6:.0f} ppm; no edge at all leaves {(y-np.polyval(np.polyfit(t-t.mean(),y,1),t-t.mean())).std()*1e6:.0f}')
# Gaia's orbit
n=20000;P=rng.normal(212.141872,.027752,n);e=rng.normal(.557673,.002574,n);w=np.radians(rng.normal(224.582465,.501099,n));tp=rng.normal(-48.751001,.205566,n)+936.875;K=rng.normal(19.897,.096,n)
def when(nu): E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2));return tp+P*(E-e*np.sin(E))/2/np.pi
import datetime;U=lambda v:(datetime.datetime(2000,1,1,12)+datetime.timedelta(days=v+5455)).strftime('%Y-%m-%d %Hh')
b0=when(-np.pi/2-w);b0=b0+P*np.round((1955-np.median(b0))/212.14);print('in line by Gaia\'s orbit, the other star behind:',g(b0),'; the edge came',g(b0-rng.choice(ch[:,0],n)),'d before')
nu=-np.pi/2-w;half=b0-rng.choice(ch[:,0],n);d=rng.choice(ch[:,1],n)
for m2 in(.8,.9,1.,1.1,1.2):
    f=1.0361e-7*K**3*P*(1-e*e)**1.5;m1=np.sqrt(m2**3/f)-m2;q=m1/m2;v=K*(1+q)*(1+e*np.cos(nu));sep=K*(1+q)*P*86400*np.sqrt(1-e*e)/2/np.pi/6.957e5*(1-e*e)/(1+e*np.cos(nu));ch_=v*half*86400/6.957e5
    print(f'  hidden star of {m2} Msun: giant {np.median(m1):.2f} Msun, hidden star under {np.median(v*d*86400/6.957e5/2):.2f} Rsun (less if the limb is met aslant), half chord {np.median(ch_):.1f} +- {ch_.std():.1f} Rsun; a giant of 13-15 Rsun needs a tilt over {np.degrees(np.arccos(15/np.median(sep))):.1f}')
TM=rng.choice(ch[:,0],n)
for j in(12,13,14,15): print('  light falls',U(np.median(TM)+j*212.1419),f'+- {np.std(P*j):.1f} d, back about {U(np.median(2*b0-TM+j*P))} +- {np.std(2*b0-TM+j*P):.1f} d')
fr=when(np.pi/2-w);fr=fr+P*np.round((1906-np.median(fr))/212.14);print('  in front (never seen):',', '.join(U(np.median(fr+j*P)) for j in(12,13,14,15)),f'+- {np.std(fr+13*P):.1f} d')
