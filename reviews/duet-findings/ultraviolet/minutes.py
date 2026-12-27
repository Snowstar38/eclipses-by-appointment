"""Five-minute light of a star in a visit over the sum of its neighbours, with its error."""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys,numpy as np,pandas as pd
pass; q=pd.read_parquet(O+'pred.parquet').set_index(['row','eclipse'])
def lc(row,e,nb=5):
    d=pd.read_csv(O+f'ph/{row}-{e}.csv'); F=d.pivot(index='bin',columns='star',values='flux'); C=d.pivot(index='bin',columns='star',values='cts'); G=d.pivot(index='bin',columns='star',values='bg'); ex=d[d.star==0].set_index('bin').ex; t=d[d.star==0].set_index('bin').t
    M=d.groupby('star').masked.sum()/d.groupby('star').cts.sum(); K=[s for s in F.columns if s>0 and M.get(s,1)<.02 and F[s].sum()>150]
    # comparison sum per minute, each star scaled alike; variance = counts (+ sky share)
    c=F[K].sum(axis=1); vc=C[K].sum(axis=1); g=np.arange(len(F))//nb; ok=(ex>20)
    A=lambda s:s[ok].groupby(g[ok.values]).sum(); f=A(F[0]); v=A(C[0])+A(G[0])*.15; cc=A(c); r=f/cc; er=r*np.sqrt(v/f.clip(lower=1)**2+A(vc)/cc**2); tt=t[ok].groupby(g[ok.values]).mean()
    return tt.values,r.values,er.values,len(K),M.get(0,np.nan),cc.values
if __name__=='__main__':
    for a in sys.argv[1:]:
        r,e=a.split(':'); e=int(e); p=q.loc[(r,e)]; t,y,s,n,m,cc=lc(r,e); tm=t.mean(); off=(t-tm)/3600; w=1/s**2; mn=(y*w).sum()/w.sum(); sl,ic=np.polyfit(off,y/mn,1,w=mn/s) if len(t)>2 else (np.nan,np.nan); sle=1/np.sqrt((w*mn**2*(off-off.mean())**2).sum()); print(r,e,'x %.2f xs %.2f T %.2f dp %.0f ds %.0f comps %d masked %.2f'%(p['x'],p['xs'],p['T'],p.dp,p.ds,n,m),'slope/h %.3f +- %.3f'%(sl,sle),'chi2',round((((y-mn)/s)**2).sum(),1),len(y),'|',np.round(y/mn,3),np.round((s/mn).mean(),3))
