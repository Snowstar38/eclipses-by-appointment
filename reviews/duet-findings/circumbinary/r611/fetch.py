"""Cutouts of R611 from TESS's full-frame cubes, sectors 7 to 111, into ~/.cache/duet-tipping.   python3 fetch.py"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../../triples/tipping',H+'../../ffi-pixels',H+'../../novelty']
import cut as lk
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(4) as p:
    for r in p.map(lambda s:lk.fetch1((176048490,121.39147,-20.041116,s)),(7,34,61,88,109,110,111)): print(r)
