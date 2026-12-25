"""Step 10. Periods of the 2-min dips, and the cuts.  Run: python3 step10_two_minute_periods.py  (writes good2.csv)"""
import os;H=os.path.dirname(os.path.abspath(__file__));K=os.path.expanduser('~/.cache/duet-clusters');os.makedirs(K,exist_ok=True)
import sys,os,pickle,numpy as np,pandas as pd
sys.path.insert(0,H);import step4_periods as per
from multiprocessing import Pool
m=pd.concat([pd.read_csv(K+'/sel-tic2.csv'),pd.read_csv(K+'/sel-tic.csv')]).drop_duplicates('tic').set_index('tic')
def go(a):
    tic,n,E,N,L=a
    ev=[(s,t,d,max(2,w/3),sd) for s,t,d,w,sd in E];r=per.period((tic,ev,[(x[0],x[1],x[2],x[3]) for x in L]))
    if r: 
        z=np.array([x[2]/x[4] for x in E]);return r+(n,N,np.median([x[4] for x in L]),float(np.median(z)),max(x[4] for x in L)and float(np.median([x[4] for x in L if x[4]>0] or [0])),min(x[5] for x in L))
J=[];f=open(K+'/ev2.pkl','rb');tot=0
while True:
    try: a=pickle.load(f)
    except EOFError: break
    tot+=1
    if len(a[2])>=2 and a[3]<=.5*len(a[2])+1 and np.percentile([x[2]/x[4] for x in a[2]],80)>6: J.append(a)
if __name__=='__main__':
    print(tot,'stars',len(J),'with dips')
    with Pool(4) as p: R=[r for r in p.imap_unordered(go,J,chunksize=2) if r]
    d=pd.DataFrame(R,columns='tic P T0 hit explained ncov nhit depth dur_h sec_phase sec_depth sec_snr even odd nev nsec nbump sd z Prot crowd'.split())
    for c in('Name','age','Tmag','BP-RP','Gmag','Plx','Source','RA_ICRS','DE_ICRS'): d[c]=m[c].reindex(d.tic).values
    d.to_csv(K+'/per2.csv',index=False);k=d[(d.nhit>=3)&(d.hit>=.75)&(d.explained>=.6)&(d.nbump<=.35*d.nev+1)];pd.set_option('display.width',260);k=k.sort_values('depth',ascending=False);k.to_csv(K+'/good2.csv',index=False);print(len(d),len(k));print(k[['tic','Name','age','Tmag','BP-RP','P','hit','explained','ncov','nhit','depth','dur_h','sec_phase','sec_depth','sec_snr','even','odd','nev','nbump','nsec','z','Prot','crowd']].round(3).to_string())
