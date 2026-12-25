"""R1003's light for switch_photodyn.py: SPOC's 2-min light of sector 100 in 30-min bins (eclipses on), QLP's of sectors 11, 38, 64 and 65 in 30-min bins (eclipses off),
and the eclipse times: primaries of sectors 99-101 (fable-r1003/, clocks corrected), secondaries of sector 100 measured here.
Run: python3 reviews/duet-findings/triples/r1003_light.py   (writes switch-R1003-light.csv and -events.csv)"""
import io,os,csv,urllib.request,numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
import switch_photodyn as S
H=S.H;P,E0,SEC=2.8787113,4079.97885,.1907;c=dict(tic=436693263,ra=193.786609,dec=-65.53488);B='https://stpubdata.s3.amazonaws.com/';t0='0000000436693263';O=[];E=[]
d=fits.open(io.BytesIO(urllib.request.urlopen(B+f'tess/public/tid/s0100/{t0[:4]}/{t0[4:8]}/{t0[8:12]}/{t0[12:]}/tess2026033082000-s0100-{t0}-0302-s_lc.fits',timeout=120).read()))[1].data
def bins(t,f,n): b=np.floor(t*n).astype(int);b-=b.min();k=np.bincount(b);g=k>0;return np.bincount(b,t)[g]/k[g],np.bincount(b,f)[g]/k[g],k[g]
def flat(t,f,cut):
    """Each eclipse window over a line (parabola for the 2-min light) through its own shoulders."""
    out=[]
    for ph,kd in((0.,1),(SEC,-1)):
        for n in range(int((t[0]-E0)/P)-2,int((t[-1]-E0)/P)+3):
            x=E0+(n+ph)*P;k=np.abs(t-x)<.2;s=k&(np.abs(t-x)>.075)
            if (s&(t<x)).sum()<cut or (s&(t>x)).sum()<cut or (k&~s).sum()<cut: continue
            q=np.polyfit(t[s]-x,f[s],2 if cut>4 else 1);y=f[k]/np.polyval(q,t[k]-x);out.append((kd,n,x,t[k],y))
    return out
k=(d['QUALITY']==0)&np.isfinite(d['PDCSAP_FLUX'])&np.isfinite(d['TIME']);t,f,n=bins(d['TIME'][k].astype(float),d['PDCSAP_FLUX'][k].astype(float),48);t,f=t[n>8],f[n>8]/np.median(f)
W=flat(t,f,3);sd=1.4826*np.median(np.abs(np.concatenate([y[np.abs(a-x)>.075] for _,_,x,a,y in W])-1))
trap=lambda q,a:1-q[1]*np.clip((q[2]/2-np.abs(a-q[0]))/(q[2]/2*q[3]),0,1)
for kd,n,x,a,y in W:
    q=least_squares(lambda q:(trap(q,a)-y)/sd,[x,.1,.1,.6],bounds=([x-.05,.01,.04,.2],[x+.05,.4,.2,1]),x_scale=[.01,.01,.01,.1]);J=np.linalg.pinv(q.jac.T@q.jac)
    E.append((100,kd,q.x[0],max(2e-4,np.sqrt(J[0,0])),q.x[1],24*q.x[2]));O+=[(100,u,v,sd) for u,v in zip(a,y)]
for r in csv.DictReader(open(os.path.join(H,'fable-r1003','r1003_events_clock_corrected.csv'))):
    if r['sector'] in('99','101'): E.append((int(r['sector']),1,float(r['t_btjd']),max(3e-4,2.2*float(r['sigma_d'])),np.nan,2.08))
m=np.mean([e[4] for e in E if e[0]==100 and e[1]==1]);E=[e if np.isfinite(e[4]) else e[:4]+(m,)+e[5:] for e in E]   # the other two sectors' QLP depths carry more of the neighbours' light
for (r,s),d in S.fetch('R1003',c).items():
    k=((d['QUALITY'].astype(int)&~4096)==0)&np.isfinite(d['SAP_FLUX'])&np.isfinite(d['TIME']);t,f,n=bins(d['TIME'][k],d['SAP_FLUX'][k],48);W=flat(t,f/np.median(f),3)
    sd=1.4826*np.median(np.abs(np.concatenate([y[np.abs(a-x)>.075] for _,_,x,a,y in W])-1))
    for kd,n,x,a,y in W:
        if np.std(y)<3*sd: E.append((s,0,x,.05,max(0,1-float(np.mean(y[np.abs(a-x)<.03]))),0.));O+=[(s,u,v,max(sd,.002)) for u,v in zip(a,y)]
np.savetxt(os.path.join(H,'switch-R1003-light.csv'),sorted(O,key=lambda o:o[1]),fmt=['%d','%.5f','%.6f','%.6f'],delimiter=',',header='sector,btjd,flux,sigma',comments='')
np.savetxt(os.path.join(H,'switch-R1003-events.csv'),sorted(E,key=lambda o:o[2]),fmt=['%d','%d','%.5f','%.5f','%.4f','%.3f'],delimiter=',',header='sector,kind,btjd,err_d,depth,t14_h',comments='')
