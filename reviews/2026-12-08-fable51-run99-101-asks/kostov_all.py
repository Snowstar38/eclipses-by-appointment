"""Match the whole catalogue against Kostov et al. 2025 Tables 3 and 4.

    python kostov_all.py <systems-table.csv> <kostov-dir> <out-dir>

Table 3 is the 7,936 validated new eclipsing binaries and Table 4 the 2,065
validated known ones (VizieR J/ApJS/279/50, read from the Parquet exports in
<kostov-dir>). For every catalogue row the script records exact-TIC membership
in each table, Kostov's period beside the catalogue's with a ratio class, and,
for rows whose TIC is absent, the nearest Kostov entry within 21 arcsec (one
TESS pixel), since an eclipse can carry a neighbour's TIC. Writes kostov-all.csv
and prints the summary that goes in the README.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

cat_path, kdir, outdir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
outdir.mkdir(parents=True, exist_ok=True)

cat = pd.read_csv(cat_path)
t3 = pd.read_parquet(kdir / "table3.parquet")
t4 = pd.read_parquet(kdir / "table4.parquet")
assert len(t3) == 7936 and len(t4) == 2065, (len(t3), len(t4))

t3 = t3.rename(columns={"Per": "k_period", "Depth-pri": "k_depth_ppt", "Dur-pri": "k_dur_h", "RAdeg": "k_ra", "DEdeg": "k_dec"})
t3["k_table"] = 3
t4 = t4.rename(columns={"Per-TESS": "k_period", "RAdeg": "k_ra", "DEdeg": "k_dec"})
t4["k_table"] = 4
t4["k_depth_ppt"] = np.nan
t4["k_dur_h"] = np.nan
cols = ["TIC", "k_table", "k_period", "k_depth_ppt", "k_dur_h", "k_ra", "k_dec"]
k = pd.concat([t3[cols], t4[cols + ["Per-Gaia", "Per-ASAS", "Per-ATLAS", "Per-VSX", "Per-WISE", "Per-ZTF"]]], ignore_index=True)
k["TIC"] = k["TIC"].astype("int64")
assert k["TIC"].is_unique, "a TIC appears in both tables"

NAMED = {"1:1": 1.0, "2:1": 2.0, "1:2": 0.5, "3:1": 3.0, "1:3": 1 / 3, "3:2": 1.5, "2:3": 2 / 3, "4:1": 4.0, "1:4": 0.25}


def ratio_class(ours, theirs, tol=0.01):
    """Catalogue period over Kostov's, named if within tol of a small-integer ratio."""
    if not (ours > 0 and theirs > 0):
        return "no period"
    r = ours / theirs
    for name, val in NAMED.items():
        if abs(r / val - 1) < tol:
            return name
    return "other"


cat["tic"] = cat["tic"].astype("int64")
m = cat.merge(k, left_on="tic", right_on="TIC", how="left")
m["kostov_by_tic"] = m["k_table"].notna()
m["ratio_class"] = [ratio_class(a, b) if ok else "" for a, b, ok in zip(m["eclipse_period_d"], m["k_period"], m["kostov_by_tic"])]
m["ratio_ours_over_kostov"] = np.where(m["kostov_by_tic"], m["eclipse_period_d"] / m["k_period"], np.nan)

# Positional match for rows whose TIC is absent: nearest Kostov entry within 21 arcsec.
kra, kdec = np.radians(k["k_ra"].to_numpy()), np.radians(k["k_dec"].to_numpy())
pos_tic, pos_sep, pos_tab, pos_per = [], [], [], []
for _, row in m.iterrows():
    if row["kostov_by_tic"] or not np.isfinite(row["ra_deg"]):
        pos_tic.append(np.nan); pos_sep.append(np.nan); pos_tab.append(np.nan); pos_per.append(np.nan)
        continue
    ra, dec = np.radians(row["ra_deg"]), np.radians(row["dec_deg"])
    cosd = np.sin(dec) * np.sin(kdec) + np.cos(dec) * np.cos(kdec) * np.cos(ra - kra)
    sep = np.degrees(np.arccos(np.clip(cosd, -1, 1))) * 3600
    j = int(np.argmin(sep))
    if sep[j] <= 21:
        pos_tic.append(int(k["TIC"].iloc[j])); pos_sep.append(round(float(sep[j]), 1)); pos_tab.append(int(k["k_table"].iloc[j])); pos_per.append(float(k["k_period"].iloc[j]))
    else:
        pos_tic.append(np.nan); pos_sep.append(np.nan); pos_tab.append(np.nan); pos_per.append(np.nan)
m["kostov_neighbour_tic"] = pd.array(pos_tic, dtype="Int64")
m["kostov_neighbour_sep_arcsec"] = pos_sep
m["kostov_neighbour_table"] = pd.array(pos_tab, dtype="Int64")
m["kostov_neighbour_period"] = pos_per

keep = ["row_id", "confidence", "tic", "eclipse_period_d", "primary_depth_ppt", "prior_ml_flag", "in_chopard_vilhem",
        "kostov_by_tic", "k_table", "k_period", "k_depth_ppt", "k_dur_h", "ratio_class", "ratio_ours_over_kostov",
        "Per-Gaia", "Per-ASAS", "Per-ATLAS", "Per-VSX", "Per-WISE", "Per-ZTF",
        "kostov_neighbour_tic", "kostov_neighbour_sep_arcsec", "kostov_neighbour_table", "kostov_neighbour_period"]
out = m[keep].rename(columns={"k_table": "kostov_table", "k_period": "kostov_period_d", "k_depth_ppt": "kostov_depth_ppt", "k_dur_h": "kostov_dur_h"})
out.to_csv(outdir / "kostov-all.csv", index=False)

hit = m[m["kostov_by_tic"]]
print(f"catalogue rows {len(m)}; exact-TIC matches {len(hit)} (Table 3 new EBs {int((hit.k_table == 3).sum())}, Table 4 known EBs {int((hit.k_table == 4).sum())})")
print("\nby confidence tier:")
print(pd.crosstab(m["confidence"], m["kostov_by_tic"]).to_string())
print("\nby prior_ml_flag (rows / in Kostov 3-4):")
print(pd.crosstab(m["prior_ml_flag"].fillna("blank"), m["kostov_by_tic"]).to_string())
print("\nin_chopard_vilhem rows in Kostov 3-4:", int(hit["in_chopard_vilhem"].notna().sum()), "of", int(m["in_chopard_vilhem"].notna().sum()))
print("\nperiod ratio class (catalogue / Kostov), exact-TIC matches:")
print(hit["ratio_class"].value_counts().to_string())
print("\nexact-TIC matches, full list:")
print(hit[["row_id", "confidence", "tic", "eclipse_period_d", "k_table", "k_period", "ratio_class", "prior_ml_flag"]].to_string(index=False))
nb = m[m["kostov_neighbour_tic"].notna()]
print(f"\nrows with no TIC match but a Kostov entry within 21 arcsec: {len(nb)}")
print(nb[["row_id", "confidence", "tic", "eclipse_period_d", "kostov_neighbour_tic", "kostov_neighbour_sep_arcsec", "kostov_neighbour_table", "kostov_neighbour_period"]].to_string(index=False))
