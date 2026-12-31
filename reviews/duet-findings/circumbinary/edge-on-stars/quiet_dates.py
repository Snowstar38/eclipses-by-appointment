"""The quiet stars' dips against the dates on which Gaia's own orbits put an eclipse -> quiet-dates.csv.   python3 quiet_dates.py   (after quiet.py)"""
from quiet import *
H=os.path.dirname(os.path.abspath(__file__))+'/';R=os.path.abspath(H+'../..')+'/'
o=pd.read_csv(R+'edge-on/unseen/orbits.csv.gz');k=pd.read_csv(R+'edge-on/outcomes.csv.gz')[['tic','source_id']];o=o.merge(k,on='source_id').drop_duplicates('tic').set_index('tic')
import glob
known={}
for f in glob.glob(R+'**/*.csv',recursive=True)+glob.glob(R+'../../catalogue/*.csv')+glob.glob(R+'../*/*.csv'):
    if '/edge-on/outcomes' in f or 'edge-on-stars' in f or 'tic-records' in f or 'uv-' in f or 'dates' in f: continue
    try: h=open(f).readline().strip().split(',')
    except Exception: continue
    c=next((x for x in('tic','TIC','tic_id') if x in h),None)
    if c:
        try:
            for t in pd.to_numeric(pd.read_csv(f,usecols=[c],low_memory=False)[c],errors='coerce').dropna().astype(int).unique(): known.setdefault(t,[]).append(os.path.relpath(f,R))
        except Exception: pass
O=[]
for r,g in K.groupby('row'):
    t=int(r[1:]);a=o.loc[t] if t in o.index else None;b=[]
    for x in g.itertuples():
        z=(99,99,'',0)
        if a is not None:
            for nm in('conj_a_btjd','conj_b_btjd'):
                n=round((x.t-a[nm])/a.period);dt=x.t-a[nm]-n*a.period;s=np.sqrt(a.t_periastron_error**2*0+ (n*a.period_error)**2+(max(.02*a.period,min(a.t_periastron_error,.1*a.period)))**2)
                if abs(dt)/a.period<abs(z[1]): z=(dt/s,dt/a.period,nm[5],s)
        b.append(z)
    near=[abs(v[1])<.06 for v in b];O.append((r,t,len(g),g.G.iloc[0],g.Pg.iloc[0],a.period_error if a is not None else np.nan,a.eccentricity if a is not None else np.nan,g.sig.iloc[0],g.m2.iloc[0],round(g.ppt.max(),1),g.w.median(),sum(near),' '.join('%.3f%s%+.1fd'%(x.t,v[2],v[1]*g.Pg.iloc[0]) for x,v in zip(g.sort_values('t').itertuples(),[b[i] for i in np.argsort(g.t.values)]))[:120],';'.join(sorted(set(os.path.basename(f) for f in known.get(t,[]))))[:70]))
d=pd.DataFrame(O,columns='row tic dips G Pg Pg_err ecc sig m2 ppt hours on_gaia_date dates earlier'.split());d.to_csv(C+'dates.csv',index=False)
if __name__=='__main__':
    pd.set_option('display.width',260);pd.set_option('display.max_colwidth',100);pd.set_option('display.max_rows',900);x=d[d.dips<=5];print(len(d),(d.on_gaia_date==d.dips).sum(),'all on Gaia dates;',(x.on_gaia_date==x.dips).sum(),'of',len(x),'with 1-5 dips; known elsewhere',(d.earlier!='').sum());print(x[x.on_gaia_date==x.dips].sort_values('G').drop(columns=['tic','sig']).round(3).to_string(index=False));print(x[x.on_gaia_date<x.dips].sort_values('G').drop(columns=['tic','sig']).round(3).to_string(index=False));print(d[d.dips>5].sort_values('G').drop(columns=['tic','dates']).round(3).to_string(index=False))
