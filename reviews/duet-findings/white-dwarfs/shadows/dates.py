"""Mid-times of the eclipses in eclipsing-partners.csv, where each star stands in the lists here, and the next date of each -> next-dates.csv.   python3 dates.py   (after census.py)"""
import pairs as P,census as C,numpy as np,pandas as pd,glob,re,datetime
OWN={367853806:('front',2),402952043:('first',2),410423158:('same',2),219801481:('same',3),288633323:('same',2),79934985:('same',2)}
def utc(b): return (datetime.datetime(2027,1,1)+datetime.timedelta(days=b-4406.5)).strftime('%Y-%m-%d %Hh')
q=C.stars();g=pd.read_csv(C.H+'eclipsing-partners.csv');cat=pd.read_csv(C.R+'../../catalogue/systems-table.csv',usecols=['row_id','tic'],low_memory=False).drop_duplicates('tic').set_index('tic').row_id;L={}
for f in glob.glob(C.R+'../2026-12-*/*.csv')+[C.R+x for x in('edge-on/eclipsers.csv','white-dwarfs/on-dates.csv','edge-on/second-looks-uncounted.csv')]:
    try: s=set(pd.to_numeric(pd.read_csv(f,usecols=['tic'],low_memory=False).tic,errors='coerce').dropna().astype(int))
    except Exception: continue
    for t in s&set(g.tic): L.setdefault(t,[]).append('/'.join(f.split('/')[-2:]))
O=[]
for r in g.itertuples():
    x=q.loc[f'Q{r.tic}'];M=[];S=P.light(f'Q{r.tic}',x)
    for c in [float(v) for v in str(r.btjd).split()]:
        for s,t,z,e in S:
            i=abs(t-c)<max(.35,r.hours/24*.9)
            if t[0]<c<t[-1] and i.sum()>8: y=1-z[i];k=y>.5*np.sort(y)[-3:].mean();M.append((t[i][k]*y[k]).sum()/y[k].sum())
    M=sorted(M);p,e=x.period,x.period_error;how='Gaia'
    if r.tic in OWN and len(M)>1:
        n=np.round((np.array(M)-M[0])/p);f=abs((np.array(M)-M[0])/p-n)<.03
        if f.sum()>1: p=np.polyfit(n[f],np.array(M)[f],1)[0];e=.02/np.ptp(n[f]);how='its eclipses'
    m=max(M) if M else float(str(r.btjd).split()[-1]);n=np.ceil((4406.5-m)/p);O.append((r.tic,r.source_id,cat.get(r.tic,'; '.join(sorted(L.get(r.tic,[])))[:80] or 'in no list here'),r.Tmag,r.ra,r.dec,' '.join('%.3f'%v for v in M),r.hours,r.ppt,round(p,4),round(e,4),how,r.eccentricity,r.m1,r.m2_dark,round(m+n*p,2),utc(m+n*p),round(abs(n)*e+.02,2)))
d=pd.DataFrame(O,columns='tic source_id standing Tmag ra dec mids_btjd hours ppt period period_err period_from ecc m1 m2_dark next_btjd next_utc next_err_d'.split());d.sort_values('next_btjd').to_csv(C.H+'next-dates.csv',index=False);pd.set_option('display.width',250);pd.set_option('display.max_colwidth',60);print(d.sort_values(['standing','period'])[['tic','standing','Tmag','mids_btjd','hours','ppt','period','period_err','ecc','m2_dark','next_utc','next_err_d']].to_string())
