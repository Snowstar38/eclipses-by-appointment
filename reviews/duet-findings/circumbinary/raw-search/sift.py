"""Dips that come at no recorded eclipse of the pair, on the star's own pixels, not shared with neighbours, and at a phase where no other dip lies -> singles.csv.   python3 sift.py"""
import glob,pandas as pd,numpy as np,os,warnings,pickle;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../../';C=os.path.expanduser('~/.cache/duet-newlight/')
q=pd.read_csv(os.path.expanduser('~/.cache/duet-changers/rows.csv'),low_memory=False).drop_duplicates('row_id').set_index('row_id')
S={}
for f in glob.glob(R+'**/*.csv',recursive=True):
    try: h=open(f).readline().strip().split(',')
    except Exception: continue
    i=next((x for x in('review_id','row_id','row') if x in h),None);p=[x for x in h if x in('secondary_phase','phase2','ph2','sec_phase','ps')]
    if i and p:
        try: d=pd.read_csv(f,usecols=[i]+p,low_memory=False)
        except Exception: continue
        for c in p:
            v=pd.to_numeric(d[c],errors='coerce')
            for r,x in zip(d[i],v):
                if x==x: S.setdefault(r,set()).add(round(x%1,3))
print('rows with a second phase on record',len(S))
d=pd.concat([pd.read_csv(C+'dips.csv'),pd.read_csv(C+'dips1.csv')]).rename(columns={'h':'w'}).reset_index(drop=True)
d['P']=d.row.map(q.Puse);d['T14']=d.row.map(q['T14']).fillna(4);d['G']=d.row.map(q.gaia_g_mag);d['dep']=d.row.map(q.dep);d['dep2']=d.row.map(q.dep2);d['Pg']=d.row.map(q.gaia_orbit_period_d)
f=lambda a:(a+.5)%1-.5;d['hp']=(f(d.phase)*d.P*24).round(1)
d['hs']=[min([abs(f(p-x))*P*24 for x in S.get(r,[])] or [999]) for r,p,P in zip(d.row,d.phase,d.P)]
rise=d[d.sign<0].groupby(['row','s']).sn.max().to_dict();d['rise']=[rise.get((r,s),5.5) for r,s in zip(d.row,d.s)]
D=d[d.sign==1].copy();D['off']=np.hypot(D.dx,D.dy);tol=np.maximum(D['T14']*.7+D.w/2,4);same=np.zeros(len(D),int);pos={i:n for n,i in enumerate(D.index)}
for r,g in D.groupby('row'):
    if len(g)<2: continue
    P=g.P.iloc[0];x=abs(f(g.phase.values[:,None]-g.phase.values[None]))*P*24<3+.05*g.w.values.mean();same[[pos[i] for i in g.index]]=x.sum(1)-1
D['same']=same
K=D[(D.hp.abs()>tol)&(D.hs>tol)&(D.sn>8)&(D.sn>1.3*D.rise)&(D.rep==0)&(D.near<=4)&(D.off<.8)&(D.pxsn>8)&(D.pxppt.between(.55*D.ppt,1.9*D.ppt))&(D.bgppt.abs()<.4*D.ppt)&(D.ppt26.between(.35*D.ppt,2*D.ppt))]
print(len(D),'dips; kept',len(K),'in',K.row.nunique());K.to_csv(C+'sifted-all.csv',index=False)
A=K[K.same==0].copy();E=pd.read_csv(R+'duet-findings/triples/extra-dips/events-all.csv');A['rec']=[((E.tic==q.tic[r])&((E.time-t).abs()<.5)).any() for r,t in zip(A.row,A.t)]
A['long']=A.P>13.7
pd.set_option('display.width',250);pd.set_option('display.max_rows',900);c=['row','s','sn','t','w','ppt','ppt26','phase','cover','P','Pg','T14','G','dep','dep2','hp','off','near','rise','rec']
A[c].round(3).to_csv(H+'singles.csv',index=False);print(len(A),A.row.nunique());B=A[(A.cover>=1)|(A.P<13.7)];print('phase watched again, nothing there:',len(B));print(B.sort_values('sn',ascending=False)[c].round(3).to_string(index=False))
