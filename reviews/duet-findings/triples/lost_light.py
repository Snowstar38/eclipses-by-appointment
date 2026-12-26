"""The light an eclipse takes away, in the cube's own flux units, sector by sector. Neighbours' light changes a depth in ppt from one part of the camera to another but not this number, so it tells a tilting orbit from a crowded aperture.
For each star-sector: the lost light in apertures of 1.6, 2.6 and 3.6 px (mean and scatter over the eclipses), the same in ppt, the light in the 2.6-px aperture, and how far the lost light's centre is from the star.
Run from the repository root:  python3 -W ignore reviews/duet-findings/triples/lost_light.py R3333:11,38,65,99,100 R1663:94,104     (needs network, tess-point)"""
import sys,os;H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+'/';sys.path[:0]=[H+'triples',H+'ffi-pixels',H+'novelty']
import numpy as np,pandas as pd,ffi_wcs as W,tess_cube as TC
from tess_stars2px import tess_stars2px_function_entry as X
from concurrent.futures import ThreadPoolExecutor
c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id')
import switch_sweep_all as SW
sw=pd.concat([pd.read_csv(H+'triples/switch-2026-additions.csv'),pd.read_csv(H+'triples/switch-sweep-all.csv.gz')])
def f(a):
    r,s=a;x=c.loc[r];ra,de=float(x.ra_deg),float(x.dec_deg)
    g=sw[(sw.row_id==r)&(sw.sector==s)&(sw.kind=='P')]
    P,tc0,_,_=SW.E[int(x.tic)];tc0=float(tc0)+(float(g.shift_min.iloc[0])/1440 if len(g) else 0);out=[]
    try:
        o=X(int(x.tic),ra,de,trySector=s);L=[]
        try:L=list(W.locate(s,ra,de))
        except Exception:pass
        if not L or not np.isfinite(L[0][2]):L=[(int(o[4][0]),int(o[5][0]),float(o[6][0])-1,float(o[7][0])-1)]
        cam,ccd,col,row=L[0];r0,c0=int(round(row))-6,int(round(col))-6;d=TC.cached_cutout(s,cam,ccd,r0,c0,13,f'cl{int(x.tic)}');t=(d['TSTART']+d['TSTOP'])/2;q=d.get('DQUALITY',d.get('QUALITY'));F=d['flux'].astype(float);k=(q==0)&np.isfinite(F).all(axis=(0,1));F,t=F[:,:,k],t[k]
        T=float(x['primary_duration_h'])/24;T=T if T==T and T>0 else .12
        y,xx=np.mgrid[:13,:13];R=np.hypot(y-(row-r0),xx-(col-c0));bg=np.median(F[R>=4],0);D=0;n=0;B=0;ds=[]
        C=np.arange(np.ceil((t[0]-tc0)/P),np.floor((t[-1]-tc0)/P)+1)*P+tc0
        for q0 in C:
            i=abs(t-q0)<T*.2;j=(abs(t-q0)>T*.8)&(abs(t-q0)<T*2)
            if i.sum()<2 or j.sum()<6 or min((t[j]<q0).sum(),(t[j]>q0).sum())<3:continue
            G=F-bg;im=G[:,:,j].mean(2)-G[:,:,i].mean(2);ds.append(im);B=B+G[:,:,j].mean(2)
        n=len(ds);A=np.array(ds);D=A.mean(0);B=B/n;res=[]
        for rad in (1.6,2.6,3.6):
            v=A[:,R<=rad].sum(1);res.append((v.mean(),v.std()/max(n,2)**.5,1000*v.mean()/B[R<=rad].sum()))
        w=np.clip(D,0,None)*(R<=2.6);cy,cx=(w*y).sum()/w.sum()-(row-r0),(w*xx).sum()/w.sum()-(col-c0)
        return f'{r} s{s:<3} cam{cam}.{ccd} n={n} '+' | '.join('dF %.0f+-%.0f (%.1f ppt)'%z for z in res)+' | B(2.6) %.0f'%B[R<=2.6].sum()+f' | drop centroid off star {cx:+.2f} {cy:+.2f} px'
    except Exception as e:return f'{r} s{s} ERR {e!r}'
J=[(a.split(':')[0],int(s)) for a in sys.argv[1:] for s in a.split(':')[1].split(',')]
with ThreadPoolExecutor(6) as p:
    for z in p.map(f,J):print(z,flush=True)
