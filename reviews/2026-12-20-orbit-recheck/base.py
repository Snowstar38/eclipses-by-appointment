import csv, json, sys, time, os
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).resolve().parent
repo=here.parents[1]
cache=here/'cache'
kit=cache
def read(p):
 with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def savecsv(p,rows):
 with open(p,'w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
  w.writeheader();w.writerows(rows)
stars={r['tic']:r for r in read(here/'queue.csv')}
