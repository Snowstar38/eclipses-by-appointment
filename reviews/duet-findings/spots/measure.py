"""How the light leans during every whole eclipse, and which way the starspot wave was running at the time.
A spot near one edge of a star makes that side dim, so the half of the eclipse that covers it is shallower; and the same spot makes the whole star's light rise or fall as it is carried round.  Whether the shallow half comes
first or last for a falling star tells which way the star turns under its companion (spin.py).
Each eclipse is fitted by itself, in a window reaching up to a whole eclipse length into the light on either side: a cubic for the star's own changes, and the row's symmetric template (timing/light-travel, timing/orbits-turning),
its derivative (a shift) and the template times u, u running from -1 at the start to +1 at the end (the lean).  The slope of the star's light comes from a wider window that leaves the eclipses out (wave).  Control: the same template pressed into the light half way between the primary and the second eclipse, where there is nothing
to lean, and fitted the same way.
Writes ~/.cache/duet-spots/events.csv.gz (5 MB, not kept here).  Run from the repository root:  python3 reviews/duet-findings/spots/measure.py [n]   (every n-th row; after both download.py scripts; about 1.5 min on 4 cores)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../masses/lopsided',H+'../timing/light-travel']
from tilt import *
from rows import table
H=os.path.dirname(os.path.abspath(__file__))+'/'
def one(x,y,W,tau,c,ex,inj=0):
    """x days from the expected middle, y light over its median; returns D, shift, lean (each over D), their covariance, slope and level of the star's own light at the middle"""
    if inj: y=y*(1-inj*shape(x,W,tau,c,ex))
    dt=0.;h=W/200;hw=np.abs(x).max();b=np.c_[np.ones(len(x)),x/hw,(x/hw)**2,(x/hw)**3];B=np.ones(len(x));k=np.ones(len(x),bool);co=None
    for it in range(7):
        S=lambda z:shape(z,W,tau,c,ex);T=S(x-dt);A=np.c_[b,-B*T,B*(S(x-dt+h)-S(x-dt-h))/(2*h),-B*T*(x-dt)*2/W]
        co=np.linalg.lstsq(A[k],y[k],rcond=None)[0];r=y-A@co
        if co[4]<=0: return None
        st=np.clip(co[5]/co[4],-.1*W,.1*W);dt+=st;B=b@co[:4]
        if abs(dt)>.3*W: return None
        if it==3: s=1.4826*np.median(np.abs(r[k]));k=np.abs(r)<5*max(s,1e-9)
        if it>4 and abs(st)<1e-6: break
    n=k.sum()-7
    if n<6: return None
    s2=(r[k]**2).sum()/n;rr=r[k];rho=np.corrcoef(rr[1:],rr[:-1])[0,1];f=(1+max(rho,0))/(1-min(max(rho,0),.8));C=np.linalg.inv(A[k].T@A[k])*s2*f;D=co[4]
    m=b[:1]*0;z=dt/hw;lev=co[0]+co[1]*z+co[2]*z*z+co[3]*z**3;sl=(co[1]+2*co[2]*z+3*co[3]*z*z)/hw/lev
    return D,dt*1440,co[6]/D,np.sqrt(C[5,5])/D*1440,np.sqrt(C[6,6])/D,C[5,6]/np.sqrt(C[5,5]*C[6,6]),sl,np.sqrt(C[1,1])/hw,lev,C[1,6]/np.sqrt(C[1,1]*C[6,6])
def cut(L,P,T0,ph,W,phs):
    pad=np.clip(1.*W,.08,.5)
    for s,t,f,ex in L:
        for n in range(int(np.floor((t[0]-T0)/P-ph)),int(np.ceil((t[-1]-T0)/P-ph))+1):
            c=T0+(n+ph)*P;hw=W/2+pad
            for q,wq in phs:                                                      # keep off the other eclipse
                g=abs((ph-q+.5)%1-.5)*P
                if g>1e-6: hw=min(hw,g-.55*wq)
            if hw<W*.5+max(.2*W,2.5*ex): continue
            a,b=np.searchsorted(t,(c-hw,c+hw));x=t[a:b]-c
            if len(x)<.85*2*hw/ex or len(x)<16 or np.diff(x).max()>2.5*ex: continue
            yield s,n,x,f[a:b],ex,c
def wide(L,t0,P,T0,phs):
    """slope of the star's own light at t0 from a cubic through a fifth of a lap (at most 1.5 d) on each side, the eclipses left out: per day, over the level"""
    h=min(.22*P,1.5)
    for s,t,f,ex in L:
        if t[0]<=t0<=t[-1]:
            a,b=np.searchsorted(t,(t0-h,t0+h));x=t[a:b]-t0;y=f[a:b];k=np.ones(len(x),bool)
            for q,wq in phs: k&=np.abs(((t[a:b]-T0)/P-q+.5)%1-.5)*P>.56*wq
            x=x[k];y=y[k];lo,hi=(x<0).sum(),(x>0).sum()
            if min(lo,hi)<8 or min(lo,hi)*ex<.25*h: return np.nan,np.nan
            A=np.vander(x/h,4,increasing=True);k=np.ones(len(x),bool)
            for _ in range(3): c=np.linalg.lstsq(A[k],y[k],rcond=None)[0];r=y-A@c;k=np.abs(r)<4*1.4826*np.median(np.abs(r[k]))+1e-12
            rr=r[k];rho=np.clip(np.corrcoef(rr[1:],rr[:-1])[0,1],0,.9);return c[1]/h/c[0],np.sqrt(np.linalg.inv(A[k].T@A[k])[1,1]*rr.var()*(1+rho)/(1-rho))/h/c[0]
    return np.nan,np.nan
def job(r):
    L=load(int(r.tic));O=[]
    if not L: return O
    W,tau,c=r.W,r.tau,r.c;sec=r.phase==r.phase;W2=r.W2 if r.W2==r.W2 else W;t2=r.tau2 if r.tau2==r.tau2 else tau;c2=r.c2 if r.c2==r.c2 else c
    phs=[(0.,W),(r.phase if sec else .5,W2)];J=[(0,0.,W,tau,c,0)]
    if sec: J.append((1,r.phase,W2,t2,c2,0))
    for q in (.5*phs[1][0],): J.append((2,q,W,tau,c,r.d_pri))
    for kd,ph,w,ta,cc,inj in J:
        for s,n,x,y,ex,t0 in cut(L,r.P,r['T0'],ph,w,phs):
            med=np.median(y)
            try: z=one(x,y/med,w,ta,cc,ex,inj)
            except Exception: continue
            if z and z[0]>0 and z[3]<40: O.append((r.row_id,kd,s,n,round(ex*1440,1),t0)+z[:8]+(z[8]*med,z[9])+wide(L,t0,r.P,r['T0'],phs))
    return O
if __name__=='__main__':
    o=table();print(len(o))
    if len(sys.argv)>1: o=o.iloc[::int(sys.argv[1])]
    with Pool(4) as p: R=[x for v in p.imap_unordered(job,[r for _,r in o.iterrows()],chunksize=8) for x in v]
    d=pd.DataFrame(R,columns='row_id kind sector n cad t D shift lean shift_e lean_e rho slope slope_e level rho_sl wave wave_e'.split()).sort_values(['row_id','kind','n'])
    for a,q in dict(D=5,shift=3,lean=4,shift_e=3,lean_e=4,rho=3,slope=6,slope_e=6,level=5,rho_sl=3,t=4,wave=6,wave_e=6).items(): d[a]=d[a].round(q)
    os.makedirs(os.path.expanduser('~/.cache/duet-spots'),exist_ok=True);d.to_csv(os.path.expanduser('~/.cache/duet-spots/events.csv.gz'),index=False,lineterminator='\n',compression=dict(method='gzip',mtime=1));print(len(d),d.kind.value_counts().to_dict(),d.row_id.nunique())
