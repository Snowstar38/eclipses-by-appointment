"""Where on the sky a fast wave comes from: each pixel of the full-frame cube is asked for the wave of the star's own light curve (same frequency and phase), and the centre of that map is measured against the star's pixel.
pulse_place.py <csv: tic, ra, dec, f, T0 (a trough), sector, source_id> <out.csv>"""
import os,sys,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore');from concurrent.futures import ThreadPoolExecutor
C=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','clusters');src=open(os.path.join(C,'on_star.py')).read().split('def one(r):')[0];g=dict(__file__=os.path.join(C,'on_star.py'));exec(src,g);FW,X,TC=g['FW'],g['X'],g['TC']
def one(r):
    try:
        loc=FW.locate(int(r.sector),r.ra,r.dec)
        if not loc: return None
        cam,ccd,col,row=loc[0];L=X.layout(int(r.sector),cam,ccd);c0,r0=int(round(col))-X.H,int(round(row))-X.H;cube=X.cutout(L,r0,c0).astype(float);LL=TC.layout(L['url']);T=TC.times(L['url'],LL);t=(T['TSTART']+T['TSTOP'])/2;q=T.get('DQUALITY',np.zeros(len(t)));ok=(q==0)&np.isfinite(cube).all(axis=(0,1));t=t[ok];Y=cube[:,:,ok].reshape(-1,ok.sum())
        # each stretch loses all slower than 0.4 d; frames far off are dropped
        K=[];R=np.zeros_like(Y)
        for s in np.split(np.arange(len(t)),np.flatnonzero(np.diff(t)>.3)+1):
            if len(s)<100: continue
            n=int(np.ptp(t[s])/.2);x=(t[s]-t[s][0])/np.ptp(t[s]);B=np.array([np.cos(np.pi*k*x) for k in range(n)]).T;Q,_=np.linalg.qr(B);R[:,s]=Y[:,s]-(Y[:,s]@Q)@Q.T;K.append(s)
        k=np.concatenate(K);R=R[:,k];t=t[k];tot=R.std(0);m=tot<np.median(tot)*2.5;R=R[:,m];t=t[m];a=2*np.pi*r.f*(t-r.T0);W=np.c_[-np.cos(a),np.sin(a)];c=R@W*2/len(t);e=R.std(1)*np.sqrt(2/len(t));N=Y.shape[0];H=int(N**.5);D=c[:,0].reshape(H,H);E=e.reshape(H,H);D2=D-np.median(D);yy,xx=np.mgrid[:H,:H];near=(np.abs(xx-X.H)<5)&(np.abs(yy-X.H)<5);p=np.unravel_index(np.argmax(np.where(near,D/E,-9)),D.shape);w=(np.abs(yy-p[0])<=1)&(np.abs(xx-p[1])<=1);z=np.clip(D,0,None)*w;cx,cy=(z*xx).sum()/z.sum(),(z*yy).sum()/z.sum();dx,dy=cx-(col-c0),cy-(row-r0)
        i,j=int(round(row-r0)),int(round(col-c0));return (r.source_id,int(r.tic),int(r.sector),round((D/E)[p],1),round((D/E)[i,j],1),round(dx,2),round(dy,2),round(21*np.hypot(dx,dy),1))
    except Exception as e: return (r.source_id,int(r.tic),int(r.sector),np.nan,np.nan,np.nan,np.nan,repr(e)[:50])
if __name__=='__main__':
    q=pd.read_csv(sys.argv[1])
    with ThreadPoolExecutor(6) as p: O=[x for x in p.map(one,q.itertuples()) if x]
    d=pd.DataFrame(O,columns='source_id tic sector peak_snr here_snr dx dy arcsec'.split());d.to_csv(sys.argv[2],index=False);print(d.to_string())
