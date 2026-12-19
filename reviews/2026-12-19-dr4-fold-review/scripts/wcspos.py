import sys, json, math
sys.path.insert(0,'/home/user/repo/reviews/duet-findings/ffi-pixels'); sys.path.insert(0,'/home/user/repo/reviews/duet-findings/novelty')
import numpy as np
import ffi_wcs as FW
W=json.load(open('/home/user/data/wcs.json'))
TG=json.load(open('/home/user/kit/short-targets.json'))
def predict(tic, sector, cam, ccd):
    w=W.get(f'{sector}-{cam}-{ccd}')
    if not w or 'error' in w or 'CRVAL1' not in w: return None
    t=TG[tic]; g=t['gaia']; ra,dec=float(g['ra']),float(g['dec'])
    try:
        dt=(w['TSTART']+2457000-2457936.875)/365.25
        pmra=float(t.get('pmRA') or 0); pmde=float(t.get('pmDEC') or 0)
        dec2=dec+pmde*dt/3.6e6; ra2=ra+pmra*dt/3.6e6/max(math.cos(math.radians(dec)),1e-6)
    except Exception: ra2,dec2=ra,dec
    p=FW.sky2pix(w,ra2,dec2)
    return None if p is None else (float(p[0]),float(p[1]))
if __name__=='__main__':
    import glob, csv
    rows={}
    for f in ('01-eye-read.csv','02-needs-eye-review.csv'):
        for r in csv.DictReader(open('/home/user/kit/'+f,encoding='utf-8-sig')): rows.setdefault(r['tic'],r)
    dx=[];dy=[];dq=[]
    for p in glob.glob('/home/user/data/pix/*.json'):
        r=json.load(open(p)); t=r['tic']
        if 'error' in r or t not in rows: continue
        c=float(rows[t]['contratio'] or 'nan')
        for s in r['sectors']:
            if s.get('direct_fit') and c<0.03:
                pr=predict(t,s['sector'],s['cam'],s['ccd'])
                if pr is None: continue
                dx.append(s['col0']+s['direct_fit'][0]-pr[0]); dy.append(s['row0']+s['direct_fit'][1]-pr[1]); dq.append(s['sector'])
    dx=np.array(dx);dy=np.array(dy);dq=np.array(dq)
    print(len(dx),'isolated-star sectors; dx median',np.round(np.median(dx),3),'mad',np.round(1.4826*np.median(np.abs(dx-np.median(dx))),3),'dy median',np.round(np.median(dy),3),'mad',np.round(1.4826*np.median(np.abs(dy-np.median(dy))),3))
    r=np.hypot(dx-np.median(dx),dy-np.median(dy)); print('radial pct (px)',np.round(np.percentile(r,[50,68,90,95,99]),3))
    for lo,hi in ((1,26),(27,55),(56,110)):
        m=(dq>=lo)&(dq<=hi); print(lo,hi,m.sum(),np.round(np.median(dx[m]),3),np.round(np.median(dy[m]),3), np.round(np.percentile(np.hypot(dx[m]-np.median(dx[m]),dy[m]-np.median(dy[m])),[50,90]),3))
