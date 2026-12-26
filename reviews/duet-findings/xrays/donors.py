"""X-rays of the lobe-filling donors of masses/donors/ (Algols) beside other pairs of like period, colour and brightness on the X-ray sky.
Run from the repository root:  python3 reviews/duet-findings/xrays/donors.py > reviews/duet-findings/xrays/donors-output.txt"""
import os,pandas as pd,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/'
d=pd.read_csv(H+'../masses/donors/donors.csv').drop_duplicates('row_id').set_index('row_id');s=pd.read_csv(H+'stars.csv').set_index('row_id');c=pd.read_csv(H+'counts.csv').drop_duplicates('row_id').set_index('row_id');a=s.join(c[['n','bkg','exp']],how='inner');a['K']=9.3e-13*4*np.pi*(3.0857e21/a.plx)**2;a['LX30']=(a.n-a.bkg)/a.exp*a.K/1e30;a['err']=np.sqrt(a.n+1)/a.exp*a.K/1e30;a['MG']=a.G+5*np.log10(a.plx/100);a['kind']=d.cls.reindex(a.index)
D=a[a.index.isin(d.index)&(a.plx>.3)];print(D[['P','G','MG','bp_rp','kind','n','bkg','LX30','err']].round(2).to_string())
E=D[D.kind=='lobe-filling'];C=a[a.P.between(1.4,3.9)&(a.plx>.3)&a.bp_rp.between(E.bp_rp.min(),E.bp_rp.max())&a.MG.between(E.MG.min(),E.MG.max())&~a.index.isin(d.index)];f=lambda k:(k.n-k.bkg).sum()/(k.exp/k.K).sum()/1e30
for n,k in(('donors',E),('other pairs alike',C)):
    r=np.random.default_rng(0);b=[f(k.iloc[r.integers(0,len(k),len(k))]) for _ in range(2000)];print(f'{n}: {len(k)}, mean L_X {f(k):.2f} +- {np.std(b):.2f} e30 erg/s, {int(k.n.sum())} counts over {k.bkg.sum():.1f}')
