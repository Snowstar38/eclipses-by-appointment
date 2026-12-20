from base import *
cache.mkdir(exist_ok=True)
import requests,re
def tce(item):
 t,uris=item
 p=cache/(t+'.tce')
 if p.exists():return json.loads(p.read_text())
 for u in uris:
  a='https://stpubdata.s3.amazonaws.com/mast/hlsp/'+u[10:] if u.startswith('mast:HLSP/') else ''
  for url in (a,'https://mast.stsci.edu/api/v0.1/Download/file?uri='+u):
   if not url:continue
   try:
    raw=requests.get(url,headers={'Range':'bytes=0-43199'},timeout=15).content
    assert raw[:6]==b'SIMPLE'
    period=float(re.search(rb'TPERIOD\s*=\s*([\d.E+-]+)',raw)[1])
    result=dict(tic=t,uri=u,first_tce_days=period)
    print(t,period,flush=True)
    p.write_text(json.dumps(result))
    return result
   except Exception as e:pass
 return dict(tic=t,uri=uris[0],first_tce_days='')
if __name__=='__main__':
 uris={k:v for file in cache.glob('dv*.json') for k,(n,v) in json.loads(file.read_text()).items() if v}
 with ThreadPoolExecutor(5) as ex:savecsv(here/'tces.csv',list(ex.map(tce,sorted(uris.items()))))
