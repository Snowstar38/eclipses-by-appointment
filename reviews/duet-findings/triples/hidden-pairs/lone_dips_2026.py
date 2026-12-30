"""Lone dips in the 2026 light (sectors 99-111) of the hidden pairs, beside the days on which Gaia's wide orbit lines the pair up with its third star.
Reads the light that ../dark/new_sectors.py leaves in ~/.cache/duet-unseen; every dip near a crossing day is then looked at by eye.
python3 reviews/duet-findings/triples/hidden-pairs/lone_dips_2026.py  -> lone-dips-2026.csv (2 min)"""
import sys,os;HERE=H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../edge-on/unseen',H+'../../edge-on',H+'../dark']
from common import *;import photometry as F,glob,pickle
from concurrent.futures import ProcessPoolExecutor
def one(a):
    r,s,(t,y)=a;P,T0,D=r.period_days,r.epoch_btjd,max(r.duration_h,1.5)/24;t=np.asarray(t,float);y=np.asarray(y,float);o=np.isfinite(t+y);t,y=t[o],y[o]
    if len(t)<300: return []
    # remove the pair's own light: phase-folded running median in 60 bins when many turns, else mask eclipses
    ph=((t-T0)/P)%1;m=np.minimum(ph,1-ph)*P>.6*D
    if r.secondary_phase==r.secondary_phase: d=abs((ph-r.secondary_phase+.5)%1-.5)*P;m&=d>.6*D
    if (t.max()-t.min())/P>5:
        f0=y/np.array([np.median(y[abs(t-x)<.75]) for x in t]) if len(t)<6000 else y;b=(ph*80).astype(int);md=np.array([np.median(f0[b==k]) if (b==k).sum()>8 else 1. for k in range(80)]);y=y/md[b]
        if P<1.2: m=np.ones(len(t),bool)
    O=[]
    for h in(5,12,26):
        T,f=clean(t[m],y[m],h)
        for x,d,n in dips(T,f,h):
            if n>7 and d>.003:
                e=min(x-t.min(),t.max()-x);g=np.diff(t);gp=t[:-1][g>.3];ge=min([abs(x-v) for v in np.r_[gp,t[1:][g>.3]]] or [9]);O.append((r.name,int(r.tic),s,round(float(x),2),h,round(float(d)*1e3,1),round(float(n),1),round(float(min(e,ge)),2)))
    return O
if __name__=='__main__':
    d=F.hosts().sort_values('significance',ascending=False);d=d[~d.index.duplicated()];i=d.drop_duplicates('tic').reset_index().set_index('tic')['review_id'];J=[]
    for f in glob.glob(W+'new-*.pkl'):
        for (t,s),v in pickle.load(open(f,'rb')).items():
            if not isinstance(v,str): J.append((d.loc[i[t]],s,v))
    with ProcessPoolExecutor(4) as p: O=[x for v in p.map(one,J,chunksize=8) for x in v]
    x=pd.DataFrame(O,columns='row tic s t h ppt sn edge'.split()).sort_values('sn',ascending=False).drop_duplicates(['tic','s','t']);K=[]
    for r in x.itertuples():
        if not any(k.tic==r.tic and abs(k.t-r.t)<.8 for k in K): K.append(r)
    x=pd.DataFrame(K).drop(columns='Index');q=d.loc[x.row]
    for c in('conj_a_btjd','conj_b_btjd'):
        P=q.period.values;x[c[5]]=np.round(((x.t.values-q[c].values+P/2)%P)-P/2,1)
    x['P']=q.period.values.round(0);x['e']=q.eccentricity.values.round(2);x['inc']=q.inclination.values.round(0);x['eT']=(q.t_periastron_error.values).round(1);x['n_same']=x.apply(lambda r:((abs(x.t-r.t)<.4)&(x.s==r.s)).sum(),axis=1)
    x[(np.minimum(x.a.abs(),x.b.abs())<np.maximum(9,.045*x.P))].to_csv(HERE+'lone-dips-2026.csv',index=False);print(len(J),len(x));near=x[(np.minimum(x.a.abs(),x.b.abs())<np.maximum(6,.03*x.P))&(x.edge>.25)&(x.n_same<6)];print(near.sort_values('sn',ascending=False).head(40).to_string());print('any date, deep');print(x[(x.edge>.4)&(x.n_same<4)&(x.sn>14)].sort_values('sn',ascending=False).head(40).to_string())
