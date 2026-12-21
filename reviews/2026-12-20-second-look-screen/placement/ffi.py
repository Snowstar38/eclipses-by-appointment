"""Supply FFI-only event clocks to the same difference-image pipeline."""
from retrieve import *
from astropy.io import fits
import pixels

FFI=Path(os.environ.get("FFI_DIR",cache.parent/"main-b"))
def extra(t,s,rec,r):
    src=FFI/'series'/f'{t}_{s}.npz'
    with np.load(src) as h:
        xt=h['t']; quality=(~h['ok']).astype('i4')
    f=cache/'ffi'/t/f's{s:04d}.fits'
    f.parent.mkdir(exist_ok=True,parents=True)
    table=fits.BinTableHDU.from_columns([fits.Column(name='TIME',format='D',array=xt),
           fits.Column(name='QUALITY',format='J',array=quality)])
    table.writeto(f,overwrite=True)
    x,y=float(r['x']),float(r['y'])
    cam,ccd=int(r['cam']),int(r['ccd'])
    m=dict(x=x+.5,y=y+.5,cam=cam,ccd=ccd,ra=float(targets[t]["ra_deg"]),dec=float(targets[t]["dec_deg"]))
    n=np.rint((xt[quality==0]-rec['T0'])/rec['P']).astype(int)
    cycles=sorted(set(int(j) for j in n))
    rr=dict(rec,meta={str(s):m},events=[dict(sector=s,n=n,good=True) for n in cycles])
    pix=f"{t}_{s}_{cam}_{ccd}_{round(y)-5}_{round(x)-5}.npy"
    shutil.copyfile(FFI/'cubes'/pix,DATA/pix)
    pixels.QLP=cache/'ffi'
    pixels.correct=lambda _t,_s,a,*args:a
    E.read_table=raw_read
    z=do_sector(t,rr,s)
    z.update(time_source='cube',clock_corrected=True)
    return z

if __name__=='__main__':
    more=read(FFI/'later.csv')
    for t in ['1340608','12036590','196556831','191851104','300394159','348804216','48477974']:
        if t=='1340608':
            o=dict(tic=t,clocks=dict(primary=dict(P=7.830185323958591,T0=3710.731381422189,T14_h=2.630937294756947,fin=.6334844,depth_ppt=4.795345735121036)),stacks={'primary':packed(img/'images.jsonl.gz')[t]['sectors']})
        elif t in ('191851104','300394159','348804216','48477974'):
            clocks={k:survey[t][k] for k in ('P','T0','T14_h','fin','depth_ppt')}
            o=dict(tic=t,clocks=dict(primary=clocks),stacks={'primary':packed(img/'images.jsonl.gz')[t]['sectors']})
        else:
            o=json.loads((cache/(t+'.json')).read_bytes())
        st=o['stacks']['primary']
        for r in more:
            s=int(r['sector'])
            if r['tic']!=t or (t!='1340608' and r['qlp']=='1'):continue
            if not (FFI/'series'/f'{t}_{s}.npz').exists():continue
            if s in [k['sector'] for k in st]:continue
            z=extra(t,s,o['clocks']['primary'],r)
            st.append(z)
            print(t,s,z.get('ap_depth_ppt'),z.get('diff_peak_snr'),z.get('offset_arcsec'))
        (cache/(t+'.json')).write_text(json.dumps(o,allow_nan=False))
