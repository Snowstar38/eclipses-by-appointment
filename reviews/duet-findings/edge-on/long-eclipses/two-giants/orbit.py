"""Both eclipses of Gaia DR3 2075716810381985152 on one orbit: TESS sector 74 (light.csv), ZTF's g and r nights of 2018-2024 (ztf.csv, from ../../../ztf/ztf_small.py).   python3 orbit.py
Two round stars with darkened edges on a Kepler orbit; the light shares are free in each band.  Then suns, with Gaia's blended speed as a bound."""
import os,json,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';RN=(np.arange(120)+.5)/120
if not os.path.exists(H+'light.csv'):      # from the cache of ../../../circumbinary/raw-search/light.py
    import sys;sys.path.insert(0,H+'..');os.environ['MINE']=C=os.path.expanduser('~/.cache/duet-giant2light/');import longfit as L,eclfit as E
    r='G2075716810381985152';Z=np.load(C+'lc1/74-4-1.npz');y,y2,bg,g=L.light(Z[r].astype(float),Z[r+'|xy']);t=Z['t'];t=t+E.L_delay(t.mean(),r,Z['cr']);k=t<3326.5;pd.DataFrame(dict(btjd=t[k].round(5),light=(y[k]/np.median(y[(t>3320)&k])).round(6),wider=(y2[k]/np.median(y2[(t>3320)&k])).round(6),sky=bg[k].round(2))).to_csv(H+'light.csv',index=False)
a=pd.read_csv(H+'light.csv');z=pd.read_csv(H+'ztf.csv').drop_duplicates(['band','btjd']);z=z[z.band.isin(['g','r'])]
U=dict(T=.5,r=.65,g=.8);D=[]
i=slice(None,None,3);D.append(('T',a.btjd.values[i],a.light.values[i],np.full(len(a.btjd.values[i]),2e-3)))
for b in 'gr':
    w=z[z.band==b];m=w.mag.values;f=10**(-.4*(m-np.median(m)));t=w.btjd.values;k=(f<1.06)&(f>.3);D.append((b,t[k],f[k],np.full(k.sum(),.014)))
def hidden(d,k,u):
    mu=np.sqrt(1-RN**2);I=(1-u*(1-mu))*RN;r=RN[None];d=np.maximum(d,1e-9)[:,None];c=(r*r+d*d-k*k)/(2*r*d);return (np.arccos(np.clip(c,-1,1))/np.pi*I).sum(1)/I.sum()
def pos(t,P,T0,ec,es,ci):
    e=np.hypot(ec,es);w=np.arctan2(es,ec);n0=np.pi/2-w;E0=2*np.arctan2(np.sqrt(1-e)*np.sin(n0/2),np.sqrt(1+e)*np.cos(n0/2));M=(2*np.pi*(t-T0)/P+E0-e*np.sin(E0)+np.pi)%(2*np.pi)-np.pi;X=M+e*np.sin(M)
    for _ in range(15): X=X-(X-e*np.sin(X)-M)/(1-e*np.cos(X))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(X/2),np.sqrt(1-e)*np.cos(X/2));r=(1-e*e)/(1+e*np.cos(nu));s=np.sin(nu+w);return r*np.sqrt(np.clip(1-(s*s)*(1-ci*ci),0,None)),s>0
NM=['P','T0','e cos w','e sin w','r_big','r_small','cos i','share T','share r','share g']      # T0: the smaller, hotter star hidden; shares are its light; w is the small star's, the big one's is w + 180
def model(x,b,t):
    d,front=pos(t,*x[:4],x[6]);l=x[7+'Trg'.index(b)];f=np.ones(len(t));R,r=x[4],x[5];i=front&(d<R+r);f[i]-=l*hidden(d[i]/r,R/r,U[b]);j=~front&(d<R+r);f[j]-=(1-l)*hidden(d[j]/R,r/R,U[b]);return f
def res(x):
    O=[]
    for b,t,y,s in D: m=model(x,b,t);c=(m*y).sum()/(m*m).sum();q=(y-c*m)/s;O.append(q if b=='T' else np.clip(q,-6,6))
    return np.concatenate(O)
LO=np.array([910,3300,-.6,-.6,.005,.005,0,.05,.05,.05]);HI=np.array([935,3330,.6,.6,.06,.06,.06,.95,.95,.95]);ST=np.array([1e-3,1e-3,1e-4,1e-4,1e-5,1e-5,1e-5,1e-4,1e-4,1e-4])
def climb(x,n=60):
    r=res(x);c=r@r;lam=1e-2
    for _ in range(n):
        J=np.array([(res(x+ST*(np.arange(10)==i))-r)/ST[i] for i in range(10)]).T;A=J.T@J;g=J.T@r;ok=False
        for _ in range(8):
            y=np.clip(x-np.linalg.lstsq(A+lam*np.diag(np.diag(A)+1e-12),g,rcond=None)[0],LO,HI);q=res(y)
            if q@q<c: dc=c-q@q;x,r,c=y,q,q@q;lam=max(lam/5,1e-9);ok=True;break
            lam*=6
        if not ok or dc<1e-4*c: break
    return x,c,A
if __name__=='__main__':
    B=[]
    for R,r in((.0275,.018),(.022,.02),(.03,.014)):
        for es in(-.3,-.15,.15): B.append(climb(np.array([923.,3314.87,.1,es,R,r,.005,.39,.45,.5])))
    B.sort(key=lambda q:q[1]);x,c,A=B[0];N=len(res(x));e=np.sqrt(np.diag(np.linalg.pinv(A)))*max(1,np.sqrt(c/N))*2;print('chi2 %.0f for %d points'%(c,N-13),'| others',[round(b[1]) for b in B[:6]])
    for n,v,s in zip(NM,x,e): print('  %-8s %.5f +- %.5f'%(n,v,s))
    k=0
    for b,t,y,s in D: m=model(x,b,t);q=res(x)[k:k+len(t)];k+=len(t);print('  %s: %d points, %d in eclipse, scatter in eclipse %.2f sigma, out %.2f'%(b,len(t),(m<.995).sum(),q[m<.995].std(),q[m>.999].std()))
    ec,ew=np.hypot(x[2],x[3]),np.degrees(np.arctan2(x[3],x[2]))%360;print('e %.4f, w %.1f (small star; the big star: %.1f, and 254.7 in Gaia), inclination %.2f'%(ec,ew,(ew+180)%360,np.degrees(np.arccos(x[6]))));J=(x[7:]/(1-x[7:]))*(x[4]/x[5])**2;print('small star / big star: radius %.3f, light a square metre T r g: %s'%(x[5]/x[4],np.round(J,2)))
    for Mt in(2.,2.5,3.,4.,5.):
        A_=4.2083*x[0]**(2/3)*Mt**(1/3);print('  both together %.1f Msun: %.1f and %.1f Rsun; log g, if alike, %.2f and %.2f; each star\'s speed %.1f km/s'%(Mt,A_*x[4],A_*x[5],*[np.log10(Mt/2/(A_*v)**2)+4.438 for v in x[4:6]],np.pi*A_*695700/x[0]/86400*np.sin(np.arccos(x[6]))/np.sqrt(1-ec*ec)))
    day=lambda t:(pd.Timestamp('2014-12-08 12:00')+pd.Timedelta(days=float(t))).strftime('%Y-%m-%d %H:%M');g=np.linspace(0,x[0],200001)+x[1]-10;d,front=pos(g,*x[:4],x[6]);j=np.flatnonzero(~front);t2=g[j[d[j].argmin()]]
    for w,nm in((front,'small star hidden'),(~front,'small star in front')):
        q=w&(d<x[4]+x[5]);fl=w&(d<x[4]-x[5]);print('  %s: %.1f d from first touch to last, %.1f d from second to third; deepest T r g'%(nm,q.mean()*x[0],fl.mean()*x[0]),*['%.3f'%(1-model(x,b,g[q]).min()) for b in 'Trg'])
    for n in range(-2,4): print('  hidden small star %s (+- %.2f d)   small star in front %s'%(day(x[1]+n*x[0]),np.hypot(e[1],n*e[0]),day(t2+n*x[0])))
    json.dump(list(x),open(H+'orbit.json','w'))
