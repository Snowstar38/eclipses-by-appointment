"""Dips of ../raw-search/dips.py that no known eclipse explains, for the lists of rows.py and rows_quiet.py -> kept.csv in the cache and on screen.   python3 sift.py edge|quiet"""
import os,sys,numpy as np,pandas as pd
C=os.path.expanduser('~/.cache/duet-%slight/'%sys.argv[1]);q=pd.read_csv(C+'rows.csv').drop_duplicates('row_id').set_index('row_id')
d=pd.concat([pd.read_csv(C+x) for x in('dips.csv','dips1.csv')]).rename(columns={'h':'w'}).reset_index(drop=True);f=lambda a:(a+.5)%1-.5
for a,b in dict(P='Puse',T14='T14',G='gaia_g_mag',dep='dep',dep2='dep2',Pg='gaia_orbit_period_d').items(): d[a]=d.row.map(q[b])
d['T14']=d['T14'].fillna(5);ph=d.row.map(q.ph2) if 'ph2' in q else pd.Series(np.nan,d.index)
d['hp']=f(d.phase)*d.P*24;d['hs']=np.where(ph.notna(),f(d.phase-ph)*d.P*24,999.)
rise=d[d.sign<0].groupby(['row','s']).sn.max().to_dict();d['rise']=[rise.get((r,s),5.5) for r,s in zip(d.row,d.s)]
D=d[d.sign==1].copy();D['off']=np.hypot(D.dx,D.dy);tol=np.maximum(D['T14']*.75+D.w/2,4)
# how many other dips fall at the same phase of the pair
D['same']=0
for r,g in D.groupby('row'):
    P=g.P.iloc[0];x=abs(f(g.phase.values[:,None]-g.phase.values[None]))*P*24<4;D.loc[g.index,'same']=x.sum(1)-1
K=D[(D.hp.abs()>tol)&(D.hs.abs()>tol)&(D.sn>7)&(D.sn>1.25*D.rise)&(D.near<=6)&(D.off<.8)&(D.pxsn>6)&(D.pxppt.between(.5*D.ppt,2*D.ppt))&(D.bgppt.abs()<.4*D.ppt)&(D.ppt26.between(.35*D.ppt,2*D.ppt))]
K=K.assign(n=K.groupby('row').row.transform('size'),kind=K.row.map(q.kind) if 'kind' in q else '')
print(len(D),'dips; kept',len(K),'in',K.row.nunique(),'stars');K.to_csv(C+'kept.csv',index=False)
if __name__=='__main__':
    pd.set_option('display.width',250);pd.set_option('display.max_rows',900);print(K.sort_values(['n','row','t'])['row s sn t w ppt ppt26 phase same rep cover P Pg T14 G dep dep2 hp off near rise kind n'.split()].round(3).head(int(os.environ.get('N',400))).to_string(index=False))
