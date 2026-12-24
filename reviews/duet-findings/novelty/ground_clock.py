"""Wallner's ASAS-SN and ZTF ephemerides (public-ledger/claims.csv) against TESS: his mid-eclipse epoch and period beside a line through each star's own TESS eclipses.
measure  every eclipse of the catalogue rows in his list on QLP SAP light curves, sectors 1-98 (network, about 90 s) -> public-ledger/ground-clock-events.csv
compare  one line per row with eclipses in two sectors or more -> public-ledger/ground-clock.csv, ground-clock-output.txt
Run from the repository root:  python3 reviews/duet-findings/novelty/ground_clock.py measure | compare     (needs numpy, pandas, scipy, astropy)"""
import os,sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));O=os.path.join(H,'public-ledger','');sys.path.insert(0,os.path.join(H,'..','long-orbits'))
from scipy.optimize import least_squares
from multiprocessing import Pool
w=pd.read_csv(O+'claims.csv',dtype=str);w=w[w.list.str.contains('ASAS-SN')].copy()
for a,b in(('P_lc','period_d'),('P_lc_err','period_err_d'),('epoch_btjd','epoch_btjd'),('epoch_err','epoch_err_d')): w[a]=w[b].astype(float)
c=pd.read_csv(os.path.join(H,'..','..','..','catalogue','systems-table.csv'),dtype=str);c['p']=pd.to_numeric(c.eclipse_period_d.str.extract(r'([\d.]+)')[0])
x=w.merge(c,left_on='id',right_on='gaia_dr3_source_id');x=x[abs(x.P_lc/x.p-1)<.01].copy()
def trap(t,t0,d,T,g,a,b): return 1+a+b*(t-t0)-d*np.clip((T/2-np.abs(t-t0))/(g*T/2),0,1)
def go(r):
    import qlp
    P=r.P_lc;E=r.epoch_btjd;du=pd.to_numeric(r.primary_duration_h,errors='coerce');du=(du if du==du else 8)/24
    L=qlp.allsec(int(r.tic));out=[]
    for s,(t,f) in L.items():
        f=f/np.nanmedian(f)
        for n in range(int(np.ceil((t.min()-E)/P-.05)),int(np.floor((t.max()-E)/P+.05))+1):
            tp=E+n*P;W=max(1.0,1.6*du+.5);m=abs(t-tp)<W
            if m.sum()<30: continue
            tt,ff=t[m],f[m];best=None
            for t0 in np.arange(tp-.8,tp+.81,.1):
                k=abs(tt-t0)<du/2
                if k.sum()<4 or (tt<t0-du/2).sum()<4 or (tt>t0+du/2).sum()<4: continue
                dd=np.median(ff[~k])-np.median(ff[k])
                if best is None or dd>best[0]: best=(dd,t0)
            if best is None: continue
            try:
                q=least_squares(lambda p:trap(tt,*p)-ff,[best[1],max(best[0],1e-4),du*1.1,.5,0,0],bounds=([tp-1,0,.05,.05,-.5,-.5],[tp+1,1.,3*du+.1,1,.5,.5]),loss='soft_l1',f_scale=.002,x_scale=[.05,.01,.1,.2,.01,.01])
            except Exception: continue
            sd=1.48*np.median(abs(trap(tt,*q.x)-ff));sd=max(sd,1e-5)
            J=q.jac;C=np.linalg.pinv(J.T@J)*sd**2;e=np.sqrt(C[0,0])*1440
            k=abs(tt-q.x[0])<q.x[2]/2;b1=(tt<q.x[0]-q.x[2]/2).sum();b2=(tt>q.x[0]+q.x[2]/2).sum()
            cov=k.sum()*np.median(np.diff(tt))/q.x[2]
            if q.x[1]/sd*np.sqrt(k.sum())>8 and cov>.8 and min(b1,b2)>5: out.append((r.row_id,s,n,q.x[0],e,q.x[1]*1e3,q.x[2]*24,(q.x[0]-tp)*24))
    return out
def measure():
    with Pool(4) as p: R=[a for l in p.imap(go,[r for _,r in x.iterrows()]) for a in l]
    pd.DataFrame(R,columns='row sector n t err_min depth T14 oc_h'.split()).round(6).to_csv(O+'ground-clock-events.csv',index=False);print(len(x),'rows,',len(R),'eclipses')
def compare():
    d=pd.read_csv(O+'ground-clock-events.csv');X=x.set_index('row_id');out=[]
    for r,g in d.groupby('row'):
        med=g.depth.median();g=g[(g.depth>.5*med)&(g.depth<1.8*med)]
        P=X.P_lc[r];Pt=X.p[r];eW=X.P_lc_err[r]
        # cluster on O-C: keep mode
        if g.sector.nunique()<2: continue
        n=g.n.values;t=g.t.values;e=np.hypot(g.err_min.values,1.)/1440
        # robust line, iterate
        k=np.ones(len(n),bool)
        for _ in range(4):
            if np.ptp(n[k])==0: break
            co=np.polyfit(n[k],t[k],1,w=1/e[k]);res=(t-np.polyval(co,n))*1440
            s=max(1.48*np.median(abs(res[k])),2);k=abs(res)<5*s
        if np.ptp(n[k])==0: continue
        co,cv=np.polyfit(n[k],t[k],1,w=1/e[k],cov='unscaled');rc=np.sqrt(np.mean(((t-np.polyval(co,n))[k]/e[k])**2))
        ep=np.sqrt(cv[0,0])*max(rc,1);oc0=co[1]*24-(X.epoch_btjd[r])*24
        out.append((r,X.confidence[r],k.sum(),len(n),n[k].max()-n[k].min(),Pt,P,eW,co[0],ep,rc,(Pt-co[0])/P*2922*24,(P-co[0])/P*2922*24,(P-co[0])/np.hypot(eW,ep),oc0,X.epoch_err[r]*24,med,g['T14'].median(),X.added[r][:16]))
    o=pd.DataFrame(out,columns='row conf n_fit n cycles P_tab P_ground P_ground_err P_tess P_tess_err rchi tab_h8 ground_h8 z_ground epoch_diff_h epoch_err_h depth T14_h added'.split()).drop(columns='added');o.to_csv(O+'ground-clock.csv',index=False,float_format='%.8g')
    L=[f'{len(x)} catalogue rows in the list, {len(o)} with TESS eclipses in two sectors or more',f'mid-eclipse epoch, ground minus the TESS line: median |difference| {o.epoch_diff_h.abs().median():.2f} h, {(o.epoch_diff_h.abs()<2*o.epoch_err_h).mean()*100:.0f}% inside twice the quoted error',f'period: median |z| {o.z_ground.abs().median():.1f} on the quoted errors; tabled periods within 0.5 h per eight years of the TESS line: {(o.tab_h8.abs()<.5).mean()*100:.0f}%']
    print(*L,sep='\n');open(O+'ground-clock-output.txt','w').write('\n'.join(L)+'\n')
if __name__=='__main__': {'measure':measure,'compare':compare}[sys.argv[1]]()
