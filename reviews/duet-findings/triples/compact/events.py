"""Mid-times, lengths and depths of every eclipse of the rows in rows.csv: a trapezoid of one shape per eclipse kind, each event with its own time, depth and sloping line, so that eclipses may wander by up to 3 h.
QLP light (sectors 1-98) and, for 2026, full-frame cubes (timing/cube_retime.py's aperture; CUBES below).
Run from the repository root:  python3 reviews/duet-findings/triples/compact/events.py [rows]   (writes events/<row>.csv and events/<row>-lengths.csv; first run fetches the light)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1'
D=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[D,D+'../../long-orbits',D+'../../timing'];CK=os.path.expanduser('~/.cache/duet-compact/');os.makedirs(CK,exist_ok=True);os.makedirs(D+'events',exist_ok=True)
CUBES=dict(R4140=[100],R4141=[104,105,106,107],R4146=[110,111],R4160=[101],R4769=[99,100,101],R4770=[102,103],R4777=[111]);TG=('R4768',);PSF=('R4763','R4767','R4776');BLEND=('R4769','R4777')+PSF+TG   # PSF, TG: no QLP light, psf.py's or TGLC's instead; BLEND: foreign light in the aperture, depths compared within a sector
import numpy as np,pandas as pd,qlp,psf,tglc,time_offsets as TO,warnings;warnings.filterwarnings('ignore')
from multiprocessing import Pool;from scipy.optimize import least_squares
o=pd.read_csv(D+'rows.csv').set_index('row_id')
def cube(r,s,x):
    f=f'{CK}{r}_{s}.npz'
    if not os.path.exists(f):
        a,sys.argv=sys.argv,['x']
        import cube_retime as C
        sys.argv=a;q=C.cube_lc(s,x.ra,x.de);np.savez(f,t=q[0],y=q[1])
    z=np.load(f);return z['t'],z['y']
def trap(x,T,f,ex):
    q=(np.arange(5)+.5)/5-.5;return np.clip((T/2-np.abs(x[:,None]+q*ex))/(T/2*(1-f)+1e-9),0,1).mean(1)
def go(r):
    x=o.loc[r];tic=int(x.tic);P=float(x.P1);T0=float(x['T0']) if x['T0']==x['T0'] else None;T=x.T_h/24;L={}
    for s in [*map(int,x.sectors.split()),*CUBES.get(r,[])]:
        t,y=psf.star(r,s,x.ra,x.de) if r in PSF else tglc.lc(x.dr4_source_id,s) if r in TG else cube(r,s,x) if s>98 else qlp.lc(tic,s)
        k=np.isfinite(y);t,y=t[k],y[k]
        if len(t)<100: continue
        y=y/np.nanmedian(y);ex=.0208 if s<27 else .00694 if s<56 else .00231
        if ex<.005: g=np.round(t/.00694).astype(int);u=np.unique(g,return_inverse=True)[1];n=np.bincount(u);t=np.bincount(u,t)/n;y=np.array([np.median(y[u==i]) for i in range(len(n))]);ex=.00694
        w=int(round(max(3.5*T,.6)/ex))|1;m=pd.Series(y).rolling(w,center=True,min_periods=w//4).quantile(.6).values;L[s]=(t,y/m,ex,float(np.ravel(0 if s>98 or r in PSF+TG else TO.correction_min(s,t.mean(),x.ra,x.de,tic=tic))[0])/1440)
    if T0 is None: # fold search for epoch
        best=None
        for s,(t,y,ex,c) in L.items():
            for a in np.arange(0,P,T/6):
                k=np.abs((t-t[0]-a+P/2)%P-P/2)<T*.35
                if k.sum()>3:
                    v=(1-np.median(y[k]))*np.sqrt(k.sum())
                    if best is None or v>best[0]: best=(v,t[0]+a)
        T0=float(best[1])
    ph2=.5
    # secondary phase: strongest box away from primary
    B=[];
    for a in np.arange(.1,.9,T/P/5):
        z=[];
        for s,(t,y,ex,c) in L.items(): k=np.abs((t-T0-a*P+P/2)%P-P/2)<T*.35;z+=list(1-y[k])
        z=np.array(z);B.append((np.median(z)*np.sqrt(len(z))/(1.48*np.median(np.abs(z-np.median(z)))+1e-9) if len(z)>5 else 0,a))
    sn2,ph2=max(B);sh={'pri':[T,.2,0],'sec':[T,.2,0]};out=[];W0=.13 if P>3 else .07
    for it in range(3):
        out=[]
        for kd,ph in(('pri',0),('sec',ph2)):
            if kd=='sec' and sn2<8: continue
            Tk,f,_=sh[kd];X=[]
            for s,(t,y,ex,c) in L.items():
                for n in range(int((t[0]-T0)//P)-1,int((t[-1]-T0)//P)+2):
                    c0=T0+(n+ph)*P;k=np.abs(t-c0)<1.1*Tk+W0;u,v=t[k]-c0,y[k]
                    if k.sum()<8 or (np.abs(u)<Tk/2).sum()<max(3,.6*Tk/ex): continue
                    G=np.arange(-W0,W0+1e-9,max(Tk/30,.002));b=None
                    for g in G:
                        m=trap(u-g,Tk,f,ex);A=np.c_[m,np.ones(len(u)),u];q,re_=np.linalg.lstsq(A,1-v,rcond=None)[:2];z=((A@q-1+v)**2).sum()
                        if q[0]>0 and (b is None or z<b[0]): b=(z,g,q)
                    if b is None: continue
                    fu=lambda p:p[1]*trap(u-p[0],Tk,f,ex)+p[2]+p[3]*u-(1-v);q=least_squares(fu,[b[1],*b[2]],x_scale=[.005,.01,.001,.01],loss='soft_l1',f_scale=max(1.5*np.median(np.abs(fu([b[1],*b[2]]))),1e-5));rs=1.4826*np.median(np.abs(fu(q.x)))*1.1;J=np.array([(fu(q.x+h)-fu(q.x-h))/2/h.sum() for h in np.diag([1e-3,1e-4,1e-4,1e-4])]).T;e=rs*np.sqrt(np.linalg.pinv(J.T@J)[0,0]);sd=rs*np.sqrt(np.linalg.pinv(J.T@J)[1,1])
                    z=u-q.x[0];cov=((z>-Tk/2-ex)&(z<0)).sum()*ex/(Tk/2+ex),((z<Tk/2+ex)&(z>0)).sum()*ex/(Tk/2+ex);out.append((s,kd,n,c0+q.x[0]-c,e*1440,q.x[1]*1e3,sd*1e3,min(cov)));X.append((z,(v-1+q.x[2]+q.x[3]*u)/max(q.x[1],1e-4),np.full(len(u),ex)))
            if it<2 and X:
                z=np.concatenate([a[0] for a in X]);v=np.concatenate([a[1] for a in X]);ex=np.concatenate([a[2] for a in X]);e1=np.median(ex);fu=lambda p:p[2]*trap(z,p[0],p[1],e1)+v
                q=min((least_squares(lambda p:fu(p)+p[3],[a*Tk,b,1,0],bounds=([.03,0,.3,-1],[1.2,.97,3,1]),loss='soft_l1',f_scale=.1) for a in(.8,1.2) for b in(.1,.5)),key=lambda q:q.cost);sh[kd]=[q.x[0],q.x[1],0]
    d=pd.DataFrame(out,columns='sector kind cycle btjd err_min depth sd cov'.split());d=d.astype({k:float for k in d.columns if k!='kind'}).astype({'sector':int,'cycle':int});g=d[(d.depth>5*d.sd)&(d['cov']>.7)&(d.err_min<12)].copy();dm=g.groupby(['kind','sector'] if r in BLEND else 'kind').depth.transform('median');g=g[(g.depth>.4*dm)&(g.depth<2*dm)].sort_values('btjd');g.round(5).to_csv(D+f'events/{r}.csv',index=False)
    LN=[]
    for kd in('pri','sec'):
        for s in sorted(set(g[g.kind==kd].sector)):
            t_,y,ex,c=L[s];Tk,f,_=sh[kd];Q=[]
            for _,e in g[(g.kind==kd)&(g.sector==s)].iterrows(): k=np.abs(t_-e.btjd-c)<1.3*Tk;Q.append((t_[k]-e.btjd-c,y[k]))
            u=np.concatenate([a[0] for a in Q]);v=np.concatenate([a[1] for a in Q]);i=np.concatenate([np.full(len(a[0]),j) for j,a in enumerate(Q)]);nq=len(Q);Tm_=max(Tk*.5,.02)
            fu=lambda p:p[1]*trap(u-p[2],Tk*p[0],min(max(1-(1-f)/p[0],0),.97),ex)+p[3:3+nq][i]+p[3+nq:][i]*u-(1-v)
            q=least_squares(fu,np.r_[1,g[g.kind==kd].depth.median()/1e3,0,np.zeros(2*nq)],x_scale=np.r_[.02,.002,.002,np.full(2*nq,.001)],loss='soft_l1',f_scale=.002+0*nq);rs=1.4826*np.median(np.abs(fu(q.x)));H=np.linalg.pinv(q.jac.T@q.jac);LN.append((kd,s,nq,t_.mean(),q.x[0]*Tk*24,rs*np.sqrt(H[0,0])*Tk*24*1.3,q.x[1]*1e3,rs*np.sqrt(H[1,1])*1300))
    LN=pd.DataFrame(LN,columns='kind sector n btjd T_h eT depth edepth'.split());LN.round(4).to_csv(D+f'events/{r}-lengths.csv',index=False)
    S=''
    if len(g[g.kind=='pri'])>2:
        p=g[g.kind=='pri'];w=1/np.hypot(p.err_min,1);A=np.polyfit(p.cycle,p.btjd,1,w=w);S=f'P {A[0]:.6f} T0 {A[1]:.5f}'
        for kd in('pri','sec'):
            q=g[g.kind==kd]
            if len(q)==0: continue
            oc=(q.btjd-np.polyval(A,q.cycle)-(0 if kd=='pri' else np.median(q.btjd-np.polyval(A,q.cycle))))*1440;S+=f'\n   {kd} {len(q)} T {sh[kd][0]*24:.2f}h f {sh[kd][1]:.2f} depth {q.depth.median():.0f} err {q.err_min.median():.1f} | '+'  '.join(f's{s}: '+' '.join(f'{v:+.0f}' for v in oc[q.sector==s]) for s in sorted(set(q.sector)))
    S+='\n   T,depth '+' | '.join(kd+' '+' '.join(f's{int(a.sector)}:{a.T_h:.2f}({a.eT:.2f}),{a.depth:.0f}' for a in LN[LN.kind==kd].itertuples()) for kd in('pri','sec'))
    return f'{r} P1 {P:.5f} P2 {x.P2:.1f} e2 {x.e2:.2f}; second eclipse at phase {ph2:.3f} ({sn2:.0f}) {S}'
if __name__=='__main__':
    with Pool(4) as p:
        for z in p.imap(go,sys.argv[1:] or list(o.index)): print(z,flush=True)
