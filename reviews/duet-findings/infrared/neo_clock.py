"""Eclipse clocks back to 2014: does each row's TESS ephemeris still find its eclipses in NEOWISE's exposures of 2013 December to 2024 July?
Exposures (~/.cache/duet-wise and duet-wise2, fetched with neowise.py) are folded on the reviews' own clocks (second-eclipsers/search.py ephem; period and epoch from one fit) with a trapezoid of the tabled length, its depth and the share of it that is flat fitted once;
the time shift (positive = late) is then scanned in four stretches: before BTJD 1000 (to September 2017), 1000-1700, 1700-2600, 2600-3500.  amp is the depth over the tabled one with no shift allowed; chi2 is capped at 16 a point and scaled so that the best fit has 1 per point.
Run from the repository root:  python3 reviews/duet-findings/infrared/neo_clock.py   (writes neo-clock.csv; `neo_clock.py fetch K N` first reads from IRSA's bucket the K-th of N shares of the listed rows not yet cached, 2-3 s a star)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,re,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from multiprocessing import Pool
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(D,'..','second-eclipsers'));B=((-400,1000),(1000,1700),(1700,2600),(2600,3500))
def num(v):
    a=[float(q) for q in re.findall(r'[\d.]+',str(v).replace('–',' '))] if str(v)!='nan' else [];return np.mean(a) if a else np.nan
def load():
    F=[pd.read_csv(f) for d in('duet-wise','duet-wise2') for f in glob.glob(os.path.expanduser(f'~/.cache/{d}/*.csv'))]+[pd.read_csv(D+'/epochs.csv.gz')];return pd.concat(F).drop_duplicates(['row_id','btjd']).sort_values(['row_id','btjd'])
def light(e):
    y=0;w=0
    for k in('w1','w2'): m=e[k+'mpro']-e[k+'mpro'].median();n=1.4826*np.nanmedian(np.abs(m));v=1/np.hypot(e[k+'sigmpro'],.008)**2*(1 if n==n else 0);y=y+(m*v).fillna(0);w=w+v.fillna(0)
    y=1-10**(-.4*(y/w));return e.btjd.values,(y-np.median(y)).values,(1/np.sqrt(w)).values
def trap(x,T,flat): return np.clip((T/2-np.abs(x))/(T/2*(1-flat)+1e-9),0,1)
def one(a):
    r,e,P,T0,T,dep,sp=a
    if not all(np.isfinite(v) for v in(P,T0,T)) or T<=0 or len(e)<60: return None
    t,y,s=light(e);n=max(1.4826*np.median(np.abs(y)),.006);k=np.isfinite(y);t,y,s=t[k],y[k],s[k];s=np.hypot(s,.0)*max(1,n/np.median(s));X=((t-T0)/P+.5)%1-.5;x=X*P
    if sp==sp and .02<sp<.98: z=np.abs((X-sp+.5)%1-.5)*P>.7*T;t,y,s,x=t[z],y[z],s[z],x[z]     # the second eclipse taken out
    lim=min(.25*P,max(3*T,.35));G=np.arange(-lim,lim+1e-9,min(T/24,.01));cap=lambda q:np.minimum(q,16)
    def curve(k,d,f): z=((x[k][None]+G[:,None]+.5*P)%P-.5*P);return cap(((y[k][None]-d*trap(z,T,f))/s[k][None])**2).sum(1)
    best=None
    for f in(0,.35,.7):
        for d in dep*np.array([.5,.65,.8,.9,1.,1.15,1.35]):
            c=curve(np.ones(len(t),bool),d,f);j=c.argmin()
            if best is None or c[j]<best[0]: best=(c[j],d,f,G[j])
    c0,d,f,g=best;m=dep*trap((x+.5*P)%P-.5*P,T,.35);k=np.abs(y)<.8;a=max((m[k]**2/s[k]**2).sum(),1e-9);amp,ampe=(m[k]*y[k]/s[k]**2).sum()/a,a**-.5;nul=cap((y/s)**2).sum();o=dict(row_id=r,P=P,T0=T0,T_h=T*24,depth=dep,d_ir=d,flat=f,n=len(t),gain=nul-c0,red=c0/len(t),all_min=-g*1440,amp=amp,amp_e=ampe);sc=max(1,c0/len(t))
    for i,(a,b) in enumerate(B):
        k=(t>=a)&(t<b);o[f't{i}']=t[k].mean() if k.sum() else np.nan;o[f'n{i}']=int(((np.abs((x[k]+g+.5*P)%P-.5*P)<T/2)).sum())
        if k.sum()<8: continue
        c=curve(k,d,f)/sc;nb=cap((y[k]/s[k])**2).sum()/sc;j=c.argmin();w=G[c<c[j]+1];o.update({f'g{i}':nb-c[j],f's{i}':-G[j]*1440,f'e{i}':max(np.ptp(w)/2,min(T/24,.01)/2)*1440,f'z{i}':c[np.abs(G).argmin()]-c[j],f'lo{i}':-G[c<c[j]+9].max()*1440,f'hi{i}':-G[c<c[j]+9].min()*1440})
    return o
if __name__=='__main__' and sys.argv[1:2]==['fetch']:
    import neowise as W;H=os.path.expanduser('~/.cache/duet-wise2');os.makedirs(H,exist_ok=True);have=set(load().row_id);R=[r for r in pd.read_csv('catalogue/systems-table.csv',low_memory=False).row_id.drop_duplicates() if r not in have];B=[R[i:i+6] for i in range(0,len(R),6)][int(sys.argv[2])::int(sys.argv[3])]
    for b in B: a=W.fetch(b,12);a.to_csv(f'{H}/{b[0]}.csv',index=False);print(b,len(a),flush=True)
    sys.exit()
if __name__=='__main__':
    import search as Z;C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');E=Z.ephem();A=[]
    for r,e in load().groupby('row_id'):
        c=C.loc[r];q=E.get(int(num(c.tic))) if num(c.tic)==num(c.tic) else None
        if q is None: continue
        T=num(c.primary_duration_h);T=(T if T==T and T>0 else q[2])/24;d=num(c.primary_depth_ppt)/1e3
        if d==d: A.append((r,e,q[0],q[1],T,d,q[3]))
    with Pool(4) as p: z=pd.DataFrame([o for o in p.map(one,A,chunksize=4) if o])
    if os.path.exists(D+'/neo-clock.csv') and 'all' not in sys.argv: w=pd.read_csv(D+'/neo-clock.csv');z=pd.concat([w[~w.row_id.isin(z.row_id)],z]).sort_values('row_id')      # rows whose exposures are not at hand keep their lines
    z.round(4).assign(P=z.P.round(8)).to_csv(D+'/neo-clock.csv',index=False,lineterminator='\n');print(len(z),'rows;',(z.gain>30).sum(),'with their eclipses seen (gain over 30)')
