"""Where on the pixels the second eclipses of second_clocks_fainter.py go missing: TIC, row, (sector, date, pixels from the star) for its deepest ones, then the same for the pair's own.
python3 fainter_places.py ROW,ROW... > fainter-places-output.txt   (after second_clocks_fainter.py; some 10 s a star)"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import second_clocks_fainter as X,numpy as np,pandas as pd,os
SC=X.SC
def one(a):
    t,i,Pp,P2,E2,hrs=a;D=X.light(i)[t];r=SC.resid(t,D);s,T,g,e=r;n=np.round((T-E2)/P2);c=E2+n*P2;h=min(hrs/48,.1);u=[]
    for y in sorted((np.median(g[j]),int(s[j][0]),float(np.median(c[j]))) for j in [(n==k)&(abs(T-c)<h) for k in np.unique(n)] if j.sum()>=2):
        if sum(q[1]==y[1] for q in u)<2 and len(u)<6: u.append(y)
    q=SC.d.loc[t];out=[]
    for s_ in sorted({y[1] for y in u}): SC._get((t,s_,q.ra,q.dec))
    m0=u[0][1];TT=T[s==m0];own=[]
    m=np.ceil((TT[0]-q.epoch_btjd)/Pp)*Pp+q.epoch_btjd;own=[SC.spot(t,m0,m+k*Pp,q.duration_h) for k in range(3)]
    return t,q.review_id,[(y[1],round(y[2],2),round(float(SC.spot(t,y[1],y[2],hrs)),2)) for y in u],np.round(own,2)
if __name__=='__main__':
    q=pd.concat([pd.read_csv(X.W+f'fainter-part{i}.csv').assign(part=i) for i in range(10) if os.path.exists(X.W+f'fainter-part{i}.csv')]);q=q[q.row.isin(sys.argv[1].split(','))]
    with X.ProcessPoolExecutor(6) as p:
        for r in p.map(one,[(z.tic,z.part,z.pair_period,z.second_period,z.epoch_btjd,z.hours) for z in q.itertuples()]): print(*r)
