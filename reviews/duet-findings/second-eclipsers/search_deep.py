"""search.py's second-pair search with every QLP sector (1-98) of the rows that have more than four, not the newest four: light curves from triples/extra-dips/search_all.py's cache (run that first), sector 80 left out.  About 9 min on 4 cores; "k/n" runs one part.
Candidates (box-search peak over 9 times the spectrum's scatter, dips over 1.6 times the rises) go through refine.py's period and coherence tests on up to ten sectors.  Writes search-deep.csv and refined-deep.csv; prints how many of second-signals.csv come back.
Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/search_deep.py > reviews/duet-findings/second-eclipsers/search-deep-output.txt"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,pickle,collections,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import search as S,refine as RF
DD=collections.defaultdict(list);E=S.ephem()
def go(a): return S.one(a)
def fine(r): r=dict(r);r['sectors']=' '.join(str(r['sectors']).split()[-10:]);return RF.one(r)[0]
if __name__=='__main__':
    for tic,s,t,f in pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb')): DD[tic].append((s,t,f.astype(float)))
    S.load=lambda tic,secs:iter([x for x in sorted(DD[tic],key=lambda x:x[0]) if x[0] in secs]);J=[]
    for r in S.C.index:
        t=int(S.C.tic[r]);s=sorted(x[0] for x in DD.get(t,[]) if x[0]!=80)
        if t in E and len(s)>4: J.append((r,t,*E[t],s))
    a=[x for x in sys.argv[1:] if '/' in x];k,n=map(int,(a[0] if a else '0/1').split('/'))
    with Pool(4) as p: d=pd.DataFrame([x for x in p.imap(go,J[k::n],chunksize=2) if x])
    w=set(pd.read_csv(os.path.join(H,'second-signals.csv')).row_id);old=pd.read_csv(os.path.join(H,'refined.csv'));old=set(old[old.cand].row_id);print(len(d),'rows searched;',(d.row_id.isin(w)&(d.sde>9)).sum(),'of the',d.row_id.isin(w).sum(),'known second signals among them come back')
    c=d[(d.sde>9)&(d.ratio>1.6)&~d.row_id.isin(old)]
    with Pool(4) as p: q=pd.DataFrame(p.map(fine,c.to_dict('records'),chunksize=1)).round(6)
    x=q.P/q.P2;near=np.zeros(len(q),bool)
    for m in range(1,9):
        for l in range(1,5): near|=np.abs(x*l/m-1)<(.035 if m<=2 and l<=2 else .004)
    q['cand']=~near&(q.coherence>.6)&(q.depth>5*q.noise)&(q.P2<9)&(q.P>1);print(len(q),'other candidates,',q.cand.sum(),'coherent and not the row\'s own light:');print(q[q.cand].drop(columns='sectors').round(4).to_string(index=False))
    if not a: d.round(4).to_csv(os.path.join(H,'search-deep.csv'),index=False);q.to_csv(os.path.join(H,'refined-deep.csv'),index=False)
