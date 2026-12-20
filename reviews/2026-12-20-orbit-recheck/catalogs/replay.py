"""Rebuild screen.csv offline from reduced catalogue tables. Python 3.9 or later."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import re

HERE = Path(__file__).resolve().parent

def read(name):
    with (HERE/name).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))

def sources(name):
    groups = defaultdict(list)
    for row in read(name):
        groups[row["tic"]].append(row)
    return groups

def agree(p, ref, factors=(0.5, 1, 2), tolerance=.002):
    return p and any(abs(float(p)/float(ref)/f - 1) < tolerance for f in factors)

def classify():
    frozen = sources("matches.csv")
    variables = sources("variables.csv")
    surveys = sources("survey.csv")
    papers = sources("papers.csv")
    obaf = sources("obaf.csv")
    coverage = read("coverage.csv")
    tics = set(r["tic"] for r in coverage)
    assert len(tics) == len(coverage) == 540
    assert all(set(s) <= tics for s in (frozen, variables, surveys, papers, obaf))
    for row in coverage:
        t = row["tic"]
        known, candidate, gaps, vsx, other = [], [], [], [], []
        k2 = False
        assert row["veb_dr3"] == row["veb_dr4"] == "0"
        assert row["gaia_dr3"] == row["gaia_dr4"]
        assert float(row["dr3_at_2000_sep_as"]) < .3
        for m in frozen[t]:
            name, details = m["table"], m["details"]
            same = m["same_id"] == "1"
            near = float(m["sep_as"]) < 5
            label = ("TIC " + m["catalogue_tic"]) if m["catalogue_tic"] else ""
            txt = " ".join(s for s in (name, label, details, m["sep_as"], "arcsec") if s)
            if name == "Kostov25-T2":
                k2 |= same
            elif name == "Kounkel21":
                (known if near and "fVar=d" in details else other).append(txt)
            elif name == "Chopard-unconfirmed":
                candidate.append(txt)
            elif name in ("IJspeert21", "Prsa22", "MAST-EB"):
                period = re.search(r"(?:eclPer|Per|period)=(\S+)", details)
                if same or (period and agree(period[1],row["period_days"])):
                    known.append(txt + ("" if same else " (matching signal, offset position)"))
                else:
                    other.append(txt)
            elif name == "IJspeert24":
                assert any(x["record_tic"] == m["catalogue_tic"] for x in obaf[t])
            elif name in ("Chopard-Vilhem-v12", "Chopard-Vilhem-v2"):
                assert same
                known.append(txt)
            elif name == "Schanche19":
                assert near and "Flag=EB" in details
                known.append(txt)
            elif name == "ASAS-SN":
                assert same and re.search(r"Type=E[ABW] ",details)
                known.append(txt)
            else:
                raise ValueError(m)
        if k2:
            candidate.append("Kostov et al. (2025) table 2")
        signals = {}
        for x in obaf[t]:
            if not x["period_days"] or not x["epoch_btjd"]:
                continue
            period = float(row["period_days"])
            phase = (float(x["epoch_btjd"]) - float(row["epoch_btjd"])) / period
            phase = abs((phase + .5) % 1 - .5)
            ratio = float(x["period_days"]) / period
            factor = min((.5, 1, 2), key=lambda f: abs(ratio/f - 1))
            if factor == .5:
                phase = min(phase, abs(.5-phase))
            if abs(ratio/factor - 1) < .005 and phase < .02:
                sig = x["record_tic"]
                if sig not in signals or phase < signals[sig][0]:
                    signals[sig] = phase, x
        for sig,(phase,x) in signals.items():
            label = "same Gaia source" if x["record_gaia"] == row["gaia_dr3"] else "matching signal, offset position"
            known.append(f"IJspeert24 TIC {sig} {x['series']} P={float(x['period_days']):.7f} d, "
                         f"{x['sep_as']} arcsec, phase difference {phase:.5f} ({label})")
        assert all(not x["record_gaia"] or x["record_gaia"] != row["gaia_dr3"] or x["record_tic"] in signals for x in obaf[t])
        if row["gaia_transit_days"]:
            candidate.append(f"Gaia DR4 planetary transit P={row['gaia_transit_days']} d")
        for x in papers[t]:
            if x["source"] == "Earlier register":
                other.append("Earlier register " + x["row"] + " " + x["classification"])
            elif x["source"] == "Tarrants & Mendes 2023":
                assert x["identifier"] == row["gaia_dr3"]
                label = x["source"] + " " + x["id"]
                if x["classification"] == "EB":
                    known.append(label + " EB")
                elif x["classification"] == "Blend":
                    known.append(label + " proposed EB blend")
                else:
                    assert x["classification"] == "?"
                    candidate.append(label + " unresolved")
            elif x["source"] == "Callahan et al. 2025":
                assert x["identifier"] == t and x["classification"] == "Eclipses=True"
                known.append(x["source"] + " heartbeat star with eclipse flag P=" + x["period_days"] + " d")
            else:
                raise ValueError(x)
        if not row["simbad"]:
            gaps.append("SIMBAD")
        if row["vsx_api"] != "1":
            gaps.append("VSX direct API (VizieR 2026-10-18 checked)")
        assert row["vsx_vizier_as"] == "150"
        assert row["atlas"] == row["ztf_kepler"] == "1"
        for x in variables[t]:
            txt = f"VSX {x['oid']} {x['name']} {x['type']} {x['sep_as']} arcsec"
            if x["period"]:
                txt += f" P={x['period']} d"
            vsx.append(txt)
            if x["type"].startswith("E"):
                if float(x["sep_as"]) < 5:
                    known.append(txt)
                elif (x["phase"] and abs(float(x["phase"])) < .02 and
                      agree(x["period"], row["period_days"], (0.5, 1, 2, 6), .0001)):
                    known.append(txt + " (offset signal, cycle alias)")
                elif agree(x["period"], row["period_days"], (.25, .5, 1, 2, 4), .0001):
                    other.append(txt + " (possible contaminant, phase unavailable)")
        for x in surveys[t]:
            txt = f"{x['source']} {x['id']} {x['type']} {x['sep_as']} arcsec"
            if x["period"]:
                txt += f" P={x['period']} d"
            if float(x["sep_as"]) < 5 and x["type"] in ("DBH","DBF","CBH","CBF","EA","EB","EW"):
                known.append(txt)
            else:
                other.append(txt)
        if any(x["classification"].startswith("Known") for x in papers[t]):
            assert known, "earlier recovery needs a credited source"
        yield dict(tic=t, gaia_dr3=row["gaia_dr3"], known_eb=" | ".join(known), candidate=" | ".join(candidate),
                   gaps=" | ".join(gaps), kostov_table2=int(k2), gaia_transit_days=row["gaia_transit_days"],
                   vsx=" | ".join(vsx), simbad=row["simbad"], other=" | ".join(other))

if __name__ == "__main__":
    rows = list(classify())
    with (HERE/"screen.csv").open("w", encoding="utf8", newline="") as f:
        w=csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(Counter("earlier identification" if r["known_eb"] else "candidate" if r["candidate"] else "no flag" for r in rows))
    print(Counter(r["gaps"] for r in rows))
