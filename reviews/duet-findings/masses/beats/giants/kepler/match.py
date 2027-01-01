"""Which giants of Gaia DR4 did Kepler watch?  Kepler's numbers run in strips of declination, so the positions in a few headers find the rest.
  curl -O https://stpubdata.s3.amazonaws.com/kepler/public/manifest.txt.gz
  zcat manifest.txt.gz | grep -o "lightcurves/[0-9]*/[0-9]*/kplr[0-9]*-[0-9]*_llc.fits" | sort > llc.txt
  python3 match.py giants_dr4_bright.csv giants_dr4.csv        -> kepler-giants.csv (90 s)
then fetch.py (light/, 30 s), chunks.py and ../waves.py clock, ../refine.py, ../final.py, all with LIGHT=cache/ BAND='3.4 24.4'; PYTHONPATH=.. for chunks.py and ring.py."""
import urllib.request,re,collections,numpy as np,sys
from concurrent.futures import ThreadPoolExecutor
B='https://stpubdata.s3.amazonaws.com/kepler/public/'
D=collections.defaultdict(list)
for l in (open('llc.txt') if __import__('os').path.exists('llc.txt') else []): l=l.strip();D[int(l.split('/')[2])].append(l)
ids=np.array(sorted(D))
def pos(k):
    for _ in range(3):
        try:
            r=urllib.request.Request(B+D[k][0],headers={'Range':'bytes=0-5759'});h=urllib.request.urlopen(r,timeout=20).read().decode('latin1')
            g=lambda n:(lambda m:float(m.group(1)) if m else float('nan'))(re.search(n+r' *= *([-\d.]+)',h));return k,g('RA_OBJ'),g('DEC_OBJ'),g('KEPMAG')
        except Exception: pass
    return k,float('nan'),float('nan'),float('nan')
import pandas as pd,time,os
def prep(a):
    g=a[~a.solution_type.str.startswith('Puls')].sort_values('significance',ascending=False).drop_duplicates('source_id').copy();g['f']=1.0361e-7*g.k1**3*g.period*(1-g.eccentricity**2)**1.5;g['a1_s']=g.k1*g.period*86400*np.sqrt(1-g.eccentricity**2)/2/np.pi/299792.458;return g[(g.k1_error/g.k1<.2)&g.period.between(20,3300)&(g.a1_s>40)]
if __name__=='__main__':
    t0=time.time();a=pd.concat([*[pd.read_csv(f,low_memory=False) for f in sys.argv[1:]]])
    g=prep(a);g=g[g.ra.between(279,302.5)&g.dec.between(36.2,52.7)&(g.g<14.5)&(g.f>.08)];print('giants in the box',len(g))
    with ThreadPoolExecutor(96) as p:
        S=pd.DataFrame(list(p.map(pos,ids[::25])),columns='k ra dec m'.split()).dropna(subset=['ra']);S['i']=np.searchsorted(ids,S.k);print('sampled',len(S),time.time()-t0,flush=True)
        S.to_csv('sample.csv',index=False);C=set()
        r=S.ra.values;dd=S.dec.values;ii=S.i.values
        for o in g.itertuples():   # brackets: consecutive samples whose ra span holds the star and dec within 0.15 deg
            h=np.flatnonzero((r[:-1]-.01<=o.ra)&(r[1:]+.01>=o.ra)&(abs(dd[:-1]-o.dec)<.12)&(abs(dd[1:]-o.dec)<.12)&(r[1:]>=r[:-1]))
            for j in h: C|=set(range(ii[j],ii[j+1]+1))
        # strip edges: brackets where ra wraps
        for j in np.flatnonzero(r[1:]<r[:-1]): C|=set(range(ii[j],ii[j+1]+1))
        C=sorted(C);print('to read',len(C),flush=True);T=pd.DataFrame(list(p.map(pos,ids[C])),columns='k ra dec m'.split());T.to_csv('cands.csv',index=False)
    T=T.dropna();O=[]
    for o in g.itertuples():
        s=np.hypot((T.ra-o.ra)*np.cos(np.radians(o.dec)),T.dec-o.dec)*3600;j=s.values.argmin()
        if s.values[j]<4: O.append((o.source_id,int(T.k.values[j]),round(s.values[j],2),T.m.values[j],len(D[int(T.k.values[j])])))
    m=pd.DataFrame(O,columns='source_id kic sep kepmag quarters'.split()).merge(g,on='source_id');m.to_csv('kepler-giants.csv',index=False);print(len(m),time.time()-t0);print(m[['source_id','kic','sep','kepmag','g','quarters']].head())
