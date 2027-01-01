"""Watched dates where a slow pair's main eclipse should be and is not -> empty.csv.   python3 empty.py (1 min; light in ~/.cache/slow)"""
import glob,numpy as np,pandas as pd,eclipses as E
from multiprocessing import Pool
d=pd.read_csv(E.H+'eclipses.csv');d=d[(d.kind==0)&(d.depth_ppt>8*d.depth_err)&(d.chi2<8)&(d.mid_err<.06)&d.mid_err.gt(0)];G={r:g for r,g in d.groupby('row') if len(g)>=2}
def one(fn):
    Z=np.load(fn);O=[]
    for r in Z.files:
        if r not in G: continue
        g=G[r];a=E.q.loc[r];c=np.polyfit(g.lap,g.mid,1) if len(set(g.lap))>1 else None
        if c is None: continue
        y1,y2,bg,_=E.D.light(Z[r].astype(float),Z[r+'|xy']);t=Z['t'];t=t+E.lk.delay(t,a.ra_deg,a.dec_deg)-E.lk.delay(t,*Z['cr']);y=(y2 if a.gaia_g_mag<9.5 else y1);y=y/np.median(y);w=g.width_h.median()/24;dep=g.depth_ppt.median()/1e3
        for n in range(int((t[0]-c[1])/c[0])-1,int((t[-1]-c[1])/c[0])+2):
            x=c[0]*n+c[1];s=max(.3,w)             # anywhere within s of the date
            i=abs(t-x)<s+w
            if i.sum()<.85*96*(s+w) or not(t[0]<x-s-w and x+s+w<t[-1]) or np.ptp(bg[i])>.5*np.median(y1): continue
            b=np.polyfit(t[i]-x,y[i],1);r_=y[i]-np.polyval(b,t[i]-x);k=max(3,int(w*48*.8));m=np.convolve(r_,np.ones(k)/k,'valid');top=np.percentile(r_,80);O.append((r,int(fn.split('/')[-1].split('-')[0]),n,round(x,3),round(1e3*(top-m.min()),1),round(1e3*dep,1),round(float(1.48e3*np.median(abs(np.diff(r_)))/k**.5),2),round(w*24,1)))
    return O
if __name__=='__main__':
    with Pool(4) as p: X=pd.DataFrame([x for v in p.imap_unordered(one,[f for f in glob.glob(E.C+'lc*/*.npz') if 'tmp' not in f],chunksize=8) for x in v],columns='row sector lap date dip_ppt expected_ppt noise width_h'.split())
    X['empty']=(X.dip_ppt<.45*X.expected_ppt)&(X.expected_ppt>12*X.noise);n=X.groupby('row')['empty'].agg(['sum','size']);X[X['empty']].sort_values(['row','date']).to_csv(E.H+'empty.csv',index=False)
    n=n[n['sum']>0].join(E.q[['Puse','gaia_orbit_period_d','gaia_g_mag','confidence']]);pd.set_option('display.width',200);pd.set_option('display.max_rows',300);print(X.row.nunique(),'rows,',len(X),'watched dates;',int(X['empty'].sum()),'empty in',len(n),'rows');print(n.sort_values('sum',ascending=False).to_string())
