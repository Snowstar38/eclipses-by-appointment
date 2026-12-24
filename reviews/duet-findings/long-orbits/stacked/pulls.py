"""The stacked-appointment additions (R3859-R4138): periods from the review's eclipse times against Gaia DR4's, the tabled periods against the same fits, second-eclipse phases, and eclipses that leave a straight line.
Times are the review's, corrected with timing/time_offsets.py where they come from QLP; each error gets 2 min plus 0.5% of T14 added.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/stacked/pulls.py > reviews/duet-findings/long-orbits/stacked/pulls-output.txt   (writes periods.csv)"""
import os,sys,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','..');sys.path.insert(0,os.path.join(D,'timing'));import time_offsets as C
R=os.path.join(D,'..','2026-12-24-stacked-appointments');h=pd.read_csv(os.path.join(R,'host-stars.csv')).set_index('tic');e=pd.read_csv(os.path.join(R,'events','events.csv'))
s=h.period_status.str.extract(r'at ([\d.]+) \+- ([\d.]+)').astype(float);h['P4'],h['s4']=s[0],s[1]
e=e[(e.used==1)&(e.whole==1)&e.err_d.notna()&(e.err_d<.2)].copy()
e["t"]=[b-(float(np.ravel(C.correction_min(int(q),b,h.ra_deg[t],h.dec_deg[t],int(t)))[0])/1440 if c=='QLP' else 0) for b,q,t,c in zip(e.btjd,e.sector,e.tic,e.source)]
e['s']=np.sqrt(e.err_d**2+((2+.3*e.tic.map(h.duration_h))/1440)**2);O=[];rw=lambda z:(np.percentile(z,84.13)-np.percentile(z,15.87))/2
for t,x in e.groupby('tic'):
    K=[(k,g) for k,g in x.groupby('kind') if len(g)>1]
    if not K or sum(len(g) for _,g in K)<2: continue
    A=[];y=[];w=[]
    for i,(k,g) in enumerate(K): z=np.zeros((len(g),len(K)+1));z[:,i]=1;z[:,-1]=g.cycle;A.append(z);y.append(g.t);w.append(1/g.s)
    A,y,w=np.vstack(A),np.concatenate(y),np.concatenate(w);Q=np.linalg.inv((A*w[:,None]).T@(A*w[:,None]));p=Q@(A.T@(y*w*w));r=(y-A@p)*w;n=len(y)-len(p)
    ph=ep=np.nan
    if len(K)==2: ph=((p[1]-p[0] if K[1][0]=='other' else p[0]-p[1])/p[-1])%1;ep=np.sqrt(Q[0,0]+Q[1,1]-2*Q[0,1])/p[-1]
    O.append((h.review_id[t],t,p[-1],Q[-1,-1]**.5,h.P4[t],h.s4[t],h.dr4_solution[t],h.dr4_e[t],h.period_days[t],h.period_err_days[t],h.duration_h[t],h.depth_ppt[t],len(y),(r**2).sum(),n,60*24*np.abs(r/w).max(),ph,ep))
o=pd.DataFrame(O,columns='row_id tic P sP P4 s4 solution e tabled tabled_err T14_h depth_ppt events chi2 dof worst_min phase2 phase2_err'.split());o['pull']=(o.P-o.P4)/np.hypot(o.sP,o.s4);o.round(6).to_csv(os.path.join(H,'periods.csv'),index=False)
print('%d rows: DR4 period pull median %+.2f, robust width %.2f, %d beyond 2 sigma, %d beyond 3'%(len(o),o['pull'].median(),rw(o['pull']),(o['pull'].abs()>2).sum(),(o['pull'].abs()>3).sum()))
for a,b in((20,30),(30,50),(50,300)): q=o[(o.P>=a)&(o.P<b)];print('  P %d-%d d: %d, width %.2f'%(a,b,len(q),rw(q['pull'])))
d=(o.tabled-o.P)/np.hypot(o.sP,o.tabled_err.fillna(0));print('tabled periods off by more than 3 combined errors:',o[d.abs()>3].row_id.tolist())
q=o[(o.dof>0)];print('reduced chi2 of the times: median %.2f; above 4:'%(q.chi2/q.dof).median());print(q[(q.chi2/q.dof>4)][['row_id','tic','P','T14_h','depth_ppt','events','chi2','dof','worst_min']].round(3).to_string(index=False))
print('pulls beyond 2.5:');print(o[o['pull'].abs()>2.5][['row_id','tic','P','sP','P4','s4','e','events','pull']].round(5).to_string(index=False))
c=o[o.phase2.notna()&(o.phase2_err<.003)];print('%d second-eclipse phases; circular-looking (|phase - 0.5| < 0.005): %d with median DR4 e %.3f, others %d with %.3f'%(len(c),((c.phase2-.5).abs()<.005).sum(),c[(c.phase2-.5).abs()<.005].e.median(),((c.phase2-.5).abs()>=.005).sum(),c[(c.phase2-.5).abs()>=.005].e.median()))
print('second eclipse half an orbit away but DR4 e > 0.1:');print(c[((c.phase2-.5).abs()<.005)&(c.e>.1)][['row_id','P','T14_h','phase2','phase2_err','e','solution']].round(4).to_string(index=False))
