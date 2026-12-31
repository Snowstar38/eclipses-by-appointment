"""The clocks that replace tabled ones -> mended-clocks.csv, table-output.txt.   python3 table.py (after clocks.py)
Kept: every window named by the new clock shows its eclipse (93% or more), five timed eclipses or more on a line to 11 min (middle miss) and 30 (worst), no rival period, and 4 h or more of drift over 2,500 d between the old clock and the new.  Three further rows, whose tabled period is wrong outright, are named by hand below with the reason."""
import os,re,datetime as D,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-newlight/');d=pd.read_csv(C+'clocks.csv');d=d[~d.row.duplicated()]
f=lambda v:tuple(map(int,v.split('/')));x=d.P/d.table;d['k']=np.where(abs(x-1)<.004,1,np.where(abs(x-.5)<.002,2,0))
d['Pn']=d.P*np.where(d.k==2,2,1);d['drift_h']=np.where(d.k>0,abs(d.Pn-d.table)*2500/d.table*24,np.nan);d['full']=d.hit.map(lambda v:f(v)[0]/f(v)[1])
a=d[(d.k>0)&(d.drift_h>=4)&(d.nt>=5)&(d.mx<=30)&(d.rms<=11)&(d.rivals==0)&(d.full>=.93)&(d.ns>=2)].copy();a['kind']=np.where(a.k==2,'clock; both eclipses used','clock')
WHY={'R10574':'four main eclipses, 28, 54 and 1 turns apart; the tabled 9.69 d names four more that are not there','R6092':'five of five windows; the tabled period misses two','R10538':'every second main eclipse of the tabled period is not there'}
b=d[d.row.isin(list(WHY))].copy();b['Pn']=b.P;b['kind']='period';o=pd.concat([a,b]).sort_values('row')
old=pd.read_csv(H+'../../ledger.csv',low_memory=False);old=old[old.column.astype(str).str.contains('eclipse_period_d')&~old.evidence.astype(str).str.contains('raw-clocks')];E={}
for i,p in zip(old.id,old.proposed):
    m=re.search(r'\d+\.\d+',str(p));r=re.match(r'[A-Z]+\d+',str(i))
    if m and r: E[r[0]]=float(m[0])
L=[];say=lambda *z:(L.append(' '.join(map(str,z))),print(*z))
v=d[d.row.isin(E)&(d.rms<11)&(d.nt>=3)&(d.rivals==0)&(d.full>=.93)];say('periods already in the ledger from other light, against these:')
for r in v.itertuples(): k=1 if abs(r.P/E[r.row]-1)<.004 else 2;say(f'  {r.row}: ledger {E[r.row]}, here {k*r.P:.6f} +- {k*r.eP:.6f} ({r.nt} eclipses timed)')
o['known']=o.row.isin(E);n=o[~o.known];say(len(n),'rows not yet in the ledger;',n.conf.value_counts().to_dict(),'; middle of: sectors',n.ns.median(),', scatter',round(n.rms.median(),1),'min, drift of the old clock over 2,500 d',round(n.drift_h.median(),1),'h')
s=lambda h:(sum(f(z)[1]-f(z)[0] for z in h),sum(f(z)[1] for z in h));q=n[n.kind!='period'];say('main-eclipse windows with no eclipse: old clocks %d of %d'%s(q.hit0),', new clocks %d of %d'%s(q.hit),'(both kinds of eclipse where both were used)')
def nxt(T,P): k=np.ceil((4407-T)/P);return (D.datetime(1970,1,1)+D.timedelta(days=float(2457000+T+k*P-2440587.5))).strftime('%Y-%m-%d %H:%M')
n=n.assign(next_ut=[nxt(T,P) for T,P in zip(n['T'],n.Pn)],why=n.row.map(WHY).fillna(''),e=n.eP*n.Pn/n.P)
w=n[['row','conf','table','Pn','e','T','rms','mx','nt','ns','hit0','hit','kind','next_ut','why']];w.columns='row_id confidence period_table period period_error epoch_btjd middle_miss_min worst_miss_min timed sectors seen_old seen_new kind next_eclipse_ut note'.split();w.round({'period_table':6,'period':6,'period_error':6,'epoch_btjd':4,'middle_miss_min':1}).to_csv(H+'mended-clocks.csv',index=False);open(H+'table-output.txt','w').write('\n'.join(L)+'\n')
