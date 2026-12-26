"""gaia_only_periods.py's finds made exact: each eclipse of a row timed with one trapezoid shape per kind, the period from a line through all of them, and, where a star has 2025-26 cubes, the eclipses the new period puts there (never used in finding it) against Gaia's.
Dropped after looking: R4705 (the match is a flare of bad frames at a sector's start).
Run from the repository root:  python3 reviews/duet-findings/host-table/gaia_only_refine.py [rows|single] > reviews/duet-findings/host-table/gaia-only-refined-output.txt   (writes gaia-only-refined.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,re,numpy as np,pandas as pd
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','long-orbits'),os.path.join(H,'..','timing'),os.path.join(H,'..','triples'),os.path.join(H,'..','ffi-pixels'),os.path.join(H,'..','novelty')];import qlp,time_offsets as TO
SET=sys.argv[1] if len(sys.argv)>1 else 'rows';B='reviews/2026-12-25-edge-on-appointments/'
if SET=='rows': h=pd.read_csv(B+'host-stars.csv').set_index('review_id');d=pd.read_csv(os.path.join(H,'gaia-only-periods.csv'));d=d[(d.n_hit>0)&(d.row_id!='R4705')]
else:   # `single`: the uncounted stars whose second dip matches the first in depth, length and shape, looked at one by one
    g=pd.read_csv(os.path.join(H,'single-eclipse-gaia.csv')).set_index('tic');h=pd.concat([pd.read_csv(B+'excluded.csv'),pd.DataFrame([dict(tic=173465028,outcome='plausible',depth_ppt=32.,duration_h=7.,period_days=38.12394,gaia_period_days=38.12394)])]);h=h[h.tic.isin(g.index)&h.outcome.str.startswith('plaus')].set_index('tic',drop=False);h['ra_deg'],h['dec_deg']=g.ra,g.dec;h.index=['T%d'%t for t in h.index];d=pd.read_csv(os.path.join(H,'single-eclipse-periods.csv'));d=pd.concat([d,pd.DataFrame([dict(row_id='T173465028',tic=173465028,gaia=38.12394,gaia_err=.0218,P=38.121,n_hit=1,hits='s16 reference 1760.86 32',depths='reference 3590.67 32')])]);d=d[(d.n_hit>0)&d.row_id.isin(h.index)]   # TIC 173465028 is the December 23 review's (its list gives no epoch); found by pairing dips of like depth and length
def where(x,s,c,T):
    """Offset (pixels) of the light lost in the eclipse at c from the star's own place in sector s's cube, and its size over the noise."""
    import ffi_wcs as W,tess_cube as TC
    try:
        cam,ccd,col,row=W.locate(s,x.ra_deg,x.dec_deg)[0];r0,c0=int(round(row))-6,int(round(col))-6;q=TC.cached_cutout(s,cam,ccd,r0,c0,13,f'go{int(x.tic)}');t=(q['TSTART']+q['TSTOP'])/2;f=q['flux'].astype(float);z=q.get('DQUALITY',q.get('QUALITY'));k=(z==0)&np.isfinite(f).all(axis=(0,1))&(np.abs(t-c)<.55*T+.5);t,f=t[k]-c,f[:,:,k].reshape(169,-1);i=np.abs(t)<.25*T;o=np.abs(t)>.55*T
        if i.sum()<2 or o.sum()<4: return None
        n=2 if (t[o]<0).sum()>2 and (t[o]>0).sum()>2 else 1;V=np.vander(t,n);co=np.linalg.lstsq(V[o],f[:,o].T,rcond=None)[0];R=f-(V@co).T;D=-R[:,i].mean(1).reshape(13,13);D-=np.median(D);e=(R[:,o].std(1)*np.sqrt(1/i.sum()+1/o.sum())).reshape(13,13);y,xx=np.mgrid[:13,:13];rc=(row-r0,col-c0);m=np.hypot(y-rc[0],xx-rc[1])<=3.5;p=np.unravel_index(np.argmax(np.where(m,D,-9e9)),D.shape);k=(np.abs(y-p[0])<=2)&(np.abs(xx-p[1])<=2)
        g=least_squares(lambda v:(v[0]*np.exp(-((y[k]-v[1])**2+(xx[k]-v[2])**2)/2/v[3]**2)+v[4]-D[k])/D[p],[D[p],*p,.9,0],loss='soft_l1',f_scale=.05).x;return float(np.hypot(g[1]-rc[0],g[2]-rc[1])),float(D[p]/e[p])
    except Exception as ex: return None
trap=lambda q,t,c:q[0]*np.clip((q[1]/2-np.abs(t-c))/(q[1]/2*q[2]),0,1)
def cube(x,s):
    import cube_light as CL
    r=CL.one(('x',int(x.tic),x.ra_deg,x.dec_deg,s));return None if r is None else r[1:]
def main(r):
    x=h.loc[r.row_id];out=[];K={}
    for a in r.depths.split(' '*1+'other ')if ' other ' in r.depths else [r.depths]:
        w=a.replace('reference ','').split();K['reference' if a.startswith('reference') else 'other']=(float(w[0]),float(w[1])/1e3)
    E=[(k,c,dp) for k,(c,dp) in K.items()]+[(z.split()[1],float(z.split()[2]),float(z.split()[3])/1e3) for z in r.hits.split('; ')];T0=x.duration_h/24;L=[]
    from tess_stars2px import tess_stars2px_function_entry as X
    secs=[int(v) for v in X(0,x.ra_deg,x.dec_deg)[3]];D={}
    for s in secs:
        if s<99:
            l=qlp.lc(int(x.tic),s)
            if l is not None: t,f=l;b=np.floor(t*96).astype(int);b-=b[0];n=np.bincount(b);g=n>0;t=np.bincount(b,t)[g]/n[g];D[s]=(t-np.ravel(TO.correction_min(s,t,x.ra_deg,x.dec_deg,tic=int(x.tic)))/1440,np.bincount(b,f)[g]/n[g]/np.median(f))
    for k,c,dp in E:
        for s,(t,y) in D.items():
            if t[0]-.1<c<t[-1]+.1:
                m=np.abs(t-c)<max(1.6*T0,.6*T0+.35)
                if m.sum()>12: L.append((k,s,c,dp,t[m],y[m]))
    U=[]
    for k in K:
        S=[l for l in L if l[0]==k]
        if not S: continue
        P0=[S[0][3],T0,.4]+[l[2] for l in S]
        def f(p,full=False):
            R=[]
            for i,l in enumerate(S):
                t,y=l[4],l[5];q=1-trap(p[:3],t,p[3+i]);V=np.vander(t-t.mean(),3 if len(t)>40 else 2);co=np.linalg.lstsq(V*q[:,None],y,rcond=None)[0];z=y-(V@co)*q;sd=1.4826*np.median(np.abs(np.diff(y)))/1.414;R.append(np.clip(z/sd,-8,8))
            return np.concatenate(R)
        q=least_squares(f,P0,x_scale=[.02,.05,.2]+[.03]*len(S),bounds=([.0005,.3*T0,.05]+[l[2]-.35*T0-.1 for l in S],[.8,2.5*T0,1]+[l[2]+.35*T0+.1 for l in S]),loss='soft_l1');C=np.linalg.pinv(q.jac.T@q.jac)*max(1,2*q.cost/max(1,len(q.fun)-len(P0)))
        for i,l in enumerate(S): U.append((k,l[1],q.x[3+i],max(np.sqrt(C[3+i,3+i]),.0007)))
    P=r.P;kk=[k for k in K if any(u[0]==k for u in U)]
    for _ in range(3):
        n=[round((u[2]-K[u[0]][0])/P) for u in U];A=np.array([[a]+[float(u[0]==k) for k in kk] for a,u in zip(n,U)]);w=np.array([1/u[3] for u in U]);z=np.array([u[2] for u in U]);co=np.linalg.lstsq(A*w[:,None],z*w,rcond=None)[0];P=co[0]
    e=np.sqrt(np.linalg.pinv((A*w[:,None]).T@(A*w[:,None]))[0,0]);rs=(z-A@co)*1440;chi=((rs/1440*w)**2).sum();dof=len(U)-A.shape[1];e*=max(1,(chi/dof)**.5) if dof else 1
    print('%s (TIC %d)  P %.5f +- %.5f d   Gaia %.4f +- %.4f (%+.1f sigma)'%(r.row_id,x.tic,P,e,r.gaia,r.gaia_err,(P-r.gaia)/r.gaia_err));[print('    %-9s sector %d  BTJD %.4f +- %.4f  cycle %+d  off the line %+.1f min'%(u[0],u[1],u[2],u[3],a,b)) for u,a,b in zip(U,n,rs)]
    pl=[(u[1],where(x,u[1],u[2],T0)) for u in U] if SET=='single' else []
    if pl: print('    lost light from the star, px (signal to noise): '+', '.join('sector %d %.2f (%.0f)'%(a,*b) if b else 'sector %d none'%a for a,b in pl))
    ts=[]
    for s in [s for s in secs if 98<s<112]:
        l=cube(x,s)
        if l is None: continue
        t,y=l
        for i,k in enumerate(kk):
            for nm,pp in(('new',P),('Gaia',r.gaia)):
                c0=co[1+i] if nm=='new' else K[k][0]
                for m in range(int(np.ceil((t[0]-c0)/pp)),int(np.floor((t[-1]-c0)/pp))+1):
                    c=c0+m*pp;g=(np.abs(t-c)<.25*T0);o=(np.abs(t-c)>.6*T0)&(np.abs(t-c)<.6*T0+.4)
                    if g.sum()>2 and o.sum()>6 and (t[o]<c).any() and (t[o]>c).any(): v=np.polyval(np.polyfit(t[o]-c,y[o],1),0)-y[g].mean();sd=np.std(y[o]-np.polyval(np.polyfit(t[o]-c,y[o],1),t[o]-c));ts.append((nm,k,s,c,v,sd/g.sum()**.5))
    for a in ts: print('    held out: %s period, %s eclipse, sector %d at BTJD %.3f: %.1f +- %.1f ppt (timed eclipse %.0f)'%(a[0],a[1],a[2],a[3],1e3*a[4],1e3*a[5],1e3*K[a[1]][1]))
    return dict(row_id=r.row_id,tic=int(x.tic),period_d=round(P,6),period_err_d=round(e,6),gaia_period_d=r.gaia,gaia_err_d=r.gaia_err,reference_eclipses=sum(u[0]=='reference' for u in U),other_eclipses=sum(u[0]=='other' for u in U),eclipses=' '.join('%s:%.4f'%(u[0][:3],u[2]) for u in U),on_star=sum(1 for a,b in pl if b and b[0]<.6 and b[1]>5),held_out='; '.join('%.2f:%.0f+-%.0f'%(a[3],1e3*a[4],1e3*a[5]) for a in ts if a[0]=='new'))
if __name__=='__main__': 
    k,n=map(int,(sys.argv[2] if len(sys.argv)>2 else '0/1').split('/'));pd.DataFrame([main(r) for r in d.iloc[k::n].itertuples()]).to_csv(os.path.join(H,('gaia-only-refined' if SET=='rows' else 'single-eclipse-refined')+('.csv' if n==1 else f'-{k}.csv')),index=False)
