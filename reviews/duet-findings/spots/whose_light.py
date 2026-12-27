"""Whose light carries the rotation wave?  For every row with a clean wave (sync.py's cut on rotation.csv) one sector's full-frame cube: the wave is fitted to each pixel of an 11 x 11 stamp at the phase it has in the middle 7 x 7, and the
place where the wave is strongest is set against the star's own place (cube WCS).  A wave more than 1.5 pixels (32 arcsec) from the star is a neighbour's.
Run from the repository root:  python3 reviews/duet-findings/spots/whose_light.py   (network, about 10 min; writes whose-light.csv);  python3 reviews/duet-findings/spots/whose_light.py show > reviews/duet-findings/spots/whose-light-output.txt   (and other-star.csv, the rows sync.py and fast_spins.py leave out)"""
import os,sys,warnings;warnings.filterwarnings('ignore');os.environ['OMP_NUM_THREADS']='1';import numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));F=H+'/..'
def tools():
    global FW,X,TC
    for p in (F+'/ffi-pixels',F+'/timing',F+'/../2026-12-19-dr4-fold-review/scripts'): sys.path.insert(0,p)
    import ffi_wcs as FW,pix as X,tess_cube as TC,urllib3,functools
    kw=dict(maxsize=44,retries=urllib3.Retry(4,backoff_factor=.5,status_forcelist=(500,502,503)),ca_certs=os.environ.get('SSL_CERT_FILE') or os.environ.get('REQUESTS_CA_BUNDLE'));px=os.environ.get('HTTPS_PROXY');N=urllib3.ProxyManager(px,**kw) if px else urllib3.PoolManager(**kw)      # connections kept open, headers read in large pieces
    def raw(u,a,b):
        r=N.request('GET',u,headers={'Range':f'bytes={a}-{b-1}'},timeout=60)
        if r.status not in(200,206): raise OSError(r.status)
        return r.data
    big=functools.lru_cache(400)(lambda u,k:raw(u,k*2**18,(k+1)*2**18))
    def small(u,a,b):
        if b-a>2880: return raw(u,a,b)
        k=a//2**18;x=big(u,k)[a-k*2**18:b-k*2**18];return x if len(x)==b-a else x+big(u,k+1)[:b-a-len(x)]
    X.get=raw;TC.get=small;TC.layout=functools.lru_cache(60)(TC.layout);t0=TC.times;TC.times=lambda u,L:_T(u,L,t0)
def _T(u,L,f,C={}):
    if u not in C: C[u]=f(u,L)
    return C[u]
def rows():
    C=pd.read_csv(F+'/../../catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');r=pd.read_csv(H+'/rotation.csv').set_index('row_id');q=r[(r.quality>.6)&(r.Prot<12)&(r.amplitude>.0008)&(r.sectors>1)].copy()
    for a,b in(('tic','tic'),('ra','ra_deg'),('dec','dec_deg'),('T','tess_mag')): q[a]=C[b].reindex(q.index)
    from tess_stars2px import tess_stars2px_function_entry as S2
    i,_,_,s,*_=S2(np.arange(len(q)),q.ra.values,q.dec.values);d=pd.DataFrame({'i':i,'s':s}).query('27<=s<=98').groupby('i').s.apply(list);q['secs']=[d.get(k,[]) for k in range(len(q))];return q.reset_index()
def design(u,g,P):
    A=[f(2*np.pi*u*k/P) for f in(np.cos,np.sin) for k in(1,2)]
    for j in np.unique(g): i=g==j;A+=[i*1.,i*(u-u[i].mean())/10]
    return np.array(A).T
def one(r):
    O=[];n=len(r.secs)
    for s in sorted({r.secs[n//2],r.secs[-1]} if n else []):
        try:
            loc=FW.locate(s,r.ra,r.dec)
            if not loc: continue
            cam,ccd,col,row=loc[0];L=X.layout(s,cam,ccd);c0,r0=int(round(col))-X.H,int(round(row))-X.H;cube=X.cutout(L,r0,c0);LL=TC.layout(L['url']);T=TC.times(L['url'],LL);t=(T['TSTART']+T['TSTOP'])/2;ok=(np.asarray(T.get('DQUALITY',np.zeros(len(t))))==0)&np.isfinite(cube).all(axis=(0,1))&np.isfinite(t)
            c=cube[:,:,ok].astype(float);t=t[ok];b=max(1,int(.0417/np.median(np.diff(t))));m=len(t)//b*b;c=c[:,:,:m].reshape(c.shape[0],c.shape[1],-1,b).mean(3);t=t[:m].reshape(-1,b).mean(1)          # hour bins
            M=np.median(c,2);c=c-np.median(c[M<=np.percentile(M,25)],axis=0);M=np.median(c,2);h=X.H;tot=c[h-3:h+4,h-3:h+4].sum((0,1));u=t-t[0];g=np.r_[True,np.diff(t)>.5].cumsum();z=tot/np.median(tot)-1
            k0=z>np.percentile(z,8)-3*np.std(z[np.abs(z-np.median(z))<3*1.48*np.median(np.abs(z-np.median(z)))]);k0&=np.array([min(np.sum(g==j),99)>40 for j in g]);best=None
            for P in np.linspace(.9,1.1,21)*r.Prot:
                A=design(u,g,P);k=k0.copy()
                for _ in range(4): x=np.linalg.lstsq(A[k],tot[k],rcond=None)[0];rr=tot-A@x;sd=1.48*np.median(np.abs(rr[k]));k=k0&(rr>-3.5*sd)&(rr<5*sd)
                if best is None or sd<best[0]: best=(sd,P,k,x)
            sd,P,k,x=best;A=design(u,g,P);W=A[:,:4]@x[:4];amp=np.std(W);Y=c.reshape(-1,len(t)).T
            B=np.c_[W,A[:,4:]];co=np.linalg.lstsq(B[k],Y[k],rcond=None)[0];rs=(Y-B@co)[k];V=np.linalg.pinv(B[k].T@B[k])[0,0];a=co[0].reshape(M.shape);e=np.sqrt((rs**2).mean(0)*V*4).reshape(M.shape)                                     # x4 in variance: neighbouring hours agree
            q=np.where((np.arange(11)[:,None]>0)&(np.arange(11)[:,None]<10)&(np.arange(11)>0)&(np.arange(11)<10),a,-9);p=np.unravel_index(q.argmax(),q.shape);w=a[p[0]-1:p[0]+2,p[1]-1:p[1]+2].clip(0);yy,xx=np.mgrid[p[0]-1:p[0]+2,p[1]-1:p[1]+2];dx=(w*xx).sum()/w.sum()-(col-c0);dy=(w*yy).sum()/w.sum()-(row-r0)
            i,j=int(round(row-r0)),int(round(col-c0));own=a[i-1:i+2,j-1:j+2].sum();O.append(dict(row_id=r.row_id,sector=s,Prot=round(P,3),wave_ppt=round(1e3*1.414*amp/np.median(tot),2),snr=round(float(a[p]/e[p]),1),dx=round(dx,2),dy=round(dy,2),offset=round(float(np.hypot(dx,dy)),2),share_on_star=round(float(own),2),left=round(float(sd/amp),2)))
        except Exception as ex: O.append(dict(row_id=r.row_id,sector=s,snr=np.nan,left=repr(ex)[:50]))
    return O
if __name__=='__main__':
    if sys.argv[1:]==['show']:
        d=pd.read_csv(H+'/whose-light.csv').merge(pd.read_csv(H+'/rotation.csv')[['row_id','P','Prot','amplitude','quality']].rename(columns=dict(Prot='spin')),on='row_id');d=d[(d.snr>6)&(pd.to_numeric(d.left,errors='coerce')<1)];n=d.groupby('row_id').offset.agg(['min','max','size','median']);x=d.drop_duplicates('row_id').set_index('row_id').join(n);x['ratio']=x.spin/x.P
        print(f'{len(x)} rows with the wave seen in the cubes;',f'median offset {x["median"].median():.2f} px');off=x['min']>1.5;on=x['max']<1.2;print(f'on the star in every sector read {on.sum()}, on another star in every sector {off.sum()}, between {(~on&~off).sum()}')
        for l,q in(('in step (5%)',(x.ratio-1).abs()<.05),('half the orbit',(x.ratio-.5).abs()<.03),('slower, to 1.4',x.ratio.between(1.05,1.4)),('slower still',x.ratio>1.4),('a little faster, 0.7-0.95',x.ratio.between(.7,.95)),('much faster, P > 6 d',(x.ratio<.7)&((x.ratio-.5).abs()>.03)&(x.P>6))): print(f'  {l:28s} {q.sum():4d} rows, on another star {off[q].sum():3d} ({off[q].mean():.2f})')
        x[off].sort_values('row_id')[['P','spin','offset','dx','dy','share_on_star']].round(3).to_csv(H+'/other-star.csv',lineterminator='\n');print(x[off].sort_values('ratio')[['P','spin','amplitude','quality','sector','wave_ppt','snr','dx','dy','min','max','share_on_star']].to_string())
    else:
        from multiprocessing import get_context
        q=rows();print(len(q),flush=True);R=[]
        with get_context('spawn').Pool(5,initializer=tools) as p:
            for i,o in enumerate(p.imap_unordered(one,[__import__('types').SimpleNamespace(**x) for x in q.to_dict('records')])):
                R+=o
                if i%50==49: print(i+1,len(R),flush=True);pd.DataFrame(R).to_csv(H+'/whose-light.csv',index=False)
        pd.DataFrame(R).sort_values(['row_id','sector']).to_csv(H+'/whose-light.csv',index=False,lineterminator='\n');print('done')
