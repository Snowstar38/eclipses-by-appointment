from base import *
cache.mkdir(exist_ok=True)
import requests
def mast(s,params):
 for i in range(4):
  try:
   r=requests.post('https://mast.stsci.edu/api/v0/invoke',data={'request':json.dumps(dict(service='Mast.Caom.'+s,params=params,format='json',pagesize=50000))},timeout=65).json()
   assert r.get('status')=='COMPLETE' and len(r['data'])<50000 and r.get('paging',{}).get('pagesFiltered',1)<=1,str(r)[:180]
   return r['data']
  except Exception as e:print(s,str(e)[:200],flush=True);time.sleep(2+i)
 raise ValueError(s)
def tap(q):
 response=requests.get('https://mast.stsci.edu/vo-tap/api/v0.1/caom/sync',params={'REQUEST':'doQuery','LANG':'ADQL','FORMAT':'csv','QUERY':q,'MAXREC':50000},timeout=35)
 response.raise_for_status()
 return list(csv.DictReader(response.text.splitlines()))
def check(ts):
 out=cache/('dv'+ts[0]+'.json')
 if out.exists():return json.loads(out.read_text())
 obs=mast('Filtered',dict(columns='obsid,obs_collection,provenance_name,target_name,sequence_number,dataproduct_type,obs_id',filters=[dict(paramName='target_name',values=ts),dict(paramName='obs_collection',values=['TESS','HLSP'])]))
 ids={str(r['obsid']):r['target_name'] for r in obs if r['provenance_name'] in ('SPOC','TESS-SPOC')}
 assert set(ids.values())<=set(ts)
 found=defaultdict(set)
 for j in range(0,len(ids),90):
  names=list(ids)[j:j+90]
  planes={x['planetid']:x['observationtid'] for x in tap('SELECT planetid,observationtid FROM dbo.caomplane WHERE observationtid IN ('+','.join(names)+')')}
  assert set(names)==set(planes.values())
  prods=tap('SELECT planetid,datauri FROM dbo.caomartifact WHERE planetid IN ('+','.join(planes)+')')
  assert len(prods)<50000 and set(names)==set(planes[x['planetid']] for x in prods),(ts,len(prods))
  for x in prods:
   if '_dvt.fits' in x['datauri']:
    t=ids[planes[x['planetid']]]
    assert t.zfill(16) in x['datauri'],x
    found[t].add(x['datauri'])
 data={t:[list(ids.values()).count(t),sorted(found[t])] for t in ts}
 print(ts[0],len(ids),len([a for a,b in data.values() if b]),flush=True)
 out.write_text(json.dumps(data))
 return data
if __name__=='__main__':
 ts=list(stars)
 def run(group):
  try:return check(group)
  except Exception as e:print(group[0],repr(e),flush=True);return {}
 with ThreadPoolExecutor(3) as ex:results={t:v for r in ex.map(run,[ts[i:i+12 if i==288 else i+16] for i in list(range(0,300,16))+list(range(300,len(ts),16))]) for t,v in r.items()}
 assert set(results)==set(ts)
 exo=defaultdict(list)
 for typ in ('TOI','CTOI'):
  for r in read(kit/('exofop-'+typ.lower()+'.csv')):
   if r['TIC ID'] in stars:exo[r['TIC ID']].append(typ+' '+r[typ]+' '+r['TFOPWG Disposition']+' '+r['Period (days)']+' d')
 savecsv(here/'tess.csv',[dict(tic=t,observations=n,dvt_count=len(v),first_dvt=v[0] if v else '',exofop=' | '.join(exo[t])) for t,(n,v) in results.items()])
