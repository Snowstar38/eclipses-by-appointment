"""One star's raw light round a moment, half hour by half hour in text, and where on the pixels the extra light sits.   python3 show.py TIC SECTOR-CAM-CCD TIME HOURS"""
import sys,os,numpy as np;import scan as A
def run(tic,f,tc,hrs,bins=3,verbose=1):
    r='Q%d'%int(tic);p=A.C+('lc/' if int(f.split('-')[0])>98 else 'lc1/')+f+'.npz';Z=np.load(p);t=Z['t'];xy=Z[r+'|xy'];a,b,bg,g=A.L.light(Z[r].astype(float),xy);m=np.median(a);h=hrs/48
    i=abs(t-tc)<.85*h;o=(abs(t-tc)>1.2*h)&(abs(t-tc)<1.2*h+.6);D=g[:,:,i].mean(2)-g[:,:,o].mean(2);s=np.sqrt(g[:,:,o].var(2)*(1/i.sum()+1/o.sum()));B=g[:,:,o].mean(2);yy,xx=np.mgrid[:7,:7];w=np.hypot(xx-xy[0],yy-xy[1])<2.3
    c=lambda Q:((Q*xx)[w].sum()/Q[w].sum(),(Q*yy)[w].sum()/Q[w].sum());cs,cd=c(B),c(D)
    F=Z[r].astype(float)-bg;cx=[(F*xx[:,:,None])[w].sum(0)/F[w].sum(0),(F*yy[:,:,None])[w].sum(0)/F[w].sum(0)]
    if verbose:
        print(f'{r} {f} star at {xy.round(2)} of 7x7; light centre {np.round(cs,2)}, extra light centre {np.round(cd,2)}; extra {D[w].sum()/B[w].sum()*1e3:.2f} ppt; in px noise units:');print((D/s).round(1));print('share of star:');print((D/np.clip(B,.01*B.max(),None)*1e3).round(1))
        for n in range(0,len(t)-bins+1,bins):
            if abs(t[n]-tc)<1.6+h: k=slice(n,n+bins);print('%.3f %7.2f %7.2f sky %8.2f  x %+.4f y %+.4f'%(t[k].mean(),(a[k].mean()/m-1)*1e3,(b[k].mean()/np.median(b)-1)*1e3,(bg[k].mean()-np.median(bg))/m*1e3,cx[0][k].mean()-np.median(cx[0]),cx[1][k].mean()-np.median(cx[1])))
    return cs,cd
if __name__=='__main__': run(sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]) if len(sys.argv)>5 else 3)
