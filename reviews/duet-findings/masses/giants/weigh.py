"""Both stars' masses for eclipsing giants from four numbers: the tide in the light (tides.csv), the eclipse's length, Gaia's K1 and the giant's radius (Gaia DR3 parallax and photometry; vbroad times the period, for a locked giant).
On a grid of giant mass (flat in log, 0.12-8 Msun), cos i (flat) and a 6% error on T14: K1 gives M2, T14 gives r1 = R1/a at that tilt, roche_tide.py the light, Kepler's law R1.  Giants past their Roche lobe are left out.  The light's error adds its jackknife, 8% for the darkening laws and the size of the sine term, which a tide lacks and spots do not.
Run from the repository root:  python3 reviews/duet-findings/masses/giants/weigh.py > reviews/duet-findings/masses/giants/weigh-output.txt   (writes weighed.csv; about a minute)"""
import os,sys,numpy as np,pandas as pd
from scipy.interpolate import RegularGridInterpolator
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import roche_tide as R
s=pd.read_csv(os.path.join(H,'sample.csv')).drop_duplicates('tic').set_index('tic');d=pd.read_csv(os.path.join(H,'tides.csv')).set_index('tic').join(s.drop(columns='row_id'))
MG=d.phot_g_mean_mag+5*np.log10(d.parallax.where(d.parallax>5*d.parallax_error)/100)-d.ag_gspphot.fillna(0);T=d.teff_gspphot.fillna(d.rv_template_teff);x=T-5772;bc=.06+6.731e-5*x-6.647e-8*x**2+2.859e-11*x**3-7.197e-15*x**4
d['RG']=np.sqrt(10**(-.4*(MG+bc-4.74)))*(5772/T)**2;d['sRG']=np.where(d.teff_gspphot.notna(),.10,.25);d['RV']=d.vbroad*d.P/50.6
d['f']=1.0361e-7*d.K1**3*d.P*(1-d.e**2)**1.5;d['err']=np.sqrt(d.c2e**2+d.s2**2+(.08*d.c2)**2+.3**2)
C=os.path.join(H,'roche-table.npz');lq=np.log(np.geomspace(.1,20,16));F=np.array([.05,.2,.35,.5,.6,.7,.78,.85,.9,.94,.965])
if not os.path.exists(C): np.savez(C,A=np.array([[R.amp(np.exp(a),b*R.lobe(np.exp(a)),90.)[1]*-1e3/(np.exp(a)*(b*R.lobe(np.exp(a)))**3) for b in F] for a in lq]))
TB=RegularGridInterpolator((lq,F),np.load(C)['A'],bounds_error=False,fill_value=None)
M1=np.geomspace(.12,8,90);CI=np.linspace(0,.6,61);DT=np.array([-2,-1,0,1,2])*.06;m,c,dt=np.meshgrid(M1,CI,DT,indexing='ij');WT=np.exp(-.5*(dt/.06)**2)
def m2(f,m):
    y=(f*m**2)**(1/3)+f
    for _ in range(40): y=y-(y**3-f*(m+y)**2)/(3*y*y-2*f*(m+y))
    return y
def solve(r,use=('tide','R')):
    si=np.sqrt(1-c*c);M=m2(r.f/si**3,m);a=215.03*((m+M)*(r.P/365.25)**2)**(1/3);r2=np.where(M<1.6,M**.9,M**.6)/a;w=np.sin(np.pi*r.dur*(1+dt)/24/r.P);r1=np.sqrt((w*si)**2+c*c)-r2;q=M/m;L=R.lobe(q);ok=(r1>.01)&(r1<.995*L)&(c<r1+r2)
    A=np.zeros(m.shape);A[ok]=-TB(np.c_[np.log(q[ok]),(r1/L)[ok]])*(q*r1**3*si**2)[ok];ch=np.zeros(m.shape)
    if 'tide' in use: ch+=((r.c2-A)/r.err)**2
    if 'R' in use:
        z=np.full(m.shape,1.);z[ok]=(r1*a)[ok]
        if r.RG==r.RG: ch+=np.minimum((np.log(z/r.RG)/r.sRG)**2,16)
        if r.RV==r.RV and r.RV>0: ch+=np.minimum((np.log(z/r.RV)/.15)**2,16)
    W=np.where(ok,WT*np.exp(-.5*(ch-ch[ok].min())),0);W/=W.sum()
    def pc(v,p): o=np.argsort(v,axis=None);cs=np.cumsum(W.ravel()[o]);return v.ravel()[o][np.searchsorted(cs,p)]
    O={}
    for n,v in dict(M1=m,M2=M,q=q,R1=r1*a,r1=r1,fill=r1/L,inc=np.degrees(np.arccos(c)),A=A).items(): O[n],O[n+'_lo'],O[n+'_hi']=pc(v,.5),pc(v,.16),pc(v,.84)
    return dict(O,chi2=ch[ok].min())
if __name__=='__main__':
    k=d[(d.c2/d.err<-4)&(d.c2<-1)].copy();print('%d of %d stars show a tide beyond 4 errors'%(len(k),len(d)));O=[]
    for t,r in k.iterrows():
        a=solve(r);b=solve(r,('R',));O.append(dict(row_id=r.row_id,tic=t,P=r.P,T14=r.dur,depth1=r.d1,depth2=r.d2,K1=r.K1,f=r.f,teff=T[t],tide=r.c2,tide_err=r.err,RG=r.RG,Rv=r.RV,**{n:a[n] for n in a},tide_from_R=b['A'],tfR_lo=b['A_lo'],tfR_hi=b['A_hi'],M1_noTide=b['M1']))
    o=pd.DataFrame(O).sort_values('M1').round(3);o.to_csv(os.path.join(H,'weighed.csv'),index=False)
    pd.set_option('display.width',260);print(o[['row_id','P','T14','depth1','depth2','K1','teff','tide','tide_err','tide_from_R','tfR_lo','tfR_hi','M1','M1_lo','M1_hi','M2','M2_lo','M2_hi','R1','RG','Rv','fill','inc','chi2']].round(2).to_string(index=False))
