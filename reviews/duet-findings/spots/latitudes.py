"""Where on their stars do the spots sit?  As the spot wave dims and brightens a star, does its eclipse get deeper (the companion's path is clean) or shallower (the spots are in the path)?  d ln D / d ln F star by star, against
latitude_model.py for spots in belts of latitude, for rows with a weighed dark companion (k and b known).  The constant is per sector where the spin slips against the orbit by over 4% (the wave's height at eclipse then changes
inside a sector), per star otherwise; errors from each star's own scatter.  Control: the template pressed into the light away from eclipses, whose depth is a fixed share of the light, so its slope is 0.
Run from the repository root:  python3 reviews/duet-findings/spots/latitudes.py > reviews/duet-findings/spots/latitudes-output.txt   (40 s)"""
from spin import *
from scipy.optimize import nnls
t=pd.read_csv(H+'stars.csv').drop_duplicates(['row_id','kind']).set_index(['row_id','kind']);c=pd.read_csv(F+'masses/companions/companions.csv').drop_duplicates('row_id').set_index('row_id');o=table().set_index('row_id');r=pd.read_csv(H+'rotation.csv').set_index('row_id')
d=pd.read_csv(os.path.expanduser('~/.cache/duet-spots/events.csv.gz')).merge(pd.read_csv(os.path.expanduser('~/.cache/duet-spots/slopes.csv.gz')),on=['row_id','kind','n']);d['W']=o.W.reindex(d.row_id).values;d=d[(d.quality>.6)&(d.lean_e<.6)&(d.W<.25*d.Prot)&(d.kind!=1)]
def slope(q,slip):
    y=np.log(q.D.values);x=q.height.values;w=1/np.hypot(q.lean_e.values,.01)**2;k=np.ones(len(x),bool);g=q.sector.values if slip else np.zeros(len(x));_,j=np.unique(g,return_inverse=True)
    for _ in range(4):
        W=np.bincount(j,w*k)+1e-30;m=lambda v:v-(np.bincount(j,w*k*v)/W)[j];X,Y=m(x),m(y);S=(w*k*X*X).sum()
        if S<=0: return np.nan,np.nan,0
        b=(w*k*X*Y).sum()/S;z=(Y-b*X)*np.sqrt(w);s=1.4826*np.median(np.abs(z[k]));k=np.abs(z)<4*s
    n=k.sum()-len(np.unique(j[k]))-1
    return (b,np.sqrt((z[k]**2).sum()/n/S),n) if n>3 else (np.nan,np.nan,0)
R=[]
for (i,kd),q in d.groupby(['row_id','kind']):
    x=r.Prot.get(i,np.nan)/o.P[i]
    if len(q)<8: continue
    b,e,n=slope(q,abs(x-1)>.04);v=t.loc[(i,0)] if (i,0) in t.index else None;R.append(dict(row_id=i,kind=kd,n=n,slope=b,err=e,x=x,P=o.P[i],D=q.D.median(),wave=np.sqrt((q.height**2).mean()),k=c.k.get(i,np.nan),b=c.b.get(i,np.nan),b_e=c.b_e.get(i,np.nan),Teff=np.nan,ratio=v.ratio if v is not None else np.nan,ratio_e=v.err if v is not None else np.nan))
a=pd.DataFrame(R);a=a[a.err.notna()];a.round(4).to_csv(H+'latitudes.csv',index=False,lineterminator='\n');W=lambda q,f=.5:(lambda w:'%+.2f +- %.2f'%((w*q.slope).sum()/w.sum(),w.sum()**-.5))(1/(q.err**2+f*f))
E_=a[a.kind==0];own=(E_.ratio<-2.5*E_.ratio_e)
print('d ln D / d ln F, weighted with an own scatter of 0.5');print('  all, error under 1.5:',W(E_[E_.err<1.5]),(E_.err<1.5).sum(),'rows');print('  control:',W(a[(a.kind==2)&(a.err<1.5)]),((a.kind==2)&(a.err<1.5)).sum(),'rows');print('  stars whose lean shows the wave is theirs:',W(E_[own&(E_.err<1.5)]),(own&(E_.err<1.5)).sum(),'rows')
from latitude_model import table_,KB,BELT
g=E_[E_.k.between(.08,.7)&(E_.b<.85)&(E_.err<2)];print('\nweighed dark companions, by impact parameter:')
for lo,hi in((0,.2),(.2,.4),(.4,.6),(.6,.85)):
    q=g[g.b.between(lo,hi)]
    if len(q)>1: print(f'  b {lo}-{hi}: {len(q)} rows {W(q)};  with their own wave {W(q[q.ratio<-2.5*q.ratio_e]) if (q.ratio<-2.5*q.ratio_e).sum()>1 else "-"}')
M=table_();print('\none belt for all of them: chi2 (own scatter 0.5) against the model at each star\'s k and b')
u=g[(g.ratio<-2*g.ratio_e)|(g.err<.8)]
near=lambda k,b:min(KB,key=lambda z:(np.log(z[0]/k)*1.)**2+((z[1]-b)*2)**2)
for q,n in((g,'all'),(g[g.ratio<-2.5*g.ratio_e],'wave their own')):
    print(' ',n,len(q),'rows:','  '.join('%d-%d deg %.0f'%(*l,sum((x.slope-M[l,near(x.k,x.b)])**2/(x.err**2+.25) for x in q.itertuples())) for l in BELT),'  spots without effect on depth %.0f'%sum(x.slope**2/(x.err**2+.25) for x in q.itertuples()),'  clean path %.0f'%sum((x.slope+1)**2/(x.err**2+.25) for x in q.itertuples()))
print('\n'+E_[(E_.err<1.)&own].sort_values('err').round(2).drop(columns=['kind','Teff']).to_string(index=False))
