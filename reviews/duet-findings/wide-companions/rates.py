"""How often the catalogue's eclipsing pairs carry a wide co-moving companion, by orbital period, against matched field stars.
Run after search.py, from the repository root:  python3 reviews/duet-findings/wide-companions/rates.py
Writes companions.csv (the rows' companions within 30,000 au) and prints the rates (rates-output.txt)."""
import os,glob,numpy as np,pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); O=os.path.expanduser('~/.cache/duet-wide/')
def load():
    t=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(O+'targets*.csv.gz'))],ignore_index=True); p=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(O+'pairs*.csv.gz'))],ignore_index=True)
    c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id'); t['P']=t.row.map(c.eclipse_period_d); p=p.merge(t[t.skip==0].drop_duplicates(['row','sid'])[['row','sid','parallax','parallax_error','phot_g_mean_mag','bp_rp','ruwe','pmra','pmdec','ra','dec','radial_velocity','radial_velocity_error']],on=['row','sid']); p['P']=p.row.map(c.eclipse_period_d); t['conf']=t.row.map(c.confidence)
    p['MG']=p.phot_g_mean_mag+5*np.log10(p.parallax/100); p['MG2']=p.phot_g_mean_mag2+5*np.log10(p.parallax/100); p['wd']=p.MG2>3.25*p.bp_rp2+9.63
    return t,p,c
def rate(t,p,m,w=None):
    """share of stars (rows, controls) with a companion satisfying mask m; controls averaged within a row, so each row weighs the same"""
    has=set(p[m].sid[p[m].kind=='row']); r=t[t.kind=='row']; k=len(set(r.sid)&has); n=len(r)
    q=p[m&(p.kind=='control')].drop_duplicates(['row','sid']); c=t[(t.kind=='control')&t.row.isin(r.row)]
    nc=c.groupby('row').size(); hc=q.groupby('row').size().reindex(nc.index).fillna(0); f=(hc/nc).mean(); e=(hc/nc).std()/np.sqrt(len(nc)); return k,n,f,e
if __name__=='__main__':
    t,p,c=load(); print('rows read',(t.kind=='row').sum(),'of',len(c),'; usable parallax',((t.kind=='row')&(t.skip==0)).sum(),'; controls',(t.kind=='control').sum())
    t=t[t.skip==0]; t['crowd']=t.crowd.fillna(0)
    T=t[(t.parallax>2)&(t.crowd<=3)]; Q=p[(p.parallax>2)&(p.crowd<=3)]
    print('within 500 pc, uncrowded: rows',(T.kind=='row').sum())
    print('\nby separation, all periods (share with a companion; rows / matched field stars)')
    for lo,hi in [(0,300),(300,1000),(1000,3000),(3000,1e4),(1e4,3e4),(3e4,1e5)]:
        k,n,f,e=rate(T,Q,(Q.s_au>=lo)&(Q.s_au<hi)); print(f'{lo:7.0f}-{hi:7.0f} au  {k:4d}/{n} = {100*k/n:5.2f}% +- {100*np.sqrt(k*(1-k/n))/n:4.2f}   field {100*f:5.2f} +- {100*e:4.2f}   ratio {k/n/f:4.2f}')
    for lo,hi in [(1000,1e4),(1000,3e4)]:
        print(f'\n{lo}-{hi:.0f} au by period')
        for a,b in [(0,1),(1,2),(2,3),(3,5),(5,8),(8,12),(12,20),(20,50),(50,5000)]:
            x=T[(T.P>=a)&(T.P<b)]; k,n,f,e=rate(x,Q[Q.row.isin(x.row)],(Q[Q.row.isin(x.row)].s_au>=lo)&(Q[Q.row.isin(x.row)].s_au<hi)); print(f'{a:5g}-{b:5g} d  {k:4d}/{n:4d} = {100*k/max(n,1):5.2f}% +- {100*np.sqrt(max(k,1)*(1-k/n))/n:4.2f}   field {100*f:5.2f} +- {100*e:4.2f}   ratio {k/n/f:4.2f} +- {np.sqrt(max(k,1))/n/f:4.2f}')
