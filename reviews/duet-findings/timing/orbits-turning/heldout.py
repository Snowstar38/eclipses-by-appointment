"""Did the orbits go on turning in 2026?  cube-sectors.csv (never fitted) against the earlier sectors: each row's interval in 2025-26 minus its mean interval in sectors 1-98, set against relativity's drift
times the years between the two means (one scale, as turning.py), and against the row's own earlier line.
Run from the repository root:  python3 reviews/duet-findings/timing/orbits-turning/heldout.py > reviews/duet-findings/timing/orbits-turning/heldout-output.txt"""
from turning import *
c=pd.read_csv(H+'cube-sectors.csv');c=c[c.d_min.notna()] if 'd_min' in c else c;o=pd.read_csv(H+'turning.csv').set_index('row_id');E=pd.read_csv(H+'stars.csv').set_index('row_id');A=pd.read_csv(H+'../light-travel/stars.csv').set_index('row_id');R=[]
for r,g in c.groupby('row_id'):
    x=o.loc[r];q=(bz if x.set=='eccentric' else az);q=q[q.row_id==r];ref=(E.phase[r]-q.phase0.iloc[0])*x.P*1440 if x.set=='eccentric' else A.dt2[r]/60
    g=g[(g.Ds/x.d_sec).between(.6,1.6)&(g.Dp/x.d_pri).between(.6,1.6)&(g.d_e<4)]
    if not len(g): continue
    w=1/(g.d_e**2+.05**2);n=((g.d_min+ref)*w).sum()/w.sum();ne=w.sum()**-.5;tn=(g.t*w).sum()/w.sum()/365.25
    d=((q.ds-q.dp)/60).values;t=q.t.values/365.25;v=(q.ds_e**2+q.dp_e**2).values/3600+.03**2+(x.extra if x.extra==x.extra else 0)**2;m=(d/v).sum()/(1/v).sum();me=(1/v).sum()**-.5;tm=(t/v).sum()/(1/v).sum()
    R.append(dict(row_id=r,sectors=len(g),years=tn-tm,moved=n-m,moved_e=np.hypot(ne,me),gr=x.pred*(tn-tm),line=x.slope*(tn-tm),line_e=np.hypot(np.hypot(ne,me),x.slope_e*(tn-tm)),gaia=x.es_gaia==x.es_gaia,tide=x.pred_tide/x.pred,e=x.e,P=x.P,slope=x.slope,slope_e=x.slope_e,pred=x.pred))
R=pd.DataFrame(R).set_index('row_id');R.round(4).to_csv(H+'heldout.csv',lineterminator='\n')
if __name__=='__main__':
    print(len(R),'rows with 2025-26 cubes; median error',round(R.moved_e.median(),2),'min over',round(R.years.median(),1),'yr')
    with Pool(4) as pool:
        def line(n,q):
            w=(q.moved.values,q.gr.values,q.moved_e.values);r=fit(*w);b=np.array(pool.map(bt,[(*w,i) for i in range(100)]));s=np.array(pool.map(fl,[(*w,i) for i in range(100)]));print(f'{n:44s}{len(q):4d} rows  moved = {r[0]:5.2f} +- {(np.percentile(b,84)-np.percentile(b,16))/2:.2f} x relativity;  2 lnL over no turning {2*(-T.logpdf(w[0]/np.hypot(w[2],r[1]),3)+np.log(np.hypot(w[2],r[1]))).sum()-2*r[2]:.1f};  extra scatter {r[1]:.2f} min;  largest of 100 with signs at random {abs(s).max():.2f}, over the real value {np.mean(s>=r[0]):.0%}')
        L=R[(R.tide<.5)&R.e.between(.03,.85)&(R.pred.abs()>.03)];line('tides under half of relativity',L);line('  Gaia e sin w',L[L.gaia]);line('  the rest',L[~L.gaia]);line('  Gaia DR4 gave the e sin w',L[o.from_dr4.reindex(L.index).astype(bool)]);line('  Gaia DR3 did',L[L.gaia&~o.from_dr4.reindex(L.index).astype(bool)]);line('  without the four heaviest rows',L.assign(sn=L.gr.abs()/L.moved_e).sort_values('sn').iloc[:-4])
    L[['moved','moved_e','gr','line','years']].assign(sn=L.gr.abs()/L.moved_e).sort_values('sn',ascending=False).head(14).round(2).pipe(lambda t:print('\nrows that weigh most (minutes)\n'+t.to_string()));print('\nrows whose earlier line foretells at 4 sigma or more (minutes)');print(R[(R.slope.abs()/R.slope_e>4)].sort_values('moved_e')[['sectors','years','moved','moved_e','line','line_e','gr','P','e']].round(2).to_string())
    print('\nall sectors together, 0.3 min added to each: rows off relativity + tides (k2 0 to 0.03) by over 3 sigma, or measured to 0.05 min/yr')
    Q=[]
    for r in R.index:
        x=o.loc[r];q=(bz if x.set=='eccentric' else az);q=q[q.row_id==r];ref=(E.phase[r]-q.phase0.iloc[0])*x.P*1440 if x.set=='eccentric' else A.dt2[r]/60;g=c[(c.row_id==r)&(c.d_e<4)]
        t=np.r_[q.t,g.t]/365.25;d=np.r_[(q.ds-q.dp)/60,g.d_min+ref];e=np.sqrt(np.r_[(q.ds_e**2+q.dp_e**2)/3600,g.d_e**2]+.09);X=np.c_[np.ones(len(t)),t-t.mean()]/e[:,None];C2=np.linalg.inv(X.T@X);b=C2@(X.T@(d/e));ch=((d/e-X@b)**2).sum()/max(len(t)-2,1);se=C2[1,1]**.5*max(1,ch**.5)
        lo,hi=sorted([x.pred,x.pred+3*x.pred_tide]);z=(b[1]-hi)/se if b[1]>hi else (b[1]-lo)/se if b[1]<lo else 0;Q.append(dict(row_id=r,tic=int(x.tic),P=x.P,e=x.e,es=x.es,n=len(t),span=np.ptp(t),slope=b[1],err=se,relativity=x.pred,tides=x.pred_tide,chi2=ch,off=z))
    Q=pd.DataFrame(Q).set_index('row_id');Q.round(4).to_csv(H+'all-sectors.csv',lineterminator='\n');print(Q[(Q.off.abs()>3)|(Q.err<.05)].sort_values('off').round(3).to_string())
