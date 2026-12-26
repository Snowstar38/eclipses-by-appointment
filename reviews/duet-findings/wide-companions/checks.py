"""Checks on the wide companions: (1) radial velocities of companions against the pairs' systemic velocities from Gaia's own orbits, (2) a
trend test of companion share against eclipse period by shuffling, (3) cuts that could fake the trend.  Run after search.py."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rates import *
t,p,c=load(); t=t[t.skip==0]; t['crowd']=t.crowd.fillna(0)
o=pd.read_csv('reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv'); o=o[o.center_of_mass_velocity.notna()].drop_duplicates('review_id').set_index('review_id')
q=p[(p.kind=='row')&(p.s_au<3e4)&(p.sep>2)&(p.crowd<=3)&p.radial_velocity2.notna()&p.row.isin(o.index)].copy()
q['g']=q.row.map(o.center_of_mass_velocity); q['eg']=q.row.map(o.center_of_mass_velocity_error); q['d']=q.radial_velocity2-q.g; q['e']=np.hypot(q.radial_velocity_error2,q.eg)
print('companions with a velocity beside a pair with a Gaia orbit:',len(q)); print(q[['row','P','sep','s_au','g','eg','radial_velocity2','radial_velocity_error2','d','e','ruwe2']].round(2).sort_values('d').to_string(index=False))
k=q.sep>4; print('beyond 4 arcsec:',(ok:=np.abs(q.d)<np.maximum(3*q.e,3))[k].sum(),'of',k.sum()); print('agree within 3 sigma or 3 km/s:',ok.sum(),'of',len(q)); sh=[np.mean(np.abs(q.radial_velocity2.sample(frac=1,random_state=s).to_numpy()-q.g.to_numpy())<np.maximum(3*q.e,3)) for s in range(500)]; print('velocities shuffled between pairs:',f'{np.mean(sh):.2f}')
base=t[(t.parallax>2)&(t.crowd<=3)]; bq=p[(p.parallax>2)&(p.crowd<=3)]
def table(lab,T,Q,m):
    out=[]
    for a,b in [(0,3),(3,5),(5,20),(20,5000)]:
        x=T[(T.P>=a)&(T.P<b)]; y=Q[m&Q.row.isin(x.row)]; k,n,f,e=rate(x,y,pd.Series(True,index=y.index)); out.append(f'{k}/{n}, {k/n/f:.2f} +- {np.sqrt(max(k,1))/n/f:.2f}')
    print(f'{lab:32s}','  |  '.join(out))
s=(bq.s_au>1000)&(bq.s_au<3e4); dG=bq.phot_g_mean_mag2-bq.phot_g_mean_mag
print('\ncompanions at 1,000-30,000 au: rows with one / rows, ratio to the field;  P < 3 d | 3-5 | 5-20 | > 20')
table('all, to 500 pc',base,bq,s); table('beyond 21" (a TESS pixel)',base,bq,s&(bq.sep>21)); table('3 mag or more fainter',base,bq,s&(dG>3)); table('less than 3 mag fainter',base,bq,s&(dG<=3))
T=t[(t.parallax>1)&(t.parallax<=2)&(t.crowd<=3)];Q=p[(p.parallax>1)&(p.parallax<=2)&(p.crowd<=3)]; table('500 pc to 1 kpc',T,Q,(Q.s_au>1000)&(Q.s_au<3e4))
r=set(c.index[c.gaia_orbit_type.notna()|c.method_category.eq('Gaia-orbit period fold')]); T=base[base.row.isin(r)]; Q=bq[bq.row.isin(r)]; table('found from a Gaia orbit',T,Q,(Q.s_au>1000)&(Q.s_au<3e4))
T=base[~base.row.isin(r)]; Q=bq[~bq.row.isin(r)]; table('found otherwise',T,Q,(Q.s_au>1000)&(Q.s_au<3e4))
T=base[(base.bp_rp>.5)&(base.bp_rp<1)]; Q=bq[(bq.bp_rp>.5)&(bq.bp_rp<1)]; table('BP-RP 0.5-1',T,Q,(Q.s_au>1000)&(Q.s_au<3e4))
# shuffle: companions minus expectation, against rank of period
a=t[(t.parallax>1)&(t.crowd<=3)&t.P.notna()]; w=p[(p.parallax>1)&(p.crowd<=3)&(p.s_au>1000)&(p.s_au<3e4)]
r=a[a.kind=='row'].drop_duplicates('row').set_index('row'); h=r.index.isin(w[w.kind=='row'].row).astype(float)
cc=a[a.kind=='control'].groupby('row').size(); f=(w[w.kind=='control'].drop_duplicates(['row','sid']).groupby('row').size().reindex(cc.index).fillna(0)/cc).reindex(r.index)
z=h-f.fillna(f.mean()).to_numpy(); x=np.log10(r.P).rank().to_numpy(); x=(x-x.mean())/x.std(); S=(x*z).sum(); g=np.random.default_rng(1); N=np.array([(g.permutation(x)*z).sum() for _ in range(20000)])
print(f'\ntrend over {len(r)} rows to 1 kpc: {S/N.std():.1f} sigma, shuffles beyond it {(N<=S).sum()} of 20000')
u=(r.P>=5)&(r.P<20); print(f'5-20 d to 1 kpc: {int(h[u].sum())} rows with a companion, {f[u].sum():.1f} expected from the field')
b=(r.P>=5)&(r.P<20)&(r.parallax>2); print(f'5-20 d to 500 pc: {int(h[b].sum())}, {f[b].sum():.1f} expected')
q=w[w.kind=='row']; q=q[['row','P','sid','sid2','sep','s_au','parallax','parallax_error','parallax2','parallax_error2','dpm','spm','orb','MG','bp_rp','MG2','bp_rp2','phot_g_mean_mag2','ruwe','ruwe2','radial_velocity2','radial_velocity_error2','wd','crowd']].sort_values('row').round(3)
q.columns=['row_id','eclipse_period_d','gaia_dr3','companion_gaia_dr3','sep_arcsec','sep_au','plx','plx_err','companion_plx','companion_plx_err','pm_diff_masyr','pm_diff_err','orbit_limit_masyr','M_G','bp_rp','companion_M_G','companion_bp_rp','companion_G','ruwe','companion_ruwe','companion_rv','companion_rv_err','white_dwarf','crowding']
q.to_csv(os.path.join(HERE,'companions.csv'),index=False); print('companions.csv:',len(q),'companions of',q.row_id.nunique(),'rows')
k=p[(p.s_au<3e4)&(p.sep>4)&(p.crowd<=3)&(p.parallax>1.5)&(p.parallax_error2<.15)]
print('\nparallax of the star against its companion: median relative difference, and robust width in formal errors')
for kd in ['row','control']:
    for lo,hi in [(0,1.4),(1.4,3),(3,50)]:
        h=k[(k.kind==kd)&(k.ruwe>lo)&(k.ruwe<=hi)]; z=(h.parallax-h.parallax2)/np.hypot(h.parallax_error,h.parallax_error2); print(f'  {kd} RUWE {lo}-{hi}: {len(h)}, {((h.parallax-h.parallax2)/h.parallax2).median():+.4f}, {1.4826*(z-z.median()).abs().median():.2f}')
for d in (2,1):
    q=p[(p.kind=='row')&(p.crowd<=3)&(p.parallax>d)]; a=((q.s_au>1e3)&(q.s_au<3e4)).sum(); o=((q.s_au>5e4)&(q.s_au<1e5)).sum(); print(f'parallax over {d}: {a} companions at 1,000-30,000 au, {o} at 50,000-100,000 au: at most {o*(9e8-1e6)/(1e10-2.5e9):.0f} strangers')
