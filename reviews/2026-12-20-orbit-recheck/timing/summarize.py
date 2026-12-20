"""Select a measurement, set the photometric ceiling and save portable evidence."""
import csv, json, math, sys, time
from collections import Counter
import numpy as np
from fit import HERE, KIT, CACHE

def hb(r):
    """Brightening beside the dip as a fraction of the central depth."""
    v = np.array(r['fold_prim'],float)
    x = (np.arange(60)+.5)/10-3
    if not all(np.isfinite(v[m]).any() for m in (abs(x)>2.2, abs(x)<.5, (x>.65)&(x<1.7), (x<-.65)&(x>-1.7))):return None
    base=np.nanmedian(v[abs(x)>2.2])
    dep=base-np.nanmin(v[abs(x)<.5])
    if not np.isfinite(dep) or dep<=0:return None
    return max(float(np.nanmean(v[(z*x>.65)&(z*x<1.7)])-base)/dep for z in (-1,1))

def check(r,bright):
    if r['status']!='ok':return 'hold',r['status'].replace('_',' ')
    reject=[]; caution=[]
    p=r['P']; d=r['depth_ppt']; h=r['T14_h']; n=r['good_events']
    s=r['depth_snr']; oe=r['odd_even']['sigma']; durfrac=h/24/p
    if n<3:reject.append('under three timed primaries')
    if n<4:caution.append('only three timed primaries')
    if len(r['sectors_with_eclipse'])<2:caution.append('timed in one sector')
    if bright is None or (bright>.30 and d<80):reject.append('brightening or unstable baseline beside the dip')
    if h>12 and d<15:reject.append('wide and shallow')
    if durfrac>.15 or durfrac<=0:reject.append('width inconsistent with detached eclipses')
    if r['timing_rms_min']>max(15.,9*h):reject.append('large timing scatter')
    if s<12 or (d<3 and s<40):reject.append('low significance')
    if s<20:caution.append('fold below 20 sigma')
    if oe is None:caution.append('one parity missing')
    elif abs(oe)>4:caution.append('odd and even depths differ')
    if n<r['covered_events']*.5:reject.append('under half of covered events timed')
    elif n<r['covered_events']*.75:caution.append('less than 75 percent of covered events timed')
    if r['event_amp_scatter']>.25:caution.append('depth changes between events')
    if d>600:reject.append('extreme aperture depth')
    if r['tic']=='14257439':caution.append('wave near 1.49 cycles per orbit biases alternating times and depths')
    if reject:return 'hold',', '.join(reject)
    if caution:return 'probable',', '.join(caution)
    return 'confirmed',''

# Exceptions after inspection of the raw and processed folds.
HOLDS={
    '260125813':'18 regularly spaced troughs per trial period',
    '429808508':'six regularly spaced troughs per trial period',
    '182828344':'four regularly spaced troughs per trial period',
    '336409961':'12 oscillations per trial period',
    '336640229':'five regularly spaced troughs per trial period',
    '334263382':'strong wave and unstable broad dip, continuous variation possible',
}
WAVES={'82677920','5969276','39577586','801697630','324597856','247137646'}

def choose(pair):
    a,b=pair['plain'],pair['wave']
    wave=math.hypot(*(b.get('harm_amp_ppt') or [0,0])[:2])
    bright=hb(a) if a['status']=='ok' else hb(b) if b['status']=='ok' else None
    pick='plain'
    if b['status']=='ok' and (a['status']!='ok' or wave>=min(3.,.25*b['depth_ppt']) or
                (check(a,bright)[0]!='confirmed' and check(b,bright)[0]=='confirmed')):
        pick='wave'
    r=pair[pick].copy()
    tier,reason=check(r,bright)
    if r['tic'] in HOLDS:
        tier,reason='hold',HOLDS[r['tic']]
    if r['tic'] in WAVES and pick=='wave' and check(r,hb(r))[0]=='confirmed':
        tier,reason='probable','strong wave obscures the plain fit, dip survives a local quadratic fit'
    if r['tic']=='249805561' and tier=='confirmed':
        tier,reason='probable','variable background with a broad second trough'
    r.update(mode=pick,wave_ppt=wave,brightening_ratio=bright,tier=tier,reason=reason)
    r['alternatives']={mode:{k:v for k,v in item.items() if k in (
        'P','T0','eP','T14_h','depth_ppt','timing_rms_min','status','good_events',
        'depth_snr','odd_even','secondary_fit','fold_prim','fold_full')} for mode,item in pair.items()}
    return r

def summarize(r):
    sec=r.get('secondary_fit') or {}
    secok=bool(sec and sec['snr']>=8 and .075<=sec['phase']<=.925 and
               .35<=sec['T14_h']/r['T14_h']<=2.5 and sec['T14_h']/24/r['P']<=.16 and
               sec['depth_ppt']<=1.15*r['depth_ppt'])
    g=r.get
    return dict(tic=g('tic'),tier=g('tier'),reason=g('reason'),period_days=g('P'),period_err_days=g('eP'),
        epoch_btjd=g('T0'),epoch_err_days=g('eT0'),depth_ppt=g('depth_ppt'),duration_h=g('T14_h'),
        primary_events=g('good_events'),sectors=len(g('sectors_with_eclipse',[])),timing_rms_min=g('timing_rms_min'),
        secondary_phase=sec['phase'] if secok else None,secondary_depth_ppt=sec['depth_ppt'] if secok else None,
        secondary_duration_h=sec['T14_h'] if secok else None,secondary_snr=sec['snr'] if secok else None,
        mode=g('mode'),wave_ppt=g('wave_ppt'),brightening_ratio=g('brightening_ratio'),fold_snr=g('depth_snr'),
        odd_even_sigma=g('odd_even',{}).get('sigma'),covered_events=g('covered_events'),baseline_d=g('baseline_d'),
        sectors_data='|'.join(map(str,g('sectors_data',[]))),fin=g('fin'),status=g('status'))

def save(name,rows):
    path=HERE/name
    tmp=path.with_suffix('.part')
    with tmp.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
    tmp.replace(path)

def main():
    stars=HERE/'stars'
    stars.mkdir(exist_ok=True)
    tics=[r['tic'] for r in csv.DictReader((KIT/'queue.csv').open(encoding='utf-8-sig'))]
    results=[];index=[]
    for t in tics:
        path=CACHE/'fit'/f'{t}.json'
        if not path.exists():continue
        pair=json.loads(path.read_text(encoding='utf8'))
        if not all(r.get('clock_corrected') for r in pair.values()):
            raise ValueError('Missing corrected fits for '+t)
        record=choose(pair)
        out=stars/path.name
        tmp=out.with_suffix('.part')
        tmp.write_text(json.dumps(record,allow_nan=False,separators=(',',':'))+'\n',encoding='utf8')
        tmp.replace(out)
        results.append(summarize(record))
        index.extend(json.loads((CACHE/'index'/path.name).read_text(encoding='utf8')))
    if results:
        save('phot.csv',results)
        save('products.csv',index)
    print(len(results),Counter(r['tier'] for r in results),Counter(r['status'] for r in results))
    print(len(index),Counter(r['source'] for r in index))

if __name__=='__main__':main()
