"""The catalogue in X-rays: counts at every row in eROSITA's first all-sky survey (eRASS1; the public half of the sky, galactic longitude 180-360), from the event lists on HEASARC's public bucket (nasa-heasarc).
Photons of 0.2-2.3 keV within 40 arcsec of the star, the background from a ring 80-300 arcsec, exposure from the vignetted map; the same at four places 6 arcmin away as a control (their own rings), and the photons themselves within 60 arcsec.
Run from the repository root:  python3 reviews/duet-findings/xrays/counts.py [part] [parts]   (about 10 MB a tile, 1,700 tiles, none kept; each part writes ~/.cache/erass-<part>.pkl; then  counts.py join  writes counts.csv and photons.csv.gz)"""
import os,sys,io,re,gzip,pickle,urllib.request,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));CA=os.path.expanduser('~/.cache/erass-')
from astropy.io import fits;from astropy.wcs import WCS;from astropy.coordinates import SkyCoord;from concurrent.futures import ThreadPoolExecutor;from multiprocessing import Pool
B='https://nasa-heasarc.s3.amazonaws.com/';Q='srg/data/erosita/erass1/obs/'
def get(u):
    for t in range(4):
        try: return urllib.request.urlopen(u,timeout=60).read()
        except Exception as e: err=e
    raise err
def ls(p): return re.findall(r'<Prefix>'+re.escape(p)+r'(\d+)/</Prefix>',get(B+'?list-type=2&delimiter=/&prefix='+p).decode())
def one(a):
    (d,r),S=a;O=[];F=[]
    try:
        k=f'{Q}{d}/{r}/';n=f'{r}{d}';pre=re.search(r'EXP_010/(\w\w)01_',get(B+f'?list-type=2&max-keys=20&prefix={k}EXP_010/').decode()).group(1)
        e=fits.open(io.BytesIO(gzip.decompress(get(B+k+f'EXP_010/{pre}01_{n}_020_EventList_c010.fits.gz'))))[1].data;m=(e['PI']>200)&(e['PI']<8000);R,D,E,T=(np.asarray(e[c][m],float) for c in('RA','DEC','PI','TIME'));sf=E<2300
        h=fits.open(io.BytesIO(gzip.decompress(get(B+k+f'DET_010/{pre}01_{n}_024_ExposureMap_c010.fits.gz'))));w=WCS(h[0].header);X=h[0].data;A=40**2/(300**2-80**2)
    except Exception as ex: return [dict(row_id=i,tile=str(r)+str(d),note=repr(ex)[:70]) for i,_,_ in S],[]
    for i,ra,de in S:
        try:
            x=(R-ra)*np.cos(np.radians(de))*3600;y=(D-de)*3600;z=np.hypot(x,y);px,py=w.all_world2pix(ra,de,0);t=float(X[int(round(float(py))),int(round(float(px)))]);o=dict(row_id=i,tile=n,exp=t,n=int(((z<40)&sf).sum()),bkg=((z>80)&(z<300)&sf).sum()*A,n_hard=int(((z<40)&~sf&(E<5000)).sum()),bkg_hard=((z>80)&(z<300)&~sf&(E<5000)).sum()*A)
            for j,(u,v) in enumerate(((360,0),(-360,0),(0,360),(0,-360))): q=np.hypot(x-u,y-v);o[f'c{j}']=int(((q<40)&sf).sum());o[f'b{j}']=((q>80)&(q<300)&sf).sum()*A
            O.append(o);k=z<60;F+=[(i,round(a_,1),round(b_,1),int(c_),round(t_,1)) for a_,b_,c_,t_ in zip(x[k],y[k],E[k],T[k])]
        except Exception as ex: O.append(dict(row_id=i,tile=n,note=repr(ex)[:70]))
    return O,F
if __name__=='__main__':
    if sys.argv[1:]==['join']:
        import glob;Z=[pickle.load(open(f,'rb')) for f in sorted(glob.glob(CA+'*.pkl'))];d=pd.concat([z[0] for z in Z]).sort_values('row_id');d.round(4).to_csv(os.path.join(H,'counts.csv'),index=False,lineterminator='\n');p=pd.concat([z[1] for z in Z]);b=set(d.row_id[d.n>d.bkg+2*np.sqrt(d.bkg)+2]);p[p.row_id.isin(b)].to_csv(os.path.join(H,'photons.csv.gz'),index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print(len(d),d.exp.notna().sum(),len(b));sys.exit()
    k,K=(int(sys.argv[1]),int(sys.argv[2])) if len(sys.argv)>2 else (0,1);s=pd.read_csv('catalogue/systems-table.csv',low_memory=False);l=SkyCoord(s.ra_deg.values,s.dec_deg.values,unit='deg').galactic.l.deg;s=s[l>=179.4]
    D=ls(Q)
    with ThreadPoolExecutor(20) as p: T=dict(zip(D,p.map(lambda d:ls(Q+d+'/'),D)))
    G={}
    for i,ra,de in zip(s.row_id,s.ra_deg,s.dec_deg):
        b=None
        for d in T:
            if abs(90-int(d)-de)>1.9: continue
            for r in T[d]: x=abs((int(r)-ra+180)%360-180)*np.cos(np.radians(de));b=min(b or (9,),(np.hypot(x,90-int(d)-de),d,r))
        if b and b[0]<2.6: G.setdefault((b[1],b[2]),[]).append((i,ra,de))
    J=sorted(G.items())[k::K];print(len(s),'rows,',sum(len(v) for v in G.values()),'on tiles,',len(G),'tiles; this part',len(J),flush=True)
    with Pool(8) as p: R=p.map(one,J,chunksize=2)
    pickle.dump((pd.DataFrame([o for r in R for o in r[0]]),pd.DataFrame([f for r in R for f in r[1]],columns=['row_id','dx','dy','PI','time'])),open(CA+f'{k}.pkl','wb'));print('done',k)
