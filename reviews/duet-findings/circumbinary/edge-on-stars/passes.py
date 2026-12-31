"""Each kept dip of a star with a known period, looked for at the same phase of the pair in every other sector -> passes.csv in the cache: dips that a second eclipse would repeat and that do not come again.   python3 passes.py   (after sift.py edge)"""
import os,sys,glob;os.environ['OMP_NUM_THREADS']='1'
C=os.path.expanduser('~/.cache/duet-edgelight/');os.environ.update(ROWS=C+'rows.csv',LIGHT=C)
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../raw-search')
from dips import *;import json;H=os.path.dirname(os.path.abspath(__file__))+'/'
from concurrent.futures import ProcessPoolExecutor
def series(r):
    a=q.loc[r];O={}
    for pl in('plan.json','plan1.json'):
        for j in PL[pl]:
            if j[0]!=r: continue
            s,c,k=j[3:6];Z=np.load(f'{C}{"lc" if s>98 else "lc1"}/{s}-{c}-{k}.npz')
            if r not in Z.files: continue
            t0=Z['t'];y1,y2,bg,g=light(Z[r].astype(float),Z[r+'|xy']);O[s]=(t0+lk.delay(t0,a.ra_deg,a.dec_deg)-lk.delay(t0,*Z['cr']),y1/np.median(y1),bg<np.median(bg)+8*1.48*np.median(abs(bg-np.median(bg)))+.2*np.median(y1))
    return O
PL={x:json.load(open(C+x)) for x in('plan.json','plan1.json')}
def depth(S,tc,w):
    """ppt lost in the middle of a box of w h at tc, against both sides"""
    for s,(t,y,ok) in S.items():
        if not t[0]+w/48<tc<t[-1]-w/48: continue
        x=abs(t-tc);i=ok&(x<w/48*.7);o=ok&(x>w/48*1.3)&(x<w/48*2.4+.12)
        if i.sum()<.5*w or (o&(t<tc)).sum()<3 or (o&(t>tc)).sum()<3: return None
        sd=1.48*np.median(abs(np.diff(y[ok])))/2**.5;p=np.polyfit(t[o]-tc,y[o],1);z=y[i]-np.polyval(p,t[i]-tc);return s,-1e3*z.mean(),1e3*max(sd,np.std(y[o]-np.polyval(p,t[o]-tc)))/np.sqrt(min(i.sum(),4))
def star(a):
    r,g=a;P=q.Puse[r];S=series(r);O=[];used=[]
    T0,T1=min(v[0][0] for v in S.values()),max(v[0][-1] for v in S.values())
    for d in g.sort_values('ppt',ascending=False).itertuples():
        if any(abs(((d.t-u)/P+.5)%1-.5)*P<.3 for u in used): continue
        used.append(d.t);M=[]
        for n in range(int((T0-d.t)/P)-1,int((T1-d.t)/P)+2):
            if n==0: continue
            m=[z for z in(depth(S,d.t+n*P+x,d.w) for x in(-.08,0,.08)) if z]
            if m: M.append(max(m,key=lambda z:z[1])+(n,))
        O.append((r,d.s,d.t,d.w,d.ppt,d.sn,d.phase,P,d.G,q.kind[r],bool(q.known_period[r]),len(M),sum(m[1]>.5*d.ppt for m in M),sum(m[1]<.25*d.ppt and m[2]<.15*d.ppt for m in M),' '.join('%d:%.1f'%(m[0],m[1]) for m in M)))
    return O
if __name__=='__main__':
    k=pd.read_csv(C+'kept.csv')
    with ProcessPoolExecutor(4) as p: R=[x for v in p.map(star,list(k.groupby('row')),chunksize=4) for x in v]
    d=pd.DataFrame(R,columns='row s t w ppt sn phase P G kind known n_other again absent depths'.split());d.to_csv(C+'passes.csv',index=False);print(len(d),'phases;',(d.again>0).sum(),'seen again;',((d.again==0)&(d.absent>0)).sum(),'seen once and absent since;',(d.n_other==0).sum(),'phase watched once')
    pd.set_option('display.width',250);pd.set_option('display.max_colwidth',90);pd.set_option('display.max_rows',900)
    x=d[(d.absent>0)&(d.again==0)&((d.sn>8.5)|(d.ppt>5))].sort_values('ppt');print(x.round(3).to_string(index=False))
