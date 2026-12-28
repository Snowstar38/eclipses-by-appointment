"""Eclipses that the wide companion takes part in, looked for in every QLP sector (1-98, raw flux) of the rows R4139-R6098 whose Gaia period is over 3 times the eclipses'.
  fetch LO HI   QLP light of rows R<LO>-R<HI> from MAST's public bucket to ~/.cache/duet-hidden (about 2 min per 1,000 rows)
  short         extra-dips/search.py's hunt for lone dips of 2-16 h                  -> crossings-short.csv
  long          level drops of 0.35-3 d, own eclipses cut out, against 1.2 d of light on both sides, over 8 times its scatter; the running medians of the other search erase these -> crossings-long.csv
  whole         the same search with the pair's mean eclipse divided out, and with a gap or a sector's end allowed close by: `long` passes over crossings that fall on an eclipse or near an end -> crossings-whole.csv
All lists hold scattered light and asteroids; they were read by eye, and stars.py takes up the real ones.   python3 reviews/duet-findings/triples/hidden-pairs/crossings.py STEP   (from the repository root; needs tess-point)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,io,glob,time,pickle,importlib.util,warnings,urllib.request,urllib.error,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
H=os.path.dirname(os.path.abspath(__file__))+'/';O=os.path.expanduser('~/.cache/duet-hidden/');os.makedirs(O,exist_ok=True);B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
sys.path.insert(0,H+'../../second-eclipsers');import search as S
sp=importlib.util.spec_from_file_location('lone',H+'../extra-dips/search.py');SD=importlib.util.module_from_spec(sp);sp.loader.exec_module(SD)
C=S.C.reset_index().drop_duplicates('tic').set_index('tic')
def get(tic,s):
    t=f'{tic:016d}'
    for v in('v01','v02'):
        for _ in range(3):
            try: return urllib.request.urlopen(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=30).read()
            except urllib.error.HTTPError: break
            except Exception: time.sleep(.5)
def star(tic):
    """{sector: (camera, time, raw flux over its median)}"""
    from tess_stars2px import tess_stars2px_function_entry as X
    p=f'{O}{tic}.pkl'
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    r=X(0,C.ra_deg[tic],C.dec_deg[tic]);D={};Z=sorted({(int(s),int(c)) for s,c in zip(r[3],r[4]) if 1<=s<=98})
    with ThreadPoolExecutor(12) as e: R=list(e.map(lambda s:(s,get(tic,s[0])),Z))
    for (s,c),b in R:
        if b is None: continue
        d=fits.open(io.BytesIO(b))[1].data;q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);k=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0)
        if k.sum()>300: D[s]=(c,t[k],(f[k]/np.median(f[k])).astype('f4'))
    pickle.dump(D,open(p,'wb'));return D
def grab(t): star(t)
def own(): 
    E=S.ephem();J=[int(os.path.basename(p)[:-4]) for p in glob.glob(O+'*.pkl')];return E,[j for j in J if j in E and C.gaia_orbit_period_d.get(j,0)/E[j][0]>3]
def short(a):
    tic,e=a;D=[]
    for s,(c,t,f) in sorted(star(tic).items()): b=np.floor(t*48).astype(int);b-=b[0];n=np.bincount(b);g=n>0;D.append((s,np.bincount(b,t)[g]/n[g],np.bincount(b,f.astype(float))[g]/n[g]))
    S.load=lambda *a:iter(D)
    try: return SD.one((tic,None,e)) if D else []
    except Exception: return []
def long(a):
    tic,(P,T0,du,ps)=a;L=[]
    for s,(cam,t,f) in sorted(star(tic).items()):
        f=f.astype(float);h=(du if du==du else 4)/24*.75;ph=lambda q:np.abs(((t-T0)/P-q+.5)%1-.5)*P;m=(ph(0)<h)|(ph(ps if ps==ps else .5)<h*1.2);t1,f1=t[~m],f[~m];b=np.floor(t1*12).astype(int);b-=b[0];n=np.bincount(b);g=n>=np.median(n[n>0])*.4;tt=(np.bincount(b,t1)/np.maximum(n,1))[g];ff=(np.bincount(b,f1)/np.maximum(n,1))[g]
        if len(tt)<120: continue
        for w in(.35,.7,1.4,3.):
            for x in tt[::2]:
                i=np.abs(tt-x)<w/2;l=(tt<x-w/2-.15)&(tt>x-w/2-1.2);r=(tt>x+w/2+.15)&(tt<x+w/2+1.2)
                if i.sum()<.5*w*12 or l.sum()<6 or r.sum()<6: continue
                ml,mr=np.median(ff[l]),np.median(ff[r]);sg=1.48*np.median(np.abs(np.r_[ff[l]-ml,ff[r]-mr]))+3e-4;dep=min(ml,mr)-np.median(ff[i])
                if dep>8*sg and dep>3*abs(ml-mr) and dep>.003: L.append((tic,s,cam,x,w,dep*1e3,dep/sg))
    out=[];d=pd.DataFrame(L,columns='tic sector camera time width_d depth_ppt sn'.split())
    for s,g in d.groupby('sector'):
        while len(g): r=g.loc[g.sn.idxmax()];out.append(tuple(r));g=g[np.abs(g.time-r.time)>r.width_d/2+g.width_d/2+.2]
    return out
def whole(a):
    """drops of 0.35-3 d anywhere, the pair's own mean eclipse of the sector divided out instead of cut out; one side of 0.17 d of light is enough where the other has half a day"""
    tic,(P,T0,du,ps)=a;L=[]
    for s,(cam,t,f) in sorted(star(tic).items()):
        f=f.astype(float);ph=((t-T0)/P)%1;k=(ph*60).astype(int);tr=pd.Series(f).rolling(max(5,int(1.5/np.median(np.diff(t)))),center=True,min_periods=5).median().values;y=f/tr;n=(np.bincount(k,minlength=60)>=6) if P<9 else np.zeros(60,bool);M=np.array([np.median(y[k==j]) if n[j] else 1. for j in range(60)]);f=f/np.minimum(1,np.interp(ph,(np.arange(-1,61)+.5)/60,np.r_[M[-1],M,M[0]]))
        b=np.floor(t*12).astype(int);b-=b[0];n=np.bincount(b);g=n>=np.median(n[n>0])*.4;tt=(np.bincount(b,t)/np.maximum(n,1))[g];ff=np.array([np.median(f[b==j]) for j in np.where(g)[0]])
        if len(tt)<120: continue
        for w in(.35,.7,1.4,3.):
            for x in tt[::2]:
                i=np.abs(tt-x)<w/2;l=(tt<x-w/2-.1)&(tt>x-w/2-1.2);r=(tt>x+w/2+.1)&(tt<x+w/2+1.2);a_,b_=l.sum(),r.sum()
                if i.sum()<.5*w*12 or min(a_,b_)<2 or max(a_,b_)<6: continue
                ml,mr=np.median(ff[l]),np.median(ff[r]);sg=1.48*np.median(np.abs(np.r_[ff[l]-ml,ff[r]-mr] if min(a_,b_)>5 else ff[l]-ml if a_>b_ else ff[r]-mr))+3e-4;dep=min(ml,mr)-np.median(ff[i])
                if dep>8*sg and dep>3*abs(ml-mr) and dep>.004: L.append((tic,s,cam,x,w,dep*1e3,dep/sg))
    out=[];d=pd.DataFrame(L,columns='tic sector camera time width_d depth_ppt sn'.split())
    for s,g in d.groupby('sector'):
        while len(g): r=g.loc[g.sn.idxmax()];out.append(tuple(r));g=g[np.abs(g.time-r.time)>r.width_d/2+g.width_d/2+.2]
    return out
if __name__=='__main__':
    st=sys.argv[1]
    if st=='fetch':
        n=pd.to_numeric(C.row_id.str.extract(r'^R(\d+)')[0]);J=C.index[(n>=int(sys.argv[2]))&(n<=int(sys.argv[3]))&C.ra_deg.notna()]
        with Pool(5) as p: p.map(grab,[int(j) for j in J],chunksize=4)
        sys.exit()
    E,J=own()
    with Pool(4) as p: A=[x for r in p.imap_unordered(dict(short=short,long=long,whole=whole)[st],[(j,E[j]) for j in J],chunksize=8) for x in r]
    d=pd.DataFrame(A,columns='tic sector sn time width_h depth_ppt noise_ppt phase rise_sn covered repeats other_max_ppt'.split() if st=='short' else 'tic sector camera time width_d depth_ppt sn'.split());w=.15 if st=='short' else .6
    d['shared']=[((d.sector==s)&(np.abs(d.time-t)<w)&(d.tic!=k)).sum() for s,t,k in zip(d.sector,d.time,d.tic)];d.insert(0,'row_id',d.tic.map(C.row_id));d['P']=d.tic.map(lambda t:E[t][0]);d['gaia_P']=d.tic.map(C.gaia_orbit_period_d)
    k=d[(d.sn>8)&(d.sn>1.7*d.rise_sn)&(d.shared<3)&(d.covered>=1)] if st=='short' else d[d.shared<2]
    k.sort_values(['row_id','time']).round(3).to_csv(H+f'crossings-{st}.csv',index=False);print(len(J),'rows;',len(d),'dips,',len(k),'kept in',k.row_id.nunique(),'rows')
