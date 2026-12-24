"""Eclipsing binaries the reviews set aside for want of a repeat, or that QLP's gaps hid, put on the clocks ASAS-SN and ZTF give them (Wallner's list, novelty/public-ledger/claims.csv).
For each star every full-frame cube of sectors 1-111 is cut out at the target (11 x 11 px, 3 x 3 aperture, cube WCS, times at the star). At each eclipse phase named below (0 = the ground minimum) an event is timed with a
trapezoid when frames cover it, and the light that goes missing is placed: centroid of the out-of-eclipse minus in-eclipse image inside 2.5 px of the star, less the star's own pixel from the WCS.
Gaia's phase of the second conjunction comes from its e and omega, 2,000 draws of their errors.
Run from the repository root (network, about 2 min; numpy, pandas, scipy, astropy, tess-point 0.9.5.post1):  python3 reviews/duet-findings/yield/ground_settles.py
Writes ground-settles-events.csv, ground-settles.csv and ground-settles-output.txt."""
import os,sys,glob,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','');a=sys.argv;sys.argv=a[:1]
sys.path[:0]=[os.path.join(D,x) for x in('timing','ffi-pixels','novelty','../2026-12-19-dr4-fold-review/scripts')]
import ffi_wcs as FW,pix as X,eclib as E,tess_cube as TC
from tess_stars2px import tess_stars2px_function_entry as tp
# tic: (Gaia DR3, second-eclipse phase or None, e, omega, their errors, which conjunction the ground minimum is, status in the reviews)
S={287035536:('1241798366670426112',.647,.4979,264.15,.0451,6.15,'B','plausible: two unlike events, no period'),
   144157102:('6147285123378224512',.460,.2958,106.44,.0508,7.09,'A','plausible: integer cycles open'),
   398556213:('2707813980608692992',.613,.2026,16.21,.0695,15.8,'A','plausible: integer cycles open'),
   95836684:('3989601374727008128',.522,None,None,None,None,'A','plausible: integer cycles open'),
   352725084:('2023283918354633344',None,.6531,9.63,.0130,2.05,'A','plausible: single event'),
   186165363:('4259915041416135680',.661,.3217,339.86,.0373,6.75,'A','plausible: single event'),
   193016110:('618781096590989824',.646,.3230,47.37,.0523,3.81,'A','not found: QLP gap at the primary'),
   461392495:('4457629149293023488',.183,.5080,177.83,.0550,4.73,'A','not reviewed: single-sector dip'),
   8853239:('697853918412786176',.475,.1613,94.51,.0279,21.68,'A','plausible: single event')}
def conj(e,w,k):
    nu=(np.pi/2 if k=='A' else -np.pi/2)-np.radians(w);x=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2));return (x-e*np.sin(x))/2/np.pi
def cube(s,ra,dec):
    cam,ccd,col,row=FW.locate(s,ra,dec)[0];L=X.layout(s,cam,ccd);c0,r0=int(round(col))-X.H,int(round(row))-X.H;cb=X.cutout(L,r0,c0).astype(float);T=TC.times(L['url'],TC.layout(L['url']));t=(T['TSTART']+T['TSTOP'])/2
    q=T.get('DQUALITY',np.zeros(len(t)));w=FW.cube_meta(s,cam,ccd)['wcs'];t=t+(E.bary_delay(t,ra,dec)-E.bary_delay(t,w['CRVAL1'],w['CRVAL2']));ok=(q==0)&np.isfinite(cb).all(axis=(0,1))&np.isfinite(t);cb=cb[:,:,ok];t=t[ok]
    m=np.median(cb,axis=2);cb=cb-np.median(cb[m<=np.percentile(m,33)],axis=0);sx,sy=col-c0,row-r0;ax,ay=int(round(sx)),int(round(sy));y=cb[ay-1:ay+2,ax-1:ax+2].sum(axis=(0,1));return t,y/np.median(y),cb,sx,sy
trap=lambda t,p:1+p[4]+p[5]*(t-p[0])-p[1]*np.clip((p[2]/2-np.abs(t-p[0]))/(p[3]*p[2]/2),0,1)
def main():
    w=pd.read_csv(os.path.join(D,'novelty/public-ledger/claims.csv'),dtype=str).drop_duplicates('id').set_index('id');pos=pd.read_csv(os.path.join(H,'ground-settles-positions.csv')).set_index('tic')
    t=list(S);z=tp(t,pos.ra[t].values,pos.dec[t].values);J=[(int(i),int(s)) for i,s in zip(z[0],z[3]) if 0<s<=111];out=[]
    def f(j):
        try: return j,cube(j[1],pos.ra[j[0]],pos.dec[j[0]])
        except Exception as e: return j,None
    with ThreadPoolExecutor(14) as p:
        for (i,s),Z in p.map(f,J):
            if Z is None: continue
            t,y,cb,sx,sy=Z;r=w.loc[S[i][0]];P,T0=float(r.period_d),float(r.epoch_btjd);yy,xx=np.mgrid[0:cb.shape[0],0:cb.shape[1]];near=(xx-sx)**2+(yy-sy)**2<=2.5**2
            for kind,ph in(('primary',0),('secondary',S[i][1])):
                if ph is None: continue
                for n in range(int(np.ceil((t[0]-T0)/P-ph)),int((t[-1]-T0)/P-ph)+1):
                    c=T0+(n+ph)*P;m=abs(t-c)<1.1
                    if m.sum()<30: continue
                    tt,v=t[m],y[m]/np.median(y[m]);b=None
                    for q in np.arange(c-.5,c+.51,.04):
                        k=abs(tt-q)<.09;l=(tt<q-.2)&(tt>q-.6);h=(tt>q+.2)&(tt<q+.6)
                        if min(k.sum(),l.sum(),h.sum())<4: continue
                        d=(np.median(v[l])+np.median(v[h]))/2-np.median(v[k]);b=(d,q) if b is None or d>b[0] else b
                    if b is None: continue
                    u=least_squares(lambda p:trap(tt,p)-v,[b[1],max(b[0],1e-3),.3,.4,0,0],bounds=([b[1]-.3,0,.06,.03,-.2,-.2],[b[1]+.3,1,1.2,1,.2,.2]),loss='soft_l1',f_scale=.002,x_scale=[.05,.01,.1,.2,.01,.01]);p0=u.x;sd=1.48*np.median(abs(trap(tt,p0)-v));e=np.sqrt(np.linalg.pinv(u.jac.T@u.jac)[0,0])*sd*1440
                    I=abs(t-p0[0])<.35*p0[2];O=(abs(t-p0[0])>.6*p0[2])&(abs(t-p0[0])<.6*p0[2]+.5);sn=p0[1]/sd*np.sqrt(I.sum())
                    if sn<12 or I.sum()<4: continue
                    G=np.where(near,cb[:,:,O].mean(2)-cb[:,:,I].mean(2),0);G=np.where(G>0,G,0);cx,cy=(G*xx).sum()/G.sum()-sx,(G*yy).sum()/G.sum()-sy
                    out.append((i,s,kind,n,p0[0],e,p0[1]*1e3,p0[2]*24,sn,(p0[0]-T0)/P-n,(p0[0]-c)*24,cx,cy,np.hypot(cx,cy)*21))
    o=pd.DataFrame(out,columns='tic sector kind cycle btjd err_min depth_ppt T14_h sn phase off_h dcol_px drow_px offset_arcsec'.split());o.to_csv(os.path.join(H,'ground-settles-events.csv'),index=False,float_format='%.7g');L=[];rng=np.random.default_rng(1);tab=[]
    for i,s in S.items():
        g=o[o.tic==i];r=w.loc[s[0]];p=g[g.kind=='primary'];q=g[g.kind=='secondary'];P,T0,eT=float(r.period_d),float(r.epoch_btjd),float(r.epoch_err_d);x=y=np.nan
        if s[2] is not None: e=np.clip(rng.normal(s[2],s[4],2000),0,.95);om=rng.normal(s[3],s[5],2000);k,l=('A','B') if s[6]=='A' else ('B','A');v=(conj(e,om,l)-conj(e,om,k))%1;x,y=np.median(v),(np.percentile(v,84)-np.percentile(v,16))/2
        n=np.r_[0,p.cycle];t=np.r_[T0,p.btjd];W=1/np.r_[eT,np.hypot(p.err_min,2)/1440];Pf=ePf=np.nan
        if len(p): co,cv=np.polyfit(n,t,1,w=W,cov='unscaled');Pf,ePf=co[0],cv[0,0]**.5
        f=lambda d:f'{len(d)} ({", ".join(map(str,sorted(set(d.sector))))}): {d.depth_ppt.median():.1f} ppt, {d.T14_h.median():.1f} h, placed {d.offset_arcsec.median():.0f} arcsec from the star' if len(d) else 'none'
        tab.append((i,s[0],s[7],P,float(r.period_err_d),Pf,ePf,len(p),p.depth_ppt.median(),p.T14_h.median(),len(q),q.phase.median(),q.depth_ppt.median(),x,y,g.offset_arcsec.median()))
        L.append(f'TIC {i} [{s[7]}] ground P {P:.5f} +- {float(r.period_err_d):.5f}; with TESS primaries {Pf:.5f} +- {ePf:.5f}\n   primaries {f(p)}\n   secondaries {f(q)}; phase {q.phase.median():.4f}, Gaia {x:.3f} +- {y:.3f}; primaries off the ground clock by '+' '.join(f'{v:+.2f}' for v in p.off_h)+' h')
    pd.DataFrame(tab,columns='tic gaia_dr3 status_in_reviews P_ground P_ground_err P P_err n_primary depth_ppt T14_h n_secondary sec_phase sec_depth_ppt gaia_phase gaia_phase_err offset_arcsec'.split()).to_csv(os.path.join(H,'ground-settles.csv'),index=False,float_format='%.8g')
    print('\n'.join(L));open(os.path.join(H,'ground-settles-output.txt'),'w').write('\n'.join(L)+'\n')
main()
