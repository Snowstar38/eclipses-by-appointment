"""ZTF DR23 light of one star at a time from IRSA's public HATS copy, with numpy and urllib3 alone (ztf_fast.py needs pyarrow, healpy and numba).
light(source_id, ra, dec) -> list of (band, BTJD, mag), catflags 0, within 1.5 arcsec.   python3 ztf_small.py SOURCE_ID RA DEC [out.csv]   (some 20 s a star)
Gaia's source_id holds the star's place in the HEALPix grid that the files are cut by."""
import os,sys,re,types,struct,urllib.request,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../infrared')
try: import numba
except ImportError: m=types.ModuleType('numba');m.njit=lambda *a,**k:a[0] if a and callable(a[0]) else (lambda f:f);sys.modules['numba']=m
import small_parquet as SP
B='https://ipac-irsa-ztf.s3.amazonaws.com/'
def unsnap(b,n):
    """snappy, by slices"""
    b=bytes(b);o=bytearray();p=0
    while b[p]>127: p+=1
    p+=1;m=len(b)
    while p<m:
        c=b[p];p+=1;t=c&3
        if t==0:
            l=c>>2
            if l>=60: k=l-59;l=int.from_bytes(b[p:p+k],'little');p+=k
            l+=1;o+=b[p:p+l];p+=l;continue
        if t==1: l=((c>>2)&7)+4;f=((c>>5)<<8)|b[p];p+=1
        elif t==2: l=(c>>2)+1;f=b[p]|(b[p+1]<<8);p+=2
        else: l=(c>>2)+1;f=int.from_bytes(b[p:p+4],'little');p+=4
        q=len(o)-f
        if f>=l: o+=o[q:q+l]
        else: s=bytes(o[q:]);o+=(s*(l//f+1))[:l]
    return np.frombuffer(bytes(o),np.uint8)
SP.unsnap=unsnap;DT=SP.DT
def hyb(b,w,n):
    b=bytes(b);O=[];i=p=0;Bw=(w+7)//8
    while i<n and p<len(b):
        r=s=0
        while True:
            c=b[p];p+=1;r|=(c&127)<<s;s+=7
            if c<128: break
        if r&1: k=(r>>1)*8;v=np.unpackbits(np.frombuffer(b[p:p+(r>>1)*w],np.uint8),bitorder='little').reshape(-1,w)@(1<<np.arange(w));p+=(r>>1)*w
        else: k=r>>1;v=np.full(k,int.from_bytes(b[p:p+Bw],'little'));p+=Bw
        O.append(v);i+=k
    return np.concatenate(O)[:n]
def chunk(f,g,path): return next(c[3] for c in f.rg[g][1] if '.'.join(x.decode() for x in c[3][3])==path)
def part(f,c,W):
    """values [a, b) of a list column for every (a, b) in W, page by page"""
    q=min(x for x in(c.get(11),c[9]) if x);end=q+c[7];D=None;cum=0;O={w:[] for w in W};last=max(b for a,b in W);ty=DT[c[1]];cod=c[4]
    dec=(lambda x,n:unsnap(x,n)) if cod==1 else (lambda x,n:np.frombuffer(x,np.uint8))
    while q<end and cum<last:
        h=SP.T(SP.get(f.u,q,min(q+300,end)));d=h.st();l=h.p;co=d[3]
        if d[1]==2: D=np.frombuffer(dec(SP.get(f.u,q+l,q+l+co),d[2]).tobytes(),ty)
        else:
            nv=d[5][1];hit=[w for w in W if w[0]<cum+nv and w[1]>cum]
            if hit:
                x=dec(SP.get(f.u,q+l,q+l+co),d[2]).tobytes();p=0
                for _ in range(2): n,=struct.unpack_from('<I',x,p);p+=4+n
                v=np.frombuffer(x,ty,offset=p) if d[5][2]==0 else D[hyb(x[p+1:],x[p],min(nv,max(w[1] for w in hit)-cum))]
                for w in hit: O[w].append(v[max(w[0]-cum,0):w[1]-cum])
            cum+=nv
        q+=l+co
    return {w:np.concatenate(v) for w,v in O.items()}
def light(sid,ra,dec,sep=1.5):
    p12=int(sid)>>35;h29=int(sid)>>35<<34;out=[]
    for k in range(3,8):
        pix=p12>>(24-2*k);x=urllib.request.urlopen(B+f'?list-type=2&prefix=contributed/dr23/lc/hats/ztf_dr23_lc-hats/dataset/Norder={k}/Dir={pix//10000*10000}/Npix={pix}/',timeout=60).read().decode();F=[u for u in re.findall('<Key>(.*?)</Key>',x) if u.endswith('.parquet')]
        if F: break
    for u in F:
        f=SP.File(B+u)
        for g in range(len(f.rg)):
            c0=f.rg[g][1][0][3];s=c0.get(12,{});a,b=s.get(6,s.get(2)),s.get(5,s.get(1))
            if a is not None and len(a)==8:
                a,b=struct.unpack('<q',a)[0],struct.unpack('<q',b)[0]
                if b<h29-(1<<36) or a>h29+(1<<34)+(1<<36): continue
            r,d=f.col(g,'objra'),f.col(g,'objdec');j=np.flatnonzero((abs(d-dec)<sep/3600)&(abs(r-ra)*np.cos(np.radians(dec))<sep/3600))
            if not len(j): continue
            fi,ne=f.col(g,'filterid'),f.col(g,'nepochs').astype(np.int64);of=np.r_[0,np.cumsum(ne)];C={n:chunk(f,g,'lightcurve.%s.list.element'%n) for n in('hmjd','mag','catflags')}
            if of[-1]!=C['mag'][5]: print('lengths differ',u,g,of[-1],C['mag'][5]);continue
            W=[(int(of[i]),int(of[i+1])) for i in j if of[i+1]-of[i]>=15]
            if not W: continue
            V={n:part(f,C[n],W) for n in C}
            for i in j:
                w=(int(of[i]),int(of[i+1]))
                if w in V['mag']: ok=(V['catflags'][w]==0)&np.isfinite(V['mag'][w]);out.append(('xgri'[int(fi[i])],V['hmjd'][w][ok]+400000.5+2000000-2457000,V['mag'][w][ok]))
    return out
if __name__=='__main__':
    L=light(int(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]))
    for b,t,m in L: print(b,len(t),'%.1f to %.1f'%(t.min(),t.max()) if len(t) else '','median %.3f'%np.median(m) if len(m) else '')
    if len(sys.argv)>4: open(sys.argv[4],'w').write('band,btjd,mag\n'+''.join('%s,%.5f,%.4f\n'%(b,x,y) for b,t,m in L for x,y in zip(t,m)))
