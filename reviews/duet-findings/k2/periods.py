"""Periods from K2 and TESS together (4 to 10 years apart): K2's own eclipses count the cycles to each TESS sector, step by step, and one line goes through all; the tabled period's walk off it over 8 years.
Run from the repository root:  python3 reviews/duet-findings/k2/periods.py > reviews/duet-findings/k2/periods-output.txt   (writes periods.csv, from events.csv)"""
import os,numpy as np,pandas as pd
D=os.path.dirname(os.path.abspath(__file__));C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');d=pd.read_csv(D+'/events.csv');O=[]
BAD={('R3924',2384.27)}
for (r,k),g in d.groupby(['row_id','kind']):
    P=g.P0.iloc[0];L=[]
    for s in('k2','tess'):
        q=g[(g.set==s)&g.err_min.notna()&(g.err_min<60)]
        if len(q):
            m=q.depth.median();q=q[(q.depth>.75*m)&(q.depth<1.3*m)&(q.err_min<4*q.err_min.median())]
            if len(q): L.append(q)
    if len(L)<2 or L[0].set.iloc[0]!='k2' or len(L[0])<1: continue
    a,b=L;f=lambda t,e:(lambda A,w:np.linalg.lstsq(A*w[:,None],t*w,rcond=None)[0])(np.c_[np.ones(len(t)),n],1/e)
    t=a.btjd.values;e=np.hypot(a.err_min.values,.2)/1440;n0=np.round((t-t[0])/P);T=list(t);E=list(e);N=list(n0);amb=0
    if len(t)>1:
        n=n0;p=f(t,e);res=np.abs(t-p[0]-p[1]*n);kp=res<max(4*1.4826*np.median(res),.002);T,E,N=list(t[kp]),list(e[kp]),list(n[kp])
    if len(T)<1: continue
    if len(set(N))>1: n=np.array(N);A=np.c_[np.ones(len(n)),n]/np.array(E)[:,None];V=np.linalg.inv(A.T@A);p=V@A.T@(np.array(T)/np.array(E));res=(np.array(T)-p[0]-p[1]*n)/np.array(E);V*=max(1,(res**2).sum()/max(len(n)-2,1))
    else: p=np.array([T[0]-N[0]*P,P]);V=np.diag([E[0]**2,(P*3e-4)**2])
    how='K2' if len(set(N))>1 else 'table';b=b.sort_values('btjd')
    for u,h in zip(b.btjd,np.hypot(b.err_min,.3)/1440):
        c=(u-p[0])/p[1];m=round(c);sc=np.sqrt(V[0,0]+2*m*V[0,1]+m*m*V[1,1])/p[1];amb=max(amb,sc)
        if abs(c-m)>.3: amb=9
        if sc>.12: break
        T.append(u);E.append(h);N.append(m);n=np.array(N);A=np.c_[np.ones(len(n)),n]/np.array(E)[:,None];V=np.linalg.inv(A.T@A);p=V@A.T@(np.array(T)/np.array(E));res=(np.array(T)-p[0]-p[1]*n)/np.array(E);V*=max(1,(res**2).sum()/max(len(n)-2,1))
    if not(T[-1]>1400) or amb>.12: O.append(dict(row_id=r,kind=k,P_table=C.eclipse_period_d[r],note='cycles open (%.2f), from %s; K2 alone %.5f'%(amb,how,p[1])));continue
    o=(np.array(T)-p[0]-p[1]*n)*1440;w=(float(C.eclipse_period_d[r])-p[1]);O.append(dict(row_id=r,kind=k,P=p[1],P_err=V[1,1]**.5,T0=p[0]+p[1]*round((3500-p[0])/p[1]),n=len(T),rms_min=np.sqrt(np.average(o**2,weights=1/np.array(E)**2)),max_min=np.abs(o).max(),P_table=C.eclipse_period_d[r],walk_8yr_h=w*2922/p[1]*24,cycle_doubt=amb,note=how))
o=pd.DataFrame(O);o.round(7).to_csv(D+'/periods.csv',index=False,lineterminator='\n');print(o[o.kind=='pri'].round(dict(rms_min=2,max_min=1,walk_8yr_h=2,cycle_doubt=3,P=6,P_err=7,T0=4)).to_string())
