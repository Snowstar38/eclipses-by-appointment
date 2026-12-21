"""Offline credit screen. The two staged reviews are the immutable inputs."""
import argparse
import csv
import json
import math
import zipfile
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (HERE / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def group(records, targets):
    result = defaultdict(list)
    for row in records:
        assert row["tic"] in targets
        result[row["tic"]].append(row)
    return result


def exofop(directory, targets):
    for table in ("TOI", "CTOI"):
        for r in read(directory / ("exofop-" + table.lower() + ".csv")):
            t = r["TIC ID"]
            if t not in targets:
                continue
            epoch = r.get("Epoch (BJD)", r.get("Transit Epoch (BJD)"))
            comment = r.get("Comments", "")
            yield dict(tic=t, table=table, id=r[table], tess=r.get("TESS Disposition", ""),
                       tfopwg=r["TFOPWG Disposition"], user_disp=r.get("User Disposition", ""),
                       period_days=r["Period (days)"], epoch_btjd=Decimal(epoch)-2457000 if epoch else "",
                       comment_flag="FP/SEB1" if "FP/SEB1" in comment else
                                    "FP EB" if "FP EB" in comment else "")


def separation(c, s):
    dec1, dec2 = map(math.radians, [float(c["dec_deg"]), float(s["dec"])])
    a = math.radians(float(c["ra_deg"]) - float(s["ra"])) / 2
    hav = math.sin((dec1-dec2)/2)**2 + math.cos(dec1)*math.cos(dec2)*math.sin(a)**2
    return math.degrees(2*math.asin(math.sqrt(hav))) * 3600


def compare(q, z, p, e, factors=(.5, 1, 2)):
    m = min(factors, key=lambda f: abs(q/p/f-1))
    phase = ((z-e)/p+.5) % 1 - .5
    return m, q/p/m-1, phase


def show(value):
    return f"{float(value):.8f}".rstrip("0").rstrip(".")


def compact(parts):
    return " | ".join(dict.fromkeys(parts))


# Offset IDs and period ratios found by the second-look reviewers. Verify both
# the counterpart and the measured period against the staged data below.
BLENDS = {
    # target       VSX OID    Gaia DR4 EB          fold / EB
    "296371910": ("",        "5995879215438467712",  3.5),
    "429431659": ("7859086", "",                    12),
    "138639116": ("1928020", "2077497636949668480", 53.5),
    "328040799": ("2132979", "2005559034997736064",  4),
    "289561436": ("1547570", "",                    21),
    "138497670": ("2245001", "3439453245643449728", 23.5),
}


def folded_blend(t, c, review, tables):
    oid, dr4, ratio = BLENDS[t]
    labels = []
    clocks = [float(x) for x in (c["period_days"], review["period_d"]) if x]
    for table, key, wanted in (("variables", "oid", oid), ("gaia-neighbours", "source_id", dr4)):
        if not wanted:
            continue
        hit, = [x for x in tables[table][t] if x[key] == wanted]
        if table == "variables":
            name = "VSX " + hit["name"] + " " + hit["type"]
            assert hit["type"].startswith("E")
            q = float(hit["period"])
        else:
            name = "Gaia DR4 " + wanted
            q = float(hit["period_days"])
        assert min(abs(p/q/ratio - 1) for p in clocks) < .001
        labels.append(f"{name} ({hit['sep_as']} arcsec, {show(q)} d)")
    return "Offset variable identified in second look, " + " and ".join(labels) + f", fold ~{ratio}x"


def run(args):
    reviews = args.repo / "reviews"
    staged = reviews / "2026-12-20-next-400"
    data = staged / "catalogs"
    verdicts = read(reviews / "2026-12-20-next-400-second-look" / "verdicts.csv")
    targets = {v["tic"] for v in verdicts}
    assert len(verdicts) == len(targets) == 400
    assert {v["tic"] for v in verdicts if v["verdict"] == "wrong star or blend"} == set(BLENDS)
    names = ("coverage", "tess", "all-tces", "matches", "papers", "register", "simbad",
             "gaia-neighbours", "obaf", "variables", "survey")
    tab = {n: group(read(data / (n+".csv")), targets) for n in names}
    if args.exofop:
        write("exofop.csv", list(exofop(args.exofop, targets)))
    toi = group(read(HERE / "exofop.csv"), targets)
    assert len(toi) == 44 and sum(map(len, toi.values())) == 48
    assert len(tab["register"]) == 6
    assert len(tab["all-tces"]) == 122
    assert len(tab["simbad"]) == 308
    assert len({(r["uri"], r["tce"]) for group_ in tab["all-tces"].values() for r in group_}) == 422
    with zipfile.ZipFile(staged / "trial/fits.zip") as z:
        obs = [ev for ev in json.loads(z.read("90640204.json"))["events"]
               if ev["good"] and ev["sector"] == 38]
    final = group(read(args.timing), targets)
    assert set(final) == targets

    screen, comparisons = [], []
    for v in verdicts:
        t = v["tic"]
        c, = tab["coverage"][t]
        tess, = tab["tess"][t]
        assert c["gaia_dr3"] == c["gaia_dr4"] == v["gaia_dr4"]
        assert c["probable_match"] == "true" and float(c["dr3_at_2000_sep_as"]) < .21
        assert c["veb_dr3"] == c["veb_dr4"] == "0" and not c["class_dr3"]
        assert c["vsx_api"] == "0" and c["vsx_vizier_as"] == "150"
        assert c["atlas"] == c["ztf_kepler"] == "1" and c["simbad"] == "20"
        p, e, source = float(c["period_days"]), float(c["epoch_btjd"]), c["clock"]
        if source != "event fit" and v["fit_usable"] == "yes":
            p, e, source = float(v["period_d"]), float(v["epoch_btjd"]), "second look"
        a, = final[t]
        if a["period_days"] and a["epoch_btjd"]:
            p, e, source = float(a["period_days"]), float(a["epoch_btjd"]), "timing"
        assert p > 0 and e > 0
        known, candidate, other, simbad, vsx = [], [], [], [], []
        k2 = False
        for x in tab["matches"][t]:
            name = x["table"]
            target = x["same_id"] == "1"
            sep, detail = x["sep_as"], x["details"]
            if name == "Kostov25-T2":
                assert target == (x["catalogue_tic"] == t)
                if target:
                    k2 = True
                    candidate.append("Kostov et al. (2025) table 2")
                else:
                    other.append(f"Kostov table 2 neighbour TIC {x['catalogue_tic']} at {sep} arcsec")
            elif name == "IJspeert24":
                assert any(r["record_tic"] == x["catalogue_tic"] for r in tab["obaf"][t])
            elif name == "Schanche19":
                assert float(sep) < .4 and "Flag=EB" in detail
                known.append(f"Schanche et al. (2019) {detail.split(' Comments=')[0]} at {sep} arcsec")
            elif name == "ASAS-SN":
                assert target and x["catalogue_gaia"] == c["gaia_dr3"]
                items = known if detail.split()[0] in ("Type=EA", "Type=EB") else other
                items.append("ASAS-SN " + detail)
            elif name.startswith("Chopard"):
                assert target and x["catalogue_tic"] == t and x["catalogue_gaia"] == c["gaia_dr3"]
                if name == "Chopard-unconfirmed":
                    candidate.append("Chopard-Vilhem " + detail)
                else:
                    assert "verdict=confirmed" in detail
                    known.append("Chopard-Vilhem confirmed, P=" + detail.split("=")[1].split()[0] + " d")
            else:
                raise ValueError(x)
        for x in tab["papers"][t]:
            if x["source"] == "Earlier register":
                reg, = tab["register"][t]
                assert reg["review_id"] == x["row"] and reg["count_addition"] == "false"
                assert (args.repo / reg["report"]).is_file()
                other.append(f"Earlier register {x['row']} {reg['physical_verdict']} (uncounted)")
            elif x["source"] == "Tarrants & Mendes 2023":
                assert x["identifier"] == c["gaia_dr3"]
                label = x["source"] + " " + x["id"]
                if x["classification"] == "EB":
                    known.append(label + " EB")
                elif x["classification"] == "EN":
                    assert x["id"] == "TOI-6242" and x["row"] == "S5.T2.2.178"
                    known.append(label + " EN (row text reads New EB)")
                else:
                    assert x["classification"] == "?"
                    candidate.append(label + " unresolved")
            else:
                assert x["source"] == "Callahan et al. 2025" and x["identifier"] == t
                assert x["classification"] == "Eclipses=False"
                other.append(x["source"] + " Eclipses=False")
        if c["gaia_transit_days"]:
            candidate.append("Gaia DR4 planetary transit P=" + show(c["gaia_transit_days"]) + " d")
        for x in tab["simbad"][t]:
            sep = float(x["sep_as"])
            assert sep <= 20 and abs(separation(c, x) - sep) < .001
            if sep < 5:
                text = f"{x['main_id']} {x['otype']} at {x['sep_as']} arcsec"
                simbad.append(text)
                if x["otype"] == "EB*":
                    known.append("SIMBAD " + text)
        for x in tab["survey"][t]:
            if float(x["sep_as"]) < 5:
                items = known if x["type"] in ("DBH","DBF","CBH","CBF","EA","EB","EW") else other
                items.append(f"{x['source']} {x['id']} {x['type']} at {x['sep_as']} arcsec")
        if t in BLENDS:
            known.append(folded_blend(t, c, v, tab))
        for x in tab["variables"][t]:
            assert float(x["sep_as"]) >= 5
            if not x["period"]:
                continue
            q = float(x["period"])
            ratios = [f for n in range(1,13) for f in (n, 1/n)]
            if min(abs(q/p/m-1) for m in ratios) < .002 or t in BLENDS and x["oid"] == BLENDS[t][0]:
                text = f"{x['name']} {x['type']} at {x['sep_as']} arcsec, P={show(q)} d"
                vsx.append(text)
                if x["type"].startswith("E") and x["epoch"] and t not in BLENDS:
                    _, err, ph = compare(q, float(x["epoch"]) - 2457000, p, e, (.5, 1, 2, 6))
                    if abs(err) < .0001 and abs(ph) < .02:
                        known.append("VSX offset signal " + text)
        signals = {}
        for x in tab["obaf"][t]:
            rec, series = x["record_tic"], x["series"]
            q, z = float(x["period_days"]), float(x["epoch_btjd"])
            m, err, phase = compare(q, z, p, e)
            distance = min(abs(phase), .5-abs(phase)) if m == .5 else abs(phase)
            result = "standard" if abs(err) < .005 and distance < .02 else ""
            if t == "90640204" and rec == "90640225":
                m, err, phase = compare(q, z, p, e, (.25,))
                assert abs(err) < .005 and abs(phase) < .002 and min(abs(z-r["tc"]) for r in obs)*1440 < 3
                result = "sector 38 event"
            if t == "67300566" and rec == "67300564":
                m, err, phase = compare(q, z, p, e, (3,))
                if abs(err) < .005 and abs(phase) < .02:
                    result = "3P alias"
            comparisons.append(dict(tic=t, record_tic=rec, sep_as=x["sep_as"], series=series, clock=source,
                                    period_days=show(p), epoch_btjd=show(e), catalogue_period=show(q),
                                    catalogue_epoch=show(z), multiple=m, frac_error=round(err,7),
                                    phase=round(phase,7), match=result))
            if result:
                label = f"IJspeert et al. (2024) TIC {rec} at {x['sep_as']} arcsec, {series} {show(q)} d"
                if result == "standard":
                    label += f", phase {phase:+.5f}"
                else:
                    label += ", " + result
                if rec not in signals or distance < signals[rec][0]:
                    signals[rec] = distance, label
        known.extend(x[1] for x in signals.values())
        tces = tab["all-tces"][t]
        assert len({x["uri"] for x in tces}) == int(tess["dvt_count"])
        if tces:
            trials = []
            for x in tces:
                q = float(x["period_days"])
                mult, delta, phase = compare(q, float(x["epoch_btjd"]), p, e)
                trials.append((abs(delta), q, mult, phase))
            delta, q, mult, phase = min(trials)
            label = f"TESS TCE count {len(tces)} in {tess['dvt_count']} DVT"
            if delta < .005:
                factor = {.5: "P/2", 1: "P", 2: "2P"}[mult]
                label += f", {show(q)} d near {factor}, epoch phase {phase:+.4f}"
            else:
                label += ", no close P/2, P or 2P"
            candidate.append(label)
        assert bool(toi[t]) == bool(tess["exofop"])
        for x in toi[t]:
            name = x["table"] + " " + x["id"]
            assert name in tess["exofop"]
            period = float(x["period_days"] or 0)
            label = "ExoFOP " + name + " " + (x["tfopwg"] or x["user_disp"])
            if period:
                label += " " + show(period) + " d"
            if x["epoch_btjd"]:
                phase = ((float(x["epoch_btjd"]) - e)/p + .5) % 1 - .5
                label += f", epoch phase {phase:+.4f}"
            candidate.append(label)
            if x["tess"] == "EB":
                known.append("TESS " + name + " EB, TFOP " + x["comment_flag"])
            if x["tfopwg"] == "CP":
                known.append(name + " CP (prior accepted transit)")
            if name == "TOI 2521.01":
                known.append("Published transiting companion TOI-2521 b (2023MNRAS.523.6162L)")
            if name == "TOI 569.01":
                known.append("Published transiting brown dwarf TOI-569 b (arXiv 2002.01943)")
            if name in ("TOI 1818.01", "TOI 6117.01"):
                assert abs(period/p - 1) < .005 and x["epoch_btjd"] and abs(phase) < .02
                known.append(name + " transit tied to Gaia DR4 orbit by Helvig (Skydex, 2026-12-16)")
        if any(r["classification"].startswith("Known") for r in tab["papers"][t]):
            assert known
        screen.append(dict(tic=t, gaia_dr3=c["gaia_dr3"], known_eb=int(bool(known)),
                           candidate=int(bool(candidate)), prior=compact(known + candidate),
                           candidate_evidence=compact(candidate), gaps="VSX direct API (VizieR 2026-10-18 checked)",
                           kostov_table2=int(k2), gaia_transit_days=c["gaia_transit_days"], vsx=compact(vsx),
                           simbad=compact(simbad), other=compact(other), known_evidence=compact(known)))
    assert len(comparisons) == 32
    assert len({x["tic"] for x in comparisons if x["match"]}) == 8
    write("obaf-check.csv", comparisons)
    write("screen.csv", screen)
    for name, chosen in [("all", targets), ("confirmed and probable",
                        {v["tic"] for v in verdicts if v["verdict"] in ("confirmed", "probable")})]:
        print(name, Counter("known" if r["known_eb"] else "candidate only" if r["candidate"] else
                            "no flag" for r in screen if r["tic"] in chosen))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?", default=HERE.parents[2])
    parser.add_argument("--timing", type=Path, default=HERE.parent / "timing/timing.csv")
    parser.add_argument("--exofop", type=Path, help="Optional source folder for rebuilding the TOI subset")
    run(parser.parse_args())
