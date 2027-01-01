"""The clock of each close pair hidden in the sample: the dips that census.py's search accepts off Gaia's dates, the beat that takes them, and how many of its beats in the star's light are empty -> pairs.csv, pairs-output.txt
python3 pairs.py > pairs-output.txt     (1 min; after census.py's caches)"""
import census as C,numpy as np,pandas as pd,json,os,re,sys
from multiprocessing import Pool
R=C.R;PL={}
PICK={200336790:(2,'two unlike eclipses, 13 and 11.5%'),304788749:(2,'two eclipses, 7.00 and 6.83 d apart by turns'),366475505:(1,'two eclipses; three stars, ../../triples/swept/'),394728475:(1,'two eclipses whose gap shrinks by five hours in six years'),252191162:(1,'two eclipses, both deepening within two months'),164414084:(1,''),289168354:(1,''),339500871:(1,''),220380540:(1,''),196779408:(1,'one dip over the search\'s line, twelve on the beat'),431369956:(1,'')}      # beats in one turn, for the stars whose clock is settled
SETTLED={196779408:(4.57903,3630.394),431369956:(28.53952,1744.743)}
def light(r,q):
    O=[]
    for c in C.CS:
        for p in('plan.json','plan1.json'):
            for j in PL.setdefault(c+p,json.load(open(c+p)) if c+p not in PL else PL[c+p]):
                f=c+('lc/' if j[3]>98 else 'lc1/')+'%d-%d-%d.npz'%tuple(j[3:6])
                if j[0]!=r or not os.path.exists(f): continue
                Z=np.load(f)
                if r not in Z.files: continue
                t0=Z['t'];a,b,bg,g=C.DD.light(Z[r].astype(float),Z[r+'|xy']);m=np.median(a)
                if not m>50: continue
                t=t0+C.DD.lk.delay(t0,q.ra,q.dec)-C.DD.lk.delay(t0,*Z['cr']);y,ok=C.DD.clean(t,a/m,bg,1e6,-5e5,.2);b=C.DD.rmed(t,y,ok,1.6);z=y/b;k=ok&np.isfinite(z);O.append((j[3],t[k],z[k],1.48*np.median(abs(np.diff(z[k])))/1.41))
    return O
def depth(O,tc,h=.07):
    """light lost in the middle of a beat, and the least that could be told; nan without light"""
    for s,t,z,e in O:
        i=abs(t-tc)<h
        if i.sum()>=4: return 1e3*(1-np.median(z[i])),3e3*e/np.sqrt(i.sum())
    return np.nan,np.nan
def clock(T,D,O,lo=.8,hi=450):
    """periods through the three deepest dips or any two, each refined on the dips it takes; scored by beats kept less twice the beats missed"""
    i0=np.argsort(-D)[:12];T,D=T[i0],D[i0];cand=set();B=[]
    for i in range(len(T)):
        for j in range(i):
            d=abs(T[i]-T[j])
            for n in range(1,min(int(d/lo)+1,300)):
                if d/n<hi: cand.add(round(d/n,4))
    for P in sorted(cand):
        n=np.round((T-T[0])/P);o=abs(T-T[0]-n*P)<max(.05,.0)
        if o.sum()<min(3,len(T)) : continue
        p,t0=np.polyfit(n[o],T[o],1);r=abs(T[o]-t0-n[o]*p).max()
        if r>.06: continue
        hit=miss=0;dm=np.median(D[o])
        for s,t,z,e in O:
            for m in range(int(np.ceil((t[0]+.1-t0)/p)),int((t[-1]-.1-t0)/p)+1):
                x,l=depth(O,t0+m*p)
                if x!=x: continue
                if x>max(.35*dm,l): hit+=1
                elif l<.35*dm: miss+=1
            if miss>6 and miss>hit: break
        B.append((hit-2*miss-.0*p,-p,p,t0,hit,miss,int(o.sum()),r))
    return sorted(B,reverse=True)[:60]
def one(a):
    r,g,q=a;O=light(r,q);B=clock(g.t.values,g.ppt.values,O)
    if not B: return r,[],O and [o[0] for o in O]
    U=[]
    for b in B:
        if all(abs(b[2]/u[2]-1)>2e-3 for u in U): U.append(b)
    return r,U[:4],[o[0] for o in O]
if __name__=='__main__':
    A,k,q=C.found();v=pd.read_csv(C.H+'verdicts.csv');p=set(v.tic[v.verdict!='hidden pair']);k['tic']=k.row.str[1:].astype(int);k=k[~k.tic.isin(p)&(k.ppt>4)&(k.sn>8)&(k.tic!=47863179)&(k.tic!=387238782)]      # 47863179: a fault of the light on BTJD 1476.5 and 4359.8; 387238782: triples/
    cat=pd.read_csv(R+'../../catalogue/systems-table.csv',usecols=['row_id','tic'],low_memory=False).drop_duplicates('tic').set_index('tic').row_id;ex=set()
    import glob
    for f in glob.glob(R+'../2026-12-*/excluded.csv'): ex|=set(pd.to_numeric(pd.read_csv(f,usecols=[0],low_memory=False).iloc[:,0],errors='coerce').dropna().astype(int))
    J=[(r,g.sort_values('t'),q.loc[r]) for r,g in k.groupby('row')];X=[]
    with Pool(4) as P: X=P.map(one,J,chunksize=1)
    W=[]
    for (r,U,S),(_,g,x) in zip(X,J):
        t=int(r[1:]);st=cat.get(t,'house: claimed or excluded' if t in ex else 'new here');print(f"TIC {t} [{st}] G {x.g:.2f} Gaia {x.period:.1f} d e {x.eccentricity:.2f} partner {x.m2_dark:.2f} Msun; {len(g)} dips, {g.ppt.max():.1f} ppt, {g.off.median():.2f} px, sectors {S}\n    dips:",' '.join('%.2f(%.0f)'%(a,b) for a,b in list(zip(g.t,g.ppt))[:14]))
        for u in U: print('    P %.5f  T0 %.3f  kept %d missed %d  on %d dips, worst %.0f min'%(u[2],u[3],u[4],u[5],u[6],u[7]*1440))
        pk=PICK.get(t);u=U[0][2:4] if U else (np.nan,np.nan);u=SETTLED.get(t,u)
        W.append((t,x.source_id,st,x.g,x.ra,x.dec,x.period,x.eccentricity,x.m2_dark,len(g),g.ppt.max(),g.off.median(),*((u[0]*pk[0],u[1],'settled',pk[1]) if pk else (np.nan,np.nan,'R row' if str(st).startswith('R') else 'open','')),' '.join('%.3f'%a for a in g.t[:12])))
    d=pd.DataFrame(W,columns='tic source_id standing g ra dec gaia_period ecc m2_dark dips ppt px P T0 clock note dips_btjd'.split()).round(5);d=d[(d.px<.5)|(d.clock!='open')];d.sort_values(['clock','g']).to_csv(C.H+'pairs.csv',index=False);print(d.groupby('clock').size().to_dict(),'| settled and new here',int(((d.clock=='settled')&(d.standing=='new here')).sum()))
