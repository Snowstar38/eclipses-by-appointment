"""Which way do the eclipsed stars turn?  Lean of each eclipse (events.csv.gz, measure.py) against the slope of the star's own light at that moment, star by star.
A star that turns the way its companion circles has lean = -1 to -2.3 times slope (model.py), the slope being per radian of turning; one that turns backwards has the same with a plus sign.  The clock is held to a straight line through the
row's eclipses, with the scatter each row shows about it allowed for (the shift and the lean of one eclipse are 87% correlated).  The wave, its slope per radian and the rotation period are waves.py's; only sectors where two harmonics take 60% of the variance count.
Rows whose template leans in the control windows too (a neighbour's eclipses, pulsations) are set aside.  Writes stars.csv; prints the groups.
Run from the repository root:  python3 reviews/duet-findings/spots/spin.py > reviews/duet-findings/spots/spin-output.txt   (40 s)"""
import os,sys,numpy as np,pandas as pd
QMIN=.6
H=os.path.dirname(os.path.abspath(__file__))+'/';F=H+'../';sys.path[:0]=[F+'masses/lopsided',F+'timing/light-travel']
from rows import table
def clock(t,y,e):
    X=np.c_[np.ones(len(t)),t-t.mean()][:,:2 if np.ptp(t)>60 and len(t)>4 else 1];j=.5
    for _ in range(15):
        E=np.hypot(e,j);w=1/E
        for _ in range(6): b=np.linalg.lstsq(X*w[:,None],y*w,rcond=None)[0];r=y-X@b;w=1/E/np.sqrt(1+(r/E/2)**2)
        s=1.4826*np.median(np.abs(r/E))*np.sqrt(len(y)/max(len(y)-X.shape[1],1))
        if s<=1.02 and j<=.3 or abs(s-1)<.02: break
        j=np.clip(j*s**1.5+(0.05 if s>1 else 0),.3,60)
    return r,j
def fit(q,ctrl=False):
    """slope of lean on wave: weighted, no constant but a small free one (0.01 prior), errors grown by the scatter"""
    if ctrl: r=q['shift'].values;j=0.
    else: r,j=clock(q.t.values,q['shift'].values,q.shift_e.values)
    v=q.shift_e.values**2+j*j+1e-9;L=q.lean.values-q.rho.values*q.lean_e.values*q.shift_e.values/v*r;E=np.sqrt(np.maximum(q.lean_e.values**2*(1-q.rho.values**2*q.shift_e.values**2/v),1e-6));x=q.s.values;E=np.hypot(E,.01);k=np.ones(len(x),bool)
    for _ in range(3):
        w=k/E**2;N=np.array([[(w*x*x).sum()-0*(w*q.se.values**2).sum(),(w*x).sum()],[(w*x).sum(),w.sum()+1e4]]);b=np.linalg.solve(N,[(w*x*L).sum(),(w*L).sum()]);z=(L-b[0]*x-b[1])/E;k=np.abs(z)<4*max(1.4826*np.median(np.abs(z[k])),1)
    c=(z[k]**2).sum()/max(k.sum()-1,1);return dict(n=int(k.sum()),ratio=b[0],err=np.sqrt(np.linalg.inv(N)[0,0]*max(c,1)),chi2=c,jitter=j,wave=np.sqrt((k*x*x).sum()/k.sum()),noise=np.sqrt((k*q.se.values**2).sum()/k.sum()))
def build():
    o=table().set_index('row_id');d=pd.read_csv(os.path.expanduser('~/.cache/duet-spots/events.csv.gz')).merge(pd.read_csv(os.path.expanduser('~/.cache/duet-spots/slopes.csv.gz')),on=['row_id','kind','n']);rot=pd.read_csv(H+'rotation.csv').set_index('row_id')
    d['W']=o.W.reindex(d.row_id).values;d=d[(d.lean.abs()<3)&(d.lean_e<1.5)&(d.quality>QMIN)&(d.W<.25*d.Prot)]
    R=[]
    for (i,k),q in d.groupby(['row_id','kind']):
        if len(q)<5: continue
        try: R.append(dict(row_id=i,kind=k,**fit(q,k==2)))
        except np.linalg.LinAlgError: pass
    t=pd.DataFrame(R);a=t[t.kind==2].set_index('row_id');t=t[t.kind<2].copy();t['ctrl']=a.ratio.reindex(t.row_id).values;t['ctrl_e']=a.err.reindex(t.row_id).values
    c=pd.read_csv(F+'masses/companions/companions.csv').drop_duplicates('row_id').set_index('row_id');s=pd.concat([pd.read_csv(F+'timing/light-travel/sample.csv'),pd.read_csv(F+'timing/orbits-turning/sample.csv')]).drop_duplicates('row_id').set_index('row_id')
    for n,v in dict(tic=o.tic,P=o.P,Prot=rot.Prot,quality=rot.quality,amp=rot.amplitude,e=s.e,d_pri=o.d_pri,d_sec=o.d_sec,k=c.k,b=c.b,M2=c.M2).items(): t[n]=v.reindex(t.row_id).values
    from scipy.interpolate import RegularGridInterpolator as G
    m=pd.read_csv(H+'model.csv').pivot(index='k',columns='b',values='ratio');g=G((m.index.values,m.columns.values),m.values);ok=t.k.notna()&(t.kind==0);t['pred']=np.nan;t.loc[ok,'pred']=g(np.c_[t.k[ok].clip(.1,1.3),t.b[ok].clip(0,.95)]);return t.reset_index(drop=True)
if __name__=='__main__':
    t=build();t['aside']=(np.abs(t.ctrl)>3*t.ctrl_e)&(np.abs(t.ctrl)>.3)
    t.round(dict(ratio=3,err=3,chi2=2,jitter=2,wave=5,noise=5,ctrl=3,ctrl_e=3,quality=3,amp=5,P=5,Prot=4,d_pri=4,d_sec=4,k=3,b=3,M2=3,pred=3)).to_csv(H+'stars.csv',index=False,lineterminator='\n')
    pd.set_option('display.width',200);g=t[~t.aside];print(len(t),'eclipses of',t.row_id.nunique(),'rows;',t.aside.sum(),'set aside by their control windows')
    def mean(q,y,e,f=.4): w=1/(q[e]**2+f*f);return '%+.2f +- %.2f'%((w*q[y]).sum()/w.sum(),max(w.sum()**-.5,np.sqrt((w*w*(q[y]-(w*q[y]).sum()/w.sum())**2).sum())/w.sum()))
    for k,n in((0,'primary'),(1,'second')):
        print('\n',n,'eclipses')
        for a,b in((1,2),(2,3),(3,4),(4,6),(6,9),(9,15),(15,80)):
            q=g[(g.kind==k)&g.P.between(a,b)&(g.err<1)&(g.wave>4*g.noise)];c=q[q.ctrl_e<1.5]
            if len(q)>2: print(f'  {a:2d}-{b} d: {len(q):4d} rows  lean/slope {mean(q,"ratio","err")}   control {mean(c,"ctrl","ctrl_e")}   beyond 3 sigma: {(q.ratio<-3*q.err).sum()} turn with the orbit, {(q.ratio>3*q.err).sum()} against')
    q=g[(g.kind==0)&g.pred.notna()&(g.err<1)&(g.wave>4*g.noise)];print('\nrows with a weighed dark companion:',len(q))
    for a,b in((1,3),(3,6),(6,15)):
        v=q[q.P.between(a,b)].copy();v['f']=v.ratio/v.pred;v['fe']=v.err/abs(v.pred);print(f'  {a}-{b} d, {len(v)} rows: measured / model {mean(v,"f","fe",.3)}')
    print('\nfirmest, with the orbit:');cl='row_id kind tic P Prot n wave ratio err ctrl ctrl_e chi2 jitter d_pri d_sec k b pred'.split();print(g[(g.ratio<-4*g.err)].sort_values('err')[cl].head(45).round(3).to_string(index=False));print('\nagainst it, beyond 3 sigma:');print(g[(g.ratio>3*g.err)].sort_values('err')[cl].head(40).round(3).to_string(index=False))
