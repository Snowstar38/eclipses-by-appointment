"""Add to each pixel-check sector record the star's catalogue position on the detector (cube WCS at mid-sector,
Gaia DR4 coordinates moved to the sector's date with the TIC proper motion) and the offsets of the missing-light
centroid and of the star's own image from it.  python3 -I pixwcs.py [pixdir]"""
import sys, json, glob, math
sys.path.insert(0, '/home/user/work')
import wcspos

def augment(r, predict=wcspos.predict):
    n = 0
    for s in r.get('sectors', []):
        if 'cam' not in s: continue
        pr = predict(r['tic'], s['sector'], s['cam'], s['ccd'])
        if pr is None: continue
        s["wcs_xy"] = [pr[0] - s["col0"], pr[1] - s["row0"]]
        for key, out in (('diff_fit', 'offset_wcs_arcsec'), ('direct_fit', 'direct_wcs_arcsec')):
            f = s.get(key)
            if f: s[out] = 21.0 * math.hypot(s['col0'] + f[0] - pr[0], s['row0'] + f[1] - pr[1]); n += 1
    return n

if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else '/home/user/data/pix'
    for p in glob.glob(d + '/*.json'):
        r = json.load(open(p))
        if augment(r): json.dump(r, open(p, 'w'))
