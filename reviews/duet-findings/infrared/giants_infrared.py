"""Do other near-full giants carry a wide body in front of them, as R4022's does?  NEOWISE's light of a giant of masses/giants/ against a Roche giant (mass ratio, filling, inclination and gravity darkening free) crossed at phase 0.5 by
(a) an opaque star no wider than an ordinary companion (radius up to 0.08 of the orbit, or SMAX=), (b) an opaque body of any size, or (c) a body of free size and opacity; at phase 0 a share of the light is hidden.  W1 and W2 share the geometry.  Errors from 24 resamplings of the visits.
Run from the repository root after neowise.py:  python3 reviews/duet-findings/infrared/giants_infrared.py R3904 R3866 ...  (needs lightcurve.py's sample; > giants-infrared-output.txt)"""
import sys,os,numpy as np,pandas as pd;D=os.path.dirname(os.path.abspath(__file__));H=os.path.join(D,'..','masses','giants');sys.path.insert(0,H);AR=sys.argv[1:];sys.argv=sys.argv[:1]
import lightcurve as L;from scipy.optimize import least_squares;from multiprocessing import Pool
SMAX=float(os.environ.get('SMAX',.08));R=L.R;LD=(.20,.10);PH=np.linspace(0,1,73);S=L.s.reset_index().set_index('row_id')
def curves(q,fill,inc,y,ro,r2):
    """The giant's light over an orbit, the share that a disc of radius ro covers when in front, and the share in sight of a disc of radius r2 behind it."""
    r_=R.surface(q,fill*R.lobe(q));x,yy,z=r_*R.L,r_*R.M_,r_*R.N;d3=((1-x)**2+yy**2+z**2)**1.5
    gx=-x/r_**3+q*((1-x)/d3-1)+(1+q)*x;gy=-yy/r_**3-q*yy/d3+(1+q)*yy;gz=-z/r_**3-q*z/d3;g=np.sqrt(gx*gx+gy*gy+gz*gz);nx,ny,nz=-gx/g,-gy/g,-gz/g;dA=r_*r_/np.clip(nx*R.L+ny*R.M_+nz*R.N,.05,1);W=(g/g.mean())**y;s_,c_=np.sin(np.radians(inc)),np.cos(np.radians(inc));F=[];C=[]
    for f in PH:
        a=2*np.pi*(f+.5);ca,sa=np.cos(a),np.sin(a);w=np.clip(nx*s_*ca+ny*s_*sa+nz*c_,0,1);w=dA*W*w*(1-LD[0]*(1-w)-LD[1]*(1-w)**2);t=w.sum();F.append(t)
        C.append((w*np.clip((ro-np.hypot(-x*sa+yy*ca+sa,-x*c_*ca-yy*c_*sa+z*s_+c_*ca))/.012+.5,0,1)).sum()/t if .25<f<.75 else 0.)
    F=np.array(F);d=np.hypot(np.sin(2*np.pi*PH),c_*np.cos(2*np.pi*PH));R1=fill*R.lobe(q);v=np.where((PH<.25)|(PH>.75),np.clip((d-R1+r2)/(2*r2),0,1),1.);return F/np.interp(.25,PH,F),np.array(C),v
def res(p,G,mode,full=False):
    mode=max(mode,0)
    q,fill,inc,y,ro=p[:5];op=1. if mode==0 else p[7];F,C,v=curves(q,fill,inc,y,ro,ro if mode==0 else .05);O=[];M=[]
    for (ph,m,s),l2 in zip(G,p[5:7]): k=-2.5*np.log10(np.maximum((1-l2)*np.interp(ph,PH,F*(1-op*C))+l2*np.interp(ph,PH,v),1e-3));d=(m-k);d-=np.median(d);O.append(np.clip(d/s,-4,4));M.append(d)
    return M if full else np.r_[np.concatenate(O),(y-.3)/.15]
def fit(a):
    G,mode,p0=a;m1=max(mode,0);lo=[.3,.5,55,0,.015,0,0]+[.02]*m1;hi=[8,.995,90,1,SMAX if mode<0 else .45,.6,.6]+[1.]*m1;p0=np.clip(np.array(p0,float)[:len(lo)],np.array(lo)+1e-3,np.array(hi)-1e-3);z=least_squares(res,p0,args=(G,mode),bounds=(lo,hi),x_scale=[.5,.05,4,.1,.04,.03,.03]+[.1]*m1,diff_step=.01,max_nfev=18);return 2*z.cost,z.x
if __name__=='__main__':
    E=pd.read_csv(D+'/epochs.csv.gz')
    with Pool(4) as pool:
        for r in AR:
            t=S.loc[r];e=E[E.row_id==r].copy();e['vis']=(e.btjd.diff()>60).cumsum();vis=e.vis.unique()
            def data(V):
                g=pd.concat([e[e.vis==v] for v in V]);o=[]
                for k in('w1','w2'): h=g[g[k+'mpro'].notna()];o.append((((h.btjd-t['T0'])/t.P%1).values,h[k+'mpro'].values,np.hypot(h[k+'sigmpro'].values,.012)))
                return o
            G=data(vis);ST=[(q,f,i,.3,ro,.05,.05,op) for q,f,i in((1.,.95,75),(3.,.85,88),(1.2,.9,86)) for ro,op in((.07,.9),(.28,.2))]
            J=[(G,m,s) for m in(-1,0,1) for s in ST];Z=pool.map(fit,J,chunksize=1);A={m:min((z for z,j in zip(Z,J) if j[1]==m),key=lambda z:z[0]) for m in(-1,0,1)};n=sum(len(g[0]) for g in G);rng=np.random.default_rng(0)
            B=np.array([z[1] for z in pool.map(fit,[(data(rng.choice(vis,len(vis))),0,A[0][1]) for _ in range(16)])]);d=B.std(0);f=lambda x:f'q {x[0]:.2f}, fill {x[1]:.2f}, i {x[2]:.0f}, radius {x[4]:.3f}'+(f', opacity {x[7]:.2f}' if len(x)>7 else '')+f', hidden light W1 {x[5]:.3f}, W2 {x[6]:.3f}'
            print(f'{r} (P {t.P:.2f} d): {n} points on {len(vis)} visits\n   an ordinary star crossing (radius up to {SMAX}): chi2 {A[-1][0]:.0f}  {f(A[-1][1])}\n   an opaque body of any size: chi2 {A[0][0]:.0f}  {f(A[0][1])}; errors: radius {d[4]:.3f}, hidden light {d[5]:.3f}, {d[6]:.3f}\n   a half-clear body: chi2 {A[1][0]:.0f}  {f(A[1][1])}',flush=True)
