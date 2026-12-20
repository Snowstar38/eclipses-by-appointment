"""Eclipse durations of the December 19 additions across TESS epochs: which pairs are tilting?
For every addition in reviews/2026-12-19-dr4-adjudication/host-stars.csv with a tabled duration and two or more QLP
sectors to 98 (857 stars), each sector's primaries (QLP SAP flux from MAST's public bucket, quality 0, trend from the
out-of-eclipse light) are fitted together with an exposure-averaged trapezoid (free shift, depth, T14, flat part).
Noise is calibrated on sectors less than 40 d apart, where nothing physical changes; sectors within 60 d form an
epoch, and a star is flagged when its epochs' T14 disagree at p < 1e-4 and by more than 5%.
python3 additions_duration_sweep.py -> additions-duration-sweep.csv, additions-duration-sweep-output.txt
(downloads about 1.8 GB of light curves to ~/.cache/eba-qlp-sweep)
The December 20 additions (R2921-R3284):  python3 additions_duration_sweep.py --table ../../2026-12-20-orbit-recheck/host-stars.csv
  --sectors-from ../../2026-12-20-orbit-recheck/timing/phot.csv --tag dec20
-> additions-duration-sweep-dec20.csv, additions-duration-sweep-dec20-output.txt"""
import csv, os, numpy as np, multiprocessing as mp, json, warnings, urllib.request, concurrent.futures as cf
from astropy.io import fits
from scipy.optimize import least_squares
from scipy.ndimage import median_filter
warnings.filterwarnings('ignore')
HERE=os.path.dirname(os.path.abspath(__file__)); CACHE=os.path.expanduser('~/.cache/eba-qlp-sweep')
import sys
TABLE=os.path.join(HERE,sys.argv[sys.argv.index('--table')+1]) if '--table' in sys.argv else os.path.join(HERE,'..','..','2026-12-19-dr4-adjudication','host-stars.csv')
TAG='-'+sys.argv[sys.argv.index('--tag')+1] if '--tag' in sys.argv else ''
R=list(csv.DictReader(open(TABLE,encoding='utf-8')))
if '--sectors-from' in sys.argv:   # a table whose 'sectors' is a count: take the sector list from another file's sectors_data
    SEC={r['tic']:r['sectors_data'] for r in csv.DictReader(open(os.path.join(HERE,sys.argv[sys.argv.index('--sectors-from')+1]),encoding='utf-8'))}
    for r in R: r['sectors']=SEC.get(r['tic'],'')
B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
def get(j):
    tic,s=j; p=f'{CACHE}/{tic}-{s}.fits'
    if os.path.exists(p): return
    t=f'{tic:016d}'
    for v in ('v01','v02'):
        try: open(p,'wb').write(urllib.request.urlopen(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=60).read()); return
        except Exception: pass
def exptime(s): return 1800/86400 if s<=26 else (600/86400 if s<=55 else 200/86400)
SUB=np.linspace(-0.4,0.4,5)
def trap(x,tc,dep,T14,Tf):
    a=np.abs(x-tc); z=np.ones_like(x); z[a<=Tf/2]=1-dep; m=(a>Tf/2)&(a<T14/2); z[m]=1-dep*(T14/2-a[m])/max((T14-Tf)/2,1e-5); return z
def model(x,p,ex):
    xs=(x[:,None]+SUB[None,:]*ex).ravel(); return trap(xs,*p[:4]).reshape(len(x),len(SUB)).mean(1)*(p[4]+p[5]*x)
def star(r):
    tic=int(r['tic']); P=float(r['period_days']); T0=float(r['epoch_btjd']); D=float(r['duration_h'])/24
    ph2=float(r['secondary_phase']) if r['secondary_phase'] else None
    out=[]
    for s in [int(s) for s in r['sectors'].split('|') if s and int(s)<=98]:
        try:
            d=fits.getdata(f'{CACHE}/{tic}-{s}.fits',1)
            ok=np.isfinite(d['TIME'])&np.isfinite(d['SAP_FLUX'])&(d['QUALITY']==0); t=d['TIME'][ok]; y=d['SAP_FLUX'][ok]/np.nanmedian(d['SAP_FLUX'][ok])
        except Exception: continue
        if len(t)<100: continue
        n=np.round((t-T0)/P); x=t-(T0+n*P)
        m=np.abs(x)>0.8*D+0.05
        if ph2 is not None:
            n2=np.round((t-T0)/P-ph2); m&=np.abs(t-(T0+(n2+ph2)*P))>0.8*D+0.05
        if m.sum()<50: continue
        k=max(int((3*D)/np.median(np.diff(t)))|1,5)
        tr=np.interp(t,t[m],median_filter(y[m],k,mode='nearest')); yy=y/tr
        w=np.abs(x)<1.5*D
        nin=np.sum(np.abs(x)<D/2)
        if w.sum()<15 or nin<8 or len(set(n[np.abs(x)<D/2]))<1: continue
        # need both ingress and egress covered
        if np.sum((x>-D/2)&(x<-D/6))<3 or np.sum((x<D/2)&(x>D/6))<3: continue
        ex=exptime(s)
        try:
            rr=least_squares(lambda p: yy[w]-model(x[w],p,ex),[0,0.05,D,D*0.3,1,0],bounds=([-0.3*D,0,0.3*D,0,0.9,-1],[0.3*D,0.9,2*D,1.5*D,1.1,1]))
        except Exception: continue
        s2=np.sum(rr.fun**2)/max(w.sum()-6,1); J=rr.jac
        try: e=np.sqrt(np.abs(np.diag(np.linalg.pinv(J.T@J)*s2)))
        except Exception: continue
        out.append(dict(sector=s,t=float(np.mean(t)),T14=float(rr.x[2]*24),eT14=float(e[2]*24),depth=float(rr.x[1]*1e3),edepth=float(e[1]*1e3),ncyc=int(len(set(n[np.abs(x)<D/2])))))
    return r['review_id'],tic,P,out
OUT=[]
def say(*a):
    s=' '.join(str(x) for x in a); print(s); OUT.append(s)
if __name__=='__main__':
    os.makedirs(CACHE,exist_ok=True)
    rows=[r for r in R if len([s for s in r['sectors'].split('|') if s and int(s)<=98])>=2 and r['duration_h']]
    with cf.ThreadPoolExecutor(48) as ex: list(ex.map(get,[(int(r['tic']),int(s)) for r in rows for s in r['sectors'].split('|') if s and int(s)<=98]))
    with mp.Pool(4) as pool: res=pool.map(star,rows,chunksize=8)
    say(len(res),'stars,',sum(len(o) for *_,o in res),'sector fits')
    # adjacent-sector calibration
    z=[];rel=[]
    for rid,tic,P,o in res:
        o=sorted(o,key=lambda a:a['t'])
        for a,b in zip(o,o[1:]):
            if b['t']-a['t']<40 and a['depth']>5 and b['depth']>5:
                z.append((b['T14']-a['T14'])/np.hypot(a['eT14'],b['eT14'])); rel.append((b['T14']-a['T14'])/((a['T14']+b['T14'])/2))
    z=np.array(z); rel=np.array(rel)
    say('adjacent pairs',len(z),'robust sd of z %.2f'%(1.4826*np.median(np.abs(z))),'robust sd of rel %.4f'%(1.4826*np.median(np.abs(rel))), 'frac |z|>5: %.3f'%np.mean(np.abs(z)>5))
    SC=1.4826*np.median(np.abs(z)); FL=1.4826*np.median(np.abs(rel))/np.sqrt(2)
    out=[]
    for rid,tic,P,o in res:
        o=[a for a in o if a['depth']>5 and a['eT14']<1]
        if len(o)<2: continue
        o=sorted(o,key=lambda a:a['t'])
        # epochs: group sectors within 60 d
        ep=[[o[0]]]
        for a in o[1:]:
            (ep[-1].append(a) if a['t']-ep[-1][-1]['t']<60 else ep.append([a]))
        if len(ep)<2: continue
        E=[]
        for g in ep:
            T=np.array([a['T14'] for a in g]); e=np.hypot(np.array([a['eT14'] for a in g])*SC, FL*T)
            wv=1/e**2; m=np.sum(T*wv)/wv.sum(); E.append((np.mean([a['t'] for a in g]),m,1/np.sqrt(wv.sum()),np.median([a['depth'] for a in g])))
        E=np.array(E); w=1/E[:,2]**2; mu=np.sum(E[:,1]*w)/w.sum(); chi=np.sum(((E[:,1]-mu)/E[:,2])**2); dof=len(E)-1
        span=(E[:,1].max()-E[:,1].min())/mu
        out.append((rid,tic,P,len(E),chi/dof,span,E))
    out.sort(key=lambda a:-a[4])
    from scipy.stats import chi2 as C2
    n=len(out); say('stars with >=2 epochs',n)
    sig=[a for a in out if C2.sf(a[4]*(a[3]-1),a[3]-1)<1e-4 and a[5]>0.05]
    say('significant (p<1e-4, span>5%):',len(sig))
    for a in sig[:60]:
        say(f"{a[0]} TIC {a[1]} P {a[2]:.3f} epochs {a[3]} chi2/dof {a[4]:.1f} span {a[5]*100:.0f}% | "+' '.join(f"{2014.0+ (e[0]+2457000-2456658.5)/365.25:.1f}:{e[1]:.2f}h/{e[3]:.0f}" for e in a[6]))
    
    
    with open(os.path.join(HERE,f'additions-duration-sweep{TAG}.csv'),'w',newline='') as fo:
        W=csv.writer(fo); W.writerow(['review_id','tic','period_days','epochs','chi2_per_dof','T14_span_frac','epoch_btjd|T14_h|err_h|depth_ppt'])
        for a in out: W.writerow([a[0],a[1],round(a[2],6),a[3],round(a[4],2),round(a[5],3),' '.join(f"{e[0]:.1f}|{e[1]:.3f}|{e[2]:.3f}|{e[3]:.1f}" for e in a[6])])
    open(os.path.join(HERE,f'additions-duration-sweep{TAG}-output.txt'),'w').write('\n'.join(OUT)+'\n')
