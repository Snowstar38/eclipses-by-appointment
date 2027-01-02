"""positions, colours and magnitudes of the southern giants from the DR3 copy in MAST's bucket -> pos.csv (network, 6 min; needs gcc and libzstd).   TILTS=tilts_dr4_south.part1of1.csv.gz python3 south_places.py"""
import sys,os,ctypes,struct,types,numpy as np,pandas as pd,time,collections
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
m=types.ModuleType('numba');m.njit=lambda *a,**k:a[0] if a and callable(a[0]) else (lambda f:f);sys.modules['numba']=m
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../../infrared');import small_parquet as SP
Z=ctypes.CDLL('libzstd.so.1');Z.ZSTD_decompress.restype=ctypes.c_size_t;SO=os.path.expanduser('~/.cache/duet-rle.so');SRC=os.path.dirname(os.path.abspath(__file__))+'/rle.c'
if not os.path.exists(SO): os.system(f'gcc -O3 -shared -fPIC -o {SO} {SRC}')
R=ctypes.CDLL(SO)
def unz(x,k): o=ctypes.create_string_buffer(k);b=x.tobytes();n=Z.ZSTD_decompress(o,ctypes.c_size_t(k),b,ctypes.c_size_t(len(b)));assert n==k;return np.frombuffer(o.raw,np.uint8)
def rle(b,w,n): b=np.ascontiguousarray(b);o=np.zeros(n,np.int32);R.rle(b.ctypes.data_as(ctypes.c_void_p),ctypes.c_long(len(b)),int(w),ctypes.c_long(n),o.ctypes.data_as(ctypes.c_void_p));return o
SP.unsnap=unz;SP.rle=rle
U='https://stpubdata.s3.amazonaws.com/gaia/gaia_dr3/public/hats/gaia/dataset/Norder=%d/Dir=%d/Npix=%d.parquet'
def stat(f,g,name): c=next(c[3] for c in f.rg[g][1] if c[3][3][-1].decode()==name);s=c.get(12,{});return struct.unpack('<q',s.get(6,s.get(2)))[0],struct.unpack('<q',s.get(5,s.get(1)))[0]
W=['source_id','ra','dec','phot_g_mean_mag','bp_rp','parallax','ruwe']
def openf(l12):
    for o in(3,2,4,5,6,7,1):
        k=l12>>(24-2*o)
        try: return o,k,SP.File(U%(o,k//10000*10000,k))
        except FileNotFoundError: continue
def part(a):
    o,k,ids=a;O=[];
    try: f=SP.File(U%(o,k//10000*10000,k))
    except FileNotFoundError: return a,None
    h=next(x for x in f.names() if 'healpix' in x);h29=[(i>>35)<<34 for i in ids]
    for g in range(len(f.rg)):
        lo,hi=stat(f,g,h);J=[i for i,q in zip(ids,h29) if q+(1<<34)>=lo and q<=hi]
        if not J: continue
        for c in f.rg[g][1]: c[3][4]=1
        s=f.col(g,'source_id').astype('int64');j=np.flatnonzero(np.isin(s,J))
        if len(j)==0: continue
        C={w:f.col(g,w)[j] for w in W[1:]}
        for n,x in enumerate(j): O.append((int(s[x]),)+tuple(float(C[w][n]) for w in W[1:]))
    return a,O
if __name__=='__main__':
    s=pd.read_csv(os.environ['TILTS']).sort_values('period').drop_duplicates('source_id');x=abs(s.inclination-90);a=4.208*s.period**(2/3)*2.7**(1/3);lim=np.degrees(np.arcsin(np.clip(44/a/(1-s.eccentricity**2),0,1)));k=s[(x-1.6*s.inclination_error<lim)&(x-1.6*s.inclination_error<25)];print(len(s),len(k),flush=True)
    N=int(sys.argv[1]) if len(sys.argv)>1 else None
    todo=list(k.source_id);O=[];t=time.time()
    for o in(3,2,4,5,6,7):
        d=collections.defaultdict(list)
        for i in todo: d[(i>>35)>>(24-2*o)].append(i)
        J=[(o,p,v) for p,v in d.items()]
        if N: J=J[:N]
        todo=[];ok=0
        with ProcessPoolExecutor(24) as P:
            for a,r in P.map(part,J):
                if r is None: todo+=a[2]
                else: O+=r;ok+=len(a[2])
        print(o,len(J),'asked',ok,'got',len(O),'left',len(todo),round(time.time()-t),flush=True)
        if N or not todo: break
    pd.DataFrame(O,columns=W).to_csv('pos.csv',index=False)
