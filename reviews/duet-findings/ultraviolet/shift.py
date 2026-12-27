"""How late each eclipse in GALEX is against TESS's clock, with errors widened by the visit's own neighbours (control.py) and the ultraviolet depth left free by 12% about 1.08 of TESS's (shifts.csv).
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/shift.py   (after forecast.py)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)

import os,pickle,numpy as np,pandas as pd,re
pass; V=pickle.load(open(O+'curves.pkl','rb')); 
exec(open(H+'/control.py').read().split("k=c[(c.star>0)")[0]); k=c[(c.star>0)&(c.se<.2)]; pull=k.groupby('v').apply(lambda q:max(1,np.sqrt(((q.sl/q.se)**2).mean())))
trap=lambda x,T,fl:np.clip((T/2-np.abs(x))/(T/2*(1-fl)+1e-9),0,1); out=[]
for (row,e),(x,z,zs,T,fl,dp,lv,le,pe,w,N,M) in V.items():
    pu=pull.get(f'{row}-{e}',2.); G=np.arange(-6,6.001,.05); K=np.arange(.8,1.45,.05); L=np.full((len(G),len(K)),np.inf)
    for i,g in enumerate(G):
        for j,q in enumerate(K):
            m=1-dp*q*trap(x-g,T,fl); a=(z*m/zs**2).sum()/(m*m/zs**2).sum(); ch=(((z-a*m)/zs)**2).sum()/pu**2
            if lv==lv: ch+=((lv-m.mean())/np.hypot(le,.015))**2
            L[i,j]=ch+((q-1.08)/.12)**2
    p=L.min(1); n0=(((z-1)/zs)**2).sum()/pu**2+(((lv-1)/np.hypot(le,.015))**2 if lv==lv else 0); i0=np.abs(G).argmin(); ok=G[p<p.min()+1]; ok4=G[p<p.min()+4]
    out.append(dict(row=row,eclipse=e,kind=w,N=N,x=x.mean(),T=T,depth=dp,level=lv,level_e=le,pull=pu,gain0=n0-p[i0],gainbest=n0-p.min(),z0=p[i0]-p.min(),best_min=G[p.argmin()]*60,lo1=ok.min()*60,hi1=ok.max()*60,lo2=ok4.min()*60,hi2=ok4.max()*60,pred_err_min=pe*60))
d=pd.DataFrame(out).sort_values('gain0',ascending=False); d.to_csv(O+'shifts.csv',index=False); print(d.round(2).to_string(index=False)); print('sum of gain at the forecast, forecast in eclipse:',d[(d.x.abs()<d['T']/2)].gain0.sum().round(1),len(d[(d.x.abs()<d['T']/2)]))
