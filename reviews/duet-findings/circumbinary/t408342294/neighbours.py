"""Every Gaia DR3 star within 90" of TIC 408342294, from the copy of DR3 in MAST's public bucket -> neighbours.csv.   python3 neighbours.py [ra dec gaia_id out.csv]   (1 min; needs the system's libzstd; ../../infrared/small_parquet.py reads the file's index)"""
import os,sys,ctypes,ctypes.util,struct,numpy as np,types
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../infrared')
try: import numba
except ImportError:
    m=types.ModuleType('numba');m.njit=lambda *a,**k:a[0] if a and callable(a[0]) else (lambda f:f);sys.modules['numba']=m
import small_parquet as SP
Z=ctypes.CDLL(ctypes.util.find_library('zstd') or 'libzstd.so.1');Z.ZSTD_decompress.restype=ctypes.c_size_t
def unz(x,k):
    o=ctypes.create_string_buffer(k);b=x.tobytes();n=Z.ZSTD_decompress(o,ctypes.c_size_t(k),b,ctypes.c_size_t(len(b)));assert n==k,(n,k);return np.frombuffer(o.raw,np.uint8)
A=[float(x) if '.' in x else int(x) for x in sys.argv[1:4]] if len(sys.argv)>3 else [68.8977,32.57979,171833639990891392];RA,DE,SID=A;OUT=sys.argv[4] if len(sys.argv)>4 else 'neighbours.csv';l12=SID>>35
for o_ in(3,2,4,5,6,7,1):      # crowded parts of the sky are cut finer, empty ones coarser
    try: k_=l12>>(24-2*o_);f=SP.File('https://stpubdata.s3.amazonaws.com/gaia/gaia_dr3/public/hats/gaia/dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o_,k_//10000*10000,k_));break
    except FileNotFoundError: continue
N=f.names();h=next(x for x in N if 'healpix' in x);lo,hi=l12<<34,(l12+1)<<34;O=[]
def stat(g,name):
    c=next(c[3] for c in f.rg[g][1] if c[3][3][-1].decode()==name);s=c.get(12,{});a,b=s.get(6,s.get(2)),s.get(5,s.get(1));return c[4],struct.unpack('<q',a)[0],struct.unpack('<q',b)[0]
u=lambda a,d:np.array([np.cos(np.radians(d))*np.cos(np.radians(a)),np.cos(np.radians(d))*np.sin(np.radians(a)),np.sin(np.radians(d))])
if len(sys.argv)==2: print(len(f.rg),N[:12],[x for x in N if 'mag' in x][:5],stat(0,h),f.m.get(3));sys.exit()
SP.unsnap=lambda x,k:unz(x,k);W=['source_id','ra','dec','phot_g_mean_mag','bp_rp','parallax','pmra','pmdec','ruwe'];pad=1<<37
for g in range(len(f.rg)):
    c,a,b=stat(g,h)
    if b<lo-pad or a>hi+pad: continue
    for k in f.rg[g][1]: k[3][4]=1
    ra,de=f.col(g,'ra').astype(float),f.col(g,'dec').astype(float);d=np.degrees(np.arccos(np.clip(u(ra,de).T@u(RA,DE),-1,1)))*3600;i=np.flatnonzero(d<90)
    if len(i):
        X=[f.col(g,w) for w in W]
        for j in i: O.append((d[j],(ra[j]-RA)*np.cos(np.radians(DE))*3600,(de[j]-DE)*3600)+tuple(x[j] for x in X))
import csv
O.sort();w=csv.writer(open(H+OUT,'w'),lineterminator='\n');w.writerow(['sep_arcsec','east_arcsec','north_arcsec']+W)
for o in O: w.writerow([round(o[0],2),round(o[1],2),round(o[2],2)]+[int(o[3])]+[round(float(x),4) for x in o[4:]]);print(*('%.2f'%x for x in o[:3]),int(o[3]),*('%.3f'%float(x) for x in o[6:]))
