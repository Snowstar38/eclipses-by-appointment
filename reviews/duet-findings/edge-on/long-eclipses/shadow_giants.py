"""Do the giants' partners cast a shadow?  Every giant is asked on Gaia's dates twice: in its own light, and with the eclipses put in that an ordinary star of the partner's weight would make (tilt drawn among those that eclipse, giant's weight 1-2.5 Msun, dates moved by Gaia's errors).
MINE=the cache WIN=8,12,16,24,36,54,80,120 python3 shadow_giants.py lc|lc1 out.csv SEED      one row for each star, side and passage; 'z' its own light, 'zi' with the eclipse put in ('di' the depth put in, ppt)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,numpy as np,pandas as pd,longfit as L
from multiprocessing import Pool
q=pd.read_csv(L.C+'rows.csv').drop_duplicates('row_id').set_index('row_id')
MTm,MTv=[.1,.2,.3,.5,.7,.85,1.,1.2,1.5,2,3],[13,11,9.9,8.1,6.4,5.2,4.2,3.5,2.6,1.3,0]
def conj(e,w,k): nu=(np.pi/2 if k=='A' else 1.5*np.pi)-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return ((E-e*np.sin(E))/2/np.pi)%1
def m2(f,M1):
    m=1.
    for _ in range(60): m=min(max((f*(M1+m)**2)**(1/3),.02),20)
    return m
SEED=0;TURN=.010
def draw(r,a):
    """one made-up orbit that eclipses: weight of the star (chance that a random tilt eclipses), and for each side depth, length, date offset"""
    g=np.random.default_rng([SEED,int(r[1:])%2**31]);M1=np.exp(g.uniform(0,np.log(2.5)));e=float(np.clip(a.eccentricity,0,.95));w=np.radians(a.arg_periastron);R1=a.R1*(1+.06*g.normal())
    f=1.0361e-7*a.k1**3*a.period*(1-e*e)**1.5;M2=m2(f,M1);R2=M2**.9 if M2<1 else M2**.75;A=4.208*a.period**(2/3)*(M1+M2)**(1/3);O={}
    rr={'A':A*(1-e*e)/(1+e*np.sin(w)),'B':A*(1-e*e)/(1-e*np.sin(w))};cm=R1/min(rr.values());ci=g.uniform(0,cm)
    MT1=a.m_g-(.35+.495*np.clip(a.bp_rp-.7,0,2));l2=10**(-.4*(np.interp(M2,MTm,MTv)-MT1));n0=g.normal()*TURN*a.period;nP=g.normal()
    for k in'AB':
        b=ci*rr[k]/R1;vis=b<1
        v=2*np.pi*A/a.period/24*A/rr[k]*np.sqrt(1-e*e)     # Rsun/h across the line of sight
        h=2*R1*np.sqrt(max(1-b*b,0))/v;mu=np.sqrt(max(1-b*b,0));O[k]=(vis,((R2/R1)**2*(1-.55*(1-mu))/(1-.55/3) if k=='A' else l2)/(1+l2),h,n0,nP)
    return cm,M2,O
def one(fn):
    S=L.sets(fn);t=S[0][1]['t'];Cv={};mine=[]
    for m,Z in S:
        c=L.curves(Z)
        if m: mine=list(c)
        Cv.update({(k if m else 'c'+k):v for k,v in c.items()})
    P,_,ok=L.drifts(t,Cv);B=L.basis(t,P,ok);T,Q,w,c,cov,v,XX=B;O=[];f=os.path.basename(fn)[:-4]
    for r in mine:
        a=q.loc[r];J=[]
        for k in'AB':
            T0=a.t_periastron+936.875+conj(a.eccentricity,np.radians(a.arg_periastron),k)*a.period
            for n in range(int(np.floor((T[0]-30-T0)/a.period)),int(np.ceil((T[-1]+30-T0)/a.period))+1):
                x=T0+n*a.period;win=min(max(2.5*np.hypot(n*a.period_error,np.hypot(.25*min(a.t_periastron_error,.1*a.period),.008*a.period)),.4),.05*a.period+.2)
                if T[0]-win<x<T[-1]+win: J.append((k,n,x,win))
        if not J: continue
        cm,M2,D=draw(r,a);y=L.mend(Cv[r][0])[ok];y2=L.mend(Cv[r][1])[ok];g=lambda z:-(XX@(z-Q@(Q.T@z)))/v*1e3;d=g(y);d2=g(y2)
        sd={u:max(1.4826*np.median(abs(d[w==u]-np.median(d[w==u]))),.05) if (w==u).sum()>15 else np.inf for u in L.W};sg=np.array([sd[u] for u in w]);z=d/sg
        yi=y.copy()
        for k,n,x,win in J:
            vis,dep,h,n0,nP=D[k]
            if vis and h>0: yi=yi*(1-dep*L.trap(T,x+n0+nP*n*a.period_error,h,.12))
        di=g(yi);si={u:max(1.4826*np.median(abs(di[w==u]-np.median(di[w==u]))),.05) if (w==u).sum()>15 else np.inf for u in L.W};zi=di/np.array([si[u] for u in w])
        for k,n,x,win in J:
            i=(abs(c-x)<win)&(w>.3*a.durA_h)&(w<1.6*a.durA_h+4)&(cov>.55)
            if not i.any(): continue
            j=np.flatnonzero(i);j0=j[z[j].argmax()];j1=j[zi[j].argmax()];vis,dep,h,n0,nP=D[k];O.append((r,f,k,n,x,win,c[j0],w[j0],z[j0],d[j0],d2[j0],cm,M2,vis,dep*1e3,h,x+n0+nP*n*a.period_error,c[j1],w[j1],zi[j1],di[j1]))
    return O
if __name__=='__main__':
    SEED=int(sys.argv[3]) if len(sys.argv)>3 else 0
    F=sorted(glob.glob(L.C+sys.argv[1]+'/*.npz'),key=os.path.getsize)[::-1]
    with Pool(4) as p: X=p.map(one,[f for f in F if 'tmp' not in f],chunksize=1)
    d=pd.DataFrame([o for x in X for o in x],columns='row f side lap due win t w z ppt ppt2 chance M2 eclipses di hi ti tfound wfound zi ppti'.split()).round(4);d.to_csv(sys.argv[2],index=False);print(len(d),d.row.nunique(),(d.z>8).sum(),(d.zi>8).sum())
