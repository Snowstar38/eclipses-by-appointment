"""Which rows with no tabled second eclipse are pairs at twice the tabled period?  Alternate eclipses of such a pair are two different stars' and differ in depth, or come off the beat when the orbit is not quite round or a third star pulls.
Every eclipse is timed and measured by triples/compact/events.py; a line for each sector and one alternating term are fitted to the times and to the depths, so slow drifts do not count.
Sample: no secondary depth in the table, primary over 8 ppt, 0.8-13 d, no Gaia orbit at the eclipse period.  Control: 150 rows (0.8-8 d) whose tabled period is Gaia's own velocity period, treated alike.
Run from the repository root:  python3 reviews/duet-findings/host-table/alternate_beat.py [control]   (writes alternate-beat.csv or alternate-beat-control.csv; fetches the QLP light, up to 8 sectors a star; about 3 min on 4 cores once fetched)"""
import sys,os;H=os.path.dirname(os.path.abspath(__file__))+'/';CTL='control' in sys.argv;sys.argv=['x'];sys.path.insert(0,H+'../triples/compact');import events as E,re,glob,numpy as np,pandas as pd;from multiprocessing import Pool
c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');n=pd.read_csv(H+'../infrared/neo-clock.csv').set_index('row_id')
for a in('primary_depth_ppt','secondary_depth_ppt','eclipse_period_d','gaia_orbit_period_d','gaia_K1_kms'): c[a]=pd.to_numeric(c[a],errors='coerce')
q=(c.gaia_orbit_period_d/c.eclipse_period_d-1).abs();k=c.secondary_depth_ppt.isna()&(c.primary_depth_ppt>8)&c.index.isin(n.index)&c.tic.astype(str).str.isdigit()
p=c[k&c.eclipse_period_d.between(.8,8)&(q<.01)&c.gaia_K1_kms.notna()].sample(150,random_state=1) if CTL else c[k&c.eclipse_period_d.between(.8,13,inclusive='neither')&~(q<.02)]
p=pd.DataFrame(dict(tic=p.tic.astype(int),ra=p.ra_deg,de=p.dec_deg)).join(n[['P','T0','T_h']]);p['P1']=p.P;p['P2']=0.;p['e2']=0.;TMP=os.path.expanduser('~/.cache/duet-beat/');os.makedirs(TMP+'events',exist_ok=True)
def sectors(t):
    from concurrent.futures import ThreadPoolExecutor
    have={int(re.search(r'_(\d+)_v',f)[1]) for f in glob.glob(f'{E.qlp.CACHE}/{t:016d}_*')}
    if not have:
        with ThreadPoolExecutor(24) as x: have={s for s,f in zip(range(1,99),x.map(lambda s:E.qlp.get(t,s),range(1,99))) if f}
    return ' '.join(map(str,sorted(have)[-8:]))
def one(r):
    E.o=p;E.D=TMP;x=dict(p.loc[r]);E.o=pd.DataFrame([dict(x,sectors=sectors(int(x['tic'])))],index=[r])
    if E.o.sectors[r]=='': return None
    try: E.go(r)
    except Exception: return None
    d=pd.read_csv(TMP+f'events/{r}.csv');d=d[d.kind=='pri']
    if len(d)<8: return None
    K=[1-2*(d.cycle.values%2)]
    for s,g in d.groupby('sector'): m=(d.sector==s).values;K.append(m*1.);(len(g)>3) and K.append(m*(d.cycle.values-g.cycle.mean()))
    K=np.array(K).T;o=[r,x['P'],len(d),d.sector.nunique()]
    if K.shape[0]<K.shape[1]+4: return None
    for v,e,u in(((d.btjd.values-x['T0']-d.cycle.values*x['P'])*1440,np.hypot(d.err_min.values,.3),2),(d.depth.values/d.depth.median()*100,d.sd.values/d.depth.median()*100,2)):
        w=1/e
        for _ in range(3): b=np.linalg.lstsq(K*w[:,None],v*w,rcond=None)[0];y=(v-K@b)*w;s=max(1,1.48*np.median(np.abs(y))*np.sqrt(len(y)/(len(y)-K.shape[1])));w=np.where(np.abs(y)>4*s,w*.05,w)
        o+=[u*b[0],u*s*np.linalg.pinv((K*w[:,None]).T@(K*w[:,None]))[0,0]**.5]
    return o
if __name__=='__main__':
    with Pool(4) as P: R=[z for z in P.imap_unordered(one,list(p.index)) if z]
    d=pd.DataFrame(R,columns='row_id period_d eclipses sectors time_step_min time_step_err depth_step_pct depth_step_err'.split());d['z_time']=d.time_step_min/d.time_step_err;d['z_depth']=d.depth_step_pct/d.depth_step_err;d=d.round(5).sort_values('row_id');d.round(dict(time_step_min=2,time_step_err=2,depth_step_pct=2,depth_step_err=2,z_time=1,z_depth=1)).to_csv(H+f"alternate-beat{'-control' if CTL else ''}.csv",index=False,lineterminator='\n');b=d[(d.z_time.abs()>5)|(d.z_depth.abs()>5)];print(f'{len(d)} of {len(p)} rows measured; {len(b)} alternate at 5 sigma');print(b.round(2).to_string(index=False))
