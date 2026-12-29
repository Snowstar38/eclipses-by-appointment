"""TIC 211409161 (R5859, G 11.1): the star eclipses on Gaia's own 25.36-d velocity orbit; its 0.716-d pair keeps a clock too steady to ride that orbit.
Light: the star's own pixels in the full-frame cubes of sectors 1, 28, 68 and 95 (../compact/psf.py), and TESS's two-minute light of sector 95.   python3 reviews/duet-findings/triples/two-pairs/r5859.py > reviews/duet-findings/triples/two-pairs/r5859-output.txt   (1 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,io,urllib.request,datetime,warnings,numpy as np;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../compact',H+'../pull']
import psf,pull
from astropy.io import fits
from scipy.optimize import least_squares
R={s:psf.star('211409161',s,321.7768132320495,-30.527417389990244,3.4) for s in(1,28,68,95)}
print('--- the 25.35-d eclipses: one shape for three')
Pp,T0=.7158223,3158.47683;X={1:1335.09,28:2070.36,68:3160.57};D=[]
for s,x in X.items():
    t,f=R[s];p=((t-T0)/Pp+.5)%1-.5;m=(abs(t-x)<.6)&(abs(p)*Pp>.03)&(f/np.median(f)>.978);t,f=t[m],f[m]/np.median(f[m]);sd=np.median(abs(np.diff(f)))*1.05;D.append((s,x,t,f,sd,max(.0014,np.median(np.diff(t)))));print(s,len(t),sd)
def tz(d,dep,w,q,ex):
    o=0
    for u in np.linspace(-.42,.42,7)*ex:o=o+np.clip((w/2-abs(d+u))/(q*w/2),0,1)
    return 1-dep*o/7
def res(p,free=False):
    O=[]
    for i,(s,x,t,f,sd,ex) in enumerate(D):
        dep,w=(p[2+3*i],p[3+3*i]) if free else (p[0],p[1]);x0=p[4+3*i] if free else p[3+i];m=tz(t-x-x0,dep,w,p[1] if free and 0 else (p[0] if free else p[2]),ex);V=np.vander((t-x),3)*m[:,None];c=np.linalg.lstsq(V,f,rcond=None)[0];O.append(np.clip((V@c-f)/sd,-5,5))
    return np.concatenate(O)
for w0 in(.08,.12,.2):
    a=least_squares(res,[.014,w0,.8,0,0,0],x_scale=[.002,.01,.2,.01,.01,.01],bounds=([0,.02,.05]+[-.1]*3,[.05,.4,1]+[.1]*3));C=np.linalg.pinv(a.jac.T@a.jac)**1;s=np.sqrt(2*a.cost/len(a.fun));e=s*np.sqrt(np.diag(C));print('common',2*a.cost,len(a.fun),a.x.round(4),e.round(4))
tt=np.array([x+v for x,v in zip(X.values(),a.x[3:])]);n=np.array([0,29,72]);c,cv=np.polyfit(n,tt,1,w=1/e[3:],cov='unscaled');print(tt,c,np.sqrt(np.diag(cv)),(tt-np.polyval(c,n))*1440)
print('next (UTC):',[str(datetime.datetime(2014,12,8,12)+datetime.timedelta(days=float(np.polyval(c,k))))[:16] for k in range(122,130)])
print('--- the 0.716-d clock')
d=fits.open(io.BytesIO(urllib.request.urlopen('https://stpubdata.s3.amazonaws.com/tess/public/tid/s0095/0000/0002/1140/9161/'+'tess2025206162959-s0095-0000000211409161-0292-s_lc.fits').read()))[1].data;m=np.isfinite(d['TIME'])&np.isfinite(d['SAP_FLUX'])&((d['QUALITY']&~4096)==0);R[95]=(d['TIME'][m].astype(float),d['SAP_FLUX'][m].astype(float)/np.median(d['SAP_FLUX'][m]))
P,T0,Pb,Tb=.7158223,3158.47683,25.3537,1335.09
E=[]
for s,(t,f) in R.items():
    ex=np.median(np.diff(t))
    for k in np.arange(np.ceil((t[0]-T0)/P),(t[-1]-T0)/P):
        x=T0+k*P;m=abs(t-x)<.12;m&=abs((t-Tb)/Pb-np.round((t-Tb)/Pb))*Pb>.13
        if m.sum()<.75*.24/ex: continue
        E.append((s,k,x,t[m]-x,f[m],max(ex,.0014)))
def shape(p,d,ex):
    o=0
    for u in np.linspace(-.42,.42,7)*ex:o=o+np.clip((p[1]/2-abs(d+u))/(p[2]*p[1]/2),0,1)
    return 1-p[0]*o/7
def res(p,off):
    O=[]
    for (s,k,x,d,f,ex),o in zip(E,off):
        m=shape(p,d-o,ex);V=np.c_[m,m*d,m*d*d];c=np.linalg.lstsq(V,f,rcond=None)[0];q=f-V@c;O.append(q)
    return O
sh=[.0031,.052,.4]
Q=[np.median(abs(np.diff(e[4])))*1.05 for e in E]
q0=np.array(Q);good=[]
def cost(p,off): return np.concatenate([np.clip(a/b,-5,5) for a,b in zip(res(p,off),Q)])
for it in range(2):
    sh=least_squares(cost,sh,args=(np.zeros(len(E)),),bounds=([.0005,.02,.05],[.02,.12,1]),x_scale=[.001,.01,.2]).x
print(len(E),sh,(cost(sh,np.zeros(len(E)))**2).sum())
ph=np.array([((e[2]-Tb)/Pb)%1 for e in E]);sec=np.array([e[0] for e in E])
grid=np.arange(-.016,.0161,.0005);C=np.array([[np.sum(np.clip(a/b,-5,5)**2) for a,b in zip(res(sh,np.full(len(E),g)),Q)] for g in grid])
C-=C.min(0)*0
def comb(m):
    c=C[:,m].sum(1);i=c.argmin();j=slice(max(0,i-4),i+5);a=np.polyfit(grid[j],c[j],2);return -a[1]/2/a[0]*1440,1440/np.sqrt(a[0]),c.min()
for s in R: print(s,(sec==s).sum(),'%.2f +- %.2f'%comb(sec==s)[:2])
for lo in np.arange(0,1,.125):
    m=(ph>=lo)&(ph<lo+.125);print('outer phase %.3f'%lo,m.sum(),'%.2f +- %.2f'%comb(m)[:2] if m.sum()>2 else '')
x=np.array([q[2] for q in E]);g=grid
P2,Tp,e2=25.3539,928.267,.4727;n=np.round((x-3158.47683)/.7158223)
# Gaia's Tp refined by the eclipse: conj b of 929.43 at Tp 928.27 -> 1335.1036-16*25.35389
Tp=928.267+(1335.10356-16*25.35389-929.43)
M,E,v=pull.kep(x,P2,Tp,e2);D=v-M+e2*np.sin(v);S=np.sin(2*v)+e2*np.sin(v)+e2/3*np.sin(3*v);K=np.cos(2*v)+e2*np.cos(v)+e2/3*np.cos(3*v);U=.2387*.7158223**2/P2*(1-e2**2)**-1.5
def cost(y):
    b=1e9
    for a in np.arange(-.004,.0041,.0005):
        for s in np.arange(-3,3.1,.5)*1e-6:
            o=y+a+s*(n-n.mean());b=min(b,sum(np.interp(q,g,C[:,i]) for i,q in enumerate(o)))
    return b
c0=cost(0*x);sc=c0/ (len(x)*0+1);print('steady',c0,'swing p-p in min, flat, share .25:',np.ptp(.25*U*D)*1440)
for Q in(.25,.4,.6):
    r=min((cost(Q*U*((1-1.5*np.sin(j)**2)*D+.75*np.sin(j)**2*(np.cos(h)*S-np.sin(h)*K))),np.degrees(j),np.degrees(h)) for j in np.radians([0,20,40,55,70,90]) for h in np.arange(0,6.28,.52));print(Q,[round(float(a),1) for a in r],round(float(r[0]-c0),1))
