"""the TESS sectors of every star (tess-point): sectors.pkl, and jobs.pkl, at most 14 sectors to 98 a star, T < 13.55"""
import os,sys,numpy as np,pandas as pd,time;from concurrent.futures import ProcessPoolExecutor
import tess_stars2px as T
W=os.path.expanduser(os.environ.get('GP','~/.cache/duet-giant-pairs/A'))+'/'
def f(a):
    i,ra,de=a;o=T.tess_stars2px_function_entry(np.arange(len(ra)),ra,de);return pd.DataFrame(dict(source_id=i[o[0]],sector=o[3],cam=o[4],ccd=o[5],col=o[6],row=o[7]))
if __name__=='__main__':
    s=pd.read_pickle(W+'sample.pkl').sample(frac=1,random_state=0);t=time.time();n=60
    J=[(x.source_id.values,x.ra.values,x.dec.values) for x in (s.iloc[k::300] for k in range(300))]
    with ProcessPoolExecutor(3) as p: r=pd.concat(p.map(f,J))
    r=r[r.sector.between(1,98)];r.to_pickle(W+'sectors.pkl');print(len(r),r.groupby('source_id').size().describe(),time.time()-t)
    t=pd.read_csv(W+'tic.csv');s=pd.read_pickle(W+'sample.pkl').reset_index(drop=True);x=r.drop_duplicates(['source_id','sector']);m=s[['source_id','kind']].merge(t[['source_id','tic','Tmag']]);j=x.merge(m[m.Tmag<13.55],on='source_id').sort_values(['source_id','sector']);j=j[j.groupby('source_id').cumcount()<14]
    ids=j.source_id.unique();j['o']=j.source_id.map(pd.Series(np.random.default_rng(0).permutation(len(ids)),ids));j.sort_values(['o','sector']).to_pickle(W+'jobs.pkl');print(len(j),'star-sectors')
