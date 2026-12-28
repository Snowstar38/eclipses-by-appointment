"""Is QLP's detrended light (KSPSAP_FLUX, DET_FLUX) in step with its own times and with its raw light (SAP_FLUX)?  Deep short-period eclipsers of the catalogue, half sector by half sector, sectors 1-98.
python3 reviews/duet-findings/timing/qlp_scrambled.py > reviews/duet-findings/timing/qlp-scrambled-output.txt   (2 min; writes qlp-scrambled.csv)"""
import os,sys,time,numpy as np,pandas as pd;os.environ.setdefault('GP','/tmp/none');H=os.path.dirname(os.path.abspath(__file__))+'/';sys.argv=sys.argv[:1];sys.path.insert(0,H+'../faint-giants/pairs');import fetch as F
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
def star(t):
    def one(s):
        b=F.get(int(t),s)
        if b is None: return []
        try: T,f,k=F.parse(b)
        except Exception: return []
        if len(T)<300: return []
        g=np.diff(T);mid=T[0]+np.ptp(T)/2;j=np.argmax(np.where(np.abs(T[1:]-mid)<4,g,0));O=[]
        for h,(a,c) in enumerate(((0,j+1),(j+1,len(T)))):
            x,y=f[a:c]/np.median(f[a:c]),k[a:c]/np.median(k[a:c]);w=np.isfinite(x)&np.isfinite(y)
            if w.sum()<120 or np.percentile(x[w],2)>.96: continue
            O.append((int(t),s,h+1,round(T[a],2),round(T[c-1],2),np.corrcoef(np.clip(x[w],.3,1.03),np.clip(y[w],.3,1.03))[0,1]))
        return O
    with ThreadPoolExecutor(24) as p: return [o for r in p.map(one,range(1,99)) for o in r]
if __name__=='__main__':
    c=pd.read_csv(H+'../../../catalogue/systems-table.csv',low_memory=False)
    for k in('tic','primary_depth_ppt','eclipse_period_d','tess_mag','dec_deg'): c[k]=pd.to_numeric(c[k],errors='coerce')
    c=c[(c.primary_depth_ppt>70)&(c.eclipse_period_d<6)&(c.tess_mag<13)].drop_duplicates('tic');q=c.tic
    with ProcessPoolExecutor(4) as p: R=pd.DataFrame([o for r in p.map(star,q) for o in r],columns='tic sector half start end r'.split())
    R.round(4).to_csv(H+'qlp-scrambled.csv',index=False,lineterminator='\n');g=R.groupby(['sector','half']).agg(stars=('r','size'),r=('r','median'),low=('r',lambda v:(v<.5).sum()),start=('start','min'),end=('end','max')).reset_index()
    print(len(R),'half sectors of',R.tic.nunique(),'stars; raw against detrended light, median correlation',round(R.r.median(),3));print('sectors with a star or more:',R.sector.nunique(),'; none:',sorted(set(range(1,99))-set(R.sector)));print('half sectors whose median falls under 0.6:');print(g[g.r<.6].round(3).to_string(index=False));print('lowest others:');print(g[g.r>=.6].sort_values('r').head(6).round(3).to_string(index=False))
