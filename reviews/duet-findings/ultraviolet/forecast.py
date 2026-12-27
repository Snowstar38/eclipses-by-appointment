"""What TESS's clocks foretell for GALEX's visits of 2003-2012, level and slope, beside what was seen (eclipses.csv).
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/forecast.py   (after photons.py and clocks.py; then shift.py)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys,json,glob,numpy as np,pandas as pd; os.environ['PYTHONWARNINGS']='ignore'
from astropy.time import Time; from astropy.coordinates import SkyCoord,EarthLocation; import astropy.units as u
import minutes as plc
pass; f=pd.read_parquet(O+'fold.parquet'); red=pd.read_parquet(O+'red.parquet').sort_values('sep').drop_duplicates(['row','eclipse']).set_index(['row','eclipse'])
trap=lambda x,T,fl:np.clip((T/2-np.abs(x))/(T/2*(1-fl)+1e-9),0,1)
def bj(t,ra,de): T=Time(np.atleast_1d(t)+315964800,format='unix',scale='utc',location=EarthLocation.from_geocentric(0,0,0,unit=u.m)); return (T.tdb+T.light_travel_time(SkyCoord(ra*u.deg,de*u.deg),ephemeris='builtin')).jd-2457000
R=[];V={}
for p in sorted(glob.glob(O+'ph/*.csv')):
    row,e=os.path.basename(p)[:-4].rsplit('-',1); e=int(e); c=json.load(open(O+'clk/%s.json'%row)); a=red.loc[(row,e)]
    try: t,y,s,n,m,cc=plc.lc(row,e,5)
    except Exception as er: print(row,e,'no light',er); continue
    if len(t)<2: continue
    tb=bj(t,a.ra,a.dec)
    # clocks: P from own kind if possible else other kind's P with this kind's epoch
    M=[]
    for w in 'ps':
        if w not in c: continue
        k=c[w]; 
        if 'P' in k: P,T0,C=k['P'],k['T0'],np.array(k['cov'])
        else:
            o=c['s' if w=='p' else 'p'] if ('s' if w=='p' else 'p') in c else None
            if o is None or 'P' not in o: P,T0,C=c['P0'],k['t'][0]-k['N'][0]*c['P0'],np.array([[k['te'][0]**2,0],[0,np.nan]])
            else: P=o['P'];T0=k['t'][0]-k['N'][0]*P;C=np.array([[k['te'][0]**2+(k['N'][0])**2*o['cov'][1][1],-k['N'][0]*o['cov'][1][1]],[0,o['cov'][1][1]]]);C[1,0]=C[0,1]
        N=np.round((tb.mean()-T0)/P); pe=np.sqrt(C[0,0]+2*N*C[0,1]+N*N*C[1,1])*24; M.append((abs(tb.mean()-T0-N*P)*24-k['T']/2,w,N,T0+N*P,pe,k['T'],k['flat'],k['depth']))
    _,w,N,tp,pe,T,fl,dp=min(M); x=(tb-tp)*24; g=f[(f.row==row)&(f.ncomp>=3)]; lv=np.nan;le=np.nan;nb=0
    if (g.eclipse==e).any():
        o=g[g.eclipse!=e]; ok=np.ones(len(o),bool)
        for q in M: 
            pp=c['p' if q[1]=='p' else 's'].get('P',c['P0']); ok&=np.abs(((o.btjd.values-q[3])/pp+.5)%1-.5)*pp*24>q[5]/2+max(.3,2*q[4] if q[4]==q[4] else .3)
        o=o[ok]; nb=len(o)
        if nb: b=np.median(o.lf); sc=max(.015,1.4826*np.median(np.abs(o.lf-b))) if nb>2 else .02; h=g[g.eclipse==e].iloc[0]; lv=np.exp(h.lf-b); le=lv*np.hypot(h.lfe,sc/np.sqrt(1)*np.sqrt(1+1/nb))
    W=1/s**2; mn=(y*W).sum()/W.sum(); z=y/mn; zs=s/mn; md=1-dp*trap(x,T,fl); 
    A=np.polyfit(x-x.mean(),z,1,w=1/zs) if len(x)>2 else [np.nan]; se=1/np.sqrt((((x-x.mean())/zs)**2).sum()); ms=np.polyfit(x-x.mean(),md/md.mean(),1)[0] if len(x)>2 else np.nan
    V[(row,e)]=(x,z,zs,T,fl,dp,lv,le,pe,w,int(N),[(q[1],q[3],q[5]) for q in M]);R.append(dict(row=row,eclipse=e,year=2014.94+tb.mean()/365.25,kind=w,N=int(N),x_h=x.mean(),pred_err_h=pe,T=T,depth=dp,level=lv,level_e=le,nb=nb,model=md.mean(),slope=A[0],slope_e=se,slope_model=ms,cps=a.net_n/a.sec))
d=pd.DataFrame(R).sort_values('depth',ascending=False); d.to_csv(O+'eclipses.csv',index=False); print(d.round(3).to_string(index=False))

import pickle;pickle.dump(V,open(O+'curves.pkl','wb'))
