"""SUMMARY.md, with the known-eclipser rows with both periods, from the screen."""
import collections
import screen as s
O = s.out; by = collections.defaultdict(list)
for o in O: by[o["verdict"]].append(o)
P = lambda o: float(o["duet_P"].split(":")[-1])
ORDER = ["VSX", "ASAS-SN", "ZTF", "Gaia DR4 vari_eb", "Gaia DR3 vari_eb", "IJspeert 2024", "Prsa 2022"]
SHORT = {"Gaia DR4 vari_eb": "Gaia DR4", "Gaia DR3 vari_eb": "Gaia DR3", "Gaia DR3 NSS EclipsingBinary": "Gaia DR3 orbit", "Gaia DR4 NSS EclipsingBinary": "Gaia DR4 orbit"}
def table(v):
    L = ["| source_id | P (d) | Catalogue | Name | Its P (d) | Its P is | Other EB periods |", "|---|---|---|---|---|---|---|"]
    for o in by[v]:
        e = [c for c in o["_C"] if c[0] and c[4]]; r = lambda c: s.rel(c[4], P(o)) or "%.3f P" % (c[4] / P(o))
        e = [c for c in e if not c[6] or s.rel(c[4], P(o))]
        e.sort(key=lambda c: (not s.rel(c[4], P(o)), ORDER.index(c[1]) if c[1] in ORDER else 9)); b, rest = e[0], e[1:]
        n = "same id" if b[2] in (o["source_id"], o["dr3_source_id"]) or b[2].endswith(o["dr3_source_id"]) else b[2].replace("ASASSN-V ASASSN-V", "ASASSN-V")
        where = f' (neighbour, {b[5]:.1f}")' if b[6] else ""
        L.append("| %s | %s | %s %s | %s%s | %s | %s | %s |" % (o["source_id"], o["duet_P"], SHORT.get(b[1], b[1]), b[3].replace("|", "/") if b[3] != "EB candidate" else "candidate", n, where, s.pf(b[4]), r(b),
                 "; ".join("%s %s%s" % (SHORT.get(c[1], c[1]), s.pf(c[4]), " (neighbour)" if c[6] else "" if s.rel(c[4], P(o)) else " (no)") for c in rest)))
    return L
if __name__ == "__main__":
    q = sum(o["simbad_id"] == "?" for o in O); g = lambda v, x: sum(o["duet_grade"] == x for o in by[v])
    row = lambda v: [f"| {o['source_id']} | {o['duet_P']} | {o['duet_grade']} | {o['claims'].replace('|', '/') or ('in DR4 variability summary, no class' if 'DR4' in o['gaia_var_flags'] else '')} |" for o in by[v]]
    head = ["| source_id | P (d) | Grade | Claims |", "|---|---|---|---|"]
    L = ["# 35 new close eclipsing giants against the published catalogues",
         "2026-12-27. Rows of close-giants-eclipsers.csv with an empty `earlier`. The ids are Gaia DR4's; %d have another DR3 id (`dr3_source_id`), used for every DR3 table. P is the list's eclipse period. A claim is the target's if it carries its Gaia id or lies within 1.5\"; 20\" cones otherwise." % sum(o["dr3_source_id"] != o["source_id"] for o in O), "",
         "| Verdict | Rows | Solid | Tentative |", "|---|---|---|---|"]
    for v in ("new", "known-EB-same-P", "known-EB-other-P", "known-EB-no-P", "known-variable-other-type", "neighbour-only"): L.append(f"| {v} | {len(by[v])} | {g(v, 'solid')} | {g(v, 'tentative')} |")
    L += ["",
          f"- **SIMBAD: {q} of 35 rows untested.** The Harvard mirror gave no answer in 30 s, so those cells are `?` and `new` means new to the other catalogues only. When it answers, in this folder: `python simbad_cones.py 20 && sh run_final.sh`.",
          "- Asked for all 35, no errors left: VSX (VizieR copy), ASAS-SN, ZTF (Chen 2020), IJspeert 2024, Prsa 2022, Kostov 2025 (its unvetted target list is not counted), Gaia DR3 and DR4 classes, eclipsing tables and orbit solutions. The `new` rows were asked again at VSX, ASAS-SN and ZTF on a second mirror: nothing there either.",
          "- Grades: the list has none; its README calls all solid but TIC 270441920, 119555300 and 82567619 (three eclipses each), tentative here.",
          "- TIC: no fills needed, all 35 came with one. Each was checked in TIC v8.2 and carries the target's Gaia id.",
          "- `known-EB-other-P` holds one near miss: 1943151236028837120, ZTF period 1.4% above P, just outside the 1% rule; probably the same signal.",
          "- `known-EB-no-P`: Gaia DR4 class ECL and no published eclipsing period.",
          "- ZTF's automatic types include EW at 11 to 125 d; they are counted as eclipsing claims, as in the 401-giant screen.",
          "- 2175993439058578560: the ASAS-SN row 3.0\" away carries another Gaia DR3 id but the target's brightness and WISE match, and counts as the target's. The verdict does not depend on it.",
          "", "## Known eclipsers, period agrees within 1% of P, P/2 or 2P", "\"(no)\" marks a published period that does not agree.", ""] + table("known-EB-same-P")
    L += ["", "## Known eclipsers, other period"] + table("known-EB-other-P")
    for v, t in (("known-EB-no-P", "Known eclipsers, no period"), ("known-variable-other-type", "Known variables of another type"), ("new", "New")): L += ["", "## " + t] + head + row(v)
    open(s.HERE + "SUMMARY.md", "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n"); print(len(L), "lines")
