"""Stars whose velocity DESI DR1 finds changed, asked for eclipses in TESS; and whether the velocities follow the eclipse clock, which they do only if the eclipses are the star's own.
sample   sample.pkl: 2,736 stars of G under 14.2 that moved over 25 km/s between DESI visits or 30 from Gaia's mean, and 1,500 that kept still
then, in faint-giants/pairs with GP=~/.cache/duet-desi/movers: tic.py; sectors.py; fetch.py; bls.py (3 min)
cand     c1.csv; then coh.py $GP/c1.csv $GP/coh1.csv
say      > spectra/movers-output.txt, and movers.csv (1 min).  Run from the repository root after epochs.py."""
import os,sys,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';D=os.path.expanduser('~/.cache/duet-desi/');W=D+'movers/';E=None
def epochs():
    E=pd.read_parquet(D+'epochs-cal.parquet');return E[(E.fiberstatus==0)&(E.rvs_warn==0)&E.vcal.notna()&(E.vrad_err<3)&(E.sn_r>10)&(E.phot_g_mean_mag<17.5)&(E.vsini<250)]
def sample():
    E=epochs();E['e']=np.sqrt(E.vrad_err**2+E.zerr**2+1.5**2);S=E.groupby('source_id').agg(n=('t','size'),lo=('vcal','min'),hi=('vcal','max'),e=('e','max'),teff=('teff','mean'),logg=('logg','mean'),feh=('feh','mean'),g=('phot_g_mean_mag','first'),plx=('parallax','first'),rv=('radial_velocity','first'),ra=('target_ra','first'),dec=('target_dec','first')).reset_index()
    S['dv']=S.hi-S.lo;S['dg']=np.maximum(abs(S.hi-S.rv),abs(S.lo-S.rv));S['MG']=S.g+5*np.log10(np.clip(S.plx,1e-3,None)/100);a=S[((S.dv>25)|((S.dg>30)&(S.e<3)))&(S.g<14.2)].assign(kind='moves');b=S[(S.n>1)&(S.dv<4)&~(S.dg>8)&(S.g<14.2)].sample(1500,random_state=1).assign(kind='still');os.makedirs(W,exist_ok=True);pd.concat([a,b]).to_pickle(W+'sample.pkl')
def cand(): b=pd.read_csv(W+'bls.csv').merge(pd.read_pickle(W+'sample.pkl')[['source_id','kind']]);b[b.z>20][['source_id','P','z','kind']].to_csv(W+'c1.csv',index=False)
KG=np.arange(3,220,1.)[:,None]
def misfit(t,v,se,g,P,T0,f):
    """chi2 of a round orbit on the clock (T0+f P: the star seen is behind), least over K; f may be an array"""
    x=-np.sin(2*np.pi*((t-T0)/P-np.atleast_1d(f)[:,None]))
    w=se**-2;out=[]
    for y in x:
        r=v-KG*y;s=w.sum();m=(w*r).sum(1);u=0.
        if np.isfinite(g): u=1/((.35*KG[:,0])**2+9);s=s+u;m=m+u*g
        q=m/s;c=(w*(r-q[:,None])**2).sum(1)+(u*(g-q)**2 if np.isfinite(g) else 0);j=c.argmin();out.append((c[j],KG[j,0]))
    return np.array(out)
def one(a):
    i,t,v,se,g,P,T0,eo=a;F=(np.arange(40)+.5)/40;r=[]
    for m in(1,2):
        c=misfit(t,v,se,g,P*m,T0,[0.] if m==1 else [0.,.5]);b=misfit(t,v,se,g,P*m,T0,F)[:,0]
        if m==2: b=np.minimum(b,np.roll(b,20))
        k=c[:,0].argmin();r.append((c[k,0],c[k,1],np.mean(b<=c[k,0])))
    return (i,)+r[0]+r[1]
def say():
    s=pd.read_pickle(W+'sample.pkl').set_index('source_id');b=pd.read_csv(W+'bls.csv').set_index('source_id');o=pd.read_csv(W+'coh1.csv').set_index('source_id').join(s).join(pd.read_csv(W+'tic.csv').set_index('source_id')[['tic','Tmag']]);c=set(pd.read_csv(H+'../../../catalogue/systems-table.csv').gaia_dr3_source_id)
    o['eclipse']=(o.S>150)&(o.S/o.S_sin>.9)&(o.agree>.6)&(o.dep>.0005);n=b.join(s.kind).kind.value_counts();e=o[o.eclipse].kind.value_counts();b=b.rename(columns={'n':'sectors'});print('searched in TESS:',n.to_dict(),' with dips that repeat like eclipses:',e.to_dict(),' share %.3f against %.3f'%(e['moves']/n['moves'],e.get('still',0)/n['still']))
    q=b.join(s).query("kind=='moves'").join(o.eclipse.rename('x'));q['x']=q.x.fillna(False).astype(bool)
    for l,h in((25,40),(40,60),(60,100),(100,400)): z=q[(q.dv>=l)&(q.dv<h)];print(f'  moved {l}-{h} km/s between visits: {len(z)}, eclipse {z.x.mean():.2f}')
    E=epochs();G=dict(list(E[E.source_id.isin(o.index)].groupby('source_id')));k=o[o.eclipse&(o.kind=='moves')];J=[(i,G[i].t.values,G[i].vcal.values,np.hypot(np.hypot(G[i].zerr.values,G[i].vrad_err.values),4),G[i].radial_velocity.iloc[0],r.P,r.T0,0) for i,r in k.iterrows()]
    with ProcessPoolExecutor(4) as p: R=pd.DataFrame(list(p.map(one,J,chunksize=8)),columns='source_id chi_P K_P chance_P chi_2P K_2P chance_2P'.split()).set_index('source_id')
    def judge(k):
        two=(k.even-k.odd).abs()/k.dep>.12;k['m']=np.where((k.chi_2P+6<k.chi_P)|((k.chi_2P<k.chi_P)&two),2,1)
        for x in('chi','K','chance'): k[x]=np.where(k.m==1,k[x+'_P'],k[x+'_2P'])
        k['period']=k.P*k.m;k['follows']=(k.chi<4+3*(k.n-1))&(k.chance<=.15)&(k.K>8)&(k.K<215);return k
    rg=np.random.default_rng(0);lu=[]                      # the same stars on clocks shifted at random
    with ProcessPoolExecutor(4) as p:
        for _ in range(6): r=pd.DataFrame(list(p.map(one,[a[:6]+(a[6]+a[5]*2*rg.uniform(.08,.42)*(1 if rg.random()<.5 else -1),)+a[7:] for a in J],chunksize=8)),columns=['source_id',*R.columns]).set_index('source_id');lu.append(judge(k.join(r)))
    k=judge(k.join(R));k['listed']=k.index.isin(c)
    print('\nwith two or more velocities:',(k.n>1).sum());
    g=lambda k,m:k[(k.n==m) if m<4 else k.n>=4]
    for m in(2,3,4): z=g(k,m);print(f'  {m}{" or more" if m==4 else ""} visits: {len(z)} stars, velocities on the clock in {z.follows.mean():.2f}; on clocks shifted at random {np.mean([g(x,m).follows.mean() for x in lu]):.2f}')
    M1=np.interp(k.teff,[3700,3950,4600,5000,5300,5700,6000,6250,6500,7000,8000],[.5,.62,.72,.8,.88,.98,1.08,1.18,1.3,1.5,1.8]);f=1.0361e-7*k.K**3*k.period;M=np.full(len(k),.5)
    for _ in range(90): M=(f*(M1+M)**2)**(1/3)
    k['M2']=np.where(k.follows,M,np.nan);v=k[k.follows&(k.n>1)];print('velocities follow the clock (two visits or more):',len(v),' of them in the catalogue already:',v.listed.sum(),' in the catalogue at all:',k.listed.sum(),'of',len(k));print('  depth under 5%%: %d; period over 3 d: %d; companion under 0.35 Msun: %d'%((v.dep<.05).sum(),(v.period>3).sum(),(v.M2<.35).sum()))
    t=k.reset_index()[['source_id','tic','ra','dec','g','Tmag','teff','logg','feh','period','T0','w_d','dep','sec','sec_ph','nsec','n','dv','rv','chi','chance','K','M2','follows','listed']].rename(columns={'n':'visits','rv':'gaia_rv','w_d':'width_d','dep':'depth','sec':'second','sec_ph':'second_phase'}).sort_values(['follows','depth'],ascending=False);t.round(5).to_csv(H+'movers.csv',index=False);return k
if __name__=='__main__': globals()[sys.argv[1]]()
