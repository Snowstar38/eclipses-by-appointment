"""Light of the triply eclipsing giants from TESS's full-frame cubes, every sector.   python3 light.py [STAR ...]   -> ~/.cache/duet-weigh3/ (network, 1-2 min)"""
import os,sys,numpy as np
from concurrent.futures import ThreadPoolExecutor
R=os.environ.get('DF',os.path.dirname(os.path.abspath(__file__))+'/../../../')
sys.path[:0]=[R+'triples/tipping',R+'ffi-pixels',R+'novelty']
import cut,ffi_wcs as FW
O=os.path.expanduser('~/.cache/duet-weigh3/');os.makedirs(O,exist_ok=True);cut.O=O
import json;STAR={k:(v['ra'],v['dec']) for k,v in json.load(open(os.path.dirname(os.path.abspath(__file__))+'/stars.json')).items() if not sys.argv[1:] or k in sys.argv[1:]}
if __name__=='__main__':
    J=[(k,*STAR[k],s) for k in STAR for s in range(1,112)]
    with ThreadPoolExecutor(32) as p:
        for a,r in zip(J,p.map(cut.fetch1,J)):
            if r[1]: print(a[0],r,flush=True)
