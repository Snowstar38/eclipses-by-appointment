"""Where the light is lost: full-frame cube pixels out of eclipse minus in eclipse, one sector per star, centroid of the difference against the star's own pixel (cube WCS).
Run:  python3 on_star.py <csv with tic,ra,dec,P,T0,dur_h,sectors> <out.csv>"""
import os,sys,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));B=os.path.join(H,'..')
exec(open(os.path.join(B,'timing','cube_retime.py')).read().split('host = pd')[0].replace("os.path.dirname(os.path.abspath(__file__))","'"+os.path.join(B,'timing')+"'"))
def one(r):
    out=[]
    for s in [int(x) for x in str(r.sectors).split('|')][:3]:
        try:
            loc=FW.locate(s,r.ra,r.dec)
            if not loc: continue
            cam,ccd,col,row=loc[0];L=X.layout(s,cam,ccd);c0,r0=int(round(col))-X.H,int(round(row))-X.H;cube=X.cutout(L,r0,c0);LL=TC.layout(L['url']);T=TC.times(L['url'],LL);t=(T['TSTART']+T['TSTOP'])/2;q=T.get('DQUALITY',np.zeros(len(t)));t=t+E.bary_delay(t,r.ra,r.dec)*0
            x=(t-r.T0+r.P/2)%r.P-r.P/2;W=r.dur_h/24;ok=(q==0)&np.isfinite(cube).all(axis=(0,1));n=np.round((t-r.T0)/r.P);D=0;V=0;m=0
            for c in np.unique(n):
                i=ok&(n==c)&(np.abs(x)<.22*W);o=ok&(n==c)&(np.abs(x)>.75*W)&(np.abs(x)<1.7*W)
                if i.sum()<2 or (o&(x<0)).sum()<2 or (o&(x>0)).sum()<2: continue
                D=D+cube[:,:,o].mean(2)-cube[:,:,i].mean(2);V=V+cube[:,:,o].var(2)*(1/o.sum()+1/i.sum());m+=1
            if not m: continue
            D=D/m;sn=D.max()/np.sqrt(np.median(V))*m;yy,xx=np.mgrid[:D.shape[0],:D.shape[1]];D0=D-np.median(D);p=np.unravel_index(np.argmax(np.where((np.abs(xx-X.H)<5)&(np.abs(yy-X.H)<5),D0,-1e9)),D.shape);w=(np.abs(yy-p[0])<=1)&(np.abs(xx-p[1])<=1);z=np.clip(D0,0,None)*w
            cx,cy=(z*xx).sum()/z.sum(),(z*yy).sum()/z.sum();dx,dy=cx-(col-c0),cy-(row-r0);out.append((r.tic,s,m,round(float(sn),1),round(float(dx),2),round(float(dy),2),round(21*float(np.hypot(dx,dy)),1)))
        except Exception as e: out.append((r.tic,s,0,repr(e)[:60],np.nan,np.nan,np.nan))
    return out
if __name__=='__main__':
    q=pd.read_csv(sys.argv[1])
    with ThreadPoolExecutor(10) as p: R=[y for x in p.map(one,q.itertuples()) for y in x]
    d=pd.DataFrame(R,columns='tic sector eclipses snr dx dy arcsec'.split());d.to_csv(sys.argv[2],index=False);print(d.to_string())
