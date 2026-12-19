"""Host-only ceiling on the classification. Other checks may reduce it."""
from fetch import targets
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
records = []
test_list = []
for x in targets:
    t = x["tic"]
    target, *near = fields[t]
    assert target["source_id"] == x["gaia_dr3"]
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
    prior = set(x["pixel_sectors_on"].split("|"))
    good = [
        s
        for s in images[t]
        if s["sector"] in prior
        and float(s["target_reg_offset"]) <= max(5.25, 3 * float(s["formal_error"]))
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
    if t == "24318948":
        notes.append(
            "Deficit within 0.9 arcsec of TIC 24318935 in all three sectors, Gaia DR3 4588516529592439424 (IJspeert et al. 2024)."
        )
        label = "hold"
    elif t == "110972589":
        notes.append(
            "Sector 7 favours a pair of Gaia sources 40 arcsec away, while sector 88 favours the target."
        )
        label = "hold"
    elif not x["depth_ppt"]:
        notes.append("No repeated eclipse for imaging. Budget uses the November depth.")
        label = "hold"
    elif x.get("pixel_sectors_off"):
        notes.append("Off-target difference images in sectors " + x["pixel_sectors_off"] + ".")
        label = "hold"
    elif not good:
        notes.append("No matching sector with a usable difference image at S/N 5 or higher.")
        label = "hold"
    else:
        notes.append(
            f"{len(good)} matched sector"
            + ("s" if len(good) > 1 else "")
            + f", median offset {med:.2f} arcsec."
        )
        if len(good) < 2:
            label = "probable"
        if sep is not None and sep < 4:
            label = "probable"
            notes.append(f"Potential rival at {sep:.2f} arcsec unresolved.")
        if worst is not None and worst < 0.7:
            label = "probable"
            notes.append(f"Minimum median two-source target share {worst:.2f}.")
        if any(
            float(s["target_reg_offset"]) > 10.5 and float(s["signal_noise"]) >= 8
            for s in images[t]
        ):
            label = "probable"
            notes.append("At least one other sector gives a discordant offset above 10.5 arcsec.")
    if not test:
        notes.append("No DR3 rival in the expanded flux screen.")
    else:
        notes.append(f"{len(cap)} G-band rivals, {len(test)} in expanded screen.")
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
print(Counter((x.get("tier", "ground"), r["host_tier"]) for x, r in zip(targets, records)))
print("Rivals", len(test_list), "nominal", sum(z["capable"] == "True" for z in test_list))
for r in records:
    if r["host_tier"] == "hold":
        print(r["tic"], r["host_note"])
