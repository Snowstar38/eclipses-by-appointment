"""The fourteen 'closer pairs' of new-eclipsers.csv: does the light of their short dips go missing on the star, or on a neighbour?   python3 closer_places.py > closer-places-output.txt (3 min, network)   -> closer-places.csv
Every dip of the table is cut out, the frame at its floor taken from the frames beside it, and the place of the difference turned onto the sky."""
import os,sys,re,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../';sys.path[:0]=[R+'triples/tipping',R+'ffi-pixels',R+'novelty']
import cut as lk,ffi_wcs as FW
from concurrent.futures import ThreadPoolExecutor
O=os.path.expanduser('~/.cache/duet-tipping/');d=pd.read_csv(H+'new-eclipsers.csv');d=d[d.kind=='closer pair']
START=lambda s:None
def sectors(t0):      # sector of a date, from the cubes' own headers near it
    return [s for s,(a,b) in SPAN.items() if a-.1<t0<b+.1]
def span(s):
    import tess_cube as TC;u=f'{TC.B}tess-s{s:04d}-1-1-cube.fits';l=TC.layout(u);T=TC.times(u,l);return s,(float(np.nanmin(T['TSTART'][T['TSTART']>0])),float(T['TSTOP'].max()))
if __name__=='__main__':
    with ThreadPoolExecutor(16) as p: SPAN=dict(p.map(span,range(1,112)))
    J=[]
    for r in d.itertuples():
        t=[float(x) for x in str(r.all_dips).split()];S={}
        for x in t:
            for s in sectors(x): S.setdefault(s,[]).append(x)
        J+=[(int(r.tic),r.ra,r.dec,s,S[s],r.length_h) for s in sorted(S,key=lambda k:-len(S[k]))[:5]]
    with ThreadPoolExecutor(16) as p: G=list(p.map(lambda j:lk.fetch1(j[:4]),J))
    OUT=[]
    for (tic,ra,de,s,T,h),g in zip(J,G):
        fn=f'{O}{tic}-{s}.npz'
        if not os.path.exists(fn): continue
        z=np.load(fn);f,t=z['f'].astype(float),z['t'];q=(z['q']==0)&np.isfinite(f).all((0,1));t=t[q]+lk.delay(t[q],ra,de)-lk.delay(t[q],*z['cr']);f=f[:,:,q];x,y=float(z['x']),float(z['y']);yy,xx=np.mgrid[:15,:15];w=np.hypot(xx-x,yy-y)<2.6;D=0;n=0;ap=np.hypot(xx-x,yy-y)<1.7;st=np.median(f,2);st=st[ap].sum()-ap.sum()*np.median(st[~w&(st<np.percentile(st,40))])
        for a in T:
            a=t[abs(t-a)<.12][np.argmin(np.convolve(f[ap][:,abs(t-a)<.12].sum(0),np.ones(3)/3,'same')[1:-1])+1] if (abs(t-a)<.12).sum()>5 else a
            hw=np.clip(h/48,.03,.1);i=abs(t-a)<hw*.7;o=(abs(t-a)>hw*1.8)&(abs(t-a)<hw*4)
            if i.sum()<1 or o.sum()<3: continue
            D=D+f[:,:,o].mean(2)-f[:,:,i].mean(2);n+=1
        if not n: continue
        D=D/n;D=D-np.median(D[~w]);v=np.clip(D,0,None)*w;cx,cy=(v*xx).sum()/v.sum()-x,(v*yy).sum()/v.sum()-y;W=FW.cube_meta(s,int(z['cam']),int(z['ccd']))['wcs'];x0,y0=FW.sky2pix(W,ra,de);e=np.array(FW.sky2pix(W,ra+20/3600/np.cos(np.radians(de)),de))-(x0,y0);k=np.array(FW.sky2pix(W,ra,de+20/3600))-(x0,y0);sk=np.linalg.solve(np.array([e,k]).T/20,(cx,cy));OUT.append((tic,s,n,cx,cy,*sk,1e3*D[ap].sum()/st))
    o=pd.DataFrame(OUT,columns='tic sector dips dx dy east_arcsec north_arcsec lost_ppt'.split());o.round(2).to_csv(H+'closer-places.csv',index=False)
    for t,g in o.groupby('tic',sort=False): r=d[d.tic==t].iloc[0];w=g.dips/g.dips.sum();e,n=(g.east_arcsec*w).sum(),(g.north_arcsec*w).sum();se=[g.east_arcsec.std()/len(g)**.5,g.north_arcsec.std()/len(g)**.5];print(f'TIC {t} G {r.g} Gaia {r.gaia_period} d: {g.dips.sum()} dips in {len(g)} sectors; light lost {e:+.1f}" east, {n:+.1f}" north of the star (+- {se[0]:.1f}, {se[1]:.1f}), {np.hypot(e,n):.1f}" off;  each sector:',[(int(a),round(b),round(c)) for a,b,c in zip(g.sector,g.east_arcsec,g.north_arcsec)])
