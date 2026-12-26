"""One star's light in sectors that exist only as full-frame-image cubes, in 30-min bins, appended to nothing: writes <row>-cube-light.csv (sector, btjd, flux).
13 x 13 cutouts at the cube's own WCS position (tess-point where a cube has none), aperture radius 1.6 px, background the median of pixels 4 px or more away, quality 0, frames beside gaps dropped.
Run from the repository root:  python3 reviews/duet-findings/triples/cube_light.py R288 97,105,106,108      (needs network, tess-point)
With NPZ=1 it writes <row>-cube-lc.npz instead, switch_photodyn.py's input for a row fitted on cubes (R3333)."""
import os,sys,numpy as np,pandas as pd
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','ffi-pixels'),os.path.join(H,'..','novelty')]
import ffi_wcs as W,tess_cube as TC
from tess_stars2px import tess_stars2px_function_entry as X
def one(a):
    row,tic,ra,de,s=a;o=X(tic,ra,de,trySector=s)
    try: L=[l for l in W.locate(s,ra,de)]
    except Exception: L=[]
    if not L or not np.isfinite(L[0][2]): L=[(int(o[4][0]),int(o[5][0]),float(o[6][0])-1,float(o[7][0])-1)] if len(o[3]) and o[3][0]==s else []
    if not L: return None
    cam,ccd,col,r=L[0];r0,c0=int(round(r))-6,int(round(col))-6;d=TC.cached_cutout(s,cam,ccd,r0,c0,13,f'cl{tic}');t=(d['TSTART']+d['TSTOP'])/2;q=d.get('DQUALITY',d.get('QUALITY'));f=d['flux'].astype(float);k=(q==0)&np.isfinite(f).all(axis=(0,1));f,t=f[:,:,k],t[k]
    y,x=np.mgrid[:13,:13];R=np.hypot(y-(r-r0),x-(col-c0));bg=np.median(f[R>=4],axis=0);z=(f-bg)[R<=1.6].sum(0);g=(z>0)&(bg<np.median(bg)+8*1.4826*np.median(np.abs(bg-np.median(bg)))+50);t,z=t[g],z[g]/np.median(z[g])
    b=np.floor(t*48).astype(int);b-=b[0];n=np.bincount(b);w=n>=.5*np.median(n[n>0]);tt=np.bincount(b,t)[w]/n[w];zz=np.bincount(b,z)[w]/n[w];e=np.r_[tt[0],tt[1:][np.diff(tt)>.25],tt[:-1][np.diff(tt)>.25],tt[-1]];w=np.min(np.abs(tt[:,None]-e[None]),1)>.05;print(row,'sector',s,'camera',cam,ccd,'column',round(col,1),'row',round(r,1),len(tt),'bins',flush=True);return s,tt[w],zz[w]
if __name__=='__main__':
    c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id').loc[sys.argv[1]];J=[(sys.argv[1],int(c.tic),float(c.ra_deg),float(c.dec_deg),int(s)) for s in sys.argv[2].split(',')]
    with ThreadPoolExecutor(4) as p: R=[r for r in p.map(one,J) if r]
    if os.environ.get('NPZ'): np.savez_compressed(os.path.join(H,sys.argv[1].lower()+'-cube-lc.npz'),**{f's{s}':np.array([t,y],float) for s,t,y in R});sys.exit()
    with open(os.path.join(H,sys.argv[1].lower()+'-cube-light.csv'),'w') as f:
        f.write('sector,btjd,flux\n');[f.write(f'{s},{a:.5f},{b:.6f}\n') for s,t,y in R for a,b in zip(t,y)]
