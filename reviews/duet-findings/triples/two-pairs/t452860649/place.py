"""TIC 452860649: where on the pixels the 1.98-d eclipses and the 66-d ones take their light, and which Gaia star stands there.   python3 place.py > place-output.txt (needs light.py's cutouts)
neighbours.csv: ../../../circumbinary/t408342294/neighbours.py 338.65411 52.40008 2002154706473155584"""
import os,sys,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../../ffi-pixels',H+'../../../novelty'];import ffi_wcs as FW
P,T0=1.981813,2870.9684;E0=T0+.9753*P;RA,DE=338.65411,52.40008;N=np.genfromtxt(H+'neighbours.csv',delimiter=',',names=True);NM=[l.split(',')[3] for l in open(H+'neighbours.csv')][1:];S=np.zeros(len(N));n_=0
for s,ex in((56,2843.27),(57,2870.80),(76,3370.90),(77,3398.44),(84,3596.29)):
    z=np.load(os.path.expanduser(f'~/.cache/duet-tipping/452860649-{s}.npz'));f=z['f'].astype(float);t=z['t']+.003;q=(z['q']==0)&np.isfinite(f).all((0,1));x,y=float(z['x']),float(z['y']);q&=(t>2869) if s==57 else ((t<3398.9)|(t>3405.5)) if s==77 else True;f,t=f[:,:,q],t[q]
    k=np.round((t-E0)/P*2).astype(int);d=t-E0-k*P/2;far=abs(t-ex)>.6
    def cen(inn,out,ids):
        D=[f[:,:,out&(ids==u)].mean(2)-f[:,:,inn&(ids==u)].mean(2) for u in np.unique(ids) if (inn&(ids==u)).sum()>3 and (out&(ids==u)).sum()>7];D=np.mean(D,0);yy,xx=np.mgrid[:15,:15];w=np.hypot(xx-x,yy-y)<2.6;D=D-np.median(D[~w]);v=np.clip(D,0,None)*w;return (v*xx).sum()/v.sum()-x,(v*yy).sum()/v.sum()-y
    a,b=(cen(far&(k%2==j)&(abs(d)<.05),far&(k%2==j)&(abs(d)>.11)&(abs(d)<.25),k) for j in(0,1));e=abs(t-ex);m=cen(e<.1,(e>.22)&(e<.45),0*k) if s in(57,77,84) else None
    w=FW.cube_meta(s,int(z['cam']),int(z['ccd']))['wcs'];x0,y0=FW.sky2pix(w,RA,DE);o=np.array([FW.sky2pix(w,RA+r['east_arcsec']/3600/np.cos(np.radians(DE)),DE+r['north_arcsec']/3600) for r in N])-(x0,y0);S+=((o-np.mean([a,b],0))**2).sum(1);n_+=1
    print(f's{s}: 1.98-d eclipses, deep ({a[0]:+.2f}, {a[1]:+.2f}) and shallow ({b[0]:+.2f}, {b[1]:+.2f}) pixel from the star; 66-d eclipse',f'({m[0]:+.2f}, {m[1]:+.2f})' if m else 'second kind, too faint to place')
print('nearest Gaia stars to the 1.98-d light, all five sectors together (rms, pixels):')
for i in np.argsort(S)[:6]: print(f'  {(S[i]/n_)**.5:.2f}  {NM[i]}  G {N["phot_g_mean_mag"][i]:.2f}  {N["sep_arcsec"][i]:.1f}" off  parallax {N["parallax"][i]:.3f}  pm {N["pmra"][i]:.2f} {N["pmdec"][i]:.2f}')
i=NM.index('2002154706473155584');print('the star itself: %.2f'%((S[i]/n_)**.5))
