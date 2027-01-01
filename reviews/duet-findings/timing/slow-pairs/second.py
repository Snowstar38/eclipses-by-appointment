"""The phase of each slow pair's other eclipse -> second.csv: from the files of this repository where one is measured, else from dips of the raw light that come at one phase in two laps or more.   python3 second.py"""
import glob,os,warnings,pandas as pd,numpy as np;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';R=os.path.realpath(H+'../../..')+'/';C=os.path.expanduser('~/.cache/slow/');q=pd.read_csv(C+'rows.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');f=lambda a:(a+.5)%1-.5
d=pd.concat([pd.read_csv(C+'dips.csv'),pd.read_csv(C+'dips1.csv')]);d=d[(d.sign==1)&d.row.isin(q.index)].reset_index(drop=True);d['P']=d.row.map(q.Puse);d['T0']=d.row.map(q['T0']);d['T14']=d.row.map(q['T14']).fillna(3*d.P**(1/3));d['off']=np.hypot(d.dx,d.dy)
d=d[(d.sn>7)&(d.off<.9)&(d.bgppt.abs()<.6*d.ppt)&(d.near<=4)&(abs(f(d.phase))*d.P*24>d['T14']*.7+d.h/2)&~((d.t-4360.26).abs()<.15)&~((d.t-4348.7).abs()<.15)&~((d.t-1791.4).abs()<.15)&~((d.t-1349).abs()<.35)&~((d.t-2909.67).abs()<.15)]
O=[]
for r,g in d.groupby('row'):
    P=g.P.iloc[0];n=np.floor((g.t.values-g['T0'].values)/P);x=abs(f(g.phase.values[:,None]-g.phase.values[None]))*P*24<4+.004*P*24;k=np.array([len(set(n[i])) for i in x]);w=np.array([g.sn.values[i].sum() for i in x]);j=np.lexsort((w,k))[-1]
    i=x[j];ph=(g.phase.values[j]+np.median(f(g.phase.values[i]-g.phase.values[j])))%1;O.append((r,round(ph,4),float(np.median(g.h.values[i]))*1.3,int(k[j]),round(float(np.median(g.ppt.values[i])),1),round(float(g.sn.values[i].max()),1)))
s=pd.DataFrame(O,columns='row phase hours laps ppt sn'.split());S={}
for fn in glob.glob(R+'**/*.csv',recursive=True):
    if 'slow-pairs' in fn: continue
    try: h=open(fn).readline().strip().split(',')
    except Exception: continue
    i=next((x for x in('review_id','row_id','row') if x in h),None);p=[x for x in h if x in('secondary_phase','phase2','ph2','sec_phase','ps')]
    if i and p:
        try: z=pd.read_csv(fn,usecols=[i]+p,low_memory=False)
        except Exception: continue
        for c in p:
            for r,x in zip(z[i],pd.to_numeric(z[c],errors='coerce')):
                if x==x and r in q.index: S.setdefault(r,[]).append(round(x%1,4))
s['on_file']=[min([abs(f(p-x))*q.Puse[r]*24 for x in S.get(r,[])] or [999])<12 for r,p in zip(s.row,s.phase)]
k=s[(s.laps>1)|s.on_file|((s.sn>25)&(s.ppt>8))].copy();have=set(k.row);A=[]
for r,v in S.items():
    if r in have: continue
    v=[x for x in v if abs(f(x))*q.Puse[r]*24>6]
    if v: A.append((r,float(np.median(v)) if np.ptp(v)<.05 else v[0],float(q['T14'].get(r)) if q['T14'].get(r)==q['T14'].get(r) else 3*q.Puse[r]**(1/3),0,np.nan,np.nan,True))
k=pd.concat([k,pd.DataFrame(A,columns=k.columns)]).sort_values('row');k.to_csv(H+'second.csv',index=False);print(len(k),'second phases;',int((k.laps>1).sum()),'seen in two laps or more;',int((k.on_file==False).sum()),'not on file here')
