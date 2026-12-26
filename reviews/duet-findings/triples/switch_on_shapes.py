"""Depth, length and time of the eclipses of a pair that is switching on, sector by sector: QLP light (extra-dips/search_all.py's cache) and cube_light.py's sectors, one trapezoid a sector
with the ephemeris held and a shift free.  Prints; writes <row>-shapes.csv.   python3 reviews/duet-findings/triples/switch_on_shapes.py R288 6.93478 3953.341 .5"""
import os,sys,pickle,numpy as np,pandas as pd
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));r,P,T0,sp=sys.argv[1],*(float(v) for v in sys.argv[2:5]);c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id').loc[r];L=[(s,t,f.astype(float),'QLP') for tic,s,t,f in pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb')) if tic==int(c.tic)]
L=[(s,t[k],f[k],o) for s,t,f,o in L for k in [~((r=='R288')&(np.abs(t-2122.54)<.02))]]   # one frame of sector 30 taken in a pointing disturbance (-283 ppt, quality 4096)
f=os.path.join(H,r.lower()+'-cube-light.csv')
if os.path.exists(f): q=pd.read_csv(f);L+=[(s,g.btjd.to_numpy(),g.flux.to_numpy(),'cube') for s,g in q.groupby('sector')]
def trap(d,D,T,q): return np.mean([D*np.clip((T/2-np.abs(d+u))/(q*T/2),0,1) for u in(-1/144,0,1/144)],0)
O=[]
for s,t,f,src in sorted(L,key=lambda x:(x[0],x[3])):
    for kd,p0 in(('P',0.),('S',sp)):
        d=[];y=[];n=0
        for k in range(int((t[0]-T0)/P)-2,int((t[-1]-T0)/P)+3):
            tc=T0+(k+p0)*P;w=np.abs(t-tc)<.32;o=w&(np.abs(t-tc)>.11)
            if (o&(t<tc)).sum()<4 or (o&(t>tc)).sum()<4 or (np.abs(t-tc)<.05).sum()<3: continue
            z=1-f[w]/np.polyval(np.polyfit(t[o]-tc,f[o],2),t[w]-tc)
            if np.std(1-f[o]/np.polyval(np.polyfit(t[o]-tc,f[o],2),t[o]-tc))>.006: continue
            d.append(t[w]-tc);y.append(z);n+=1
        if not n: continue
        d,y=np.concatenate(d),np.concatenate(y);sd=1.4826*np.median(np.abs(y[np.abs(d)>.11]));best=None
        for T in(.05,.09,.13):
            for x0 in(-.03,0,.03):
                q=least_squares(lambda p:(y-trap(d-p[0],p[1],p[2],p[3]))/sd,[x0,.01,T,.8],bounds=([-.07,-.01,.03,.3],[.07,.9,.25,1]),loss='soft_l1')
                if best is None or q.cost<best.cost: best=q
        J=np.linalg.pinv(best.jac.T@best.jac);e=np.sqrt(np.diag(J))*max(1,np.sqrt(2*best.cost/len(y)));flat=(y[np.abs(d)<.04]).mean();fe=sd/np.sqrt((np.abs(d)<.04).sum())
        O.append((r,s,src,kd,2018+(t.mean()-1119.5)/365.25,n,1e3*best.x[1],1e3*e[1],24*best.x[2],24*e[2],1440*best.x[0],1440*e[0],1e3*flat,1e3*fe))
O=pd.DataFrame(O,columns='row_id sector source kind year n depth_ppt depth_err t14_h t14_err shift_min shift_err mean_ppt mean_err'.split()).round(3);O.to_csv(os.path.join(H,r.lower()+'-shapes.csv'),index=False);print(O.round(2).to_string(index=False))
