"""The 9,393 quiet stars: dips shared with few others on their camera, grouped star by star -> quiet.csv in the cache and on screen.   python3 quiet.py   (after dips.py on rows_quiet.py's list)"""
import os,numpy as np,pandas as pd
C=os.path.expanduser('~/.cache/duet-quietlight/');q=pd.read_csv(C+'rows.csv').set_index('row_id')
d=pd.concat([pd.read_csv(C+x) for x in('dips.csv','dips1.csv')]).rename(columns={'h':'w'}).reset_index(drop=True);d['off']=np.hypot(d.dx,d.dy)
rise=d[d.sign<0].groupby(['row','s']).sn.max().to_dict();d['rise']=[rise.get((r,s),5.5) for r,s in zip(d.row,d.s)];D=d[d.sign==1].copy()
n=D.groupby(['s','cam']).row.transform('nunique')
bn=D.assign(b=(D.t/.25).round()).groupby(['s','b']).row.nunique().to_dict();D['all']=[max(bn.get((s,round(t/.25)+k),0) for k in(-1,0,1)) for s,t in zip(D.s,D.t)]
K=D[(D.sn>9)&(D.sn>1.4*D.rise)&(D.near<=2)&(D['all']<=8)&(D.off<.7)&(D.pxsn>6)&D.pxppt.between(.5*D.ppt,2*D.ppt)&(D.bgppt.abs()<.3*D.ppt)&D.ppt26.between(.4*D.ppt,2*D.ppt)].copy()
K['n']=K.groupby('row').row.transform('size');K['G']=K.row.map(q.gaia_g_mag);K['Pg']=K.row.map(q.gaia_orbit_period_d);K['m2']=K.row.map(q.m2_dark);K['sig']=K.row.map(q.significance);K.to_csv(C+'quiet.csv',index=False)
if __name__=='__main__':
    print(len(D),'dips; kept',len(K),'in',K.row.nunique());g=K.groupby('row').agg(n=('n','first'),ppt=('ppt','median'),sn=('sn','max'),G=('G','first'),Pg=('Pg','first'),m2=('m2','first'),sig=('sig','first'),w=('w','median'),t=('t',lambda x:' '.join('%.2f'%v for v in sorted(x)[:7])),s=('s',lambda x:' '.join(str(v) for v in sorted(set(x))[:6])))
    pd.set_option('display.width',230);pd.set_option('display.max_colwidth',75);pd.set_option('display.max_rows',900);print(g.sort_values(['n','ppt'],ascending=False).round(2).to_string())
