"""The readings of draws.json in words: python3 show.py > output.txt"""
import json,numpy as np,datetime
D=json.load(open('draws.json'));U=lambda v:(datetime.datetime(2000,1,1,12)+datetime.timedelta(days=v+5455)).strftime('%Y-%m')
c=np.array([d[0] for d in D]);X=np.array([d[1] for d in D]);lean=np.array([d[2] for d in D]);emax=np.array([d[6] for d in D]);per=np.array([d[7] for d in D]);en=np.array([d[8] for d in D]);e0=np.array([d[5] for d in D]);R=np.exp(X[:,3])+np.exp(X[:,4])
print(len(D),'draws');safe=per>1.6*R;print('closest pass over 1.6 summed radii for 300 yr each way:',safe.sum())
for nm,k in(('all',np.ones(len(D),bool)),('lean<70, safe',safe&(lean<70)),('lean 70-120',(lean>=70)&(lean<120)),('of them safe',safe&(lean>=70)&(lean<120)),('lean>120, safe',safe&(lean>=120)),('safe',safe)):
    if k.sum()<3: print(nm,k.sum());continue
    f=lambda v:'%.3g (%.3g-%.3g)'%tuple(np.percentile(v[k],[50,16,84]))
    print(nm,k.sum(),'chi2 min %.1f'%c[k].min(),'| P3',f(X[:,12]),'e3',f(np.hypot(X[:,14],X[:,15])),'m1',f(np.exp(X[:,0])),'m2',f(np.exp(X[:,1])),'m3',f(np.exp(X[:,2])),'R1',f(np.exp(X[:,3])),'lean',f(lean),'| e0',f(e0),'emax',f(emax),'e at 2024, 2027.5, 2029, 2031',*[f(en[:,j]) for j in range(4)],'first peak',f(np.array([d[10] for d in D])))
    last=[];nxt=[];beg=[]
    for i in np.flatnonzero(k):
        q=np.array(D[i][9]);a=q[q<4206];last.append(a.max() if len(a) else 0);b=q[q>4206];nxt.append(b.min() if len(b) else 1e9)
    last,nxt=np.array(last),np.array(nxt);print('   last old eclipse',U(np.percentile(last,16)),U(np.median(last)),U(np.percentile(last,84)),' next season starts',[U(v) if v<1e8 else 'over 2079' for v in np.percentile(nxt,[2.5,16,50,84])],'before 2030: %.2f'%(nxt<U0).mean() if (U0:=5479) else '')
