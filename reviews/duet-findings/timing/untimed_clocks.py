"""Eclipse clocks of the catalogue rows no timing sweep here covers: which of them run off a line, and do both eclipses go together?
Rows: every catalogue row with an epoch, three or more QLP sectors and a period of 0.3-60 d that is in none of timing/*sectors*.csv or etv-events.csv, and R1431 (untimed-clocks-*.csv, this script's own, aside).
sweep   QLP SAP flux of every sector (30-min bins, triples/extra-dips/search_all.py's cache: run that first). Per eclipse kind one trapezoid is fitted to all sectors together, each sector then moved in time against it
        (each eclipse over a line through its own flanks; sectors 14, 15, 80, 83, 85 corrected by time_offsets.py). A row counts when its primary is over 1.5 ppt and three sectors hold it at 0.5-1.8 of the common depth.
cubes   the rows named, timed again on the full-frame cubes of every sector 1-111 (3 x 3 px, cube WCS, cube times moved to the star: cube_retime.cube_lc), every eclipse by itself with one shape per kind and a free depth.
periods the straight clocks (reduced chi2 under 3, primary over 5 ppt): period and epoch from the sweep's primaries, kept where the table's period walks 40 min or more off them in the eight years 2019-2027, and tested
        on cube eclipses of sectors past 98 that the sweep does not hold.
joint   sector means of those cube times: one line for primaries and secondaries with an offset for each kind, then a parabola added; errors carry a 0.5-min floor and at least the scatter among a sector's eclipses.
Run from the repository root:  python3 reviews/duet-findings/timing/untimed_clocks.py sweep | cubes ROW ... | periods | joint      (sweep under a minute on 4 cores; cubes about 3 min for 20 rows, network)
Writes untimed-clocks-sectors.csv, untimed-clocks-events.csv (rows of other systems kept), untimed-clocks.csv, untimed-clocks-periods.csv; prints go to untimed-clocks-output.txt."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,pickle,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
from multiprocessing import Pool
from scipy.optimize import least_squares
from scipy.stats import chi2 as X2,fisher_exact
H=os.path.dirname(os.path.abspath(__file__));B=os.path.join(H,'..');sys.path[:0]=[os.path.join(B,'second-eclipsers'),H]
import search as S,time_offsets as TO
E=S.ephem();C=S.C;W3=os.path.join(H,'untimed-clocks-sectors.csv');EV=os.path.join(H,'untimed-clocks-events.csv')
trap=lambda x,d,T,ti:-d*np.clip((T/2-np.abs(x))/ti,0,1)
def timed():
    m=dict(zip(C.tic.astype(str),C.index));T=set()
    for f in glob.glob(os.path.join(H,'*sectors*.csv'))+[os.path.join(H,'etv-events.csv')]:
        if 'untimed-clocks' in f: continue
        d=pd.read_csv(f,dtype=str,low_memory=False);T|=set(d.tic.map(lambda x:m.get(str(x).split('.')[0]))) if 'tic' in d else set(d.review_id) if 'review_id' in d else set()
    return T
def one(a):
    r,tic,(P,T0,du,ps),L,ra,dec=a;out=[];h=(du if du==du and du>0 else np.clip(3.2*P**(1/3),2,16))/24
    for q,kind in((0,'p'),(ps if ps==ps else .5,'s')):
        W=min(max(1.6*h,.12),.24*P);W2=min(W+max(.6*h,.12),.45*P);dat=[]
        for _,s,t,f in L:
            f=f.astype(float);t=t-(TO.correction_min(np.full(len(t),s),t,ra,dec,tic=str(tic))/1440 if s in(14,15,80,83,85) else 0);n=np.round((t-T0)/P-q);x=t-T0-(n+q)*P;k=np.abs(x)<W2;xs,ys=[],[]
            for m in np.unique(n[k]):
                j=k&(n==m);X,Y=x[j],f[j];o=np.abs(X)>.8*h
                if (X[o]<0).sum()<2 or (X[o]>0).sum()<2 or (np.abs(X)<.5*h).sum()<2: continue
                xs.append(X);ys.append(Y/np.polyval(np.polyfit(X[o],Y[o],1),X)-1)
            if xs: dat.append((s,t.mean(),np.concatenate(xs),np.concatenate(ys),len(xs)))
        if len(dat)<3: continue
        sh=np.zeros(len(dat));gd=np.arange(-W*.6,W*.6,.004)
        for it in range(4):
            X=np.concatenate([d[2]-s for d,s in zip(dat,sh)]);Y=np.concatenate([d[3] for d in dat]);best=None
            for T in h*np.array([.4,.55,.7,.85,1.,1.15,1.3,1.6]):
                for fi in(.15,.3,.5):
                    m=trap(X,1,T,T*fi);dd=(m*Y).sum()/(m*m).sum() if (m*m).sum()>0 else 0;c=np.sum(np.abs(Y-dd*m))
                    if best is None or c<best[0]: best=(c,dd,T,T*fi)
            _,dd,T,ti=best;new=np.array([gd[np.argmin([np.sum(np.minimum((y-trap(x-g,dd,T,ti))**2,(.5*abs(dd)+1e-4)**2)) for g in gd])] for _,_,x,y,_ in dat]);sh=new-np.median(new) if it<3 else new
        for (s,tm,x,y,ne),g in zip(dat,sh):
            fg=np.linspace(g-.006,g+.006,25);g=fg[np.argmin([np.sum((y-trap(x-u,dd,T,ti))**2) for u in fg])];m=trap(x-g,1,T,ti);dm=(trap(x-g-.003,dd,T,ti)-trap(x-g+.003,dd,T,ti))/.006
            if (dm**2).sum()>0 and dd: out.append((r,tic,P,kind,s,tm,g*1440,np.std(y-dd*m)/np.sqrt((dm**2).sum())*1440,dd*1e3,T*24,(m*y).sum()/(m*m).sum()/dd,ne))
    return out
def sweep():
    D={};T=timed();J=[]
    for a in pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb')): D.setdefault(a[0],[]).append(a)
    for r in C.index:
        tic=int(C.tic[r])
        if (r not in T or r=='R1431') and tic in E and len(D.get(tic,[]))>=3 and .3<E[tic][0]<60: J.append((r,tic,E[tic],sorted(D[tic],key=lambda x:x[1]),float(C.ra_deg[r]),float(C.dec_deg[r])))
    with Pool(4) as p: d=pd.DataFrame([x for o in p.imap(one,J,chunksize=4) for x in o],columns='row_id tic P kind sector btjd oc_min err_min depth_ppt T14_h amp n'.split())
    d.round(5).to_csv(W3,index=False);w=pd.read_csv(os.path.join(B,'gaia-geometry','pm-walk-corrected.csv'),dtype={'gaia_dr3_source_id':str}).drop_duplicates('gaia_dr3_source_id').set_index('gaia_dr3_source_id').chi2_corrected;O=[]
    for r,g in d[d.kind=='p'].groupby('row_id'):
        g=g[(g.depth_ppt>1.5)&g.amp.between(.5,1.8)&(g.err_min<12)&(g.err_min>0)&(g.oc_min.abs()<.88*g.T14_h*60)]
        if len(g)<3: continue
        x=(g.btjd-g.btjd.mean())/1000;e=np.hypot(1.3*g.err_min,1);A=np.c_[np.ones(len(g)),x]/e.values[:,None];c=np.linalg.lstsq(A,g.oc_min/e,rcond=None)[0];O.append((r,g.depth_ppt.iloc[0],g.T14_h.iloc[0],len(g),((g.oc_min/e-A@c)**2).sum()/(len(g)-2),w.get(str(C.gaia_dr3_source_id[r]),np.nan)))
    o=pd.DataFrame(O,columns='row_id depth T14 n red walk'.split());q=o[(o.depth>15)&(o.T14<10)];print(len(J),'rows no sweep here has timed;',len(o),'with three timed sectors,',len(q),'of them over 15 ppt and under 10 h; median reduced chi2 about a line %.2f'%q.red.median());g=q[q.walk.notna()]
    n=[((g.red>=a)&(g.red<b)) for a,b in((0,2),(2,8),(8,1e9))]
    for t,k in zip(('under 2','2 to 8','over 8'),n): print(f'   reduced chi2 {t}: {k.sum()} rows with a corrected Gaia DR2-to-DR4 walk, {(g.walk[k]>25).sum()} of them walking at chi2 > 25')
    a,b=n[2],n[0];print('   over 8 against under 2, Fisher p %.1e'%fisher_exact([[(g.walk[a]>25).sum(),(g.walk[a]<=25).sum()],[(g.walk[b]>25).sum(),(g.walk[b]<=25).sum()]])[1]);print('   off a line by more than 4:',' '.join(f'{r.row_id}({r.red:.0f})' for r in q[q.red>4].sort_values('red',ascending=False).itertuples()))
def cubes(rows):
    a=sys.argv;sys.argv=a[:1];sys.path[:0]=[os.path.join(B,'ffi-pixels'),os.path.join(B,'novelty')];import cube_retime as CR;sys.argv=a
    from tess_stars2px import tess_stars2px_function_entry as tp;from multiprocessing.pool import ThreadPool
    def get(j):
        for _ in range(3):
            try: return CR.cube_lc(j[1],C.ra_deg[j[0]],C.dec_deg[j[0]])
            except Exception: pass
    J=[(r,int(s)) for r in rows for s in sorted(set(tp(int(C.tic[r]),C.ra_deg[r],C.dec_deg[r])[3])) if 1<=s<=111]
    with ThreadPool(12) as p: L=p.map(get,J,chunksize=1)
    K={r:{} for r in rows}
    for (r,s),x in zip(J,L):
        if x is not None: K[r][s]=x[:2]
    with Pool(4) as p: O=[x for o in p.map(events,K.items(),chunksize=1) for x in o]
    d=pd.DataFrame(O,columns='row_id kind sector cycle btjd oc_min err_min depth_ppt'.split())
    if os.path.exists(EV): o=pd.read_csv(EV);d=pd.concat([o[~o.row_id.isin(rows)],d])
    d['z']=d.row_id.str[1:].astype(int);d.sort_values(['z','kind','btjd']).drop(columns='z').round({'btjd':6,'oc_min':3,'err_min':3,'depth_ppt':2}).to_csv(EV,index=False)
def events(a):
    r,K=a;P,T0,_,ps=E[int(C.tic[r])];SW=pd.read_csv(W3);out=[]
    for q,k in((0,'p'),(ps if ps==ps else .5,'s')):
        g=SW[(SW.row_id==r)&(SW.kind==k)]
        if not len(g) or not 1.5<g.depth_ppt.iloc[0]: continue
        T=g.T14_h.iloc[0]/24;off={s:float(np.clip(o,-144,144))/1440 for s,o in zip(g.sector,g.oc_min)};ev=[]
        for s,(t,f) in sorted(K.items()):
            n=np.round((t-T0)/P-q)
            for m in np.unique(n):
                j=n==m;X=t[j]-T0-(m+q)*P;Y=f[j];w=np.abs(X-off.get(s,0))<1.3*T;X,Y=X[w],Y[w]
                if len(X)>7 and (X<-.55*T).sum()>1 and (X>.55*T).sum()>1 and (np.abs(X)<.3*T).sum()>1: ev.append((s,m,X,Y))
        if not ev: continue
        ss=sorted(set(e[0] for e in ev));ix=[ss.index(e[0]) for e in ev]
        def lin(X,Y,c0,p): b=trap(X-c0,1,p[0],p[1]*p[0]);A=np.c_[np.ones(len(X)),X,b];c=np.linalg.lstsq(A,Y,rcond=None)[0];return Y-A@c,c[2]
        def model(p):
            R=[]
            for (s,m,X,Y),i in zip(ev,ix): z=lin(X,Y,p[2+i],p)[0];sg=1.4826*np.median(np.abs(z))+1e-5;R.append(np.clip(z,-8*sg,8*sg)*min(1,np.sqrt(300/len(X))))
            return np.concatenate(R)
        p=min((least_squares(model,[T,ti]+[float(np.clip(off.get(s,0.),-.1,.1)) for s in ss],bounds=([.4*T,.05]+[-.12]*len(ss),[1.6*T,.5]+[.12]*len(ss)),x_scale=[.02,.1]+[.003]*len(ss),diff_step=1e-3) for ti in(.2,.45)),key=lambda u:u.cost).x;O=[]
        for (s,m,X,Y),i in zip(ev,ix):
            fn=lambda v:lin(X,Y,v[0],p)[0];fs=max(1e-4,np.median(np.abs(fn([p[2+i]]))));g0=min((least_squares(fn,[p[2+i]+d],x_scale=.003,diff_step=.02,loss='soft_l1',f_scale=fs) for d in(-.005,0,.005)),key=lambda z:z.cost).x[0]
            d=(fn([g0+.0015])-fn([g0-.0015]))/.003;O.append((r,k,s,int(m),T0+(m+q)*P+g0,g0*1440,np.std(fn([g0]))/np.sqrt((d*d).sum())*1440,1e3*lin(X,Y,g0,p)[1]))
        for s in ss:
            u=[x for x in O if x[2]==s and x[6]<15]
            if u: md=np.median([x[5] for x in u]);out+=[x for x in u if abs(x[5]-md)<max(5*x[6],6)]
    return out
def joint():
    d=pd.read_csv(EV);O=[]
    for r,D in d.groupby('row_id',sort=False):
        g=[]
        for (k,s),x in D.groupby(['kind','sector']):
            if np.median(x.depth_ppt)<3: continue
            v=1/(x.err_min**2+.09);g.append((k,s,x.btjd.mean(),(v*x.oc_min).sum()/v.sum(),np.hypot(max(v.sum()**-.5,x.oc_min.std(ddof=1)/np.sqrt(len(x)) if len(x)>1 else 0),.5)))
        g=pd.DataFrame(g,columns='k s t y e'.split())
        if g.s.nunique()<3: continue
        def fit(q):
            A=np.c_[g.k=='p',g.k=='s',(g.t-2900)/1000,((g.t-2900)/1000)**2].astype(float)[:,:4 if q else 3];A=A[:,np.abs(A).sum(0)>0]/g.e.values[:,None];c=np.linalg.lstsq(A,g.y/g.e,rcond=None)[0];return ((g.y/g.e-A@c)**2).sum(),len(g)-A.shape[1]
        a,b=fit(0),fit(1);O.append((r,int(C.tic[r]),C.eclipse_period_d[r],g.s.nunique(),*np.round(a,1),X2.sf(*a),*np.round(b,1)));print(f"{r} (TIC {int(C.tic[r])}, {C.eclipse_period_d[r]:.4f} d): line chi2 {a[0]:.1f} for {a[1]}, parabola {b[0]:.1f} for {b[1]}\n    "+'\n    '.join(n+': '+'  '.join(f'{2018+(x.t-1119.5)/365.25:.2f} {x.y:+.1f}+-{x.e:.1f}' for x in g[g.k==k].itertuples()) for k,n in(('p','primaries  '),('s','secondaries')) if (g.k==k).any()))
    pd.DataFrame(O,columns='row_id tic P n_sectors chi2_line dof_line p_line chi2_parabola dof_parabola'.split()).sort_values('chi2_line',ascending=False).to_csv(os.path.join(H,'untimed-clocks.csv'),index=False,float_format='%.6g')
def periods():
    d=pd.read_csv(W3);V=pd.read_csv(EV);O=[]
    for r,g in d[(d.kind=='p')&~d.row_id.isin(['R1039','R1778'])].groupby('row_id'):   # those two: their few eclipses allow other cycle counts (README, Host table)
        g=g[(g.depth_ppt>5)&g.amp.between(.5,1.8)&(g.err_min<12)&(g.err_min>0)]
        if len(g)<3 or g.btjd.max()-g.btjd.min()<365: continue
        P,T0=E[int(C.tic[r])][:2];n=np.round((g.btjd-T0)/P).values;t=n*P+T0+g.oc_min.values/1440;e=np.hypot(1.3*g.err_min.values,1)/1440;m=np.round(np.average(n,weights=e**-2));A=np.c_[np.ones(len(n)),n-m]/e[:,None]
        c=np.linalg.lstsq(A,t/e,rcond=None)[0];v=np.linalg.inv(A.T@A);red=((t/e-A@c)**2).sum()/(len(n)-2);Pt=C.eclipse_period_d[r];dr=(c[1]-Pt)/c[1]*2922*1440
        if red<3 and abs(dr)>40 and abs(c[1]/Pt-1)<.001 and abs(c[1]-Pt)>5*np.sqrt(v[1,1]*max(red,1)): O.append((r,int(C.tic[r]),Pt,c[1],np.sqrt(v[1,1]*max(red,1)),c[0],np.sqrt(v[0,0]*max(red,1)),len(n),np.ptp(g.btjd)/365.25,red,dr))
    o=pd.DataFrame(O,columns='row_id tic P_table P P_err T0_btjd T0_err n_sectors span_yr red_chi2 drift_8yr_min'.split());o.to_csv(os.path.join(H,'untimed-clocks-periods.csv'),index=False,float_format='%.9g');print(o.round(6).to_string(index=False))
    for r in o.row_id:
        k=o[o.row_id==r].iloc[0]
        for x in V[(V.row_id==r)&(V.kind=='p')&(V.sector>98)].itertuples():
            n=round((x.btjd-k.T0_btjd)/k.P);print(f'   held out: {r} sector {x.sector}, BTJD {x.btjd:.4f} +- {x.err_min:.1f} min: {(x.btjd-k.T0_btjd-n*k.P)*1440:+.1f} min from this clock (its error {np.hypot(k.T0_err,n*k.P_err)*1440:.1f}), {(x.btjd-k.T0_btjd-n*k.P_table)*1440:+.1f} at the table period')
if __name__=='__main__': {'sweep':sweep,'joint':joint,'periods':periods}[sys.argv[1]]() if sys.argv[1]!='cubes' else cubes(sys.argv[2:])
