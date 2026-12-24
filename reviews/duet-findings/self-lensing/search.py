"""Self-lensing white dwarfs among the main appointment search's single-lined orbits: does the star brighten when Gaia's orbit puts the unseen companion in front of it?
A companion of mass M in front of a star of radius R1 at separation a adds 2 (R_E/R1)^2 of light, R_E^2 = 4GMa/c^2, less the (R_wd/R1)^2 it hides, for as long as a transit lasts.
sample  main-search SB1 rows that are not giants, R1 < 2.6 Rsun, Gaia minimum companion 0.3-1.45 Msun, no catalogue eclipse, pulse over 100 ppm for the larger of that mass and 0.6 Msun (yield/main-search-yield.csv)
fetch   their TESS-SPOC full-frame light curves (PDCSAP, sectors 1-90, 30-min bins) into ~/.cache/self-lensing (network, about 4 min, 5,900 files)
search  per star, box means against both flanks on a 1-h grid (dips 5 sigma under a running median dropped first), summed over the orbit's cycles in the window of each conjunction: brightening with the companion in front (A), fading
        with it behind (B), the period free within Gaia's 3 sigma. The same window moved to up to eight other phases gives each star's own noise -> search.csv
report  passes, the share of windows A that beat their star's own noise windows, and how many transiting white dwarfs the search would see -> output.txt
cubes TIC ...  the same box at the found ephemeris on the full-frame cubes of every sector through 111 (network) -> cubes.csv
Run from the repository root:  python3 reviews/duet-findings/self-lensing/search.py sample | fetch | search | report | cubes 382044802 219411265      (numpy, pandas, scipy, astropy, tess-point 0.9.5.post1)"""
import os,sys,io,warnings,urllib.request,urllib.error,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','');CA=os.path.expanduser('~/.cache/self-lensing/');os.makedirs(CA,exist_ok=True);F=lambda n:os.path.join(H,n)
Q=lambda:pd.read_csv(F('sample.csv')).set_index('tic')
sep=lambda r:(((np.clip(r.R1,.7,1.6)+np.maximum(r.M2,.6))*(r.period/365.25)**2)**(1/3))*215.03
def sample():
    from tess_stars2px import tess_stars2px_function_entry as tp
    y=pd.read_csv(D+'yield/main-search-yield.csv');g=pd.read_csv(D+'../2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv');kn=set(pd.read_csv(D+'../../catalogue/systems-table.csv',dtype=str).tic)
    d=y.merge(g[['tic','source_id','nss_solution_type','period','period_error','t_periastron','eccentricity','eccentricity_error','arg_periastron','semi_amplitude_primary','ra','dec','Tmag']],on='tic')
    q=d[(d.nss_solution_type=='SB1')&(~d.giant)&(d.R1<2.6)&d.M2.between(.3,1.45)&(~d.catalogued.astype(bool))&(~d.found.astype(bool))&(~d.tic.astype(str).isin(kn))].copy()
    m=np.maximum(q.M2,.6);q['pulse_ppm']=(2*4*2.12e-6*m*sep(q)/q.R1**2-(.0127*(m/.6)**-.33/q.R1)**2)*1e6;q=q[q.pulse_ppm>100].sort_values('pulse_ppm',ascending=False)
    z=tp(q.tic.values,q.ra.values,q.dec.values);s=pd.DataFrame({'t':z[0],'s':z[3]}).query('0<s<112').groupby('t').s.apply(lambda v:' '.join(map(str,v)));q['sectors']=q.tic.map(s)
    q[['tic','source_id','Tmag','R1','M2','pulse_ppm','period','period_error','t_periastron','eccentricity','eccentricity_error','arg_periastron','semi_amplitude_primary','ra','dec','sectors']].to_csv(F('sample.csv'),index=False,float_format='%.8g');print(len(q),'stars')
B='https://stpubdata.s3.amazonaws.com/mast/hlsp/tess-spoc/'
def one(a):
    from astropy.io import fits
    tic,s=a;t=f'{tic:016d}'
    for v in('v1',):
        u=f'{B}s{s:04d}/target/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_tess-spoc_tess_phot_{t}-s{s:04d}_tess_v1_lc.fits'
        for k in range(3):
            try: b=urllib.request.urlopen(u,timeout=30).read();break
            except urllib.error.HTTPError: b=None;break
            except Exception: b=None
        if b: break
    if not b: return s,None
    try: d=fits.open(io.BytesIO(b))[1].data
    except Exception: return s,None
    q=d['QUALITY'];T=d['TIME'];o=[]
    ok=np.isfinite(T)&np.isfinite(d['PDCSAP_FLUX'])&(q==0)
    if ok.sum()<100: return s,None
    f=d['PDCSAP_FLUX'][ok].astype(float);T=T[ok];k=np.floor(T*48).astype(int);u,i=np.unique(k,return_inverse=True)
    order=np.argsort(i,kind='stable');cut=np.searchsorted(i[order],np.arange(len(u)+1))
    return s,np.array([[T[order[a:b]].mean(),np.median(f[order[a:b]]),b-a] for a,b in zip(cut[:-1],cut[1:])],dtype=np.float64)
def star(a):
    tic,S=a;p=f'{CA}{tic}.npz'
    if os.path.exists(p): return 0
    with ThreadPoolExecutor(16) as x: r=[(s,z) for s,z in x.map(one,[(tic,s) for s in S if s<=90]) if z is not None]
    np.savez_compressed(p,**{str(s):z for s,z in r});return len(r)
def fetch():
    q=Q()
    with Pool(4) as p: print(sum(p.imap_unordered(star,[(int(t),[int(s) for s in v.split()]) for t,v in q.sectors.dropna().items()])),'light curves')
def tconj(P,e,w,Tp,which):
    nu=(np.pi/2 if which=='A' else -np.pi/2)-w;E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2));return Tp+P/2/np.pi*(E-e*np.sin(E))
def scores(z,T):
    out=[]
    for s in z.files:
        d=z[s];n=d[:,2]>=.5*np.median(d[:,2]);t,f=d[n,0],d[n,1]
        if len(t)<200: continue
        f=f/np.median(f)
        for _ in range(2):   # drop dips: points 5 sigma under a 1.3-d running median
            from scipy.ndimage import median_filter
            y=f-median_filter(f,63,mode='nearest');sg=1.48*np.median(abs(y));k=(y>-5*sg)&(y<12*sg+.004);t,f=t[k],f[k]
        # clip outliers against running median of 1.5 d
        g=np.arange(t[0]+.05,t[-1],1/24.);F=max(T,.25);c=np.concatenate([[0],np.cumsum(f)]);c2=np.concatenate([[0],np.cumsum(t)])
        def mean(a,b):
            i,j=np.searchsorted(t,a),np.searchsorted(t,b);n=j-i;return np.where(n>0,(c[j]-c[i])/np.maximum(n,1),np.nan),n
        m,n0=mean(g-T/2,g+T/2);l,n1=mean(g-T/2-.1*T-F,g-T/2-.1*T);r,n2=mean(g+T/2+.1*T,g+T/2+.1*T+F)
        ok=(n0>=.75*T*48)&(n1>=.6*F*48)&(n2>=.6*F*48);x=(m-(l+r)/2)[ok]*1e6
        if ok.sum()<50: continue
        sd=1.48*np.median(abs(x-np.median(x)));sd=max(sd,15)
        out.append(np.c_[g[ok],x,np.full(ok.sum(),sd),np.full(ok.sum(),int(s))])
    return np.vstack(out) if out else None
q0=Q() if os.path.exists(F("sample.csv")) else None
hw=pd.read_csv(D+'gaia-errors/fable51-window-halfwidths.csv');HW={(r.tic,r.conjunction):(r.sigma_cycle0_corr_vec_d) for r in hw.itertuples()}
def go(tic):
    r=q0.loc[tic];z=np.load(f'{CA}{tic}.npz');P,sP=r.period,r.period_error;a=sep(r)
    T=np.clip(P/np.pi*r.R1/a*.92,.1,.7);S=scores(z,T)
    if S is None: return None
    t,x,sd,sec=S.T
    # leave out noisy stretches: neighbours within 1 d with |x| beyond 6 sd or 2500 ppm
    bad=abs(x)>np.maximum(2500,6*sd)
    tb=t[bad]
    if len(tb):
        i=np.clip(np.searchsorted(tb,t),1,len(tb)-1) if len(tb)>1 else np.zeros(len(t),int)
        near=np.minimum(abs(t-tb[i]),abs(t-tb[np.maximum(i-1,0)]))<.3;ok=~near
    else: ok=np.ones(len(t),bool)
    if ok.sum()<100: return None
    t,x,sd=t[ok],x[ok],sd[ok];w=1/sd**2
    e=r.eccentricity;om=np.radians(r.arg_periastron);out=[tic,P,T*24,r.R1,r.M2,r.pulse_ppm,r.Tmag,e,len(set(sec))]
    s0A=HW.get((tic,'A'),.5);s0B=HW.get((tic,'B'),.5)
    N=int((t.max()-t.min())*24)+3;WG=np.zeros(N);XG=np.zeros(N);k=np.round((t-t.min())*24).astype(int);WG[k]=w;XG[k]=x
    T0={'A':tconj(P,e,om,r.t_periastron+389.,'A'),'B':tconj(P,e,om,r.t_periastron+389.,'B')}
    nP=max(1,int(np.ceil(3*sP*70/(T/4))));Ps=P+3*sP*np.arange(-nP,nP+1)/nP
    def win(tc,s0,sg):
        best=(-9,);h=int(np.ceil((3*s0+.1)*24));off=np.arange(-h,h+1,2)
        for Pi in Ps:
            n=np.arange(np.ceil((t.min()-tc)/Pi)-1,(t.max()-tc)/Pi+1);kk=np.round((tc+n*Pi-t.min())*24).astype(int)[:,None]+off[None,:]
            good=(kk>=0)&(kk<N);kk=np.where(good,kk,0);ww=np.where(good,WG[kk],0);xx=XG[kk];W=ww.sum(0);cn=(ww>0).sum(0)
            A=(ww*xx).sum(0)/np.maximum(W,1e-12);ch=(ww*(xx-A)**2).sum(0);v=np.where((cn>=2)&(ch<2.5*(cn-1)+4),sg*A*np.sqrt(W),-9);j=int(np.argmax(v))
            if v[j]>best[0]: best=(v[j],A[j],int(cn[j]),off[j]/24,Pi,ch[j],tc+off[j]/24)
        return best if len(best)>1 else (np.nan,)*7
    out+=list(win(T0['A'],s0A,1))+list(win(T0['B'],s0B,-1))
    # nulls: windows moved away from both conjunctions
    dAB=((T0['B']-T0['A'])/P)%1;nul=[];nd=[]
    for f in np.arange(.08,.95,.1):
        if min(abs(f-dAB),1-abs(f-dAB))*P<6*max(s0A,s0B)*.5+1.5 or min(f,1-f)*P<1.5+3*s0A: continue
        nul.append(win(T0['A']+f*P,s0A,1)[0]);nd.append(win(T0['A']+f*P,s0B,-1)[0])
    out+=[np.nanmax(nul) if nul else np.nan,np.nanmean(nul) if nul else np.nan,len(nul),np.nanmax(nd) if nd else np.nan]
    return out
C='tic P T_h R1 M2 amp Tmag e nsec'.split()+[a+b for a in('A_','B_') for b in('sn','amp','n','off','P','chi','T0')]+['nullmax','nullmean','nnull','nullBmax']
def search():
    with Pool(4) as p: o=pd.DataFrame([a for a in p.imap(go,[int(t) for t in q0.index if os.path.exists(f'{CA}{t}.npz')],chunksize=8) if a],columns=C)
    o.sort_values('A_sn',ascending=False).to_csv(F('search.csv'),index=False,float_format='%.7g');print(len(o))
def report():
    from scipy.stats import binomtest
    o=pd.read_csv(F('search.csv'));q=q0;o['sig']=(o.A_amp/o.A_sn).abs();o['ratio']=o.A_amp/o.amp;thr=np.maximum(1.15*o.nullmax,4.5);L=[];say=lambda *a:L.append(' '.join(map(str,a)))
    say(len(q),'stars in the sample,',len(o),'with light at a conjunction; noise windows per star',round(o.nnull.mean(),1),', best of them S/N',round(o.nullmax.median(),2),'in the median')
    p=o[(o.A_sn>thr)&o.ratio.between(.4,5)&(o.nnull>=2)];say('\nwindow A over 4.5 and 1.15 times the star\'s best noise window, amplitude 0.4-5 times the predicted:');say(p[['tic','P','Tmag','R1','M2','amp','A_sn','A_amp','A_n','A_off','B_sn','B_amp','B_off','nullmax']].round(2).to_string(index=False))
    b=o[(o.nnull>=3)&(o.tic!=382044802)];n=int((b.A_sn>b.nullmax).sum());e=(1/(b.nnull+1)).sum();say(f'\nwindow A is the best of its star\'s windows in {n} of {len(b)} stars without TIC 382044802, {e:.0f} expected by chance (p {binomtest(n,len(b),e/len(b)).pvalue:.3f})')
    r=q.loc[o.tic];pt=(r.R1/sep(r)*(1+r.eccentricity*np.sin(np.radians(r.arg_periastron)))/(1-r.eccentricity**2)).values;ok=((o.amp/o.sig>thr)&(o.nnull>=2)).values
    say(f'chance of a transit summed over the {len(o)} stars {np.nansum(pt):.1f}; over the {ok.sum()} where the predicted pulse would pass {np.nansum(pt*ok):.1f}');print('\n'.join(L));open(F('output.txt'),'w').write('\n'.join(L)+'\n')
def cubes(ids):
    a=sys.argv;sys.argv=a[:1];sys.path[:0]=[D+x for x in('timing','ffi-pixels','novelty')];import cube_retime as CR;sys.argv=a
    o=pd.read_csv(F('search.csv')).set_index('tic');J=[(t,int(s)) for t in ids for s in q0.sectors[t].split()];out=[]
    def f(j):
        try: return j,CR.cube_lc(j[1],q0.ra[j[0]],q0.dec[j[0]])
        except Exception: return j,None
    with ThreadPoolExecutor(12) as p:
        for (t,s),Z in p.map(f,J):
            if Z is None: continue
            tt,y=Z[:2];r=o.loc[t];T=r.T_h/24;W=max(T,.25);dt=np.median(np.diff(tt))
            def box(c):
                m=abs(tt-c)<T/2;l=(tt>c-.6*T-W)&(tt<c-.6*T);h=(tt<c+.6*T+W)&(tt>c+.6*T);return (np.median(y[m])-(np.median(y[l])+np.median(y[h]))/2)*1e6 if m.sum()*dt>.75*T and min(l.sum(),h.sum())*dt>.6*W else np.nan
            x=np.array([box(c) for c in np.arange(tt[0],tt[-1],1/24.)]);sd=1.48*np.nanmedian(abs(x-np.nanmedian(x)))
            for k,T0,P in(('A',r.A_T0,r.A_P),('B',r.B_T0,r.B_P)):
                if T0==T0: out+=[(t,s,k,T0+n*P,box(T0+n*P),sd) for n in range(int(np.ceil((tt[0]-T0)/P)),int((tt[-1]-T0)/P)+1)]
    e=pd.DataFrame(out,columns='tic sector side btjd ppm err'.split()).dropna();e.to_csv(F('cubes.csv'),index=False,float_format='%.6g')
    for (t,k),g in e.groupby(['tic','side']):
        for n,h in(('sectors 1-86',g[g.sector<87]),('sectors 87-111',g[g.sector>=87])):
            if len(h): v=h.err**-2;m=(v*h.ppm).sum()/v.sum();print(t,k,n,f'{m:+.0f} +- {v.sum()**-.5:.0f} ppm, {len(h)} passages, chi2 {((h.ppm-m)**2*v).sum():.1f}')
if __name__=='__main__': cubes([int(a) for a in sys.argv[2:]]) if sys.argv[1]=='cubes' else {'sample':sample,'fetch':fetch,'search':search,'report':report}[sys.argv[1]]()
