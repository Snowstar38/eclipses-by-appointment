"""R947: the red dwarf that hides a white dwarf every 18.9 h.  Clock, depth in two colours and walls from TESS and K2 light; then the white dwarf from GALEX, K2 and TESS together.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/r947.py > reviews/duet-findings/ultraviolet/r947-output.txt"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import pickle,io,urllib.request,numpy as np; from astropy.io import fits; from scipy.optimize import least_squares; from astropy.time import Time
import tess;L=tess.lc(20419950); P0,T0=.78678187,3252.30475; X=[];Y=[];S=[];K=[]
def add(t,y,k,w):
    n=np.round((t-T0)/P0); x=t-T0-n*P0
    for c in np.unique(n):
        q=(n==c)&(np.abs(x)<w); o=q&(np.abs(x)>.02 if k else np.abs(x)>.014)
        if o.sum()<(4 if k else 30): continue
        p=np.polyfit(x[o],y[o],1); X.append(t[q]);Y.append(y[q]/np.polyval(p,x[q]));K.append(np.full(q.sum(),k))
for k,s,t,y in L:
    if k=='two': add(t,y,0,.06)
d=fits.open(io.BytesIO(urllib.request.urlopen('https://stpubdata.s3.amazonaws.com/k2/public/lightcurves/c18/211500000/32000/ktwo211532462-c18_llc.fits').read()))[1].data; q=np.isfinite(d['TIME'])&np.isfinite(d['PDCSAP_FLUX'])&(d['SAP_QUALITY']&~(16384|524288)==0); add(np.array(d['TIME'][q],float)+2454833-2457000,np.array(d['PDCSAP_FLUX'][q],float),1,.16)
t,y,k=map(np.concatenate,(X,Y,K)); sd=np.where(k==1,1.4826*np.median(np.abs(y[k==1]-1)),1.4826*np.median(np.abs(y[k==0]-1))); ex=np.where(k==1,1765.5,120)/86400; print((k==0).sum(),(k==1).sum(),sd.max(),sd.min())
def mod(p): 
    x0=((t-p[1])/p[0]+.5)%1*p[0]-.5*p[0]; r=0
    for u in np.linspace(-.5,.5,31): r=r+np.clip((p[4]/2+p[5]/2-np.abs(x0+u*ex))/p[5],0,1)
    return 1-np.where(k==1,p[3],p[2])*r/31
z=lambda p:(y-mod(p))/sd; B=None
for ing in(.0005,.0015,.003):
    o=least_squares(z,[P0,T0,.057,.168,.0163,ing],bounds=([P0-1e-4,T0-.02,0,0,.01,1e-4],[P0+1e-4,T0+.02,.5,.5,.03,.01]),x_scale=[1e-7,1e-4,.01,.01,.001,.001],loss='soft_l1')
    if B is None or o.cost<B.cost: B=o
e=np.sqrt(np.diag(np.linalg.inv(B.jac.T@B.jac))); p=B.x; print('P %.8f +- %.8f T0 %.5f +- %.5f dTESS %.4f+-%.4f dK2 %.4f+-%.4f len %.2f+-%.2f min ingress %.2f+-%.2f'%(p[0],e[0],p[1],e[1],p[2],e[2],p[3],e[3],p[4]*1440,e[4]*1440,p[5]*1440,e[5]*1440))
for i in(3,5,8,10.5): o=least_squares(lambda q:z([*q,i/1440]),p[:5],x_scale=[1e-7,1e-4,.01,.01,.001],loss='soft_l1'); print('ingress %.1f worse by %.1f'%(i,2*(o.cost-B.cost)))
# rival whole-cycle counts between K2 and TESS
N=round((3252-1277)/p[0]); 
for j in(-1,1): Pj=p[0]*(1+j/N); o=least_squares(z,[Pj,*p[1:]],bounds=([Pj-1e-4,T0-.05,0,0,.005,1e-4],[Pj+1e-4,T0+.05,.5,.5,.03,.01]),x_scale=[1e-7,1e-4,.01,.01,.001,.001],loss='soft_l1'); print('one cycle',j,'P %.6f worse by %.0f'%(Pj,2*(o.cost-B.cost)))
C=np.linalg.inv(B.jac.T@B.jac); from astropy.coordinates import SkyCoord,EarthLocation; import astropy.units as u; c=SkyCoord(127.187833,13.597523,unit='deg'); a=Time('2027-01-04').jd-2457000; n0=int(np.ceil((a-p[1])/p[0])); print('mid-eclipses as seen from the Earth, UTC:')
for n in range(n0,n0+16): tm=Time(p[1]+n*p[0]+2457000,format='jd',scale='tdb',location=EarthLocation.from_geocentric(0,0,0,unit=u.m)); er=np.sqrt(C[1,1]+2*n*C[0,1]+n*n*C[0,0])*1440; print((tm-tm.light_travel_time(c,ephemeris='builtin')).utc.iso[:16],'+-%.1f min'%er)
s=[r for r in L if r[0]=='two']; tt=np.concatenate([r[2] for r in s]);yy=np.concatenate([r[3] for r in s]); x=((tt-p[1])/p[0]+.5)%1*p[0]-.5*p[0]; print('TESS, minutes from the middle: light (error in ppt)')
for a in range(-30,30,2): q=(x*1440>=a)&(x*1440<a+2); print('%d:%.3f(%.0f)'%(a+1,yy[q].mean(),1e3*yy[q].std()/q.sum()**.5),end='  ')
q=np.abs(np.abs(x)-p[0]/2)<.0075; print('\nhalf an orbit later the light is %.1f +- %.1f ppt down'%(1e3*(1-yy[q].mean()),1e3*yy[q].std()/q.sum()**.5))

# the white dwarf
import numpy as np,cooling as wdfit
from astropy.coordinates import SkyCoord; import astropy.units as u
c=SkyCoord(127.187832767,13.597522533,unit='deg'); print(c.to_string('hmsdms'),'l,b',c.galactic.l.deg.round(1),c.galactic.b.deg.round(1))
T=wdfit.tab(); R=[]
for m,g in T.items():
    g=g[(g.Teff>9000)&(g.Teff<45000)]
    for t in np.arange(10000,40000,100):
        v={b:np.interp(t,g.Teff,g[b]) for b in('FUV','NUV','G3','G3_BP','G3_RP','Sg','Sr','Mbol')}
        c0=v['G3_BP']-v['G3_RP']; tt=v['G3']-.00522555*c0**3+.0891337*c0**2-.633923*c0+.0324473; kp=.2*v['Sg']+.8*v['Sr']
        for E in(0,.015,.03,.045):
            for dp in(-1.5,-.75,0,.75,1.5):
                mu=5*np.log10(1000/(4.45+dp*.054))-5
                ch=((v['FUV']+mu+7.25*E-17.802)/.07)**2+((v['NUV']+mu+7.15*E-17.91)/.05)**2+((10**(-.4*(kp+mu+2.6*E-16.104))/.1673-1)/.05)**2+((10**(-.4*(tt+mu+1.7*E-15.067))/.0571-1)/.06)**2+dp**2
                R.append((ch,m,t,E,dp,np.interp(t,g.Teff,g.Age),10**(-.4*(kp+mu+2.6*E-16.104)),10**(-.4*(tt+mu+1.7*E-15.067)),v['FUV']+mu+7.25*E,v['NUV']+mu+7.15*E))
R=np.array(R); w=np.exp(-.5*(R[:,0]-R[:,0].min())); w/=w.sum()
print('best chi2 %.1f  M %.1f T %.0f E %.3f dplx %.2f age %.0f Myr | Kp %.3f TESS %.4f FUV %.2f NUV %.2f'%(R[w.argmax()][0],*R[w.argmax()][1:5],R[w.argmax()][5]/1e6,*R[w.argmax()][6:]))
for i,n in((1,'mass'),(2,'Teff'),(5,'age/yr')): m=(w*R[:,i]).sum(); print(n,m.round(3),'+-',np.sqrt((w*(R[:,i]-m)**2).sum()).round(3))
for m in T: k=R[:,1]==m; j=R[k][R[k][:,0].argmin()]; print(m,'chi2 %.1f T %.0f'%(j[0],j[2]),end=' | ')
print()
MK=12.713-(5*np.log10(1000/4.45)-5); print('M_K',MK.round(2)); 
P=.78678187
for Mm,Rm in((.42,.42),(.47,.46),(.5,.49)):
    for Mw in(.55,.65): a=((Mm+Mw)*(P/365.25)**2)**(1/3)*215.03; v=2*np.pi*a/(P*1440); ch=v*23.5/2; b=np.sqrt(max(Rm**2-ch**2,0)); s=np.sqrt(1-(b/a)**2); rw=.0125; ing=2*rw/(v*ch/Rm); Vk=2*np.pi*a*695700/(P*86400); print(Mm,Mw,'a %.2f i %.1f ingress %.1f min K_red %.0f K_wd %.0f km/s'%(a,np.degrees(np.arccos(b/a)),ing,Vk*s*Mw/(Mm+Mw),Vk*s*Mm/(Mm+Mw)),'RL %.2f'%(a*.49*(Mm/Mw)**(2/3)/(.6*(Mm/Mw)**(2/3)+np.log(1+(Mm/Mw)**(1/3)))))
