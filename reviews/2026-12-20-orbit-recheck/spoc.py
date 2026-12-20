"""Extract TESS-SPOC photometry for the changing-depth check."""
from dv import *
tic='198181362'
out=cache/'spoc'
out.mkdir(exist_ok=True)
def products():
 obs=mast('Filtered',dict(columns='obsid,obs_collection,provenance_name,target_name,sequence_number,dataproduct_type,obs_id',filters=[dict(paramName='target_name',values=[tic]),dict(paramName='obs_collection',values=['TESS','HLSP'])]))
 names=[str(r['obsid']) for r in obs if r['provenance_name'] in ('SPOC','TESS-SPOC')]
 planes={x['planetid']:x['observationtid'] for x in tap('SELECT planetid,observationtid FROM dbo.caomplane WHERE observationtid IN ('+','.join(names)+')')}
 assert set(names)==set(planes.values())
 prods=tap('SELECT planetid,datauri FROM dbo.caomartifact WHERE planetid IN ('+','.join(planes)+')')
 return sorted(set(r['datauri'] for r in prods if r['datauri'].endswith(('_lc.fits','-s_lc.fits'))))
def fetch(u):
 f=out/u.split('/')[-1]
 if f.exists():return
 urls=['https://mast.stsci.edu/api/v0.1/Download/file?uri='+u]
 if u.startswith('mast:HLSP/'):urls.insert(0,'https://stpubdata.s3.amazonaws.com/mast/hlsp/'+u[10:])
 for url in urls:
    try:
        r=requests.get(url,timeout=45)
        if r.content.startswith(b'SIMPLE'):
            f.write_bytes(r.content)
            return
    except requests.RequestException:continue
 print('failed',u)
if __name__=='__main__':
 file=out/'products.json'
 if not file.exists():file.write_text(json.dumps(products()))
 uris=json.loads(file.read_text())
 print(len(uris),uris[:1],uris[-1:],flush=True)
 with ThreadPoolExecutor(4) as pool:list(pool.map(fetch,uris))
