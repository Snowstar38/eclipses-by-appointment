"""The dips of longfit.py and ondates.py in the bright giants that are worth an eye, one stretch a star (the clearest) -> bright-look.csv, and the same rules asked on dates moved by 0.1-0.4 of a turn, which shows what chance gives.
python3 bright_pick.py b-candg.csv D0.csv D1.csv out.csv   (b-candg.csv: candidates_giants.py with TO=b-)"""
import sys,numpy as np,pandas as pd
p=pd.read_csv(sys.argv[1]);p['known']=p.known.fillna('')
b=p[p.sn>12].assign(b=lambda x:(x.t/.5).round()).groupby(['f','b']).row.nunique().to_dict();p['sh']=[sum(b.get((s,round(t/.5)+k),0) for k in(-1,0,1))-int(sn>12) for s,t,sn in zip(p.f,p.t,p.sn)]   # other stars of the CCD that dip with it
ok=p.d26.between(.4*p.ppt,1.8*p.ppt)&(p['cov']>.55)
A=ok&(p.sn>15)&(p.sn>1.5*p.rise)&(p['sh']<=2)
fit=p.w.between(.25*p.dur,1.6*p.dur+4)
win=np.minimum(.04,12/p.period)
ri=p.sn/p.rise;str_=((p.sn>12)&(ri>.6))|((p.sn>8)&(ri>1.5))|(p.sn>16)
B=ok&fit&str_&(p.turn.abs()<win)
ctl=[(ok&fit&str_&(((p.turn-s+.5)%1-.5).abs()<win)) for s in(.12,-.12,.2,-.2,.28)]
D=pd.concat([pd.read_csv(x) for x in sys.argv[2:4]]);Dk=D[(D.z>9)&D.ppt2.between(.5*D.ppt,1.6*D.ppt)&(D.bg.abs()<D.ppt*3+3)]
print('A',p[A].row.nunique(),'B',p[B].row.nunique(),'chance',[p[c&~p.row.isin(p[B|A].row)].row.nunique() for c in ctl]);print('on dates',Dk.groupby('shift').row.nunique().to_dict())
u=p[A|B][['row','s','f','t','w','ppt','sn','turn','side','period','g','dur','known','rise']].assign(how=np.where(A[A|B],'A','B'));e=Dk[Dk['shift']==0];e=e.assign(s=e.f.str.split('-').str[0].astype(int),turn=e['lap']*0,side=e.side,sn=e.z,how='D')
q=p.drop_duplicates('row').set_index('row');e=e.assign(period=e.row.map(q.period),g=e.row.map(q.g),dur=e.row.map(q.dur),known=e.row.map(q.known),rise=e.row.map(q.rise));u=pd.concat([u,e[u.columns]])
u['best']=u.groupby('row').sn.transform('max');u['n']=u.groupby('row').f.transform('nunique');u['hows']=u.row.map(u.groupby('row').how.agg(lambda v:''.join(sorted(set(v)))))
u.to_csv(sys.argv[4].replace('.csv','-all.csv'),index=False);o=u.sort_values('sn',ascending=False).drop_duplicates('row');o.to_csv(sys.argv[4],index=False);print(len(o),o.hows.value_counts().to_dict(),'already',(o.known!='').sum())
