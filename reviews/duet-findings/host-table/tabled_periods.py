"""Tabled eclipse periods against TESS's own eclipses: which rows of catalogue/systems-table.csv walk off their eclipses by hours?
cand     every row whose period was fitted somewhere in this catalogue (FITS below); those fits that sit 2 h or more per eight years off the table, and are not in ledger.csv already, are timed afresh
measure  every primary of those rows on the QLP SAP light curves (sectors 1-98, trapezoid per eclipse, network), found inside a window wide enough for either period
fit      one line per row through its primaries (cycle count grown outward from the middle eclipse); kept when the line is unique, holds four fifths of the eclipses with an rms under 10 min over two sectors and 30 cycles or more and
         three eclipses or more (or is met by the held-out test), and the table walks 1 h or more, and six times its error, in eight years. Compared with the ground periods of novelty/public-ledger/claims.csv where the star is there
heldout  the kept rows' eclipses in the full-frame cubes of sectors 99-111 (cube_retime.cube_lc), which no fit here holds: distance from the new line and from the tabled period run from the middle of the QLP eclipses
Run from the repository root:  python3 reviews/duet-findings/host-table/tabled_periods.py cand | measure | fit | heldout     (measure about 6 min, heldout about 2 min, both network; needs numpy, pandas, scipy, astropy, tess-point 0.9.5.post1)
Writes tabled-periods-candidates.csv, tabled-periods-events.csv, tabled-periods-all.csv, tabled-periods.csv, tabled-periods-heldout.csv; prints go to tabled-periods-output.txt."""
import os,sys,glob,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
from types import SimpleNamespace as N
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','');sys.path[:0]=[D+'long-orbits',D+'timing',D+'ffi-pixels',D+'novelty']
c=pd.read_csv(D+'../../catalogue/systems-table.csv',dtype=str).set_index('row_id');PT=pd.to_numeric(c.eclipse_period_d.str.extract(r'([\d.]+)')[0])
F=lambda n:os.path.join(H,'tabled-periods'+n+'.csv')
trap=lambda t,p:1+p[4]+p[5]*(t-p[0])-p[1]*np.clip((p[2]/2-np.abs(t-p[0]))/(p[3]*p[2]/2),0,1)
def cand():
    l=pd.read_csv(D+'ledger.csv',dtype=str);l=l[l.column.str.contains('period',case=False,na=False)&~l.evidence.str.contains('tabled-periods',na=False)];led=set(l.id.str.split('-').str[0]);L=[]
    fs={'masses/companions/companions.csv':'P','masses/companions/fits.csv':'P','masses/inverted/sides.csv':'P','masses/beaming/beaming.csv':'P','triples/switch-search-sectors.csv':'P_fit','timing/etv-sweep-fewsector.csv':'P','timing/apsidal-survey.csv':'P_fit','timing/apsidal-sap-events.csv':'P_fit','triples/switch-ffi-2026.csv':'P'}
    for f in sorted(glob.glob(D+'timing/etv-sweep-*.csv')):
        if 'P_fit' in pd.read_csv(f,nrows=1): fs[f.replace(D,'')]='P_fit'
    for f,k in fs.items():
        d=pd.read_csv(D+f,dtype=str,low_memory=False);i='row_id' if 'row_id' in d else 'review_id';d=d.drop_duplicates(i);t=next((x for x in('T0','T0_fit','t0') if x in d),None)
        for r,p,z in zip(d[i],pd.to_numeric(d[k],errors='coerce'),pd.to_numeric(d[t],errors='coerce') if t else [np.nan]*len(d)): L.append((r,f.split('/')[-1],p,z))
    L=pd.DataFrame(L,columns='row f P T0'.split());L['Pt']=L.row.map(PT);L['d']=(L.Pt-L.P)/L.P;L=L[L.d.notna()&(L.d.abs()<.01)];bad=L[(L.d*2922*24).abs()>2];rows=sorted(set(bad.row)-led);o=[]
    for r in rows:
        g=bad[bad.row==r];a=L[L.row==r];t=a[a.T0.notna()&(a.T0>1000)&(a.T0<6000)]
        if len(t): o.append((r,PT[r],g.P.median(),t.T0.iloc[0],'|'.join(g.f.unique())))
    pd.DataFrame(o,columns='row Ptab Pc T0 src'.split()).to_csv(F('-candidates'),index=False);print(f'{L.row.nunique()} rows with a fitted period; {len(rows)} with one 2 h or more per eight years off the table and not in the ledger, {len(o)} of them with an epoch')
def go(r):
    import qlp
    P,E=r.Ptab,r.T0;dp=max(abs(r.Ptab-r.Pc),0);du=(r.du if r.du==r.du else np.clip(3*P**(1/3),2,14))/24;out=[]
    try: L=qlp.allsec(int(r.tic))
    except Exception: return out
    for s,(t,f) in L.items():
        if len(t)<30: continue
        f=f/np.nanmedian(f)
        for n in range(int(np.ceil((t.min()-E)/P-.05)),int(np.floor((t.max()-E)/P+.05))+1):
            tp=E+n*P;H=min(.35*P,1.5*dp*abs(n)+.35);W=H+1.3*du+.25;m=abs(t-tp)<W
            if m.sum()<20: continue
            tt,ff=t[m],f[m];best=None
            for t0 in np.arange(tp-H,tp+H+.01,max(du/4,.03)):
                k=abs(tt-t0)<du/2;o=(abs(tt-t0)>.75*du)&(abs(tt-t0)<.75*du+max(.8*du,.25));a=(o&(tt<t0)).sum();b=(o&(tt>t0)).sum()
                if k.sum()<3 or a<3 or b<3: continue
                dd=.5*(np.median(ff[o&(tt<t0)])+np.median(ff[o&(tt>t0)]))-np.median(ff[k])
                if best is None or dd>best[0]: best=(dd,t0)
            if best is None or best[0]<=0: continue
            k=abs(tt-best[1])<1.3*du+.25;tt,ff=tt[k],ff[k]
            try: q=least_squares(lambda p:trap(tt,p)-ff,[best[1],best[0],du*1.1,.5,0,0],bounds=([best[1]-du,0,.03,.05,-.5,-.5],[best[1]+du,1.,3*du+.1,1,.5,.5]),loss='soft_l1',f_scale=.002,x_scale=[.05,.01,.1,.2,.01,.01])
            except Exception: continue
            sd=max(1.48*np.median(abs(trap(tt,q.x)-ff)),2e-5);C=np.linalg.pinv(q.jac.T@q.jac)*sd**2;e=np.sqrt(C[0,0])*1440
            k=abs(tt-q.x[0])<q.x[2]/2;dt=np.median(np.diff(tt));cov=k.sum()*dt/q.x[2]
            if q.x[1]/sd*np.sqrt(k.sum())>8 and cov>.8 and min((tt<q.x[0]-q.x[2]/2).sum(),(tt>q.x[0]+q.x[2]/2).sum())>3: out.append((r.row,s,n,q.x[0],e,q.x[1]*1e3,q.x[2]*24))
    return out
def measure():
    o=pd.read_csv(F('-candidates'));o['tic']=o.row.map(c.tic);o['du']=pd.to_numeric(o.row.map(c.primary_duration_h),errors='coerce')
    with Pool(4) as p: R=[a for l in p.imap(go,[N(**d) for d in o.to_dict('records')]) for a in l]
    pd.DataFrame(R,columns='row sector n t err_min depth T14'.split()).round({'t':6,'err_min':3,'depth':3,'T14':3}).to_csv(F('-events'),index=False);print(len(o),'rows,',len(R),'eclipses')
def fit():
    o=pd.read_csv(F('-candidates')).set_index('row');d=pd.read_csv(F('-events'));out=[]
    for r,g in d.groupby('row'):
        Pt=o.Ptab[r];Pc=o.Pc[r];med=np.median(np.sort(g.depth)[len(g)//3:]);g=g[(g.depth>.55*med)&(g.depth<1.7*med)&(g.err_min<20)].sort_values('t')
        if len(g)<2: out.append((r,'few',len(g)));continue
        t=g.t.values;e=np.hypot(g.err_min.values,1.5)/1440;best=[]
        for P0,tag in((Pt,'tab'),(Pc,'cand')):
            co=None;P=P0;i0=np.argmin(abs(t-np.median(t)));k=np.ones(len(t),bool)
            # grow outward: period refined as baseline grows
            T0=t[i0];order=np.argsort(abs(t-T0));use=[i0]
            for i in order[1:]:
                n=np.round((t[i]-T0)/P);
                if abs(t[i]-T0-n*P)<.12*P**.5+.05: use.append(i)
                u=np.array(use);nn=np.round((t[u]-T0)/P)
                if np.ptp(nn)>0:
                    q=np.polyfit(nn,t[u],1,w=1/e[u])
                    if abs(q[0]/P0-1)<.006 and np.ptp(nn)>=3: P,T0=q[0],q[1]
            nn=np.round((t-T0)/P);res=(t-T0-nn*P)*1440;s=max(1.48*np.median(abs(res)),3);k=abs(res)<6*s
            if np.ptp(nn[k])<2: continue
            q,cv=np.polyfit(nn[k],t[k],1,w=1/e[k],cov='unscaled');res=(t-np.polyval(q,nn))*1440;rms=np.sqrt(np.mean(res[k]**2));chi=np.sum((res[k]/1440/e[k])**2)/max(k.sum()-2,1)
            best.append((k.sum(),-rms,q[0],np.sqrt(cv[0,0])*max(1,chi**.5),q[1],chi,np.ptp(nn[k]),tag,g.sector[k].nunique(),np.ptp(t[k])))
        if not best: out.append((r,'nofit',len(g)));continue
        b=max(best,key=lambda x:(x[0],x[1]))
        alt=[x for x in best if abs(x[2]-b[2])>5*np.hypot(x[3],b[3])+1e-7]
        n8=2922/b[2]
        out.append((r,'ok',len(g),b[0],b[8],int(b[6]),b[9],Pt,b[2],b[3],(Pt-b[2])*n8*24,b[3]*n8*24,-b[1],b[5],b[7],len(alt),med,c.confidence[r],c.period_source[r],c.gaia_orbit_period_d[r],c.eclipse_period_d[r],b[4]))
    q=pd.DataFrame(out,columns='row st n nfit nsec cyc span P_tab P P_err h8 h8_err rms rchi tag nalt depth conf src P_gaia Pstr T0'.split());q.drop(columns=['tag','src','Pstr']).to_csv(F('-all'),index=False,float_format='%.7g')
    k=q[(q.st=='ok')&(q.h8.abs()>1)&(q.nalt==0)&(q.nsec>=2)&(q.nfit>=.8*q.n)&(q.rms<10)&(q.h8.abs()>6*q.h8_err)&((abs(q.P_tab-q.P)*q.cyc)<.1*q.P)].copy()
    w=pd.read_csv(D+'novelty/public-ledger/claims.csv',dtype=str);w=w[w.list.str.contains('ASAS-SN')].drop_duplicates('id').set_index('id');k['P_ground']=pd.to_numeric(k.row.map(c.gaia_dr3_source_id).map(w.period_d));k['P_ground_err']=pd.to_numeric(k.row.map(c.gaia_dr3_source_id).map(w.period_err_d))
    ho=pd.read_csv(F('-heldout')) if os.path.exists(F('-heldout')) else pd.DataFrame(columns=['row']);k['n_heldout']=k.row.map(ho.groupby('row').size()).fillna(0).astype(int)
    k=k[(((k.nfit>=3)&(k.cyc>=30))|(k.n_heldout>0))&(k.depth>5)];k=k.reindex(k.h8.abs().sort_values(ascending=False).index)
    for x in('oc_new_min','oc_tab_min'): k['heldout_'+x]=k.row.map(ho.groupby('row')[x].median()) if len(ho) else np.nan
    k=k[~(k.heldout_oc_new_min.abs()>.5*k.heldout_oc_tab_min.abs())]
    k[['row','conf','nfit','nsec','cyc','span','P_tab','P','P_err','h8','h8_err','rms','T0','depth','P_gaia','P_ground','P_ground_err','n_heldout','heldout_oc_new_min','heldout_oc_tab_min']].to_csv(F(''),index=False,float_format='%.8g')
    print(len(q),'rows timed,',(q.st=='ok').sum(),'on a line;',len(k),'walk 1 h or more in eight years');print(k[['row','nfit','nsec','cyc','P_tab','P','P_err','h8','h8_err','rms','P_ground','P_ground_err','n_heldout','heldout_oc_new_min','heldout_oc_tab_min']].round({'P':6,'P_err':6,'h8':2,'h8_err':2,'rms':1,'heldout_oc_new_min':1,'heldout_oc_tab_min':0}).to_string(index=False))
def heldout():
    a=sys.argv;sys.argv=a[:1];import cube_retime as CR;sys.argv=a
    from tess_stars2px import tess_stars2px_function_entry as tp
    q=pd.read_csv(F('-all')).set_index('row');rows=[r for r in q.index if q.st[r]=='ok' and abs(q.h8[r])>1 and q.nalt[r]==0 and q.nsec[r]>=2 and q.rms[r]<10 and q.nfit[r]>=.8*q.n[r] and abs(q.h8[r])>6*q.h8_err[r]];ra=c.ra_deg.astype(float);de=c.dec_deg.astype(float);ev=pd.read_csv(F('-events'))
    S=tp(list(range(len(rows))),[ra[r] for r in rows],[de[r] for r in rows]);jobs=[(rows[i],int(s)) for i,s in zip(S[0],S[3]) if 99<=s<=111];print(len(jobs),jobs)
    def f(j):
        try: return j,CR.cube_lc(j[1],ra[j[0]],de[j[0]])
        except Exception as e: return j,repr(e)[:80]
    out=[]
    with ThreadPoolExecutor(12) as p:
        for (r,s),L in p.map(f,jobs):
            if L is None or isinstance(L,str): print(r,s,L);continue
            t,y=L[:2];g=ev[(ev.row==r)];T=g.T14.median()/24;d=g.depth.median()/1e3;P,T0,Pt=q.P[r],q.T0[r],q.P_tab[r];tm=g.t.median();nm=round((tm-T0)/P)
            for n in range(int(np.ceil((t.min()-T0)/P)),int((t.max()-T0)/P)+1):
                t1=T0+n*P;t2=T0+nm*P+(n-nm)*Pt;H=abs(t2-t1)+.15;m=abs(t-t1)<H+1.5*T;tt,yy=t[m],y[m]
                if len(tt)<20: continue
                yy=yy/np.median(yy);b=None
                for t0 in np.arange(t1-H,t1+H,.02):
                    k=abs(tt-t0)<T/2;o=~(abs(tt-t0)<.7*T)
                    if k.sum()<4 or (o&(tt<t0)).sum()<4 or (o&(tt>t0)).sum()<4: continue
                    try: x=np.median(yy[o])-np.median(yy[k])
                    except: continue
                    if b is None or x>b[0]: b=(x,t0)
                if b is None: continue
                z=least_squares(lambda p:trap(tt,p)-yy,[b[1],max(b[0],1e-3),T,.5,0,0],bounds=([b[1]-T,0,.4*T,.05,-.5,-.5],[b[1]+T,1,1.8*T,1,.5,.5]),loss='soft_l1',f_scale=.002,x_scale=[.05,.01,.1,.2,.01,.01]).x
                sd=1.48*np.median(abs(trap(tt,z)-yy));sn=z[1]/sd*np.sqrt((abs(tt-z[0])<z[2]/2).sum())
                if sn<10 or z[1]<.4*d: continue
                out.append((r,s,n,z[0],z[1]*1e3,z[2]*24,(z[0]-t1)*1440,(z[0]-t2)*1440,sn));print(*[a if isinstance(a,(str,int)) else round(float(a),3) for a in out[-1]],flush=True)
    pd.DataFrame(out,columns='row sector n t depth T14 oc_new_min oc_tab_min sn'.split()).to_csv(F('-heldout'),index=False,float_format='%.7g')
if __name__=='__main__': {'cand':cand,'measure':measure,'fit':fit,'heldout':heldout}[sys.argv[1]]()
