"""The bends that rest on NEOWISE's first stretch, asked of ZTF: each season's eclipse time (both filters, trapezoid of shape_depth.py or the table's length, depth free) against the tabled clock.
Run from the repository root:  python3 reviews/duet-findings/infrared/bends_ztf.py R1654 R1182 R1339 R1102   (prints bends-ztf-output.txt)"""
import sys,os,numpy as np,pandas as pd;D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D,D+'/../ztf'];import ztf_lc as Z
C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');N=pd.read_csv(D+'/neo-clock.csv').set_index('row_id');S=pd.read_csv(D+'/shape-depth.csv').set_index('row_id')
for r in sys.argv[1:]:
    x=N.loc[r];T,f,d=(S.T_p[r]/24,S.f_p[r],S.dp[r]) if r in S.index and S.dp[r]==S.dp[r] else (x.T_h/24,.3,x.depth);O=[]
    for q in Z.lightcurves(C.ra_deg[r],C.dec_deg[r],3.):
        if q['sep']<2 and len(q['t'])>20: m=np.asarray(q['mag']);y=1-10**(-.4*(m-np.median(m)));O.append(np.c_[q['t'],y,np.full(len(y),max(1.4826*np.median(np.abs(y)),.006))])
    if not O: print(r,'no ZTF light');continue
    a=np.concatenate(O);a=a[np.abs(a[:,1])<.6];G=np.arange(-min(2*T,.12),min(2*T,.12)+1e-9,T/40);L=[]
    for lo,hi in((1180,1700),(1700,2100),(2100,2500),(2500,2900),(2900,3300),(3300,4100)):
        b=a[(a[:,0]>=lo)&(a[:,0]<hi)]
        if len(b)<20: continue
        ph=((b[:,0]-x['T0'])/x.P+.5)%1-.5;c=[]
        for g in G:
            z=np.abs(ph*x.P-g);m=np.clip((T/2-z)/(T/2*(1-f)),0,1)
            c.append(min(np.minimum(((b[:,1]-k*d*m)/b[:,2])**2,16).sum() for k in(.7,.85,1.,1.2)))
        c=np.array(c);n=np.minimum((b[:,1]/b[:,2])**2,16).sum();j=c.argmin();w=G[c<c[j]+4];L.append(f'{2014.936+b[:,0].mean()/365.25:.1f}: '+(f'{G[j]*1440:+.0f} ({w.min()*1440:+.0f}..{w.max()*1440:+.0f}) gain {n-c[j]:.0f}' if n-c[j]>16 else 'no eclipse caught'))
    print(r,f'P {x.P:.6f}, {len(a)} points; minutes late by season:','; '.join(L))
