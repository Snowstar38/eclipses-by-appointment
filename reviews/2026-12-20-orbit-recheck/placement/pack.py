"""Pack the selected stacks and identity checks for an offline, independent replay."""
from acquire import info,load
from shared import *
import math,sys

def pack(partial=False):
    dr3={r['source_id']:r for r in rows('gaia.csv')}
    dr4=json.loads((prev/'short-targets.json').read_text(encoding='utf-8-sig'))
    matches={(r['source_id'],r['dr3_source_id']):r for r in rows('crossmatch.csv')}
    imgs=[]
    targets=[]
    for r in get_targets():
        t=r['tic']
        z=load(t)
        rec,digest=info(t)
        if not z or z['clock']!=digest:
            if partial:continue
            raise ValueError(f"Run acquire.py first for TIC {t}")
        assert rec.get('depth_ppt')==z['depth_ppt']
        a=dr3[r['dr4_id']]
        b=dr4[t]['gaia']
        sid=a['source_id']
        assert sid==b['source_id']==r['tic_gaia']
        m=matches[(sid,sid)]
        dx=3.6e6*(float(b['ra'])-float(a['ra']))*math.cos(math.radians(float(a['dec'])))
        dy=3.6e6*(float(b['dec'])-float(a['dec']))
        offset=math.hypot(dx-1.5*float(a['pmra'] or 0),dy-1.5*float(a['pmdec'] or 0))
        dg=float(b['phot_g_mean_mag'])-float(a['phot_g_mean_mag'])
        targets.append(dict(tic=t,ra_deg=r['ra_deg'],dec_deg=r['dec_deg'],gaia_dr3=sid,gaia_dr4=r['dr4_id'],
           ra_dr4=b['ra'],dec_dr4=b['dec'],g_dr4=b['phot_g_mean_mag'],propagated_offset_mas=round(offset,3),
           delta_g=round(dg,5),probable_match=m['probable_match'],depth_ppt=z['depth_ppt'],trial_depth_ppt=float(r['depth_ppm'])/1000))
        imgs.append(z)
    write('targets.csv',targets)
    with gzip.GzipFile('images.jsonl.gz','wb',mtime=0) as f:
        for z in imgs:f.write((json.dumps(z,allow_nan=False,separators=(',',':'))+'\n').encode())
    print("targets",len(targets),"sectors",sum(len(x['sectors']) for x in imgs))
    print("Identity checks",[(r['tic'],r['probable_match'],r['propagated_offset_mas'],r['delta_g']) for r in targets if r['probable_match']=='false' or abs(r['delta_g'])>.1 or r['propagated_offset_mas']>50])
    print("missing images",[(x['tic'],s) for x in imgs for s in x['sectors'] if "error" in s])

if __name__=='__main__':pack('--partial' in sys.argv)
