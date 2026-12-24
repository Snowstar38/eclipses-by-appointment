"""Where the extra dips' light goes missing: a 17 x 17-pixel full-frame-image cutout per event, light in the dip against the light 1-2.5 dip widths either side, centred with place.py's 2-D Gaussian (second-eclipsers),
and offset from the row's own eclipse image in the same sector where there is one, else from the target's catalogue place.  Writes placement.csv.
Run from the repository root:  python3 reviews/duet-findings/triples/extra-dips/pixels.py > reviews/duet-findings/triples/extra-dips/placement-output.txt"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
from multiprocessing import Pool
from tess_stars2px import tess_stars2px_function_entry as X
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','second-eclipsers'))
import search as S,place as PL,tess_cube as TC
EV=[('R3244',69,3187.22,.5),('R2964',45,2530.48,.3),('R3028',13,1670.47,.2),('R3028',27,2044.08,.2),('R3028',94,3858.68,.2),('R1598',15,1714.99,.16),('R1598',41,2424.55,.16),('R1598',55,2812.4,.16),('R1598',82,3540.91,.16),('R1598',82,3550.36,.16),
    ('R1403',62,3005.,.5),('R1403',89,3720.4,.6),('R1403',89,3728.7,.4),('R1403',89,3737.3,.6),('R319',75,3355.12,.2),('R1767',73,3307.18,.16),('R1767',59,2912.64,.16),('R668',78,3439.28,.33),('R2434',22,1906.0,.1),('R850',91,3778.76,.5),('R850',91,3793.78,.5),('R563',84,3587.93,.16),('R1787',19,1819.6,.1),('R1787',59,2913.34,.1),('R3024',56,2827.18,.2),('R3024',83,3570.93,.2),
    ('R3320',29,2110.3,.18),('R191',2,1364.44,.1),('R191',29,2090.93,.1),('R227',57,2861.11,.16),('R227',84,3599.03,.16),('R547',8,1520.18,.16),('R547',89,3721.16,.16),('R1121',38,2347.88,.2),('R1121',64,3044.97,.2),('R1121',65,3084.84,.2)]
def one(a):
    r,s,tc,w=a
    try:
        ra,de=S.C.ra_deg[r],S.C.dec_deg[r];o=X(0,ra,de,trySector=s);cam,ccd,col,row=int(o[4][0]),int(o[5][0]),o[6][0]-1,o[7][0]-1;r0,c0=int(round(row))-8,int(round(col))-8;d=TC.cached_cutout(s,cam,ccd,r0,c0,17,r);f=d['flux'].astype(float);t=(d['TSTART']+d['TSTOP'])/2
        q=d.get('DQUALITY',d.get('QUALITY'));k=np.isfinite(f).all(axis=(0,1))&(t>0)&(q==0);f,t=f[:,:,k],t[k];f=f-np.percentile(f.reshape(289,-1),10,axis=0);rc=(row-r0,col-c0);own=S.ephem()[int(S.C.tic[r])];me=S.mask(t,*own)
        def dim(c,w,use):
            i=(np.abs(t-c)<w*.3)&use;o1=(t<c-w*.8)&(t>c-w*2.5)&use;o2=(t>c+w*.8)&(t<c+w*2.5)&use;n=int(o1.sum()>2)+int(o2.sum()>2)
            if i.sum()<1 or n==0: return None
            b=sum(f[:,:,z].mean(2) for z in (o1,o2) if z.sum()>2)/n;return b-f[:,:,i].mean(2),b
        D,b=dim(tc,w,np.ones(len(t),bool));y,x,sg,A=PL.gauss(D,rc,7.);P,T=own[:2];W=(own[2] if own[2]==own[2] else 4)/24;I=[]
        for n in range(int((t[0]-T)//P),int((t[-1]-T)//P)+2):
            c=T+n*P
            if abs(c-tc)>.7*(w+W): z=dim(c,W,np.abs(t-tc)>.6*w); I+=[z[0]] if z else []
        ow=PL.gauss(np.mean(I,0),rc,3.) if I else (np.nan,)*4;yy,xx=np.mgrid[:17,:17];ap=np.hypot(yy-rc[0],xx-rc[1])<1.6
        return dict(row_id=r,sector=s,time=tc,peak_sn=np.nan if A<=0 else A/(1.48*np.median(np.abs(D-np.median(D)))),dy=y-rc[0],dx=x-rc[1],width=sg,off_target_px=np.hypot(y-rc[0],x-rc[1]),own_off_px=np.hypot(ow[0]-rc[0],ow[1]-rc[1]),off_own_px=np.hypot(y-ow[0],x-ow[1]),ap_ppt=1e3*D[ap].sum()/b[ap].sum())
    except Exception as ex: return dict(row_id=r,sector=s,time=tc,note=repr(ex)[:80])
if __name__=='__main__':
    with Pool(8) as p: d=pd.DataFrame(p.map(one,EV,chunksize=1)).round(3)
    d.to_csv(os.path.join(H,'placement.csv'),index=False);print(d.to_string(index=False))
