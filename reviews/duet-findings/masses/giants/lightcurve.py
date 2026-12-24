"""Full light curves of the strongly tidal eclipsing giants: a Roche-lobe-shaped, corotating giant (roche_tide.py) and a round companion, with both eclipses, gravity and limb darkening and the companion's heating of the giant, fitted to every QLP sector at once.
Each sector has its own quadratic and its own dilution (1 +- 0.05).  Free: q = M2/M1, the giant's fill of its lobe, i, R2/a, the companion's share of the light, the gravity-darkening exponent (0.33 +- 0.08), the heating, a clock shift.  Gaia's K1 then turns q and i into both masses, with no radius, distance or temperature put in ('light'); the second fit adds the giant's radius as weigh.py has it ('radius').
Errors leave out one sector at a time.  Run from the repository root:  python3 reviews/duet-findings/masses/giants/lightcurve.py [TIC ...]  > reviews/duet-findings/masses/giants/lightcurve-output.txt   (writes lightcurve.json; starts from weighed.csv; about 8 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,pickle,numpy as np,pandas as pd
from multiprocessing import Pool
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import roche_tide as R
PH=np.r_[np.linspace(0,.1,41),np.linspace(.115,.385,19),np.linspace(.4,.5,41)]
s=pd.read_csv(os.path.join(H,'sample.csv')).drop_duplicates('tic').set_index('tic')
s['f']=1.0361e-7*s.K1**3*s.P*(1-s.e**2)**1.5;w_=pd.read_csv(os.path.join(H,'weighed.csv')).set_index('tic');s['RG']=w_.RG;s['Rv']=w_.Rv
a_,b_=np.meshgrid((np.arange(8)+.5)/8,(np.arange(16)+.5)/16*2*np.pi,indexing='ij');DR,DX,DY=a_.ravel(),(a_*np.cos(b_)).ravel(),(a_*np.sin(b_)).ravel()
mu2=np.sqrt(1-DR**2);DW=DR*(1-.25*(1-mu2)-.2*(1-mu2)**2);DW/=DW.sum()
def model(q,fill,inc,r2,l2,y,heat,u1=.45,u2=.15):
    """Total light at PH (0: the companion behind the giant), one at quadrature."""
    r=R.surface(q,fill*R.lobe(q))
    if r is None: return None
    x,yy,z=r*R.L,r*R.M_,r*R.N;e2=(1-x)**2+yy**2+z**2;d3=e2**1.5
    gx=-x/r**3+q*((1-x)/d3-1)+(1+q)*x;gy=-yy/r**3-q*yy/d3+(1+q)*yy;gz=-z/r**3-q*z/d3;g=np.sqrt(gx*gx+gy*gy+gz*gz);nx,ny,nz=-gx/g,-gy/g,-gz/g
    dA=r*r/np.clip(nx*R.L+ny*R.M_+nz*R.N,.05,1);I=(g/g.mean())**y+heat*np.clip((nx*(1-x)-ny*yy-nz*z)/np.sqrt(e2),0,1)/e2
    s_,c_=np.sin(np.radians(inc)),np.cos(np.radians(inc));F1=np.zeros(len(PH));F2=np.ones(len(PH))
    for k,p in enumerate(PH):
        a=2*np.pi*(p+.5);ca,sa=np.cos(a),np.sin(a)        # line of sight in the corotating frame: companion toward us at p = 0.5
        mu=nx*s_*ca+ny*s_*sa+nz*c_;w=np.clip(mu,0,1);w=dA*I*w*(1-u1*(1-w)-u2*(1-w)**2)
        X=-x*sa+yy*ca;Y=-x*c_*ca-yy*c_*sa+z*s_;cx,cy=-sa,-c_*ca
        if p>.38 and np.hypot(cx,cy)<fill+r2: w=w*np.clip((np.hypot(X-cx,Y-cy)-r2)/(.012)+.5,0,1)
        F1[k]=w.sum()
        if p<.12:
            pa=np.arctan2(Y,X).ravel();rr=np.hypot(X,Y).ravel();b=np.floor((pa+np.pi)/(2*np.pi)*48).astype(int)%48;m=np.zeros(48);np.maximum.at(m,b,rr)
            Px,Py=cx+r2*DX,cy+r2*DY;j=((np.arctan2(Py,Px)+np.pi)/(2*np.pi)*48-.5);j0=np.floor(j).astype(int);t=j-j0;lim=m[j0%48]*(1-t)+m[(j0+1)%48]*t;F2[k]=np.sum(DW*np.clip((np.hypot(Px,Py)-lim)/(.3*r2/3+1e-4)+.5,0,1))
    n=F1[(PH>.2)&(PH<.3)].mean();return F1/n*(1-l2)+l2*F2
NAMES='q fill inc r2 l2 y heat dt'.split();LO=[.15,.4,60,.003,0,.05,0,-.02];HI=[12,.985,90,.2,.7,.7,1.,.02];XS=[.3,.05,3,.01,.03,.05,.05,.002]
def prep(L,r):
    O=[]
    for sec,t,f in sorted(L,key=lambda x:x[0]):
        b=np.floor(t*12).astype(int);b-=b[0];n=np.bincount(b);g=n>1;t,f=np.bincount(b,t)[g]/n[g],np.bincount(b,f)[g]/n[g];k=np.abs(f/np.median(f)-1)<.35;t,f=t[k],f[k];O.append((sec,t,f/np.median(f)))
    return O
WG=pd.read_csv(os.path.join(H,'weighed.csv')).set_index('tic')
def resid(p,O,r,full=False,rad=False):
    M=model(*p[:7]);out=[];X=[]
    if M is None: return np.full(sum(len(o[1]) for o in O)+2*len(O)+1+2*rad,1.)
    for sec,t,f in O:
        ph=np.abs(((t-r['T0'])/r.P-p[7]+.5)%1-.5);m=np.interp(ph,PH,M);x=(t-t.mean())/13;A=np.c_[np.ones_like(x),x,x*x,m];pr=np.zeros((1,4));pr[0,3]=1/.05
        w=1/.006;keep=np.ones(len(f),bool)
        for _ in range(3): c,*_r=np.linalg.lstsq(np.r_[A[keep]*w,pr],np.r_[f[keep]*w,1/.05],rcond=None);e=f-A@c;keep=np.abs(e)<max(.02,4*np.std(e[keep]))
        out.append(np.clip(e*w,-4,4)/np.sqrt(len(f)/60));out.append([(c[3]-1)/.05,0]);X.append((sec,t,ph,f,A@c,c))
    out.append([(p[5]-.33)/.08])
    if rad:
        M1,M2=m12(r.f,p[0],p[2]);R1=p[1]*R.lobe(p[0])*215.03*((M1+M2)*(r.P/365.25)**2)**(1/3);out.append([np.log(R1/r.RG)/(.1 if r.teff_gspphot==r.teff_gspphot else .25) if r.RG==r.RG else 0,np.log(R1/r.Rv)/.15 if r.Rv==r.Rv else 0])
    return X if full else np.concatenate(out)
def m12(f,q,inc): M1=f*(1+q)**2/q**3/np.sin(np.radians(inc))**3;return M1,q*M1
def solve(a):
    t,O,x0,n,rad=a;r=s.loc[t];z=least_squares(resid,np.clip(x0,np.array(LO)+1e-4,np.array(HI)-1e-4),bounds=(LO,HI),x_scale=XS,args=(O,r,False,rad),max_nfev=n,diff_step=3e-3);return list(z.x),2*z.cost
def starts(t):
    w=WG.loc[t];d=float(str(w.depth1).split('–')[0])/1e3
    return [[w.q*k,min(w.fill*c,.97),i if i else w.inc,r2,max(d,.01),.33,.01,0] for k,c,i,r2 in((1,1,0,.025),(1.5,1,86,.05),(.7,1,0,.06),(1.2,.97,78,.03))]
if __name__=='__main__':
    W=[int(x) for x in sys.argv[1:]] or list(WG.index);D={t:[] for t in W};js=os.path.join(H,'lightcurve.json');B={}
    for t,sec,x,f in pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb')):
        if t in D: D[t].append((sec,x,f.astype(float)))
    O={t:prep(D[t],s.loc[t]) for t in W};best={}
    with Pool(4) as p:
        J=[(t,O[t],x,12,False) for t in W for x in starts(t)];Q=p.map(solve,J,chunksize=1)
        for j,q in zip(J,Q): best.setdefault((j[0],0),[]).append(q)
        J=[(t,O[t],v[0],10,True) for t in W for v in sorted(best[t,0],key=lambda v:v[1])[:3]];Q=p.map(solve,J,chunksize=1)
        for j,q in zip(J,Q): best.setdefault((j[0],1),[]).append(q)
        J=[(t,[o for o in O[t] if o[0]!=k[0]],min(best[t,m],key=lambda v:v[1])[0],6,bool(m)) for t in W for m in(0,1) for k in O[t]];Q=p.map(solve,J,chunksize=1)
    for t in W:
        r=s.loc[t];B[str(t)]=dict(row=r.row_id,f=r.f,sectors=len(O[t]));print(r.row_id,t,'P %.3f, %d sectors, f(M) %.3f, companion light first: tabled depth %s'%(r.P,len(O[t]),r.f,r.d1))
        for m,nm in((0,'light'),(1,'radius')):
            b=sorted(best[t,m],key=lambda v:v[1]);x=np.array(b[0][0]);JK=np.array([q[0] for j,q in zip(J,Q) if j[0]==t and j[4]==bool(m)]);n=len(JK)
            def der(x): M1,M2=m12(r.f,x[0],x[2]);a=215.03*((M1+M2)*(r.P/365.25)**2)**(1/3);return np.array([M1,M2,x[1]*R.lobe(x[0])*a,x[3]*a])
            d0=der(x);dj=np.array([der(v) for v in JK]);e=lambda J_:np.sqrt((n-1)/n*((J_-J_.mean(0))**2).sum(0));ex,ed=e(JK),e(np.log(dj));Z=resid(x,O[t],r,True)
            B[str(t)][nm]=dict(x=list(x),err=list(ex),chi2=[v[1] for v in b],xs=[v[0] for v in b],M1=d0[0],M2=d0[1],R1=d0[2],R2=d0[3],lnerr=list(ed))
            print('  %-6s chi2'%nm,' '.join('%.0f'%v[1] for v in b),' q',' '.join('%.2f'%v[0][0] for v in b),'|',' '.join('%s %.3f+-%.3f'%z for z in zip(NAMES,x,ex)));print('         M1 %.2f (+-%.0f%%) M2 %.2f (+-%.0f%%) Msun, R1 %.1f (+-%.0f%%; Gaia %.1f, vbroad %.1f) R2 %.2f (+-%.0f%%) Rsun; rms %s ppt'%(d0[0],1e2*ed[0],d0[1],1e2*ed[1],d0[2],1e2*ed[2],r.RG,r.Rv,d0[3],1e2*ed[3],' '.join('%.1f'%(1e3*np.std(z[3]-z[4])) for z in Z)),flush=True)
    json.dump(B,open(js,'w'))
