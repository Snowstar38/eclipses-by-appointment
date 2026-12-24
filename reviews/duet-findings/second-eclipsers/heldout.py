"""Held-out test of the second clocks of R1997 and R2872: full-frame-image cutouts from sectors after the light curves that made the ephemerides end (R1997 in sector 105; R2872 in 100-102).
Quadruples.py's ephemerides are frozen. Aperture light (3 x 3 pixels on the star, sky from the outer pixels, 1-d running median outside every predicted eclipse) gives each predicted eclipse's depth and time with the fold's own shape,
the same shape at 400 random phases of the second clock gives the null, and the difference image gives where the light goes missing.  Writes heldout.csv.
Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/heldout.py > reviews/duet-findings/second-eclipsers/heldout-output.txt"""
import os,sys,numpy as np,pandas as pd
from scipy.optimize import least_squares
from tess_stars2px import tess_stars2px_function_entry as X
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','novelty')]
import search as S,tess_cube as TC,place as PL
trap=lambda x,w,g,d:-d*np.clip((w/2-np.abs(x))/(g*w/2),0,1)
SET={'R1997':((105,),(11.782056,.000008,2035.9046,.0010),(26.16,4.68/24),(10.82,4.44/24),.4955,.6),
     'R2872':((100,101,102),(.557339,.0000005,1625.6935,.0004),(4.68,1.11/24),(4.32,1.08/24),.4994,.6)}
def light(rid,s):
    ra,de=S.C.ra_deg[rid],S.C.dec_deg[rid];o=X(0,ra,de,trySector=s);cam,ccd,col,row=int(o[4][0]),int(o[5][0]),o[6][0]-1,o[7][0]-1
    r0,c0=int(round(row))-8,int(round(col))-8;d=TC.cached_cutout(s,cam,ccd,r0,c0,17,rid);f=d['flux'].astype(float);q=d.get('DQUALITY',d.get('QUALITY'));t=(d['TSTART']+d['TSTOP'])/2
    ok=(q==0)&np.isfinite(f).all(axis=(0,1))&(t>0);t=t[ok];f=f[:,:,ok];n=len(t)//3*3;t=t[:n].reshape(-1,3).mean(1);f=f[:,:,:n].reshape(17,17,-1,3).mean(3)
    f=f-np.percentile(f.reshape(289,-1),10,axis=0);m=np.median(f,axis=2);yy,xx=np.mgrid[:17,:17];g=np.where(np.hypot(yy-(row-r0),xx-(col-c0))<2.5,m,-1);p=np.unravel_index(np.argmax(g),g.shape)
    return t,f,p,(row-r0,col-c0)
def main():
    rng=np.random.default_rng(1);R=[]
    for rid,(secs,(P,eP,T0,eT),a,b,ph,g) in SET.items():
        own=S.ephem()[int(S.C.tic[rid])];A=[]
        for s in secs:
            t,f,p,rc=light(rid,s);ap=f[p[0]-1:p[0]+2,p[1]-1:p[1]+2].sum((0,1));me=S.mask(t,*own);x1=((t-T0)/P+.5)%1-.5;x2=((t-T0)/P-ph+.5)%1-.5
            inn=(np.abs(x1*P)<.6*a[1])|(np.abs(x2*P)<.6*b[1]);gp=np.diff(t)>.3;ed=np.zeros(len(t),bool)
            for e in np.r_[t[0],t[1:][gp],t[:-1][gp],t[-1]]: ed|=np.abs(t-e)<.15
            y=(ap/S.rmed(t,ap,~me&~inn,1.0)-1)*1e3;ok=np.isfinite(y)&~ed&~me;sd=1.4826*np.median(np.abs(y[ok]-np.median(y[ok])));ok&=(y<5*sd)&(np.abs(y)<120)
            print(f'\n{rid} sector {s}: {ok.sum()} ten-minute points, scatter {sd:.2f} ppt, brightest pixel {np.hypot(p[0]-rc[0],p[1]-rc[1]):.1f} px from the predicted place, forecast error {1440*np.hypot(eT,eP*(t[0]-T0)/P):.1f} min')
            z0=(ap/S.rmed(t,ap,~me,1.0)-1)*1e3   # no foreknowledge of the second pair, for the null
            def amp(T,w,z): x=((t-T+P/2)%P)-P/2;k=ok&(np.abs(x)<1.5*w);m=trap(x[k],w,g,1.);return np.nan if k.sum()<5 or (np.abs(x[k])<w/3).sum()<2 else np.polyfit(-m,-z[k],1)[0]
            for nm,T,(dep,w) in(('primary',T0,a),('second',T0+P*ph,b)):
                nul=np.array([amp(T0+u*P,w,z0) for u in rng.random(400) if min(abs((u+.5)%1-.5),abs((u-ph+.5)%1-.5))*P>1.2*w]);nul=nul[np.isfinite(nul)];v=amp(T,w,z0)
                print(f'  {nm}: at the predicted time {v:.2f} ppt (light curves {dep:.2f}); random phases {np.median(nul):+.2f}, 95% range {np.percentile(nul,2.5):+.2f} to {np.percentile(nul,97.5):+.2f}, largest {nul.max() if len(nul) else np.nan:.2f}, n {len(nul)}')
                x=((t-T+P/2)%P)-P/2;N=np.round((t-T)/P).astype(int);groups=[(n,ok&(N==n)&(np.abs(x)<1.3*w+.05)) for n in np.unique(N)] if P>3 else [('all',ok&(np.abs(x)<1.5*w))]
                for n,k in groups:
                    if (np.abs(x[k])<w/2).sum()<4 or k.sum()<.6*2*(1.3*w+.05)*144*(P>3): continue
                    q=least_squares(lambda p:(p[1]+trap(x[k]-p[0],w,g,p[2])+p[3]*x[k]-y[k])/sd,[0,0,dep,0],loss='soft_l1');C=np.linalg.pinv(q.jac.T@q.jac)
                    print(f'    cycle {n}: {1440*q.x[0]:+.1f} +- {1440*C[0,0]**.5:.1f} min, depth {q.x[2]:.1f} +- {C[2,2]**.5:.1f} ppt');R.append(dict(row_id=rid,sector=s,eclipse=nm,cycle=n,oc_min=1440*q.x[0],err_min=1440*C[0,0]**.5,depth_ppt=q.x[2],err_ppt=C[2,2]**.5,blind_ppt=v,null_max=nul.max() if len(nul) else np.nan))
            F=f.reshape(289,-1);use=~me&~ed;i=ok&(np.abs(x1*P)<.3*a[1]);o=ok&~inn;Z=F-PL.med(F,t,use&~inn);d2=(Z[:,o].mean(1)-Z[:,i].mean(1)).reshape(17,17);c2=PL.gauss(d2,rc)
            ph1=((t-own[0+1])/own[0]+.5)%1-.5;i1=~ed&(np.abs(ph1*own[0])<.25*own[2]/24);line=f'  difference image: second pair at pixel ({c2[0]:.2f}, {c2[1]:.2f})'
            if i1.sum()>1: d1=(Z[:,o].mean(1)-Z[:,i1].mean(1)).reshape(17,17);c1=PL.gauss(d1,rc,3.);line+=f", the row's own eclipse at ({c1[0]:.2f}, {c1[1]:.2f}): {np.hypot(c1[0]-c2[0],c1[1]-c2[1]):.2f} px apart"
            print(line)
    pd.DataFrame(R).round(3).to_csv(os.path.join(H,'heldout.csv'),index=False)
if __name__=='__main__': main()
