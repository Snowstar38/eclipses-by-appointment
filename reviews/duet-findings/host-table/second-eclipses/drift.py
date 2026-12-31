"""Does the gap between the two eclipses move?  One period, one gap and one steady drift of the gap for every pair with both kinds of eclipse seen twice a year or more apart -> drift-output.txt.   python3 drift.py (after table.py)"""
import os
import pandas as pd,numpy as np
C=os.path.expanduser('~/.cache/duet-newlight/');H=os.path.dirname(os.path.abspath(__file__))+'/';E=pd.read_csv(C+'timed.csv');E=E[~((E.row=='R4494')&(E.s==76))];d=pd.read_csv(H+'second-eclipses.csv').set_index('row_id')
O=[]
for r,g in E[E.row.isin(d.index)&(E.e<.03)].groupby('row'):
    P=d.period[r];P=P if P==P else d.period_table[r];x=[]
    for k in(1,2):
        h=g[(g.kind==k)];h=h[h.ppt>.45*h.ppt.quantile(.75)];x.append(h)
    a,b=x
    if min(len(a),len(b))<2 or min(np.ptp(a.t),np.ptp(b.t))<300: continue
    t=np.r_[a.t,b.t];s=np.r_[np.zeros(len(a)),np.ones(len(b))];n=np.r_[a.n,b.n];tm=np.mean(t);e=np.hypot(np.r_[a.e,b.e],.0015)
    A=np.c_[np.ones(len(t)),n,s,s*(t-tm)/365.25];w=1/e
    if np.linalg.matrix_rank(A)<4: continue
    for _ in range(4): c=np.linalg.lstsq(A*w[:,None],t*w,rcond=None)[0];res=t-A@c;w=1/e/np.sqrt(np.maximum(1,abs(res)/e/2))
    dof=len(t)-4;c2=((res*w)**2).sum()/max(dof,1);cv=np.linalg.pinv((A*w[:,None]).T@(A*w[:,None]))*max(1,c2);O.append((r,P,len(a),len(b),c[3]*1440,np.sqrt(cv[3,3])*1440,c2,np.ptp(t)/365.25))
o=pd.DataFrame(O,columns='row P n1 n2 min_yr err chi2 span'.split());o['sig']=(o.min_yr/o.err).abs();t=o.sort_values('sig',ascending=False).round(2).to_string(index=False);z=f'{len(o)} pairs; middle size of the drift {o.min_yr.abs().median():.1f} min a year, middle error {o.err.median():.1f}; over 3 errors {(o.sig>3).sum()}';print(t);print(z);open(H+'drift-output.txt','w').write(z+'\n'+t+'\n')
