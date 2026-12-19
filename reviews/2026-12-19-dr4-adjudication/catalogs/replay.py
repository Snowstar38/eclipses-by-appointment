"""Replay the catalogue decisions from the reduced tables using Python 3."""
import csv
from collections import defaultdict, Counter
from pathlib import Path

def read(name):
    with Path(name).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))

def sources(name):
    groups=defaultdict(list)
    for row in read(name):
        groups[row["tic"]].append(row)
    return groups

def decide():
    matches=sources("matches.csv")
    vsx=sources("variables.csv")
    survey=sources("survey.csv")
    for row in read("coverage.csv"):
        t=row["tic"]
        known, candidate, gaps, variables, other=[], [], [], [], []
        k2=False
        assert row["veb_dr3"]==row["veb_dr4"]=="0"
        for m in matches[t]:
            if m["table"]=="Kostov25-T2":
                k2=k2 or m["same_id"]=="1"
                continue
            txt=f"{m['table']} {m['details']} {m['sep_as']} arcsec"
            if m["table"]=="Kounkel21" and "fVar=d" in txt:
                known.append(txt)
            elif m["table"]=="IJspeert24":
                assert m["same_id"]=="0" and float(m["sep_as"])>20
                other.append(txt+f" neighbor TIC {m['catalogue_tic']}")
            else:
                assert m["table"]=="Kounkel21" or (m["table"]=="ASAS-SN" and "Type=ROT" in txt)
                other.append(txt)
        if k2:
            candidate.append("Kostov et al. (2025) table 2")
        if row["gaia_transit_days"]:
            candidate.append(f"Gaia DR4 planetary transit P={row['gaia_transit_days']} d")
        if row["class_dr3"]:
            other.append("Gaia DR3 "+row["class_dr3"])
        if not row["simbad"]:
            gaps.append("SIMBAD")
        if row["vsx_api"]!="1":
            gaps.append("VSX direct API (VizieR 2026-10-18 checked)")
        for v in vsx[t]:
            txt=f"VSX {v['oid']} {v['name']} {v['type']} {v['sep_as']} arcsec"
            if v["period"]:
                txt+=f" P={v['period']} d"
            variables.append(txt)
            if v["type"] in ("E","EA","EB","EW") and v["period"] and row["period_days"]:
                ratio=float(v["period"])/float(row["period_days"])
                if min(abs(ratio/k-1) for k in (0.5,1,2))<0.002 and v["phase"] and abs(float(v["phase"]))<0.02:
                    known.append(txt+" (matching signal in offset entry)")
        for v in survey[t]:
            txt=f"{v['source']} {v['id']} {v['type']} {v['sep_as']} arcsec"
            if v["period"]:
                txt+=f" P={v['period']} d"
            if float(v["sep_as"])<5 and v["type"] in ("DBH","DBF","CBH","CBF","EA","EB","EW"):
                known.append(txt)
            else:
                other.append(txt)
        yield dict(tic=t,gaia_dr3=row["gaia_dr3"],known_eb=" | ".join(known),candidate=" | ".join(candidate),
                   gaps=" | ".join(gaps),kostov_table2=int(k2),gaia_transit_days=row["gaia_transit_days"],
                   vsx=" | ".join(variables),simbad=row["simbad"],other=" | ".join(other))

if __name__=="__main__":
    rows=list(decide())
    assert len(rows)==len({r["tic"] for r in rows})==920
    with open("screen.csv","w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), Counter(r["gaps"] for r in rows))
    for r in rows:
        if r["known_eb"]:
            print(r["tic"],r["known_eb"])
