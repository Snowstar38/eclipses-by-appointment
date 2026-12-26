"""Three rows whose tabled period walks away from their eclipses: every dip of R1019, R1531 and R2802 in QLP's light to sector 98 (30-min bins kept by triples/extra-dips/search_all.py), found without a clock,
timed by its centroid and put on one line; the light at the tabled clock's own times is printed beside it.
Run from the repository root:  python3 reviews/duet-findings/host-table/three_clocks.py > reviews/duet-findings/host-table/three-clocks-output.txt"""
import os,pickle,numpy as np,pandas as pd
c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id');L=pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb'))
for r,lo,hi,Pg in(('R1019',30,80,2.18582),('R1531',4,10,3.12448),('R2802',5,12,18.8935)):
    ev=[];D=[]
    for tic,s,t,f in L:
        if tic!=int(c.tic[r]): continue
        f=f.astype(float);y=1e3*(1-f/pd.Series(f).rolling(49,center=True,min_periods=15).median().to_numpy());sd=1.4826*np.median(np.abs(y));i=np.where(y>4*sd)[0];D.append((s,t,y))
        for g in np.split(i,np.where(np.diff(i)>3)[0]+1):
            if len(g)<2 or not lo<y[g].max()<hi or t[g[0]]-t[0]<.1 or t[-1]-t[g[-1]]<.1: continue
            w=slice(max(0,g[0]-1),g[-1]+2);z=np.clip(y[w],0,None);ev.append((s,(t[w]*z).sum()/z.sum(),y[g].max()))
    e=np.array(ev);n=np.round((e[:,1]-e[-1,1])/Pg);k=np.abs(e[:,1]-e[-1,1]-n*Pg)<.12;q,V=np.polyfit(n[k],e[k,1],1,cov=True);o=e[k,1]-np.polyval(q,n[k]);P=float(c.eclipse_period_d[r])
    print(f'{r}: {k.sum()} eclipses in sectors {sorted(set(e[k,0].astype(int)))}, P {q[0]:.6f} +- {V[0,0]**.5:.6f} d, BTJD {q[1]:.4f}, rms {1440*o.std():.1f} min; tabled {P:.6f}, off by {1440*(P-q[0]):+.2f} min a cycle; {(~k).sum()} dips off the line')
    print('   depths, even and odd cycles: %.1f and %.1f ppt (%d, %d)'%(e[k,2][n[k]%2==0].mean(),e[k,2][n[k]%2==1].mean(),(n[k]%2==0).sum(),(n[k]%2==1).sum()))
    a=e[k,1][-1]
    for s,t,y in D:
        d=lambda P,T:y[np.abs((t-T)/P-np.round((t-T)/P))*P<.03];u,v=d(P,a),d(q[0],q[1]);print(f'   sector {s}: at the tabled clock (from the last eclipse) {np.median(u) if len(u) else np.nan:.1f} ppt, on the new line {np.median(v) if len(v) else np.nan:.1f}')
