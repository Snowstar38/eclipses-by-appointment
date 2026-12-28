"""How close must a partner be to hold a red giant's spin?  Giants on round orbits (e under 0.1): spin from the spots' wave in ZTF against the orbit, by the giant's radius over the orbit's.
274 small giants (2.5-9 Rsun, 15-120 d, R/a 0.09-0.4) beside the round-orbit giants already read (faint-giants/giant-waves.csv.gz, spots/steps-giants-waves.csv.gz).
Steps, from the repository root (python3 reviews/duet-findings/spots/lock.py <step>):  light   ZTF into ~/.cache/duet-ztf-giants (2 min);  waves   lock-waves.csv;  stats   lock.csv, lock-output.txt"""
import sys,glob,io,contextlib,numpy as np,pandas as pd,steps as T;from concurrent.futures import ProcessPoolExecutor
G,H=T.G,T.H
def table(): d,_,_=G.N.table();d=d[~d.index.duplicated()&d.solution_type.str.contains('SB1')].copy();d['x']=d.R/G.N.orb(1.2,d,d.eccentricity);return d
def light():
    import ztf_fast as Z;d=table();n=d[(d.dec>-29)&((d.eccentricity<.06)|((d.eccentricity<.1)&(d.eccentricity<2*d.eccentricity_error)))&d.R.between(2.5,9)&d.period.between(15,120)&d.x.between(.09,.4)];print(len(n));Z.fetch(n.sort_values('ra').reset_index()[['source_id','ra','dec']],'gv',4)
def waves():
    O=[]
    for z in sorted(glob.glob(G.D.C+'gv*.parquet')):
        with ProcessPoolExecutor(4) as ex: O+=[r for r in ex.map(G.one,[(int(i),q) for i,q in pd.read_parquet(z).groupby('source_id')],chunksize=8) if r]
    pd.DataFrame(O).sort_values('source_id').round(5).to_csv(H+'lock-waves.csv',**T.SB);print(len(O))
def stats():
    w=pd.concat([pd.read_csv(f) for f in(H+'lock-waves.csv',T.F+'giant-waves.csv.gz',T.GW)]).drop_duplicates('source_id').set_index('source_id').join(table()[['g','period','eccentricity','eccentricity_error','R','x']],how='inner');w=w[(w.eccentricity<.1)|((w.eccentricity<.15)&(w.eccentricity<2*w.eccentricity_error))];w['ratio']=w.wave/w.period
    k=w[(w.share>.15)&(w.next_share<.6*w.share)&((w.peak_g/w.wave-1).abs()<.05)&((w.peak_r/w.wave-1).abs()<.05)&~w.wave.between(28.6,30.6)&(w.wave<300)&(np.minimum(abs(2*w.ratio-1),abs(3*w.ratio-1))>=.03)].copy();k['locked']=k.ratio.between(.95,1.05);k[['g','R','period','eccentricity','x','wave','ratio','amp_g','amp_r','share','locked']].sort_values('x').round(4).to_csv(H+'lock.csv',lineterminator='\n')
    print(len(w),'giants on round orbits with light;',len(k),'steady waves that are not the tide\'s\nspin within 5% of the orbit, by giant\'s radius over orbit\'s')
    for lo,hi in((2.5,9),(9,16),(16,45)): q=k[k.R.between(lo,hi)];print(f'   {lo}-{hi} Rsun: '+'  '.join(f'{a}-{b}: {int(s.locked.sum())}/{len(s)}' for a,b in((.09,.13),(.13,.15),(.15,.2),(.2,.25),(.25,.4)) for s in [q[q.x.between(a,b)]] if len(s)))
    q=k[k.R<9];f=q[~q.locked];print('locked ones, spin over orbit (16, 50, 84%)',k[k.locked].ratio.quantile([.16,.5,.84]).round(3).tolist(),'\nsmall giants not locked: spin in days',np.sort(f.wave.values).round(0).astype(int).tolist(),'\n   over the orbit',np.sort(f.ratio.values).round(2).tolist())
    from scipy.stats import spearmanr;r=f[f.x<.15];print('   those under 0.15: spin against orbit, rho %.2f, chance %.2f'%spearmanr(r.period,r.wave),'; spin 16, 50, 84%',r.wave.quantile([.16,.5,.84]).round(0).tolist(),'orbit',r.period.quantile([.16,.5,.84]).round(0).tolist())
if __name__=='__main__':
    if sys.argv[1]=='stats':
        x=io.StringIO()
        with contextlib.redirect_stdout(x): stats()
        open(H+'lock-output.txt','w').write(x.getvalue());print(x.getvalue())
    else: globals()[sys.argv[1]]()
