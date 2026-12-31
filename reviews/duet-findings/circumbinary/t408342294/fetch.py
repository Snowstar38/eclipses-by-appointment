"""Cutouts (15x15 pixels, every exposure) of TIC 408342294 from TESS's full-frame cubes into ~/.cache/duet-tipping.   python3 fetch.py"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../../triples/tipping',H+'../../ffi-pixels',H+'../../novelty']
import cut as lk
from concurrent.futures import ThreadPoolExecutor
if __name__=='__main__':
    with ThreadPoolExecutor(7) as p:
        for r in p.map(lambda s:lk.fetch1((408342294,68.8977,32.57979,s)),(19,43,44,59,70,71,86)): print(r)
