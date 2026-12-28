"""The lean law of tilts.py put to hosts it never saw: stars hotter than 6,700 K, cooler than 5,200 K or fainter than G 15, outside the export that gave the law.  The house read every DR4 row of every reviewed host (hosts-orbits.csv); each is set against the 400 likest orbits of the export, as in tilts.py, and nothing is fitted before the test.
python3 reviews/duet-findings/triples/hidden-pairs/tilts_more.py table <hosts-orbits.csv> <yardstick folder>   -> hosts-more.csv, hosts-more.npz (30 s)
python3 reviews/duet-findings/triples/hidden-pairs/tilts_more.py > reviews/duet-findings/triples/hidden-pairs/tilts-more-output.txt   (30 s)"""
import sys,glob;from tilts import *
def table2(hc,yd):
    from scipy.spatial import cKDTree
    c=['source_id','solution_type','period','eccentricity','inclination','a0_mas','a0_mas_error','m1','m2_dark'];y=pd.concat([pd.read_csv(f,usecols=c) for f in glob.glob(yd+'/*.gz')],ignore_index=True);y['snr']=y.a0_mas/y.a0_mas_error;y=y[y.solution_type.isin(['Orbital','AstroSpectroSB1','OrbitalAlternative'])&(y.snr>5)&y.m2_dark.notna()].sort_values('snr').drop_duplicates('source_id',keep='last');y['c']=np.abs(np.cos(np.radians(y.inclination)));y['q']=y.m2_dark/y.m1
    h=pd.read_csv(hc,dtype={'source_id':str});print(h.columns.tolist());h=h[h.solution_type.isin(['Orbital','AstroSpectroSB1','OrbitalAlternative'])&h.inclination.notna()&~h.in_yardstick.astype(bool)].copy();h['snr']=h.significance;h['c']=np.abs(np.cos(np.radians(h.inclination)));h=h[(h.snr>5)].sort_values('snr').drop_duplicates('source_id',keep='last')
    d=pd.read_csv(RV+'decisions.csv')[['gaia_dr4','review_id','outcome','clock','period_days','tic']];d['source_id']=d.gaia_dr4.astype(str);d=d.merge(h.drop(columns=[k for k in('review_id','outcome','clock','tic','period_days') if k in h]),on='source_id');d=d[(d.clock!='own orbit')&(d.period/d.period_days>5)].reset_index(drop=True)
    F=lambda t:np.c_[np.log(t.period)/.15,t.eccentricity/.12,np.log(t.snr)/.25];ix=cKDTree(F(y)).query(F(d),k=400)[1];C=y.c.values[ix];T={};N,M,R=[],[],[]      # no partner weight for these hosts, so three measures and not four
    for i in range(len(d)):
        a=np.abs(np.log(BL/np.clip(.3*d.period_days[i]**(-2/3),.02,.6))).argmin();s=np.abs(np.log(SG/np.clip(45/d.snr[i],.5,12))).argmin()
        if (a,s) not in T: T[a,s]=blur(T.setdefault(a,ecl(BL[a])),SG[s])
        N.append(T[a,s][:,int(round(d.c[i]*200))]);M.append(T[a,s][:,np.round(C[i]*200).astype(int)].mean(1));R.append((C[i]<d.c[i]).mean())
    d['rank_among_400']=R;d['median_cos_i_400']=np.median(C,1);d=d.rename(columns=dict(period='gaia_period_days',c='cos_i'))[['tic','source_id','review_id','outcome','clock','period_days','gaia_period_days','eccentricity','snr','cos_i','rank_among_400','median_cos_i_400']];d.round(5).to_csv(H+'hosts-more.csv',index=False,lineterminator='\n');np.savez_compressed(H+'hosts-more.npz',N=np.float16(N),M=np.float16(M));print(len(d))
if __name__=='__main__':
    if len(sys.argv)>3: table2(sys.argv[2],sys.argv[3]);sys.exit()
    rd=lambda n:(pd.read_csv(H+n+'.csv'),*(np.load(H+n+'.npz')[k].astype(float) for k in 'NM'));d,N,M=rd('hosts');e,N2,M2=rd('hosts-more');o=d.outcome;good=(o.isin(['confirmed','already claimed by others'])|o.str.startswith('follows')).values;b=[(0,300),(300,1000),(1000,1e9)];print('group, stars, median distance from edge-on (deg), the same of their 400 likes, mean rank (0.5 = no preference)')
    for n in e.outcome.unique(): m=(e.outcome==n).values;print(f'   {n:42s}{m.sum():5d}  {np.degrees(np.arcsin(e.cos_i[m])).median():5.1f}  {np.degrees(np.arcsin(e.median_cos_i_400[m])).median():5.1f}   {e.rank_among_400[m].mean():.3f} +- {.2887/m.sum()**.5:.3f}')
    g2=e.outcome.isin(['confirmed','already claimed by others']).values;L=lambda w,m:(np.log(N2[m]@w)-np.log(M2[m]@w)).sum();p=fit('flat + wide',N[good],M[good])[0];q=fit('flat + every way',N[good],M[good])[0]
    print(f'\nthe {g2.sum()} confirmed or claimed, ln L over orbits facing every way, nothing fitted to them: the law of the {good.sum()} {L(W("flat + wide",p),g2):.1f}; its flat group alone {L(ray(np.exp(p[1])),g2):.1f}; its wide group alone {L(ray(np.exp(p[2])),g2):.1f}; fitted to them now: {-fit("flat + wide",N2[g2],M2[g2])[1]:.1f}')
    A=np.r_[N[good],N2[g2]],np.r_[M[good],M2[g2]];P=np.r_[d.gaia_period_days[good],e.gaia_period_days[g2]]
    def boot(N,M,n=25): r=np.random.default_rng(2);return [fit('flat + wide',N[i],M[i])[0] for i in(r.integers(0,len(N),len(N)) for _ in range(n))]
    for t,(X,Y) in(('new hosts alone',(N2[g2],M2[g2])),('all together',A)): f=fit('flat + wide',X,Y)[0];B=boot(X,Y);print(f'   {t}: {len(X)}, share flat {lg(f[0]):.2f} +- {np.std([lg(v[0]) for v in B]):.2f}, width {np.exp(f[1]):.1f} deg, the rest {np.exp(f[2]):.0f}; within 15 deg {W("flat + wide",f)[:15].sum():.2f} +- {np.std([W("flat + wide",v)[:15].sum() for v in B]):.2f}')
    for lo,hi in b: m=(P>=lo)&(P<hi);f=fit('flat + wide',A[0][m],A[1][m])[0];B=boot(A[0][m],A[1][m],15);k=(e.gaia_period_days.between(lo,hi)&g2).values;print(f'   wide orbit {lo:.0f}-{hi:.0f} d: {m.sum()} hosts ({k.sum()} new), within 15 deg {W("flat + wide",f)[:15].sum():.2f} +- {np.std([W("flat + wide",v)[:15].sum() for v in B]):.2f}; new ones, mean rank {e.rank_among_400[k].mean():.3f}')
    law=[W('flat + wide',fit('flat + wide',N[good&d.gaia_period_days.between(*x).values],M[good&d.gaia_period_days.between(*x).values])[0]) for x in b];kb=np.digitize(e.gaia_period_days,[300,1000]);O=np.array([(N2[i]@law[kb[i]])/(M2[i]@law[kb[i]]) for i in range(len(e))]);print('share of each new group that holds its own pair (68%; 95% lower limit)')
    for n in e.outcome.unique():
        m=(e.outcome==n).values
        if m.sum()>9: print(f'   {n:42s}{m.sum():5d}  %.2f (%.2f-%.2f; %.2f)'%share(O[m]))
    e['odds_from_tilt']=O.round(2);e.to_csv(H+'hosts-more.csv',index=False,lineterminator='\n')
