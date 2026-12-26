"""Do the catalogue's eccentric orbits turn as general relativity says?  The interval from primary to secondary eclipse, sector by sector (fit_ecc.py here, and light-travel/fit.py for the pairs near half
phase), gives each row a drift in min/yr.  Predicted drift: the orbit's e and omega from the interval itself (e cos w) and from Gaia's velocities or, failing them, the two eclipse lengths (e sin w);
relativity's 3 n (n G M/c^3)^(2/3)/(1 - e^2), masses as in light-travel/delay.py (q 0.6 where nothing measures it).  Tides (k2 = 0.01, radii from the eclipse lengths) are only estimated, to choose rows where they are small.
One scale for all rows, observed = scale x predicted, Student t with 3 degrees of freedom and an extra scatter that is fitted; errors by bootstrap over rows.  Nulls: the prediction's sign flipped at random; the drift of
circular pairs.  Writes turning.csv.
Run from the repository root:  python3 reviews/duet-findings/timing/orbits-turning/turning.py > reviews/duet-findings/timing/orbits-turning/turning-output.txt   (1 min)"""
import os;os.environ["OMP_NUM_THREADS"]="1"
import warnings,numpy as np,pandas as pd
from multiprocessing import Pool
from scipy.optimize import minimize,brentq
from scipy.stats import t as T
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__))+'/';D=H+'../../';rd=lambda f:pd.read_csv(D+f).drop_duplicates('row_id').set_index('row_id')
def M(nu,e): E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return E-e*np.sin(E)
def phi(ec,es):      # phase of the secondary after the primary
    e=np.hypot(ec,es);w=np.arctan2(es,ec);return ((M(-np.pi/2-w,e)-M(np.pi/2-w,e))/2/np.pi)%1
def solve(ph,es):
    lim=np.sqrt(max(.95**2-es**2,1e-6))
    try: return brentq(lambda x:phi(x,es)-ph,-lim,lim)
    except ValueError: return np.nan
a=pd.read_csv(H+'../light-travel/stars.csv').set_index('row_id');az=pd.read_csv(H+'../light-travel/sectors.csv');a=a[a.index.isin(az.row_id)].copy();a['phase']=.5+a.dt2/86400/a.P;a['set']='near half'
b=pd.read_csv(H+'stars.csv').set_index('row_id');bz=pd.read_csv(H+'sectors.csv');b=b[b.index.isin(bz.row_id)&(b.sn2>10)].copy();b['set']='eccentric'
o=pd.concat([a,b])[['P','W','W2','tau','tau2','d_pri','d_sec','phase','sn2','set']];z=pd.concat([az,bz]);S=pd.concat([pd.read_csv(H+'../light-travel/sample.csv'),pd.read_csv(H+'sample.csv')]).drop_duplicates('row_id').set_index('row_id');o['tic']=S.tic.reindex(o.index)
sd=rd('masses/inverted/sides.csv');h=rd('masses/inverted/hosts.csv');co=rd('masses/companions/companions.csv')
o['side']=sd.side.reindex(o.index);o['es_gaia']=(sd.esw*np.where(sd.side=='B',-1,1)).where(sd.side.isin(['A','B'])&(sd.esw_err<.05)).reindex(o.index);o['es_gaia_e']=sd.esw_err.reindex(o.index)
d4=pd.read_csv(H+'dr4-frame.csv').set_index('row_id').reindex(o.index);u=o.es_gaia.isna()&d4.side.isin(['A','B'])&(d4.esc_e<.05);o['es_gaia']=o.es_gaia.where(~u,d4.esc);o['es_gaia_e']=o.es_gaia_e.where(~u,d4.esc_e);o['from_dr4']=u      # Gaia DR4 (dr4_frame.py) where DR3 has none
hw=lambda W,t:W*(1-t/2);x=hw(o.W2,o.tau2.fillna(o.tau))/hw(o.W,o.tau);o['es_len']=(x-1)/(x+1)
o['es']=o.es_gaia.fillna(o.es_len);o['ec']=[solve(p,s) if s==s and abs(s)<.9 else np.nan for p,s in zip(o.phase,o.es)];o['e']=np.hypot(o.ec,o.es)
mg=h.MG.reindex(o.index);m=pd.Series(np.interp(mg,[-3,.6,1.7,2.6,3.4,4,4.7,5.6,6.5,7.6],[3,2.4,1.8,1.5,1.3,1.15,1,.85,.72,.6]),o.index).where(mg.notna()).where(h.cls.reindex(o.index)!='giant',1.4)
M1=co.M1.reindex(o.index).where(lambda x:x.between(.5,2.6)).fillna(m).fillna(1.2);K=S.K1.reindex(o.index).fillna(sd.K1.reindex(o.index));f=o.P*86400*(K*1e3)**3*(1-o.e**2)**1.5/(2*np.pi*6.674e-11)/1.989e30;m2=.6*M1
for _ in range(60): m2=(f*(M1+m2)**2)**(1/3)
o['M']=M1+m2.fillna(.6*M1).clip(upper=1.5*M1);n=2*np.pi/(o.P*86400);yr=3.15576e7
o['gr']=3*n*(n*o.M*4.9255e-6)**(2/3)/(1-o.e**2)*yr          # rad/yr
rs=np.sin(np.pi*np.sqrt(o.W*o.W2)/o.P)*(1/np.sqrt(1-o.e**2)).clip(upper=2);q=(o.M/M1-1);au=(o.M*(o.P/365.25)**2)**(1/3)*215.03;r1=(1/co.aR.reindex(o.index)).where(co.good.reindex(o.index)==True).fillna((h.R1.reindex(o.index)/au).where(lambda x:x.between(.3*rs,.95*rs))).fillna(.6*rs);r2=(rs-r1).clip(lower=.05*rs,upper=r1);o['r1']=r1;o['tide']=n*.01*((15*q*(1+1.5*o.e**2+o.e**4/8)/(1-o.e**2)**5+(1+q)/(1-o.e**2)**2)*r1**5+(15/q*(1+1.5*o.e**2+o.e**4/8)/(1-o.e**2)**5+(1+1/q)/(1-o.e**2)**2)*r2**5)*yr   #(1+1.5*o.e**2)/(1-o.e**2)**5*yr
dw=1e-4;o['lever']=[(phi(np.hypot(c,s)*np.cos(np.arctan2(s,c)+dw),np.hypot(c,s)*np.sin(np.arctan2(s,c)+dw))-phi(c,s))/dw*P*1440 if c==c else np.nan for c,s,P in zip(o.ec,o.es,o.P)]     # min of interval per radian of omega
R=[]
for k,g in z[z.row_id.isin(o.index)].groupby('row_id'):
    t=g.t.values/365.25
    if len(g)<2 or np.ptp(t)<1: continue
    d=((g.ds-g.dp)/60).values;v=(g.ds_e**2+g.dp_e**2).values/3600+.03**2;X=np.c_[np.ones(len(t)),t-t.mean()];s2=0.
    for _ in range(40):
        w=1/(v+s2);C=np.linalg.inv((X.T*w)@X);c=C@(X.T@(w*d));r=d-X@c;s2=max(0.,s2+((w*r*r).sum()-(len(t)-2))/w.sum()) if len(t)>2 else 0.
    R.append((k,len(t),np.ptp(t),c[1],C[1,1]**.5,s2**.5,(((d-(d/v).sum()/(1/v).sum())**2/v).sum())/(len(t)-1)))
o=o.join(pd.DataFrame(R,columns=['row_id','n','span','slope','slope_e','extra','c2']).set_index('row_id'));o['pred']=o.lever*o.gr;o['pred_tide']=o.lever*o.tide
def fit(x,p,e):
    def nll(v): s=np.sqrt(e**2+np.exp(2*v[1]));return -(T.logpdf((x-v[0]*p)/s,3)-np.log(s)).sum()
    r=min((minimize(nll,[a0,l0],method='Nelder-Mead',options=dict(xatol=1e-3,fatol=1e-4,initial_simplex=[[a0,l0],[a0+.6,l0],[a0,l0+1]])) for a0 in(0,1) for l0 in(-5,-3)),key=lambda r:r.fun);return r.x[0],np.exp(r.x[1]),r.fun
def fit2(x,p,q,e):
    def nll(v): s=np.sqrt(e**2+np.exp(2*v[2]));return -(T.logpdf((x-v[0]*p-v[1]*q)/s,3)-np.log(s)).sum()
    r=min((minimize(nll,[a0,b0,-3],method='Nelder-Mead',options=dict(maxiter=2000,xatol=1e-3,fatol=1e-4,initial_simplex=[[a0,b0,-3],[a0+.5,b0,-3],[a0,b0+.5,-3],[a0,b0,-2]])) for a0 in(0,1) for b0 in(0,.7)),key=lambda r:r.fun);return np.r_[r.x[:2],np.exp(r.x[2]),r.fun]
def bt2(t): x,p,q,e,i=t;j=np.random.default_rng(i).integers(0,len(x),len(x));return fit2(x[j],p[j],q[j],e[j])[:2]
def bt(t): x,p,e,i=t;j=np.random.default_rng(i).integers(0,len(x),len(x));return fit(x[j],p[j],e[j])[0]
def fl(t): x,p,e,i=t;return fit(x,p*np.random.default_rng(1000+i).choice([-1,1],len(p)),e)[0]
if __name__=='__main__':
    print(len(o),'rows with both eclipses;',o.slope.notna().sum(),'timed a year or more apart')
    k=o.es_gaia.notna()&(o.es_gaia_e<.02)&o.es_len.notna()&(o.es_gaia.abs()<.6);u=o[k];print('e sin w, eclipse lengths against Gaia:',k.sum(),'rows, slope',round((u.es_len*u.es_gaia).sum()/(u.es_gaia**2).sum(),2),', same sign in',int((u.es_len*u.es_gaia>0)[u.es_gaia.abs()>.05].sum()),'of',int((u.es_gaia.abs()>.05).sum()),', median miss',round((u.es_len-u.es_gaia).abs().median(),3))
    G=o[o.slope.notna()&(o.slope_e<.4)&o.pred.notna()&o.e.between(.03,.85)&(o.es_gaia.notna()|(o.es_len.abs()>.06))]
    with Pool(4) as pool:
        def line(name,q,x='slope',B=100):
            w=(q[x].values,q.pred.values,q.slope_e.values);r=fit(*w);b=np.array(pool.map(bt,[(*w,i) for i in range(B)]));print(f'{name:58s}{len(q):4d} rows  scale {r[0]:5.2f} +- {(np.percentile(b,84)-np.percentile(b,16))/2:.2f}   extra scatter {r[1]:.3f} min/yr   2 dlnL {2*(-T.logpdf(q[x]/np.hypot(q.slope_e,r[1]),3)+np.log(np.hypot(q.slope_e,r[1]))).sum()-2*r[2]:.1f}',flush=True);return r
        L=G[G.pred_tide.abs()<.5*G.pred.abs()];line('tides under half of relativity',L);line('tides under 0.2 of relativity',G[G.pred_tide.abs()<.2*G.pred.abs()]);line('  Gaia e sin w',L[L.es_gaia.notna()]);line('    from DR4',L[L.from_dr4]);line('  e sin w from the eclipse lengths',L[L.es_gaia.isna()])
        line('  four or more sectors',L[L.n>=4]);line('  span over 4 yr',L[L.span>4]);line('  error under 0.05 min/yr',L[L.slope_e<.05]);line('  error over 0.05 min/yr',L[L.slope_e>=.05])
        line('tides over half of relativity',G[G.pred_tide.abs()>=.5*G.pred.abs()])
        print('\nrelativity and tides fitted side by side (tides in units of k2 = 0.01)')
        for name,q in(('all rows with tides under 3 times relativity',G[G.pred_tide.abs()<3*G.pred.abs()]),('  Gaia e sin w',G[(G.pred_tide.abs()<3*G.pred.abs())&G.es_gaia.notna()]),('  without the eight best rows',G[G.pred_tide.abs()<3*G.pred.abs()].assign(sn=lambda t:(t.pred/t.slope_e).abs()).sort_values('sn').iloc[:-8])):
            w=(q.slope.values,q.pred.values,q.pred_tide.values,q.slope_e.values);r=fit2(*w);b=np.array(pool.map(bt2,[(*w,i) for i in range(100)]));c=(np.percentile(b,84,0)-np.percentile(b,16,0))/2;r0=fit(w[0],w[2],w[3]);print(f'{name:58s}{len(q):4d} rows  relativity {r[0]:.2f} +- {c[0]:.2f}  tides {r[1]:.2f} +- {c[1]:.2f}  2 dlnL over tides alone {2*(r0[2]-r[3]):.1f}',flush=True)
        
        for nm,L_ in(('all',L),('Gaia e sin w',L[L.es_gaia.notna()])):
            w=(L_.slope.values,L_.pred.values,L_.slope_e.values);s=np.array(pool.map(fl,[(*w,i) for i in range(200)]));print('null ('+nm+'), signs at random, 200 times: mean %.2f, spread %.2f, largest %.2f'%(s.mean(),s.std(),abs(s).max()))
    from scipy.stats import binomtest
    print('\ndirection alone: a drift of the sign that a forward-turning orbit gives (e > 0.1; relativity, tides and a flat third body all turn an orbit forwards)')
    q=G[(G.e>.1)&(G.pred.abs()>.03)]
    for t in(0,1,2,3): u=q[q.slope.abs()>t*q.slope_e];n=int((u.slope*u.pred>0).sum());print(f'  drifts over {t} sigma: {n} of {len(u)} forward (chance {binomtest(n,len(u)).pvalue:.0e})')
    r=L[(L.pred.abs()/L.slope_e>1.5)].sort_values('slope_e');print('\nbest rows (minutes a year)');print(r[['P','e','es','ec','M','n','span','slope','slope_e','pred','pred_tide','set']].round(3).head(25).to_string())
    print('\nfastest departures from relativity + tides (over 5 sigma, 0.2 min/yr)');x=G[((G.slope-G.pred-G.pred_tide.clip(-1e9)).abs()/np.hypot(G.slope_e,.03)>5)&((G.slope-G.pred).abs()>.2)];print(x.assign(sig=((x.slope-x.pred)/np.hypot(x.slope_e,.03)))[['tic','P','e','es','ec','n','span','slope','slope_e','pred','pred_tide','c2','sig']].round(3).sort_values('sig',key=abs,ascending=False).to_string())
    o.drop(columns=['es_gaia_e']).round(6).to_csv(H+'turning.csv',lineterminator='\n')
