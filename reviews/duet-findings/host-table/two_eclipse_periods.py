"""Rows whose light curves hold two different eclipses the table does not pair: R1030, R2919 and R1735.
Every dip deeper than 150 ppt in unflagged QLP SAP flux gets a trapezoid on a straight line. A period is kept when all dips fall on two phases (0.01 d) and no eclipse is due in covered, unflagged light without a dip; every period from 5 to 80 d is tried.
Run from the repository root:  python3 reviews/duet-findings/host-table/two_eclipse_periods.py > reviews/duet-findings/host-table/two-eclipse-periods-output.txt"""
import os,sys,itertools,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','triples','extra-dips'),os.path.join(H,'..','second-eclipsers')]
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): import outer_periods as O
S=O.S
for r in ('R1030','R2919','R1735'):
    tic=int(S.C.tic[r]);D=O.light(tic);E=[]
    for s,(t,f) in D.items():
        m=S.rmed(t,f,np.ones(len(t),bool),3.);j=np.where(f<m*.85)[0]
        if len(j)==0: continue
        for g in np.split(j,np.where(np.diff(t[j])>.4)[0]+1):
            c=t[g].mean();k=np.abs(t-c)<.6
            if len(g)<4 or (t[k]<c-.35).sum()<5 or (t[k]>c+.35).sum()<5: continue
            p,e=O.dip(t,f,c,.9,.9,.3);E.append((p[0],e[0],p[2],24*p[1],s))
    print(f'\n{r} (TIC {tic}), tabled period {S.ephem()[tic][0]:.6f} d')
    for e in E: print(f'  sector {e[4]}: BTJD {e[0]:.4f} +- {e[1]:.4f}, {1e3*e[2]:.0f} ppt, {e[3]:.2f} h')
    T=np.array([e[0] for e in E]);dep=np.array([e[2] for e in E]);wid=np.array([e[3] for e in E]);tt=np.concatenate([D[s][0] for s in D]);tt.sort();keep=[]
    sp=max(T)-min(T);f=np.arange(1/80,1/5,.002/sp)
    for q in f:
        P=1/q;ph=((T-T[0])/P)%1;d0=np.minimum(ph,1-ph)*P;b=d0>.03
        if b.sum() in (0,len(T)): continue
        x=ph[b];
        if np.ptp(x)*P>.03 or (~b).sum()+b.sum()<len(T): continue
        good=True
        for ph0 in (0,x.mean()):
            for n in range(int((tt[0]-T[0])/P)-1,int((tt[-1]-T[0])/P)+2):
                c=T[0]+(n+ph0)*P
                if np.min(np.abs(T-c))<.1: continue
                i=np.searchsorted(tt,[c-.08,c+.08])
                if i[1]-i[0]>.6*.16/np.median(np.diff(tt)) : good=False;break
            if not good: break
        if good: keep.append((P,x.mean()))
    G=[]
    for P,x in keep:
        if not G or abs(P-G[-1][-1][0])>.002*P: G.append([(P,x)])
        else: G[-1].append((P,x))
    for g in G:
        P=np.mean([a[0] for a in g]);x=np.mean([a[1] for a in g]);b=np.abs(((T-T[0])/P)%1-x)<.02;R=[]
        n=np.round((T-T[0])/P-np.where(b,x,0));A=np.c_[n,~b,b].astype(float);c,*_=np.linalg.lstsq(A,T,rcond=None);res=1440*(T-A@c);print(f'  allowed: P {c[0]:.5f} d, second kind at phase {((c[2]-c[1])/c[0])%1:.4f}; largest residual {np.abs(res).max():.1f} min; lengths {wid[~b].mean():.2f} and {wid[b].mean():.2f} h, depths {1e3*dep[~b].mean():.0f} and {1e3*dep[b].mean():.0f} ppt')
