"""second_looks.py's question for the catalogue's rows whose period is Gaia's because TESS saw each kind of eclipse once: QLP's light to sector 98 and the full-frame cubes of sectors 99-111, on Gaia's dates.
`uncounted` asks it of the stars that the reviews of December 23, 25 and 26 left out because they showed one eclipse, or were held as unsure (second-looks-uncounted.csv, -output.txt).
Rows that already have a period in host-table/gaia-only-*.csv or spherex/periods.csv are asked too, as a test.   python3 reviews/duet-findings/edge-on/second_looks_rows.py > reviews/duet-findings/edge-on/second-looks-rows-output.txt   (writes second-looks-rows.csv; 5 min)"""
import os,sys,re,glob,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'unseen',H]
import second_looks as K;from common import *;H=os.path.dirname(os.path.abspath(__file__))+'/'
from concurrent.futures import ThreadPoolExecutor
def rows():
    A=[]
    for f in sorted(glob.glob(H+'../../2026-12-2*/host-stars.csv')):
        h=pd.read_csv(f,low_memory=False)
        if 'period_status' not in h or 'duration_h' not in h: continue
        k=h[h.period_status.astype(str).str.contains("period is Gaia's")];A.append(k)
    a=pd.concat(A).copy();m=a.period_status.str.extract(r'at ([\d.]+) \+- ([\d.]+) d').astype(float);a['gaia_period'],a['gaia_period_error']=m[0],m[1]
    return a.assign(hours=pd.to_numeric(a.duration_h),depth=pd.to_numeric(a.depth_ppt)/1e3,epoch_btjd=pd.to_numeric(a.epoch_btjd))[['review_id','tic','ra_deg','dec_deg','gaia_g_mag','gaia_period','gaia_period_error','epoch_btjd','hours','depth']].dropna().drop_duplicates('tic')
def uncounted():
    u=pd.read_csv(H+'../spherex/uncounted-stars.csv').rename(columns=dict(ra='ra_deg',dec='dec_deg',phot_g_mean_mag='gaia_g_mag',gaia='gaia_period',gaia_err='gaia_period_error',duration_h='hours',row_id='review_id'));u['epoch_btjd']=u.depths.str.extract(r'reference ([\d.]+)').astype(float);u['depth']=u.depth_ppt/1e3;A=[u]
    for b in('2026-12-25-edge-on-appointments','2026-12-26-wide-appointments'):
        d=pd.read_csv(H+f'../../{b}/excluded.csv',low_memory=False);d=d[d.outcome.str.startswith(('held','plausible'))&~d.tic.isin(u.tic)&d.epoch_btjd.notna()&d.duration_h.notna()&d.depth_ppt.notna()].copy()
        e=pd.read_csv(H+f'../../{b}/host-stars.csv').period_status.astype(str).str.extract(r'at ([\d.]+) \+- ([\d.]+) d').astype(float).dropna();d['gaia_period']=d.gaia_period_days
        d['gaia_period_error']=[np.quantile((e[1]/e[0]**2)[abs(np.log(e[0]/min(p,400)))<.4],.8)*p*p for p in d.gaia_period];A.append(d.assign(review_id='T'+d.tic.astype(str),hours=d.duration_h,depth=d.depth_ppt/1e3))
    a=pd.concat(A);p=H+'second-looks-gaia-dr3.csv';need=a[a.ra_deg.isna()]
    if len(need) and not os.path.exists(p):
        sys.path.insert(0,H+'../masses/companions');import gaia_dr3 as D;D.G.COL=['source_id','ra','dec','phot_g_mean_mag'];D.G.fetch([int(q) for q in need.gaia_dr4],40).to_csv(p,index=False,lineterminator='\n')
    if len(need): g=pd.read_csv(p).drop_duplicates('source_id').set_index('source_id');m=a.gaia_dr4.astype('int64');a['ra_deg']=a.ra_deg.fillna(m.map(g.ra));a['dec_deg']=a.dec_deg.fillna(m.map(g.dec));a['gaia_g_mag']=a.gaia_g_mag.fillna(m.map(g.phot_g_mean_mag))
    return a[['review_id','tic','ra_deg','dec_deg','gaia_g_mag','gaia_period','gaia_period_error','epoch_btjd','hours','depth']].dropna(subset=['ra_deg','epoch_btjd','hours','depth','gaia_period']).drop_duplicates('tic')
def known():
    D={}
    for f,c in(('host-table/gaia-only-periods.csv','P'),('host-table/gaia-only-refined.csv','period_d'),('spherex/periods.csv',None)):
        d=pd.read_csv(H+'../'+f);c=c or [q for q in('P','period','period_d') if q in d][0]
        for r,p in zip(d.row_id,pd.to_numeric(d[c],errors='coerce')):
            if p==p: D[r]=(p,f.split('/')[-1])
    u=pd.read_csv(H+'../spherex/uncounted-judged.csv')
    for r in u[u.repeats.astype(str)=='True'].itertuples(): D[r.row_id]=(r.P,'uncounted-judged.csv')
    return D
if __name__=='__main__':
    U=sys.argv[1:]==['uncounted'];nm='uncounted' if U else 'rows';x=uncounted() if U else rows();T,Q=looks(x.tic,x.ra_deg,x.dec_deg);J=[];C=[];KN=known()
    for r in x.to_dict('records'):
        k=set()
        for s in sorted({int(q) for q in Q[T==r['tic']]}&set(S)):
            for q in range(int((S[s][0]-r['epoch_btjd'])/r['gaia_period'])-1,int((S[s][1]-r['epoch_btjd'])/r['gaia_period'])+2):
                e=r['epoch_btjd']+q*r['gaia_period'];h=4*r['gaia_period_error']*abs(q)+1
                if e+h>S[s][0] and e-h<S[s][1]: k.add(s)
        J.append((r,sorted(s for s in k if s<NEW),0));C+=[(int(r['tic']),s,r['ra_deg'],r['dec_deg']) for s in k if s>=NEW]
    print(len(x),'rows;',len(C),'star-sectors of new images',flush=True)
    with ThreadPoolExecutor(48) as p: list(p.map(lambda a:K.qlp.get(*a),[(int(r['tic']),s) for r,k,_ in J for s in k]))
    with ProcessPoolExecutor(4) as p: R=pd.DataFrame(list(p.map(K.job,J,chunksize=3)))
    d=R.merge(x,on='tic',suffixes=('','_t'));cub=cubes(C,f'second-looks-{nm}-cubes.pkl');O=[]
    for r in d.itertuples():
        o=dict(row_id=r.review_id,tic=r.tic,g=r.gaia_g_mag,gaia_period=r.gaia_period,gaia_period_error=r.gaia_period_error,note=r.note)
        if r.note=='ok':
            o.update(t0=r.t0,depth=r.depth,length_h=r.w)
            if getattr(r,'P',np.nan)==getattr(r,'P',np.nan) and r.miss==0: o.update(P=r.P,t2=r.t2,n=r.n,sn=r.sn,ratio=r.ratio,where=f'sector {r.sector:.0f}')
            Z_=[]
            for (t,s),v in cub.items():
                if t!=r.tic: continue
                a,y=v;y=np.asarray(y,float);k=np.isfinite(a)&np.isfinite(y)&(y>.02)&(y<2);l=[(s,a[k],y[k]/np.median(y[k]),1.)];P,e=(o['P'],.1*r.w/24/abs(o['n'])) if 'P' in o else (r.gaia_period,r.gaia_period_error)
                for n in range(int((S[s][0]-r.t0)/P)-1,int((S[s][1]-r.t0)/P)+2):
                    c=r.t0+n*P;h=min(3*e*abs(n)+.3*r.w/24,.15*P)
                    if c+h<S[s][0] or c-h>S[s][1]: continue
                    b,_,sh=K.scan(l,c-h,c+h,r.w/24,r.ing)
                    if b is None: continue
                    if b[0]>8 and .6<b[2]/r.depth<1.4 and b[4]<.2*r.depth: Z_.append((n,b[1],b[0],b[2]/r.depth,s))
                    elif 'P' in o and sh>.6 and b[2]+3*b[3]<.4*r.depth: o['empty_new']=s
            if Z_:
                n,t2,sn,q,s=max(Z_,key=lambda z:abs(z[0]));o['new_images']=f'sector {s}, {t2:.3f}, {q:.2f} of the depth'
                if 'P' not in o: o.update(P=(t2-r.t0)/n,t2=t2,n=n,sn=sn,ratio=q,where=f'sector {s}')
        if r.review_id in KN: o['known_P'],o['known_from']=KN[r.review_id]
        O.append(o)
    o=pd.DataFrame(O);o['dsig']=(o.P-o.gaia_period)/o.gaia_period_error;o.to_csv(H+f'second-looks-{nm}.csv',index=False,lineterminator='\n',float_format='%.9g');pd.set_option('display.width',260)
    print(o.note.value_counts().to_dict(),'; period found',o.P.notna().sum(),'; of them known before',(o.P.notna()&o.known_P.notna()).sum(),', new',(o.P.notna()&o.known_P.isna()).sum(),'; known but not found here',(o.P.isna()&o.known_P.notna()).sum())
    print(o[o.P.notna()][[c for c in ['row_id','tic','g','gaia_period','P','dsig','n','sn','ratio','where','new_images','empty_new','known_P','known_from'] if c in o]].round(4).to_string())
