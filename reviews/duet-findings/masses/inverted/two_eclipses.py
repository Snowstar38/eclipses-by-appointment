"""Both eclipses of a row fitted together: two limb-darkened spheres on an eccentric orbit whose e cos w is set by the eclipses' separation.
Free: k = R2/R1, r1 = R1/a, cos i, the TESS surface-brightness ratio J = S2/S1, e sin w (Gaia's value as a prior), third light (argument L3) and two mid-times. Conjunction A has the companion in front.
With Gaia's K1 the fit gives M2/R2 on an assumed host mass M1.
A quadratic baseline is solved for under each eclipse. M1 also comes from the density (M1+M2)/R1^3 with Gaia's R1.
Run from the repository root:  python3 reviews/duet-findings/masses/inverted/two_eclipses.py R344 R772    (or  all : every side-B row with both eclipses and a K1, writes two-eclipses.csv, about 5 min on 4 cores)"""
import os,sys,math,numpy as np,pandas as pd
ROWS=[a for a in sys.argv[1:] if a[0] in 'RAP'];SAVE=sys.argv;sys.argv=['x']
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','companions')]
import fold as F
from eclipse_fit import loss
from scipy.optimize import least_squares,brentq
hosts=pd.read_csv(os.path.join(H,'hosts.csv'),low_memory=False).set_index('row_id')
def stack(r,half):      # phase-folded bins about both eclipses, each cycle on its own line through its shoulders
    P,T0=r.P,r.T0;out={}
    for lab,c in (('tab',0.),('oth',r.ph_oth)):
        X,Y,W=[],[],[]
        for s,t,f in F.lcs(int(r.tic)):
            ph=((t-T0)/P-c+.5)%1-.5;h=ph*P*24;n=np.round((t-T0)/P-c);dt=np.median(np.diff(t))*24
            for q in np.unique(n[np.abs(h)<half]):
                i=(n==q)&(np.abs(h)<2.2*half);o=i&(np.abs(h)>half);a,b=(h[o]<0).sum(),(h[o]>0).sum();need=.5*1.2*half/dt
                if a<need or b<need or (i&~o).sum()<.8*2*half/dt: continue
                y=f[i]/np.polyval(np.polyfit(h[o],f[o],1),h[i])-1;s_=1.4826*np.median(np.abs(y[np.abs(h[i])>half]-np.median(y[np.abs(h[i])>half])))
                X.append(h[i]);Y.append(y);W.append(np.full(i.sum(),1/s_**2))
        x,y,w=map(np.concatenate,(X,Y,W));k=np.abs(y)<.5;x,y,w=x[k],y[k],w[k];e=np.linspace(-1.8*half,1.8*half,73);j=np.digitize(x,e)-1;g=[a for a in range(72) if (j==a).sum()>3]
        med=[np.average(y[j==a],weights=w[j==a]) for a in g];err=[max(1/np.sqrt(w[j==a].sum()),1.5e-4) for a in g]
        out[lab]=(np.array([(e[a]+e[a+1])/2 for a in g]),np.array(med),np.array(err),len(X))
    return out
def fit(rid,half=None,L3=0.,quiet=False):
    r=hosts.loc[rid].copy();T=min(max(r['T'],4300),8000);u1=np.interp(T,[4300,5000,6000,7000,8000],[.5,.42,.3,.22,.2]);u2=np.interp(T,[4300,5000,6000,7000,8000],[.15,.2,.27,.3,.28])
    half=half or .62*r.P*24/math.pi*min(.3,(r.R1+.7)/(4.2*(1.9*r.P**2/7.496)**(1/3)));S=stack(r,half);P=r.P*24
    # e cos w from the separation: phase of B after A
    phA=r.ph_oth if r.side=='B' else 0.;phB=0. if r.side=='B' else r.ph_oth;sep=(phB-phA)%1;esw0=r.esw
    def ecw(es): 
        def g(c):
            e=math.hypot(c,es);w=math.atan2(es,c);m=[]
            for v in (math.pi/2-w,1.5*math.pi-w): E=2*math.atan(math.sqrt((1-e)/(1+e))*math.tan(v/2));m.append((E-e*math.sin(E))/2/math.pi)
            return (m[1]-m[0])%1-sep
        return brentq(g,-math.sqrt(.96-es*es) if abs(es)<.9 else -.1,math.sqrt(.96-es*es) if abs(es)<.9 else .1)
    A,B=('oth','tab') if r.side=='B' else ('tab','oth')
    def model(p):
        k,r1,ci,J,es,ta,tb=p;ec=ecw(es);e2=1-ec*ec-es*es;out={}
        for lab,sg,t0 in ((A,1,ta),(B,-1,tb)):
            d=e2/(1+sg*es)                 # separation at conjunction over a
            x=S[lab][0]-t0;v=2*math.pi/P*(1+sg*es)/math.sqrt(e2)  # sky speed over a
            z=np.sqrt((v*x[:,None]+v*np.array([-.12,0,.12]))**2+(d*ci)**2)/r1
            if sg>0: l=loss(z.ravel(),k,u1,u2).reshape(z.shape).mean(1)
            else: l=J*k*k*loss(z.ravel()/k,1/k,.4,.2).reshape(z.shape).mean(1)
            out[lab]=-(1-L3)*l/(1+J*k*k)
        return out
    BX={a:np.column_stack([np.ones(len(S[a][0])),S[a][0]/half,(S[a][0]/half)**2])/S[a][2][:,None] for a in S};BP={a:np.linalg.pinv(BX[a]) for a in S}
    def dev(a,m): q=(S[a][1]-m)/S[a][2];return q-BX[a]@(BP[a]@q)
    def res(p):
        try: m=model(p)
        except ValueError: return np.full(sum(len(S[a][0]) for a in S)+1,1e3)
        return np.r_[dev('tab',m['tab']),dev('oth',m['oth']),(p[4]-esw0)/max(r.esw_err,.01)]
    best=None;a=4.2*(1.9*(r.P)**2/7.496)**(1/3);r10=np.clip(r.R1/a,.01,.4)
    for k in (.1,.2,.35,.6):
        for b in (.1,.6,.95):
            q=least_squares(res,[k,r10,b*r10,1.,esw0,0,0],bounds=([.01,.003,0,.001,-.9,-3,-3],[3,.6,.8,60,.9,3,3]),x_scale=[.1,.02,.02,.3,.05,.1,.1],max_nfev=150)
            if best is None or q.cost<best.cost: best=q
    p=best.x;n=len(best.fun);s=max(1,2*best.cost/(n-13));cov=np.linalg.pinv(best.jac.T@best.jac)*s;er=np.sqrt(np.diag(cov));ec=ecw(p[4]);e2=1-ec*ec-p[4]**2
    if quiet: print=lambda *a:None
    else: import builtins;print=builtins.print
    print(f'{rid} (TIC {r.tic}, P {r.P}): {S["tab"][3]} tabled and {S["oth"][3]} other eclipses, chi2 {2*best.cost:.0f} for {n-13}, L3 {L3}');nm=['k','R1/a','cos i','J','e sin w']
    print('  '+', '.join(f'{a} {b:.4f} +- {c:.4f}' for a,b,c in zip(nm,p,er))+f', e cos w {ec:+.4f} (Gaia e cos w {r.e*math.cos(math.radians(r.w)):+.3f}, e sin w {r.esw:+.3f} +- {r.esw_err:.3f})')
    si=math.sqrt(1-p[2]**2);bA=p[2]*e2/(1+p[4])/p[1];bB=p[2]*e2/(1-p[4])/p[1];g2=2*math.pi/(r.P*86400)*math.sqrt(e2)*r.K1*1e5/((p[0]*p[1])**2*si)
    f=1.0361e-7*r.K1**3*r.P*e2**1.5/si**3;rho=3*math.pi/(6.6743e-8*(r.P*86400)**2*p[1]**3)/1.41
    print(f'  impact parameter A {bA:.2f}, B {bB:.2f} (companion hidden whole under {1-p[0]:.2f}); log g2 {math.log10(g2):.2f}; (M1+M2)/R1^3 {rho:.3f} solar; companion light {p[3]*p[0]**2/(1+p[3]*p[0]**2):.4f}')
    for M1 in (1.0,1.2,1.5,2.0):
        M2=brentq(lambda m:m**3/(M1+m)**2-f,1e-4,50);R2=math.sqrt(6.6743e-8*M2*1.98841e33/g2)/6.957e10;print(f'    M1 {M1}: M2 {M2:.3f}, R2 {R2:.3f}, R1 {R2/p[0]:.2f} (Gaia {r.R1:.2f})')
    def mass(R1):      # M1 from the density and Gaia's radius
        T=rho*R1**3;M2=brentq(lambda m:m**3-f*T*T,1e-6,1e6) if T>0 else np.nan;return T-M2,M2,math.sqrt(6.6743e-8*M2*1.98841e33/g2)/6.957e10
    m1,m2,r2=mass(r.R1);print(f'    from the density and Gaia R1: M1 {m1:.2f}, M2 {m2:.3f}, R2 {r2:.3f}')
    row=dict(row_id=rid,P=r.P,e=math.sqrt(ec*ec+p[4]**2),ecosw=ec,esinw=p[4],esinw_gaia=r.esw,K1=r.K1,T1=r['T'],R1=r.R1,n_tab=S['tab'][3],n_oth=S['oth'][3],chi2=2*best.cost,dof=n-13,k=p[0],k_e=er[0],r1=p[1],r1_e=er[1],J=p[3],J_e=er[3],bA=bA,bB=bB,lg2=math.log10(g2),lg2_e=.8686*math.hypot(er[0]/p[0],er[1]/p[1]),rho=rho,M1=m1,M2=m2,R2=r2)
    MM={a:model(p)[a]+(BX[a]@(BP[a]@((S[a][1]-model(p)[a])/S[a][2])))*S[a][2] for a in S};return S,MM,row
def one(q):
    try: return fit(q,quiet=True)[2]
    except Exception as x: return dict(row_id=q,note=repr(x)[:60])
if __name__=='__main__' and SAVE[1]=='all':
    from multiprocessing import Pool
    h=hosts[(hosts.side=='B')&hosts.K1.notna()&(hosts.only!=True)&(hosts.d_oth>5*hosts.null)&(hosts.d_tab>5*hosts.null)&(hosts.n_oth>1)&(hosts.n_tab>1)]
    with Pool(4) as p: t=pd.DataFrame(p.map(one,list(h.index),chunksize=1))
    t.round(5).to_csv(os.path.join(H,'two-eclipses.csv'),index=False);print(len(h),'rows,',t.chi2.notna().sum(),'fitted')
    c=t[(t.chi2<7*t.dof)&(t.lg2_e<.04)&(t[['bA','bB']].min(axis=1)<1-t.k)&(t.k<1)&(t.k_e<.05*t.k)].sort_values('M2');print(len(c),'clean (chi2 under 7 a point, log g2 to 0.04, at least one eclipse whole). Companion mass and radius with M1 from the density and Gaia R1:')
    print(c[['row_id','P','e','T1','R1','k','k_e','J','bA','bB','lg2','lg2_e','M1','M2','R2']].round(3).to_string(index=False))
    m=np.array([.5,.6,.7,.8,.9,1.,1.1,1.2,1.4,1.6]);rr=np.array([.47,.565,.655,.735,.82,.90,1.0,1.1,1.33,1.5]);q=c.R2/np.interp(c.M2,m,rr);print('R2 over a zero-age main-sequence radius (about): median %.2f, 16-84%% %.2f-%.2f'%(q.median(),*np.percentile(q,[16,84])));print('J = S2/S1: median %.2f, above 1 in %d of %d'%(c.J.median(),(c.J>1).sum(),len(c)))
elif __name__=='__main__':
    L=float(SAVE[-1]) if SAVE[-1].replace('.','').isdigit() else 0.
    res={q:fit(q,L3=L) for q in ROWS}
    if os.environ.get('PLOT'):
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        fig,ax=plt.subplots(len(res),2,figsize=(14,4*len(res)),squeeze=False)
        for a,(q,(S,m,_)) in zip(ax,res.items()):
            for b,l in zip(a,('tab','oth')): b.errorbar(S[l][0],S[l][1]*1e3,S[l][2]*1e3,fmt='.');b.plot(S[l][0],m[l]*1e3);b.set_title(q+' '+l)
        plt.tight_layout();plt.savefig(os.environ['PLOT'],dpi=60)
