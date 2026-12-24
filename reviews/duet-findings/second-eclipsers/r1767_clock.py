"""R1767's second eclipsing pair (49.318 d): its eclipses in sectors 19 and 86, under scattered light that QLP's apertures lose, read off the full-frame images, and the clock through all four.
Each frame less the quiet median image is fitted, over 13 x 13 pixels, with the image of the star's own primary eclipse plus a quadratic sky (cube(), writes r1767-cube-s19-s86.csv); sectors 59 and 73 are QLP SAP flux.
One trapezoid shape for the four eclipses; ZTF DR23's points (r1767-ztf.csv, season by season on their median) on the clock are a check.
Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/r1767_clock.py [cube] > reviews/duet-findings/second-eclipsers/r1767-clock-output.txt"""
import os,sys,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','long-orbits'),os.path.join(H,'..','novelty')];import qlp
from astropy.io import fits
from scipy.optimize import least_squares
P,T=3.510251,3290.45627;tic=260381057;D={};CSV=os.path.join(H,'r1767-cube-s19-s86.csv')
def cube():
    import tess_cube as TC
    from tess_stars2px import tess_stars2px_function_entry as X
    c=pd.read_csv(os.path.join(H,'..','..','..','catalogue','systems-table.csv'),low_memory=False).set_index('row_id').loc['R1767'];O=[]
    for s in(19,86):
        o=X(0,c.ra_deg,c.dec_deg,trySector=s);cam,ccd,col,row=int(o[4][0]),int(o[5][0]),o[6][0]-1,o[7][0]-1;r0,c0=int(round(row))-12,int(round(col))-12
        d=TC.cached_cutout(s,cam,ccd,r0,c0,25,f'R1767s{s}');f,t,q,rc=d['flux'].astype(float),(d['TSTART']+d['TSTOP'])/2,d.get('DQUALITY',d.get('QUALITY')),(row-r0,col-c0);k=np.isfinite(f).all((0,1))&(t>0);f,t,q=f[:,:,k],t[k],q[k]
        if s==86: n=len(t)//3*3;f=f[:,:,:n].reshape(25,25,-1,3).mean(3);t=t[:n].reshape(-1,3).mean(1);q=q[:n].reshape(-1,3).max(1)
        yy,xx=np.mgrid[:25,:25];dy,dx=yy-rc[0],xx-rc[1];w=(np.abs(dy)<6.6)&(np.abs(dx)<6.6);ph=((t-T)/P+.5)%1-.5;sky=np.median(f.reshape(625,-1),0);good=(q==0)&(sky<np.percentile(sky,60));ecl=np.abs(ph*P)<.03;out=(np.abs(ph*P)>.15)&(np.abs(ph*P)<.6)
        g=f-sky;G=np.where(np.hypot(dy,dx)<2.6,g[:,:,good&out].mean(2)-g[:,:,good&ecl].mean(2),0);G/=G.sum();med=np.median(f[:,:,good&out],2);Q=np.array([G[w],*[(dy**a*dx**b)[w] for a,b in((0,0),(1,0),(0,1),(1,1),(2,0),(0,2))]]).T
        A=np.linalg.lstsq(Q,(f-med[:,:,None])[w],rcond=None)[0][0];y=A/(A[good&out].mean()-A[good&ecl].mean())*.2+1;y-=np.median(y[good&out])-1;O.append(pd.DataFrame(dict(sector=s,btjd=t.round(5),flux=y.round(5),quality=q.astype(int),sky=sky.round(1))))
    pd.concat(O).to_csv(CSV,index=False)
if 'cube' in sys.argv or not os.path.exists(CSV): cube()
L=pd.read_csv(CSV)
for s in(59,73):
    d=fits.open(qlp.get(tic,s))[1].data;t,f,q=d['TIME'],d['SAP_FLUX'],d['QUALITY'];k=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);D[s]=(t[k],f[k]/np.nanmedian(f[k]))
for s in(19,86): D[s]=(L.btjd[L.sector==s].values,L.flux[L.sector==s].values)
C={19:1827.645,59:2912.640,73:3307.183,86:3652.415};E={}
def trap(x,h,g): return np.clip((h-np.abs(x))/(h*g),0,1)
seg=[]
for s,c in C.items(): t,y=D[s];k=(np.abs(t-c)<(.33 if s!=86 else .30))&((t>c-.075) if s==86 else True);seg.append((s,t[k],y[k],c,np.median(np.diff(t[k]))))
def model(p,full=False):
    h,g=p[0],p[1];R=[];O=[]
    for i,(s,t,y,c,ex) in enumerate(seg):
        tc,dp=p[2+2*i:4+2*i];sub=(np.arange(5)-2)/5*ex;m=np.mean([trap(t+u-c-tc,h,g) for u in sub],0);x=(t-c);A=np.c_[np.ones_like(x),x,x*x];b,*_=np.linalg.lstsq(A,y+dp*m,rcond=None);r=y+dp*m-A@b;sd=1.48*np.median(np.abs(np.diff(y)))/1.41;R.append(r/sd);O.append(np.sqrt(np.mean(r**2))*1e3)
    return (np.concatenate(R),O) if full else np.concatenate(R)
q=least_squares(model,[.11,.8]+[0,.06]*4,x_scale=[.01,.1]+[.003,.005]*4,loss='soft_l1');cv=np.sqrt(np.diag(np.linalg.pinv(q.jac.T@q.jac)))
n=len(q.fun);sc=max(1,np.sqrt((model(q.x)**2).sum()/n));print('T14 %.2f +- %.2f h, ingress share %.2f, chi2/n %.2f, rms'%(48*q.x[0],48*cv[0],q.x[1],sc**2),np.round(model(q.x,True)[1],1))
tc=[];et=[]
for i,(s,t,y,c,ex) in enumerate(seg): tc.append(c+q.x[2+2*i]);et.append(cv[2+2*i]*sc);print('  sector %d: BTJD %.4f +- %.4f, depth %.1f +- %.1f ppt'%(s,tc[-1],et[-1],1e3*q.x[3+2*i],1e3*cv[3+2*i]*sc))
tc,et=np.array(tc),np.array(et);N=np.array([-30,-8,0,7]);A=np.c_[np.ones(4),N]/et[:,None];c,*_=np.linalg.lstsq(A,tc/et,rcond=None);e=np.sqrt(np.diag(np.linalg.inv(A.T@A)));r=tc-c[0]-c[1]*N;print('clock: P2 %.5f +- %.5f d, T0 %.4f +- %.4f; O-C min'%(c[1],e[1],c[0],e[0]),(r*1440).round(1),'errors',(et*1440).round(1),'chi2 %.1f for 2'%((r/et)**2).sum())
P2,T2=c[1],c[0]
z=pd.read_csv(os.path.join(H,'r1767-ztf.csv'));t,y=z.btjd.values,z.flux.values;ph=((t-T)/P)%1;d=lambda q_:np.abs((ph-q_+.5)%1-.5)*P;own=(d(0)<.12)|(d(.4998)<.1);t,y=t[~own],y[~own]
for m,lab in((0,'primary'),(.5,'phase 0.5')):
    x=(((t-T2)/P2-m+.5)%1-.5)*P2;k=np.abs(x)<.105;print('ZTF',lab,[(round(float(a),3),round(24*float(b),2),round(-1e3*float(v))) for a,b,v in zip(t[k],x[k],y[k])])
print('(BTJD, hours from the middle, ppt)');h=(((t-T2)/(P2/2)+.5)%1-.5)*P2/2;g=np.abs(((t-T2)/P2+.5)%1-.5)>.4;i=(np.abs(h)<.085)&g;print('half an orbit on: %d points, mean %.0f +- %.0f ppt'%(i.sum(),-1e3*y[i].mean(),1e3*1.48*np.median(np.abs(y))/np.sqrt(i.sum())))
from astropy.time import Time
print('next eclipses:',', '.join(Time(T2+P2*n+2457000,format='jd').iso[:16] for n in range(23,30)),'UTC')
