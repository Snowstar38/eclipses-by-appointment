"""Paths shared by the field, image and adjudication scripts."""
from pathlib import Path
import csv,gzip,json,os

here=Path(__file__).resolve().parent
prev=here.parent
cache=Path(os.environ.get("PIX_CACHE",here/"cache"))
qlp=Path(os.environ.get("QLP",cache.parent/"timing"/"qlp"))
def rows(p):
    with open(p,encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def write(p,rows):
    with open(p,'w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def imgset():
    with gzip.open("images.jsonl.gz","rt",encoding="utf8") as h:
        return {r["tic"]:r for r in map(json.loads,h)}

def get_targets():
    return rows(prev/"queue.csv")
