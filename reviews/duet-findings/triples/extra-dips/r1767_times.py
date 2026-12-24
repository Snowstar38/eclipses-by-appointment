"""R1767 (TIC 260381057): eclipse times of the pair, primaries and secondaries one by one (sector-stacked trapezoid shape, free time, depth and slope; unflagged QLP SAP flux), against one straight line per kind.
A third star on one of the outer periods TESS allows (outer_periods.py) would swing them.  Run from the repository root:
python3 reviews/duet-findings/triples/extra-dips/r1767_times.py > reviews/duet-findings/triples/extra-dips/r1767-times-output.txt     Writes r1767-times.csv."""
import os,sys,io,contextlib,numpy as np,pandas as pd
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
with contextlib.redirect_stdout(io.StringIO()): import outer_periods as O
D=O.light(260381057);P,T=3.510229,3290.45627;R=[]
for kind,ph in (('pri',0.),('sec',.4998)):
    X=[];Y=[]
    for s,(t,f) in D.items():
        x=((t-T)/P-ph+.5)%1-.5;k=np.abs(x*P)<.22;n=np.round((t-T)/P-ph)
        for m in np.unique(n[k]):
            z=k&(n==m);o=z&(np.abs(x*P)>.09)
            if z.sum()>.7*.44/np.median(np.diff(t)) and o.sum()>5: c=np.polyfit(x[o],f[o],1);X.append(x[z]*P);Y.append(f[z]/np.polyval(c,x[z]))
    X,Y=np.concatenate(X),np.concatenate(Y);q=least_squares(lambda p:Y-O.trap(X,p)*p[4],[0,.13,.18 if kind=='pri' else .09,.8,1],loss='soft_l1',f_scale=.01).x
    for s,(t,f) in D.items():
        n=np.round((t-T)/P-ph);nd=np.median(np.diff(t))
        for m in np.unique(n):
            c=T+(m+ph)*P;k=np.abs(t-c)<.2
            if k.sum()<.75*.4/nd or np.min(t[k])>c-.12 or np.max(t[k])<c+.12: continue
            sd=1.48*np.median(np.abs(np.diff(f[k])))/1.41;r=lambda p:(f[k]-O.trap(t[k]-c,[p[0],q[1],p[1],q[3]])*(p[2]+p[3]*(t[k]-c)))/sd
            z=least_squares(r,[0,q[2],1,0],x_scale=[.002,.01,.01,.01]);e=np.sqrt(np.diag(np.linalg.pinv(z.jac.T@z.jac))*max(1,2*z.cost/k.sum()));R.append(dict(sector=s,kind=kind,cycle=int(m),btjd=c+z.x[0],err_min=1440*e[0],depth_ppt=1e3*z.x[1],depth_err=1e3*e[1]))
d=pd.DataFrame(R)
for kind in('pri','sec'):
    k=d.kind==kind;c=np.polyfit(d.cycle[k],d.btjd[k],1,w=1/np.hypot(d.err_min[k],.3));d.loc[k,'oc_min']=1440*(d.btjd[k]-np.polyval(c,d.cycle[k]));x=(d.oc_min[k]/np.hypot(d.err_min[k],.3));print(f'{kind}: P {c[0]:.6f} d, {k.sum()} eclipses, chi2 {np.sum(x**2):.0f}, scatter {d.oc_min[k].std():.1f} min, median error {d.err_min[k].median():.1f}')
d.round(5).to_csv(os.path.join(H,'r1767-times.csv'),index=False)
for s,g in d.groupby('sector'): print(f'sector {s}: '+'; '.join(f'{r.kind} {r.btjd:.2f} {r.oc_min:+.1f}+-{r.err_min:.1f} ({r.depth_ppt:.0f})' for r in g.sort_values("btjd").itertuples()))
# light travel round a circular outer orbit whose phase the crossings fix (the pair farthest away, so latest, when the third star is in front: amplitude > 0), then with e and omega free
t=d.btjd.values;y=1440*(d.btjd-(T+d.cycle*P)).values;w=1/np.hypot(d.err_min,.3).values;se=(d.kind=='sec').values.astype(float);n=d.cycle.values.astype(float);C=(2912.640,3307.183)
def lin(B): A=np.c_[1-se,se,n,B] if B is not None else np.c_[1-se,se,n];c,*_=np.linalg.lstsq(A*w[:,None],y*w,rcond=None);cv=np.linalg.inv((A*w[:,None]).T@(A*w[:,None]));return ((y-A@c)*w)@((y-A@c)*w),c,np.sqrt(np.diag(cv))
def orbit(PO,e,om):
    """z of the pair (farther positive, in units of a) at t, with the third star in front at the first crossing"""
    def M(nu): E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2));return E-e*np.sin(E)
    m=2*np.pi*(t-C[0])/PO+M(np.arctan2(np.sin(np.pi/2-om),np.cos(np.pi/2-om)));E=m.copy()
    for _ in range(60): E-=(E-e*np.sin(E)-m)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return (1-e*e)/(1+e*np.cos(nu))*np.sin(nu+om)
c0=lin(None)[0];print(f'\nno third star: chi2 {c0:.1f} for {len(t)-3}')
for PO in [(C[1]-C[0])/k for k in (1,2,3,4,5,6,8,9,11,12,16)]:
    x,c,e=lin(orbit(PO,0.,0.));b=min(((lin(orbit(PO,ec,o)),ec,o) for ec in np.arange(0,.71,.1) for o in np.arange(0,2*np.pi,np.pi/12)),key=lambda q:q[0][0]);a=c[3]*60*299792.458/1.495978707e8;print(f'  outer {PO:7.2f} d: circular chi2 {x:.1f}, amplitude {c[3]:+.2f} +- {e[3]:.2f} min (a sin i {abs(a):.2f} au, mass function {abs(a)**3/(PO/365.25)**2:.2f} Msun); eccentric chi2 {b[0][0]:.1f} (e {b[1]:.1f}, omega {np.degrees(b[2]):.0f}, amplitude {b[0][1][3]:+.2f})')
