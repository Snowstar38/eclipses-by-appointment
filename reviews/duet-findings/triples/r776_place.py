"""R776 (TIC 378411251): is the eclipse on the A star or on a faint neighbour?  Full-frame cutouts of sectors 63 and 64: for each eclipse, the image out of eclipse minus the image in it, both that and the star's own image centred by the same Gaussian, so that pointing and WCS cancel.
Gaia has two stars bright enough (55% eclipses of a G 14.7 star): one 8.6 arcsec away (0.41 pixel) and one 22.6 arcsec away (1.08 pixels).
Run from the repository root:  python3 reviews/duet-findings/triples/r776_place.py   (network; needs Astropy, SciPy, tess-point)"""
import os,sys,warnings,numpy as np
from concurrent.futures import ThreadPoolExecutor
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..',k) for k in('second-eclipsers','ffi-pixels','novelty')]
import place as Q
RA,DEC=155.383486,-62.117478;EV=np.loadtxt(os.path.join(H,'switch-R776-events.csv'),delimiter=',',skiprows=1);EV=EV[EV[:,1]==1]
def one(s):
    cam,ccd,col,row=Q.W.locate(s,RA,DEC)[0];r0,c0=int(round(row))-Q.h,int(round(col))-Q.h;url=f'{Q.TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits';L=Q.TC.layout(url);fl,_=Q.TC.cutout(url,L,r0,c0,Q.SZ);d=Q.TC.times(url,L);t=(d['TSTART']+d['TSTOP'])/2;q=d.get('DQUALITY',d.get('QUALITY'));f=fl.astype(float);ok=(q==0)&np.isfinite(f).all(axis=(0,1))&(t>0);t,f=t[ok],f[:,:,ok];f=f-np.percentile(f.reshape(-1,len(t)),8,axis=0);O=[]
    for e in EV[EV[:,0]==s]:
        i=np.abs(t-e[2])<.035;a=(t>e[2]-.2)&(t<e[2]-.09);b=(t>e[2]+.09)&(t<e[2]+.2)
        if min(i.sum(),a.sum(),b.sum())<10: continue
        out=(f[:,:,a].mean(2)+f[:,:,b].mean(2))/2;dif=out-f[:,:,i].mean(2);rc=(row-r0,col-c0);y0,x0,_,_=Q.gauss(out,rc,3);y,x,w,A=Q.gauss(dif,rc,3);O.append((s,e[2],y-y0,x-x0,w,y0-rc[0],x0-rc[1]))
    return O
if __name__=='__main__':
    with ThreadPoolExecutor(2) as p: R=np.array([o for z in p.map(one,(63,64)) for o in z])
    for o in R: print('s%d BTJD %.2f  eclipse minus star: row %+.2f col %+.2f px, width %.2f; star minus WCS %+.2f %+.2f'%tuple(o))
    k=R[:,4]<1.6;m=np.median(R[k,2:4],0);e=1.4826*np.median(np.abs(R[k,2:4]-m),0)*1.25/np.sqrt(k.sum());print('median offset (%d eclipses): row %+.3f +- %.3f, col %+.3f +- %.3f px = %.1f arcsec; the neighbours sit 0.41 and 1.08 px away'%(k.sum(),m[0],e[0],m[1],e[1],21*np.hypot(*m)))
