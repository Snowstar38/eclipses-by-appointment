"""Depth of every star's main eclipse in each sector of light.py's, in both apertures -> depths-a.csv, depths-b.csv in the cache.   python3 depth.py a|b   (15 s)
The loss is the best over small shifts of the middle eclipse's core, every cycle levelled on its own shoulders (fast.c).  f1, f2: the star's light in the two apertures; depth x light is what the star lost, whatever a neighbour adds."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,re,ctypes,numpy as np,pandas as pd,collections
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-changers/');os.makedirs(C,exist_ok=True)
if not os.path.exists(C+'fast.so') or os.path.getmtime(C+'fast.so')<os.path.getmtime(H+'fast.c'): os.system(f'gcc -O3 -shared -fPIC -o {C}fast.so {H}fast.c -lm')
from multiprocessing import Pool
q=pd.read_csv(C+'rows.csv').set_index('row_id')
def clean(t,z):
    bg=z[2];m=np.median(bg);ok=(bg<m+6*1.48*np.median(abs(bg-m))+30)&np.isfinite(z).all(0);return t[ok],z[:,ok]
_C=ctypes.CDLL(C+'fast.so').meas;_d=np.ctypeslib.ndpointer(np.float64,flags='C');_C.argtypes=[_d,_d,ctypes.c_int]+[ctypes.c_double]*5+[_d];_C.restype=None
def meas(t,f,P,T0,h,S):
    o=np.zeros(4);_C(np.ascontiguousarray(t,float),np.ascontiguousarray(f,float),len(t),P,T0,h,S,float(np.median(np.diff(t))),o);return tuple(o)
def job(a):
    row,L=a;r=q.loc[row];P,T0=r.Puse,r['T0'];T=r['T14'] if r['T14']==r['T14'] else 2.4*P**.33;h=float(np.clip(T/48,.015,min(.12*P,1.2)));O=[]
    S=min(.12*P,max(.1,1.5*h))
    for s,t,z in L:
        t,z=clean(t,z)
        if len(t)<150: continue
        v=[]
        for k in(0,1): x=z[k]/np.median(z[k]) if np.median(z[k])>0 else z[k]*np.nan;v+=list(meas(t,x,P,T0,h,S)) if np.isfinite(x).all() else [np.nan]*4
        O.append((row,s,t.mean(),1e3*v[0],1440*v[1],v[2],1e3*v[3],1e3*v[4],1440*v[5],1e3*v[7],np.median(z[0]),np.median(z[1])))
    return O
def load(pat):
    D=collections.defaultdict(list)
    for fn in glob.glob(pat):
        s=int(re.findall(r'/(\d+)-',fn)[0]);z=np.load(fn)
        for k in z.files:
            if k.endswith('|t'): D[k[:-2]].append((s,z[k],z[k[:-1]+'z'].astype(float)))
    return D
if __name__=='__main__':
    w=sys.argv[1];D=load(f'{C}lc/*-{w}.npz')
    with Pool(4) as p: R=[x for y in p.imap_unordered(job,[(k,sorted(v,key=lambda a:a[0])) for k,v in D.items()],chunksize=20) for x in y]
    pd.DataFrame(R,columns='row_id sector t d1 sh1 n e1 d2 sh2 e2 f1 f2'.split()).round(4).to_csv(f'{C}depths-{w}.csv',index=False);print(len(R),len(D))
