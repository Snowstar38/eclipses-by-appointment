"""Stars of eclipsers.csv whose period came from two or three eclipses taken as one kind and sat over 3 of Gaia's errors from Gaia's: every dip read again (QLP to sector 98, full-frame images after), timed, and put on one clock.
python3 reviews/duet-findings/edge-on/recheck.py > reviews/duet-findings/edge-on/recheck-output.txt   (2 min the first time)   writes recheck.csv"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'unseen')
import numpy as np,pandas as pd,common as C
# tic: (period to start from, [(kind, a date)], half-length in days, place in the turn of the second kind or None)
W={22706429:(30.51,{'deep':1946.26,'shallow':1924.34},.22),13351355:(65.76,{'deep':1812.74,'other':3620.67},.3),266728334:(13.7128,{'deep':1590.83},.18),147563141:(19.411,{'deep':1852.97,'shallow':1857.82},.25)}
d=pd.read_csv(H+'eclipsers.csv',dtype={'gaia_dr4':str}).set_index('tic')
def trap(x,w,g): return np.clip((w-abs(x))/(w*g),0,1)
def one(t,y,c,w,g):
    m=abs(t-c)<max(3*w,.5);t,y=t[m]-c,y[m];k=np.isfinite(y);t,y=t[k],y[k];dt=np.median(np.diff(t)) if len(t)>9 else 1
    if (abs(t)<w).sum()<5 or (t<-1.1*w).sum()<3 or (t>1.1*w).sum()<3: return None
    B=[]
    for s in np.arange(-.12,.1201,.002): z=np.mean([trap(t-s+u*dt,w,g) for u in(-.33,0,.33)],0);A=np.c_[np.ones(len(t)),t,-z];p=np.linalg.lstsq(A,y,rcond=None)[0];B.append((((y-A@p)**2).sum(),s,p[2]/p[0]))
    B=np.array(B);i=B[:,0].argmin();v=B[i,0]/(len(t)-5);q=B[:,0]<B[i,0]+v;return c+B[i,1],max(np.ptp(B[q,1])/2,.0015),B[i,2],(v*np.linalg.pinv(A.T@A)[2,2])**.5,abs(B[i,1])>.118
def main():
    q=d.loc[list(W)].reset_index().rename(columns=dict(gaia_dr4='source_id'));D=C.qlp(q,'recheck-qlp.pkl');a,s=C.looks(q.tic.values,q.ra.values,q.dec.values)
    E=C.cubes([(int(t),int(x),float(d.ra[t]),float(d.dec[t])) for t,x in sorted(set(zip(a,s))) if 99<=x<=111],'recheck-cubes.pkl');O=[]
    for tic,(P,K,w) in W.items():
        L={**D.get(tic,{}),**{x:v for (k,x),v in E.items() if k==tic}};r=d.loc[tic];print(f'\nTIC {tic}, G {r.g:.1f}: tabled {r.P if "P_was" not in d else r.P:.5f} d, Gaia {r.gaia_period:.4f} d');Z={}
        for n,c0 in K.items():
            for it in range(2):
                T=[]
                for x in sorted(L):
                    t,y=np.asarray(L[x][0],float),np.asarray(L[x][1],float);t,f=C.clean(t,y,w*48)
                    for j in range(int(np.ceil((t.min()-c0)/P)),int((t.max()-c0)/P)+1):
                        m=one(t,f,c0+j*P,w,.6)
                        if m: T.append((x,j,*m))
                T=pd.DataFrame(T,columns='sector turn btjd err depth derr edge'.split());g=T[(T.depth>6*T.derr)&(T.depth>.3*T.depth.max())&~T.edge]
                if len(g)>1: p=np.polyfit(g.turn,g.btjd,1,w=1/np.hypot(g.err,.002));P,c0=p
            Z[n]=(P,c0,g,T);print(f' {n}: {len(g)} eclipses of {len(T)} dates with light, period {P:.5f}, at {c0:.4f}, off the line rms {1440*np.std(g.btjd-np.polyval(p,g.turn)):.1f} min')
            for _,x in T.iterrows(): print(f'   sector {x.sector:.0f} {x.btjd:.3f} depth {100*x.depth:.2f} +- {100*x.derr:.2f}%'+(' *' if x.name in g.index else ''))
        k=list(Z);m=Z[k[0]];O.append(dict(tic=tic,P=round(m[0],5),epoch_btjd=round(m[1],4),depth=round(m[2].depth.median(),4),eclipses=len(m[2]),second_depth=round(Z[k[1]][2].depth.median(),4) if len(k)>1 else '',second_phase=round(((Z[k[1]][1]-m[1])/m[0])%1,4) if len(k)>1 else '',second_eclipses=len(Z[k[1]][2]) if len(k)>1 else 0,gaia_period=r.gaia_period))
    pd.DataFrame(O).to_csv(H+'recheck.csv',index=False)
if __name__=='__main__': main()
