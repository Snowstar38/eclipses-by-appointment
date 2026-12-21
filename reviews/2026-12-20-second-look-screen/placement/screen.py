"""Placement adjudication, using the staged measurements except for the replacement fields."""
from base import *
import numpy as np
from collections import Counter,defaultdict
from statistics import median

def bytic(records):
    d=defaultdict(list)
    for r in records:d[r['tic']].append(r)
    return d

src=packed(img/'images.jsonl.gz')
new=packed(here/'remeasured.jsonl.gz')
oldfields=bytic(read(img/'field-members.csv'))
newfields=bytic(read(here/'new-neighbours.csv'))
def merged(basefile,newfile):
    return bytic([r for r in read(img/basefile) if r['tic'] not in new]+
                 [r for r in read(here/newfile) if r['kind']=='primary'])
fits=merged('sectors.csv','new-sectors.csv')
rivals=merged('rivals.csv','new-rivals.csv')
secondfits=bytic([r for r in read(here/'new-sectors.csv') if r['kind']=='secondary'])
def matched(x):
    return float(x['signal_noise'])>=5 and float(x['cosine_target'])>=.75 and float(x['target_reg_offset'])<=min(8,max(5.25,3*float(x['formal_error'])))
def displaced(x):
    return float(x['signal_noise'])>=8 and float(x['target_reg_offset'])>max(10.5,3*float(x['formal_error']))
def clipped(s):
    if not s.get('diff'):return False
    blank=(np.array(s['direct'])==0)&(np.array(s['diff'])==0)
    return bool(blank.all(axis=0).any() or blank.all(axis=1).any())
def overview(t):
    images=new[t]['stacks']['primary'] if t in new else src[t]['sectors']
    stamps={str(x['sector']):x for x in images}
    cut=[k for k,s in stamps.items() if clipped(s)]
    usable=[x for x in fits[t] if x['sector'] not in cut]
    good=[x for x in usable if matched(x)]
    off=[x for x in usable if displaced(x)]
    sectors={x['sector'] for x in good}
    shares=defaultdict(list)
    for r in rivals[t]:
        if r['sector'] in sectors:
            shares[r['source_id']].append(float(r['target_share']))
    target,*neigh=(newfields[t] if t in new else oldfields[t])
    test=[y for y in neigh if y['test']=='True']
    assert target['source_id']==targets[t]['gaia_dr3'] and (not good or len(shares)==len(test))
    cap=[y for y in neigh if y['capable']=='True']
    worst=min((median(v) for v in shares.values()),default=None)
    med=round(median(float(x['target_reg_offset']) for x in good),2) if good else ""
    closest=test[0] if test else None
    near=round(float(closest['dist_arcsec']),2) if closest else None
    return stamps,cut,usable,good,off,target,cap,test,worst,med,closest,near

if __name__=="__main__":
    for t,q in verdict.items():
        if q["verdict"] not in ("confirmed","probable","hold"):continue
        stamps,cut,usable,good,off,target,cap,test,worst,med,closest,near=overview(t)
        if cut or off or not good or (q["verdict"]=="confirmed" and (len(good)<2 or (worst is not None and worst<.7) or (near is not None and near<4))):
            print(t,q["verdict"],"n",len(good),"clip",cut,"close",near,"share",round(worst or 0,2),"offset",med,"off",[(s['sector'],s['target_reg_offset'],s['signal_noise'],s['max_cosine_rival'])for s in off])
