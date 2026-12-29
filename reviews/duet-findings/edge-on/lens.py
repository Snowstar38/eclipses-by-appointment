"""The stars that do not eclipse, folded for brightenings on DR4's period, any date: a white dwarf passing in front of its star lenses it (2 (R_E/R1)^2, less what it hides).
python3 reviews/duet-findings/edge-on/lens.py fold    (4 min, 4 processes; after lists.py)
python3 reviews/duet-findings/edge-on/lens.py > reviews/duet-findings/edge-on/lens-output.txt    (2 s)"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import search as S,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
W=S.W
def flip(a): r,LL=a;return S.star((r,[(s,t,2-X/np.nanmedian(X,axis=1,keepdims=True)) for s,t,X in LL]))
if sys.argv[1:]==['fold']:
    s=S.table();l=pd.read_parquet(W+'lists.parquet');s=s[~s.tic.isin(l.index)&(s.R1<3)]
    M=s.m2_dark.fillna(0).clip(.5,1.35);s['amp']=2*4*1.4766*M*s.a*695700/(s.R1*695700)**2-(0.0127*(M/.6)**-.6/s.R1)**2      # 1.4766 km = G Msun / c^2; a, R1 in Rsun
    s=s[s.amp>6e-5];D=S.load();s=s[s.tic.isin(D)];J=[(r,D[r['tic']]) for r in s.to_dict('records')]
    with ProcessPoolExecutor(4) as p: O=[y for x in p.map(flip,J,chunksize=20) for y in x]
    pd.DataFrame(O,columns='source_id tic type u T tag q S P b0 n m c2 mx s2 ph2 n2 m2'.split()).to_parquet(W+'lensfolds.parquet');s.to_parquet(W+'lensstars.parquet')
elif __name__=='__main__':
    o=pd.read_parquet(W+'lensfolds.parquet');l=pd.read_parquet(W+'lists.parquet');o=o[~o.tic.isin(l.index)];s=pd.read_parquet(W+'lensstars.parquet').set_index('tic');print(o.tic.nunique(),'stars folded');o=o[(o.tag!='one')&(o.n>=3)]
    B={k:o[o.tag==k].sort_values('q').drop_duplicates('tic',keep='last').set_index('tic') for k in('P','c1','c2')};C=lambda x:x[(x.c2/(x.n-1)<2)&(x.s2<.75*x.q)]
    for k,n in(('P',"Gaia's period"),('c1','0.83 of it'),('c2','1.17 of it')): c=C(B[k]);print(f'{n:14s} steady brightenings over',{q:int((c.q>q).sum()) for q in(4,4.5,5,6,8)})
    b=B['P'].join(s[['g','period','eccentricity','inclination','pe','m2_dark','amp','logg']]);b['e1']=abs(b.m)*np.sqrt(b.n)/b.S;b['snr']=b.amp*np.sqrt(b.n)/b.e1;c=C(b);print('\nover 4.5 (q score, m seen and amp foretold for a white dwarf, snr the score that would give)');print(c[c.q>4.5].sort_values('q',ascending=False)[['q','P','period','n','m','amp','snr','eccentricity','inclination','pe','m2_dark','g']].round(5).to_string())
    x=b[(b.snr>7)&(b.logg>3.6)];y=x[x.eccentricity<.1];print(f'\na white dwarf would show (snr > 7) in {len(x)} stars, chances of a crossing summing to {x.pe.sum():.1f}; on round orbits {len(y)}, {y.pe.sum():.1f}:',list(y.index))
