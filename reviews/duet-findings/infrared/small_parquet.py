"""a small parquet reader: numpy and numba only (snappy, plain and dictionary pages, v1 and v2), columns by byte range"""
import numpy as np,struct,urllib3,time
from numba import njit
PM=urllib3.PoolManager(maxsize=16,retries=2,timeout=60)
def get(u,a,b):
    for k in range(5):
        try:
            r=PM.request('GET',u,headers={'Range':f'bytes={a}-{b-1}'})
            if r.status==404: raise FileNotFoundError(u)
            if len(r.data)==b-a: return r.data
        except FileNotFoundError: raise
        except Exception: time.sleep(1+k)
    raise IOError(u)
class T:      # thrift, compact
    def __init__(s,b,p=0): s.b=b;s.p=p
    def v(s):
        r=0;k=0
        while True:
            c=s.b[s.p];s.p+=1;r|=(c&127)<<k;k+=7
            if c<128: return r
    def z(s): n=s.v();return (n>>1)^-(n&1)
    def val(s,t):
        if t in(1,2): return t==1
        if t==3: s.p+=1;return s.b[s.p-1]
        if t in(4,5,6): return s.z()
        if t==7: s.p+=8;return struct.unpack('<d',s.b[s.p-8:s.p])[0]
        if t==8: n=s.v();s.p+=n;return bytes(s.b[s.p-n:s.p])
        if t in(9,10):
            h=s.b[s.p];s.p+=1;n=h>>4;e=h&15
            if n==15: n=s.v()
            if e in(1,2): s.p+=n;return [x==1 for x in s.b[s.p-n:s.p]]
            return [s.val(e) for _ in range(n)]
        if t==12: return s.st()
        raise ValueError(t)
    def st(s):
        d={};f=0
        while True:
            h=s.b[s.p];s.p+=1
            if h==0: return d
            t=h&15;k=h>>4;f=f+k if k else s.z();d[f]=s.val(t)
@njit(cache=True)
def unsnap(b,n):
    o=np.empty(n,np.uint8);p=0
    while b[p]>127: p+=1
    p+=1;q=0;m=len(b)
    while p<m:
        c=np.int64(b[p]);p+=1;t=c&3
        if t==0:
            l=c>>2
            if l>=60: k=l-59;l=0
            else: k=0
            for i in range(k): l|=np.int64(b[p+i])<<(8*i)
            p+=k;l+=1
            o[q:q+l]=b[p:p+l];p+=l;q+=l;continue
        if t==1: l=((c>>2)&7)+4;f=((c>>5)<<8)|np.int64(b[p]);p+=1
        elif t==2: l=(c>>2)+1;f=np.int64(b[p])|(np.int64(b[p+1])<<8);p+=2
        else: l=(c>>2)+1;f=np.int64(b[p])|(np.int64(b[p+1])<<8)|(np.int64(b[p+2])<<16)|(np.int64(b[p+3])<<24);p+=4
        for i in range(l): o[q+i]=o[q+i-f]
        q+=l
    return o
@njit(cache=True)
def rle(b,w,n):
    o=np.zeros(n,np.int32);p=0;q=0;B=(w+7)//8
    while q<n and p<len(b):
        h=0;k=0
        while True:
            c=np.int64(b[p]);p+=1;h|=(c&127)<<k;k+=7
            if c<128: break
        if h&1:
            m=(h>>1)*8;bit=p*8
            for i in range(m):
                if q>=n: break
                v=0
                for j in range(w): v|=((np.int64(b[bit>>3])>>(bit&7))&1)<<j;bit+=1
                o[q]=v;q+=1
            p+=(h>>1)*w
        else:
            v=0
            for j in range(B): v|=np.int64(b[p+j])<<(8*j)
            p+=B
            for i in range(h>>1):
                if q>=n: break
                o[q]=v;q+=1
    return o
DT={1:'<i4',2:'<i8',4:'<f4',5:'<f8'}
class File:
    def __init__(s,u):
        s.u=u;r=PM.request('HEAD',u)
        if r.status!=200: raise FileNotFoundError(u)
        s.n=int(r.headers['Content-Length']);a=max(0,s.n-2**20);t=get(u,a,s.n);m=struct.unpack('<I',t[-8:-4])[0]
        if m+8>len(t): a=s.n-m-8;t=get(u,a,s.n)
        s.m=T(t,len(t)-8-m).st();s.opt={e[4].decode():e.get(3,0) for e in s.m[2][1:]};s.rg=s.m[4]
    def names(s): return list(s.opt)
    def col(s,g,name):
        c=next(c[3] for c in s.rg[g][1] if c[3][3][-1].decode()==name);a=min(x for x in(c.get(11),c[9]) if x);b=np.frombuffer(get(s.u,a,a+c[7]),np.uint8);p=0;D=None;O=[];n=0;ty=c[1]
        def raw(x,k): return x if c[4]==0 else unsnap(x,k)
        def plain(x,k):
            if ty in DT: return np.frombuffer(x.tobytes(),DT[ty],k)
            if ty==0: return np.unpackbits(x,bitorder='little')[:k]
            y=x.tobytes();q=0;L=[]
            for _ in range(k): m=int.from_bytes(y[q:q+4],'little');L.append(y[q+4:q+4+m]);q+=4+m
            return np.array(L,object)
        assert c[4] in(0,1),c[4]
        while n<c[5]:
            t=T(b.tobytes()[p:p+4000] if len(b)-p>4000 else b[p:].tobytes()) if 0 else T(bytes(b[p:p+4000]));h=t.st();p+=t.p;x=b[p:p+h[3]];p+=h[3]
            if h[1]==2: D=plain(raw(x,h[2]),h[7][1]);continue
            if h[1]==0:
                d=h[5];x=raw(x,h[2]);k=d[1];e=d[2];ok=None
                if s.opt[name]==1: l=int.from_bytes(x[:4].tobytes(),'little');ok=rle(x[4:4+l],1,k)==1;x=x[4+l:]
            else:
                d=h[8];k=d[1];e=d[4];l=d[5];ok=rle(x[:l],1,k)==1 if l else None;x=x[l:];x=raw(x,h[2]-l) if d.get(7,True) else x
            m=k if ok is None else int(ok.sum())
            if e in(2,8): v=D[rle(x[1:],int(x[0]),m)] if m and x[0] else np.repeat(D[:1],m)
            elif e==0: v=plain(x,m)
            else: raise ValueError(('encoding',e))
            if ok is not None and m<k: w=np.full(k,np.nan) if v.dtype!=object else np.full(k,None,object);w[ok]=v;v=w
            O.append(v);n+=k
        return np.concatenate(O)
