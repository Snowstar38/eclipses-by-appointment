"""Host-only ceiling on the classification. Other checks may reduce it."""
from shared import rows
targets=rows("targets.csv")
from collections import defaultdict, Counter
from statistics import median
import csv


def read(name):
    with open(name + ".csv", encoding="utf8") as f:
        yield from csv.DictReader(f)


def collect(name):
    d = defaultdict(list)
    for r in read(name):
        d[r["tic"]].append(r)
    return d


fields, images, rivals = map(collect, ["field-members", "sectors", "rivals"])
assert set(fields) == set(x["tic"] for x in targets)
from shared import imgset

def clipped(s):
    if not s.get("direct"):return False
    null=[[a==b==0 for a,b in zip(u,v)] for u,v in zip(s["direct"],s["diff"])]
    return any(map(all,null)) or any(map(all,zip(*null)))

edges={t:{str(s['sector']) for s in x["sectors"] if clipped(s)}
       for t,x in imgset().items()}
volatile = {(r["tic"],r["sector"]) for r in read("frame-offsets")
           if float(r["shift_arcsec"])>8 and float(r["target_offset"])<5.25}
records = []
test_list = []
for x in targets:
    t = x["tic"]
    target, *near = fields[t]
    assert target["source_id"] == x["gaia_dr3"]
    usable=[s for s in images[t] if s["sector"] not in edges[t]]
    cap = [n for n in near if n["capable"] == "True"]
    test = [n for n in near if n["test"] == "True"]
    test_list.extend(
        [
            {
                "tic": t,
                "gaia_dr3": n["source_id"],
                "distance_arcsec": n["dist_arcsec"],
                "g": n["phot_g_mean_mag"],
                "required_fraction": round(float(n["required_fraction"]), 4)
                if n["required_fraction"]
                else "",
                "capable": n["capable"],
                "test_depth_ppt": n["test_depth_ppt"],
            }
            for n in test
        ]
    )
    off = [
        s["sector"] for s in usable
        if float(s["signal_noise"]) >= 8
        and float(s["target_reg_offset"]) > max(10.5,3*float(s["formal_error"]))
    ]
    uncertain = [s for s in off if (t,s) in volatile]
    off = [s for s in off if s not in uncertain]
    good = [
        s
        for s in usable
        if float(s["target_reg_offset"]) <= min(8.0,max(5.25, 3 * float(s["formal_error"])))
        and float(s["signal_noise"])>=5
        and float(s["cosine_target"]) >= 0.75
    ]
    gs = {s["sector"] for s in good}
    shares = defaultdict(list)
    for r in rivals[t]:
        if r["sector"] in gs:
            shares[r["source_id"]].append(float(r["target_share"]))
    assert len(shares) == (len(test) if good else 0)
    worst = min([median(v) for v in shares.values()], default=None)
    med = round(median(float(s["target_reg_offset"]) for s in good), 2) if good else ""
    close = test[0] if test else None
    sep = round(float(close["dist_arcsec"]), 2) if close else None
    label = "confirmed"
    notes = []
    if not x["depth_ppt"]:
        notes.append("No fitted event for imaging. Light budget uses the trial depth.")
        label="hold"
    elif off:
        notes.append("Displaced difference image in sector(s) "+"|".join(off)+".")
        label="hold"
    elif uncertain and len(good)<2:
        notes.append("Pointing uncertainty in a discrepant sector and fewer than two secure images.")
        label="hold"
    elif not good:
        notes.append("No matching sector with a usable difference image at S/N 5 or higher.")
        label = "hold"
    else:
        notes.append(
            f"{len(good)} matched sector"
            + ("s" if len(good) > 1 else "")
            + f", median offset {med:.2f} arcsec."
        )
        if uncertain:
            label="probable"
            notes.append("Conflicting WCS at eclipse times in sector(s) "+"|".join(uncertain)+".")
        if len(good) < 2:
            label = "probable"
        if abs(float(x['delta_g']))>0.3 or float(x['propagated_offset_mas'])>100:
            label="probable"
            notes.append("Check the cross-release source match.")
        if not any(s['peak_global']=='True' for s in good):
            notes.append("Brighter difference pixel outside 3.2 pixels in every matched sector.")
            label="probable"
        if sep is not None and sep < 4:
            label = "probable"
            notes.append(f"Potential rival at {sep:.2f} arcsec unresolved.")
        if worst is not None and worst < 0.7:
            label = "probable"
            notes.append(f"Minimum median two-source target share {worst:.2f}.")
        if any(
            float(s["target_reg_offset"]) > 10.5 and float(s["signal_noise"]) >= 8 and s["sector"] not in uncertain
            for s in usable
        ):
            label = "probable"
            notes.append("At least one other sector gives a discordant offset above 10.5 arcsec.")
    if edges[t]:
        notes.append("Detector edge in sector(s) "+'|'.join(sorted(edges[t]))+". Excluded from placement.")
    if not test:
        notes.append("No DR3 rival in the expanded flux screen.")
    else:
        notes.append(f"The G-band screen gives {len(cap)} nominal and {len(test)} expanded rivals.")
    records.append(
        dict(
            tic=t,
            host_tier=label,
            host_note=" ".join(notes),
            gaia_dr3=target["source_id"],
            g=target["phot_g_mean_mag"],
            n_neighbours=len(near),
            n_capable=len(cap),
            n_tested=len(test),
            nearest_test_arcsec=sep if close else "",
            n_good_sectors=len(good),
            median_offset_arcsec=med,
            min_median_target_share=round(worst, 3) if worst is not None else "",
            close_rival=close["source_id"] if close else "",
            good_sectors="|".join(s["sector"] for s in good),
        )
    )
for name, data in [("hosts", records), ("tested-neighbours", test_list)]:
    with open(name + ".csv", "w", newline="", encoding="utf8") as f:
        out = csv.DictWriter(f, fieldnames=data[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(data)
print(Counter(r["host_tier"] for r in records))
print("Rivals", len(test_list), "nominal", sum(z["capable"] == "True" for z in test_list))
for r in records:
    if r["host_tier"] == "hold":
        print(r["tic"], r["host_note"])
