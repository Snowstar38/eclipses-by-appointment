"""Catalogue rows whose eclipses another public list reports: who, when, at what period, and whether that was before the row was added.
claims.csv holds the stars of seven lists filed in the public ledger github.com/macrogrants/skydex (CC BY 4.0) and the catalogue rows the house matched in three Zenodo records (Mukhanov 24923266, Tekulapally 25226268, Kadlec 25320279), each with the period it gives and the day its table was committed or published: Wallner's 736 long DR3 orbits
timed in ASAS-SN and ZTF and his 98 in TESS (his Zenodo records are dated two weeks earlier), Kapsoulis's 176 (also Zenodo 25305275), minimumnz's DR4 astrometric orbits, the VULTUR 121, Lantin's, and Tyagi's.
A claim counts when the star matches by TIC or Gaia DR3 id and its period is 1, 2, 1/2, 3, 1/3, 3/2, 2/3, 4 or 1/4 times the row's to 1%.
Run from the repository root:  python3 reviews/duet-findings/novelty/public_ledger_overlap.py     (needs numpy, pandas)   Writes public-ledger/overlap.csv and public-ledger/output.txt."""
import os,sys,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));O=os.path.join(H,'public-ledger','');R=os.path.join(H,'..','..','');out=open(O+'output.txt','w')
def say(*a): print(*a);print(*a,file=out)
c=pd.read_csv(R+'../catalogue/systems-table.csv',dtype=str);c['p']=pd.to_numeric(c.eclipse_period_d.str.extract(r'([\d.]+)')[0])
c['added_date']=c.added.map(lambda a:'2026-11-05' if a.startswith('through') else a[:10])
w=pd.read_csv(O+'claims.csv',dtype=str);w['period_d']=w.period_d.astype(float)
m=pd.concat([w[w.id_kind==k].merge(c,left_on='id',right_on=v) for k,v in(('tic','tic'),('gaia_dr3','gaia_dr3_source_id'))])
A=[1,2,.5,3,1/3,1.5,2/3,4,.25];m['ratio']=m.period_d/m.p;m['same']=[any(abs(x/a-1)<.01 for a in A) for x in m.ratio];m['before_row']=m.public_date<m.added_date
say(len(w),'claims on',w.id.nunique(),'ids;',m.row_id.nunique(),'catalogue rows are among them,',m[m.same].row_id.nunique(),'at the same period or a simple multiple')
s=m[m.same];say('\nrows per list, and those public before the row was added');say(s.groupby('list').agg(rows=('row_id','nunique'),before=('before_row','sum')).to_string())
b=s[s.before_row].sort_values('public_date').drop_duplicates('row_id');say('\nclaimed first elsewhere:',len(b),'rows',b.confidence.value_counts().to_dict())
F={'2026-12-19-dr4-adjudication':'December 19','2026-12-20-orbit-recheck':'December 20','2026-12-20-second-look-screen':'December 20 second look','2026-12-23-long-appointments':'December 23','2026-12-24-stacked-appointments':'December 24'};no={}
say('\n"no earlier eclipse candidate in the sources checked", as the reviews list them, and how many of those a list above had first')
for d,n in F.items():
    q=pd.read_csv(R+d+'/no-earlier-flag.csv',dtype=str,encoding='utf-8-sig');x=b[b.tic.isin(q.tic)];say(f'  {n}: {len(q)} rows, {len(x)} claimed first  ->  {len(q)-len(x)}   ({x.confidence.eq("confirmed").sum()} confirmed)')
    for r in x.row_id: no[r]=n
b=b.assign(no_earlier_flag_list=b.row_id.map(no).fillna(''))
f=s[~s.row_id.isin(b.row_id)&s.list.str.contains('ASAS-SN')&((s.ratio-1).abs()<.003)];say('\nrows the catalogue had first and ASAS-SN or ZTF then showed at the same period (independent photometry):',f.row_id.nunique(),f.drop_duplicates('row_id').confidence.value_counts().to_dict())
s=s.assign(first_elsewhere=s.row_id.isin(b.row_id)&s.before_row,no_earlier_flag_list=s.row_id.map(no).fillna(''))
s[['row_id','confidence','tic','gaia_dr3_source_id','added_date','list','public_date','period_d','period_err_d','eclipse_period_d','ratio','note','first_elsewhere','no_earlier_flag_list']].sort_values(['row_id','public_date']).to_csv(O+'overlap.csv',index=False,float_format='%.8g')
