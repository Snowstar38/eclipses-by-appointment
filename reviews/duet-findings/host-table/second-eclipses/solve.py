"""One period for both kinds of eclipse, the phase of the second and e cos w -> solve.csv in the cache; printed.  R4494 in sector 76 is stray light and is left out.   python3 solve.py"""
import os,numpy as np,pandas as pd
C=os.path.expanduser('~/.cache/duet-newlight/');E=pd.read_csv(C+'timed.csv');E=E[~((E.row=='R4494')&(E.s==76))];L=pd.read_csv(C+'timed-rows.csv').set_index('row');q=pd.read_csv(os.path.expanduser('~/.cache/duet-changers/rows.csv'),low_memory=False).drop_duplicates('row_id').set_index('row_id')
T=pd.read_csv(os.path.dirname(os.path.abspath(__file__))+'/../../../../catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id').eclipse_period_d
def ecosw(ph):   # the phase between conjunctions fixes e cos w but for a small term in e sin w; here at e sin w = 0
    from math import pi
    lo,hi=-.95,.95
    def f(x): # w=0 or 180, e=|x|
        e=abs(x);w=0 if x>0 else np.pi
        M=lambda nu:(lambda E:E-e*np.sin(E))(2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2)))
        return ((M(1.5*np.pi-w)-M(.5*np.pi-w))/(2*np.pi))%1
    for _ in range(60):
        m=(lo+hi)/2;lo,hi=(m,hi) if f(m)<ph else (lo,m)
    return m
O=[]
for r,g in E.groupby('row'):
    P0=T[r];V=[]
    for k in(1,2):
        h=g[g.kind==k];top=h.ppt[h.e<.02].quantile(.75) if (h.e<.02).any() else np.nan;V.append(h[(h.ppt>.45*top)&(h.e<.03)]);V.append(len(h))
    a,na,b,nb=V
    if not len(b): O.append((r,P0,0,0,na,nb)+(np.nan,)*11);continue
    x=pd.concat([a,b]);n=x.n.values;two=(x.kind==2).values.astype(float);cols=[np.ones(len(x)),n]+([two] if len(a) else []);A=np.array(cols).T;w=1/np.hypot(x.e,.0015).values;t=x.t.values
    if np.linalg.matrix_rank(A)<A.shape[1]: O.append((r,P0,len(a),len(b),na,nb,np.nan,np.nan,((b.t.iloc[0]-a.t.iloc[0])/P0)%1 if len(a) else np.nan)+(np.nan,)*3+(a.ppt.median(),b.ppt.median(),a.h.median(),b.h.median(),np.nan));continue
    for _ in range(4): c=np.linalg.lstsq(A*w[:,None],t*w,rcond=None)[0];res=t-A@c;w=1/np.hypot(x.e,.0015).values/np.sqrt(np.maximum(1,abs(res)/.006))
    cv=np.linalg.pinv((A*w[:,None]).T@(A*w[:,None]));ph=(c[2]/c[1])%1 if len(a) else np.nan
    O.append((r,P0,len(a),len(b),na,nb,c[1],np.sqrt(cv[1,1]),ph,np.sqrt(cv[2,2])/c[1] if len(a) else np.nan,ecosw(ph) if len(a) else np.nan,1.48*np.median(abs(res))*1440,a.ppt.median(),b.ppt.median(),a.h.median(),b.h.median(),abs(res).max()*1440))
d=pd.DataFrame(O,columns='row Ptab n1 n2 w1 w2 P eP phase ephase ecosw rms d1 d2 h1 h2 worst'.split());d['drift_h']=(d.P-d.Ptab).abs()*2500/d.P*24;d['sn']=d.row.map(L.sn);d.to_csv(C+'solve.csv',index=False)
if __name__=='__main__': pd.set_option('display.width',250);print(d.round(4).to_string(index=False))
