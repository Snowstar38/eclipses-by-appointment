"""ZTF DR23 on the stars of forecast.csv and others.csv that are fainter than G 11.8 and north of -28: nights over 4.5% faint, and how far they lie from the known eclipse and from the other one, in errors.
python3 reviews/duet-findings/edge-on/unseen/ztf.py    (1 min; run others.py first)   -> ztf-output.txt"""
from common import *
import glob
sys.path.insert(0,F+'ztf')
if __name__=='__main__':
    import others,ztf_fast as Z
    m=others.plan();t=sorted(set(pd.read_csv(H+'forecast.csv').tic)|set(pd.read_csv(H+'others.csv').tic));x=m.loc[t].reset_index();x=x[(x.g>11.8)&(x.dec>-28)][['tic','ra','dec']];x['source_id']=x.tic.astype(str);C=os.path.expanduser('~/.cache/duet-ztf-giants/unseen-*.parquet')
    if not glob.glob(C): Z.fetch(x[['source_id','ra','dec']],'unseen',2)
    z=pd.concat([pd.read_parquet(f) for f in glob.glob(C)]);z=z[z.band.isin(['g','r'])];L=[]
    for sid,g in z.groupby('source_id'):
        y=m.loc[int(sid)];T,V=[],[]
        for _,h in g.groupby(['obj','band']): T.append(h.t);V.append(10**(-.4*(h.mag-h.mag.median())))
        T,V=map(np.concatenate,(T,V));i=np.argsort(T);T,V=T[i],V[i];s=max(.006,1.48*np.median(abs(V-1)));q=pd.DataFrame(dict(n=(np.diff(T,prepend=0)>.3).cumsum(),t=T,f=V)).groupby('n').agg(t=('t','mean'),f=('f','median'),k=('t','size'));o=[]
        for r in q[(q.f<.955)&(q.f<1-4*s)].itertuples():
            n=abs(r.t-y.epoch_btjd)/y.PP;e=np.hypot(width(y.significance)*y.PP,n*y.eP);d=lambda c:((r.t-y.epoch_btjd-c)/y.PP+.5)%1-.5;o.append(f'{r.t:.2f} {100*(1-r.f):.0f}% x{r.k} (known {d(0)*y.PP/np.hypot(.3,n*y.eP):+.1f}, other {d(y.gap)*y.PP/e:+.1f})')
        L.append(f'{sid} {y.kind} P {y.PP:.2f} known {100*y.depth:.1f}%, {len(q)} nights: '+'; '.join(o[:8]))
    print('\n'.join(L));open(H+'ztf-output.txt','w').write('\n'.join(L)+'\n')
