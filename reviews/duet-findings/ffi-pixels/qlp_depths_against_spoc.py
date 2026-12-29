"""Do neighbours' light make QLP's eclipses too shallow in faint stars? The same eclipses in QLP's aperture light (SAP_FLUX) and in TESS-SPOC's (PDCSAP_FLUX, neighbours' light taken out by the TIC; and SAP_FLUX, not taken out), star by star:
the weighed companions of masses/companions/wide-companions.csv, up to three sectors each. Depth: mean light within a quarter of T14 of the middle, over a line through the shoulders.
Writes qlp-depths-against-spoc.csv.   python3 reviews/duet-findings/ffi-pixels/qlp_depths_against_spoc.py > .../qlp-depths-against-spoc-output.txt   (3 min)"""
import os,sys,json,io,warnings,urllib.request;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../long-orbits');warnings.filterwarnings('ignore')
import numpy as np,pandas as pd,qlp;from astropy.io import fits;from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
M=H+'../masses/companions/';C=os.path.expanduser('~/.cache/duet-spoc/');os.makedirs(C,exist_ok=True);B='https://stpubdata.s3.amazonaws.com/mast/hlsp/tess-spoc/'
Z={a:(b,c) for a,b,c in json.load(open(H+'../edge-on/unseen/sectors.json'))}
def spoc(tic,s):
    t=f'{tic:016d}';n=f'hlsp_tess-spoc_tess_phot_{t}-s{s:04d}_tess_v1_lc.fits';p=C+n
    if os.path.exists(p): return p
    try: d=urllib.request.urlopen(f'{B}s{s:04d}/target/{t[:4]}/{t[4:8]}/{t[8:12]}/{t[12:]}/{n}',timeout=60).read();open(p,'wb').write(d);return p
    except Exception: return None
def depth(t,f,c,T):
    f=np.asarray(f,float);x=t-c;m=np.isfinite(f)&np.isfinite(t)&(abs(x)<1.1*T);i=m&(abs(x)<.25*T);o=m&(abs(x)>.58*T)
    if i.sum()<4 or (o&(x<0)).sum()<4 or (o&(x>0)).sum()<4: return np.nan,np.nan
    p=np.polyfit(x[o],f[o],1);r=f/np.polyval(p,x);return 1-r[i].mean(),r[o].std()*np.sqrt(1/i.sum()+1/o.sum())
def job(a):
    r,s=a;q=qlp.get(r.tic,s);p=spoc(r.tic,s);O=[]
    if not q or not p: return O
    a=fits.open(q)[1].data;h=fits.open(p);b=h[1].data;k=(a['QUALITY']&~4096)==0;j=b['QUALITY']==0;T=r.T14_h/24
    for n in range(int(np.floor((Z[s][0]-r.T0)/r.P)),int(np.ceil((Z[s][1]-r.T0)/r.P))+1):
        c=r.T0+n*r.P;v=[]
        for t,f in((a['TIME'][k],a['SAP_FLUX'][k]),(b['TIME'][j],b['PDCSAP_FLUX'][j]),(b['TIME'][j],b['SAP_FLUX'][j])): v+=depth(np.asarray(t,float),f,c,T)
        O.append((r.row_id,r.tic,s,round(c,3),*v,h[1].header.get('CROWDSAP')))
    return O
if __name__=='__main__':
    w=pd.read_csv(M+'wide-companions.csv').drop_duplicates('row_id');f=pd.concat([pd.read_csv(M+'fits.csv'),pd.read_csv(M+'wide-fits.csv')]);f=f[f.note=='ok'].drop_duplicates('row_id',keep='last').set_index('row_id');S=pd.concat([pd.read_csv(M+'sample.csv'),pd.read_csv(M+'wide-sample.csv')]).drop_duplicates('row_id',keep='last').set_index('row_id')
    w=w.assign(tic=w.row_id.map(S.tic).astype(int),T0=w.row_id.map(f['T0']),T14_h=w.row_id.map(f.T14_h),secs=w.row_id.map(S.secs));w['P']=w.row_id.map(f.P);J=[]
    for r in w.itertuples():
        k=[]
        for q in map(int,str(r.secs).split()):
            if 27<=q<=81 and q!=80 and any(Z[q][0]+r.T14_h/24<r.T0+n*r.P<Z[q][1]-r.T14_h/24 for n in range(int((Z[q][0]-r.T0)/r.P)-1,int((Z[q][1]-r.T0)/r.P)+2)): k.append(q)
        J+=[(r,q) for q in k[-3:]]
    J=[(pd.Series(a._asdict()),q) for a,q in J];print(len(w),'stars,',len(J),'star-sectors',flush=True)
    with ThreadPoolExecutor(40) as p: list(p.map(lambda a:(qlp.get(a[0].tic,a[1]),spoc(a[0].tic,a[1])),J))
    with ProcessPoolExecutor(4) as p: R=[x for y in p.map(job,J,chunksize=8) for x in y]
    d=pd.DataFrame(R,columns='row_id tic sector t qlp qlp_e pdc pdc_e sap sap_e crowdsap'.split());d.round(6).to_csv(H+'qlp-depths-against-spoc.csv',index=False,lineterminator='\n')
    d=d[(d.pdc>8*d.pdc_e)&(d.qlp>8*d.qlp_e)];d['r']=d.qlp/d.pdc;d['rs']=d.sap/d.pdc;d['g']=d.row_id.map(w.set_index('row_id').gaia_g_mag);g=d.groupby('row_id').agg(r=('r','median'),rs=('rs','median'),g=('g','first'),c=('crowdsap','median'),n=('r','size'));g=g[(g.r-1).abs()<.5]
    print(len(g),'stars,',len(d),'eclipses: depth in QLP over depth in TESS-SPOC with the neighbours out');E=lambda x:1.25*x.std()/max(len(x),1)**.5
    for a,b in((0,10),(10,11),(11,12),(12,12.6),(12.6,14)): u=g[g.g.between(a,b)];print(f'  G {a}-{b}: {len(u)} stars, median {u.r.median():.3f} +- {E(u.r):.3f}; share of aperture light that is the star\'s (CROWDSAP) {u.c.median():.3f}')
    for a,b in((0,.9),(.9,.95),(.95,.98),(.98,1.01)): u=g[g.c.between(a,b)];print(f'  CROWDSAP {a}-{b}: {len(u)} stars, QLP {u.r.median():.3f} +- {E(u.r):.3f}, SPOC with neighbours in {u.rs.median():.3f}')
