"""Read the two earlier reviews relative to this one, or set REVIEWS."""
from pathlib import Path
import os,sys,csv,json,gzip
here=Path(__file__).resolve().parent
root=Path(os.environ.get("REVIEWS",here.parents[1]))
stage=root/"2026-12-20-next-400"
second=root/"2026-12-20-next-400-second-look"
first=root/"2026-12-20-orbit-recheck"
img=stage/"placement"
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(p,rows):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def packed(p):
    with gzip.open(p,'rt',encoding='utf8') as f:return {str(z["tic"]):z for z in map(json.loads,f)}
verdict={r["tic"]:r for r in read(second/"verdicts.csv")}
targets={r["tic"]:r for r in read(img/"targets.csv")}
assert len(targets)==len(verdict)==400 and set(targets)==set(verdict)
