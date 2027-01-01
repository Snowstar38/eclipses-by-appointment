"""clock2 again on stored light, with each star's clock also tried at half and twice the period.  python3 clock3.py store.pkl cand.csv out.csv placed.csv"""
import sys,pickle;A=sys.argv;
import clock2 as K,numpy as np,pandas as pd
from multiprocessing import Pool
def go(a):
    r,S,P,ra=a;O=[]
    for m in ((1,.5,1.5,.75,2) if ra>.55 else (1,.5,2,1.5)) :
        if not .19<P*m<13: continue
        try: o=K.solve((r,S,P*m))
        except Exception as e: o=None
        if o: o['m']=m;o['q']=o['chi']/max(o['n']-3,1);O.append(o)
    if not O: return None
    [o.update(sg=abs(o['chineg']-o['chipos'])/max(o['q'],1)/(1+.15*(o['m']!=1))) for o in O];return max(O,key=lambda o:o['sg'])
if __name__=='__main__':
    S=pickle.load(open(A[1],'rb'));d=pd.read_csv(A[2]);g=pd.read_csv(A[4]).set_index('row');J=[(r,S[r],P,(g.opp[r]/g.dep[r]) if r in g.index else .5) for r,P in zip(d.row,d.P) if r in S]
    with Pool(4) as p: O=[x for x in p.imap_unordered(go,J,chunksize=4) if x]
    pd.DataFrame(O).to_csv(A[3],index=False);print(len(J),len(O))
