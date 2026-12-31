"""Second eclipses that no table here records, in the raw light of sectors 1-111: every dip of raw-search/sift.py on the star, away from the main eclipse, whose row has no second eclipse in the table and no second phase in any file of the repository.
Both kinds of eclipse are timed in every sector and fitted with one period -> timed.csv in the cache.   python3 find.py (2 min; after ../../circumbinary/raw-search/sift.py)"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../../circumbinary/raw-search')
from events import *
import pandas as pd,warnings;warnings.filterwarnings('ignore')
from multiprocessing import Pool
T=pd.read_csv(R+'../../catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id').eclipse_period_d
MAIN={'R105':2656.4400,'R140':2677.3330,'R053':2714.5274,'R837':2972.8742,'A19':2809.0690}   # a main eclipse of the rows whose period in the table is newer than in rows.csv
for r,t in MAIN.items(): q.loc[r,'Puse']=T[r];q.loc[r,'T0']=t
def pick():
    k=pd.read_csv(C+'sifted-all.csv');k=k[(k.hs>=900)&k.dep2.isna()&(k.P>9)&(k.off<.5)];O=[]
    for r,g in k.groupby('row'):
        ph=g.phase.values;P=g.P.iloc[0];m=[abs((ph-x+.5)%1-.5)*P*24<4+.05*g.w.values for x in ph];b=max(m,key=lambda d:(d.sum(),g.sn.values[d].sum()));h=g[b]
        if r in MAIN: h=g[g.t.map(lambda t:.03<((t-MAIN[r])/T[r])%1<.97)];h=h.assign(phase=((h.t-MAIN[r])/T[r])%1)
        if h.sn.max()>10: O.append((r,h.loc[h.sn.idxmax()].phase,h.w.median(),h.sn.max(),list(h.t)))
    return O
def go(a):
    r,ph,w,sn,T=a;b=q.loc[r];P=b.Puse;S=series(r);D1=(b['T14'] if b['T14']==b['T14'] else 5.)/24;E=[]
    for s,(t,y,ok) in S.items():
        for kind,p0,D in((1,0,D1),(2,ph,max(w,2.5)/24*1.2)):
            for n in range(int((t[0]-b['T0'])/P-p0)-1,int((t[-1]-b['T0'])/P-p0)+2):
                x=b['T0']+(n+p0)*P
                if not t[0]+.15<x<t[-1]-.15 or (ok&(abs(t-x)<.75*D)).sum()<.7*1.5*D*48: continue
                try: z=tt(t,y,ok,x,D,srch=.25)
                except Exception: z=None
                if z: E.append((r,kind,n,s,z[0],max(z[1],.002),z[2],z[3]))
    return E
if __name__=='__main__':
    L=pick();print(len(L),'rows')
    with Pool(4) as p: E=[e for x in p.imap_unordered(go,L,chunksize=1) for e in x]
    pd.DataFrame(E,columns='row kind n s t e ppt h'.split()).sort_values(['row','kind','n']).to_csv(C+'timed.csv',index=False);pd.DataFrame(L,columns='row phase w sn dips'.split()).to_csv(C+'timed-rows.csv',index=False)
