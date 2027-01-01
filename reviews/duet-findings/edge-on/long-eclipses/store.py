"""The light of a list of stars, every sector, with its CCD's drifts, in one file, so that eclfit.py, clock.py, second.py and gpair.py need not read whole CCDs star by star.
MINE=the cache STORE=file.pkl python3 store.py list.csv      then: STORE=file.pkl MINE=... python3 store.py run eclfit.py|clock.py|second.py|gpair.py ARGS...   (runs that script on the store)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,pickle,numpy as np,pandas as pd,longfit as L
from multiprocessing import Pool
ST=os.path.expanduser(os.environ['STORE'])
def ccd(a):
    f,rows=a;s=int(f.split('-')[0]);S=L.sets(L.C+('lc' if s>98 else 'lc1')+'/'+f+'.npz');t=S[0][1]['t'];cr=S[0][1]['cr'];Cv={}
    for m,Z in S: Cv.update({(k if m else 'c'+k):v for k,v in L.curves(Z).items()})
    P,_,ok=L.drifts(t,Cv);return [((r,f),(t,{r:tuple(x.astype('f8') for x in Cv[r])},P,ok,cr)) for r in rows if r in Cv]
class One(dict):
    def __missing__(s,r): raise KeyError(r)
def patch():
    import eclfit as E,solve as S
    D=pickle.load(open(ST,'rb'));E.CUR=[None];B={}
    for (r,f),v in D.items(): B.setdefault(f,{})[r]=v
    def frame(f):   # the CCD as every star's own: light of all stored stars on it, same drifts
        x=B.get(f)
        if not x: return np.array([0.,1.]),{},np.zeros((0,2)),np.ones(2,bool),np.zeros(2)
        v=next(iter(x.values()));return v[0],{r:w[1][r] for r,w in x.items()},v[2],v[3],v[4]
    C={}
    def fr(f):
        if f not in C: C[f]=frame(f)
        return C[f]
    E.frame=fr
if __name__=='__main__':
    if sys.argv[1]=='run':
        patch();import runpy
        if sys.argv[2]=='eclfit.py':      # its own frame() must be the store's too: run as a module
            import eclfit as E
            d=pd.read_csv(sys.argv[3]).sort_values('f')
            with Pool(4) as p: O=p.map(E.one,list(d[['row','f','t','w']].itertuples(index=False,name=None)),chunksize=10)
            pd.DataFrame(O).to_csv(sys.argv[4],index=False);sys.exit()
        sys.argv=sys.argv[2:];runpy.run_path(sys.argv[0],run_name='__main__')
    else:
        R=set(pd.read_csv(sys.argv[1]).row);J={}
        for s in('plan.json','plan1.json'):
            for j in json.load(open(L.C+s)):
                if j[0] in R: J.setdefault('%d-%d-%d'%tuple(j[3:6]),[]).append(j[0])
        with Pool(4) as p: D=dict(x for v in p.imap_unordered(ccd,sorted(J.items())) for x in v)
        pickle.dump(D,open(ST,'wb'),protocol=4);print(len(J),'CCDs',len(D),'stretches',len({k[0] for k in D}),'stars')
