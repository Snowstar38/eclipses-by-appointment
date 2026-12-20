"""Validated S3 range retrieval with per-worker keepalive."""
import requests,threading,time

local=threading.local()
def get(url,a,b):
    assert 0<=a<b and b-a<24_000_000
    if not hasattr(local,'session'):
        local.session=requests.Session()
    for i in range(4):
        try:
            with local.session.get(url,headers={"Range":f"bytes={a}-{b-1}"},stream=True,timeout=(8,35)) as r:
                r.raise_for_status()
                if r.status_code!=206 or not r.headers.get("Content-Range","").startswith(f"bytes {a}-{b-1}/"):
                    raise ValueError("Unexpected returned range")
                d=r.content
                if len(d)!=b-a:
                    raise ValueError("Truncated response")
                return d
        except requests.HTTPError as e:
            if e.response.status_code in (403,404) or i==3:raise
        except requests.RequestException:
            if i==3:raise
        time.sleep(1+i)
