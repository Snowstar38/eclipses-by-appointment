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
    q = [o for o in O if o["simbad_id"] == "?"]; other = by["known-variable-other-type"]
    own = lambda o: [c for c in o["_C"] if not c[6]]; src = lambda o: {c[1] for c in own(o)}
    weak4 = sum(src(o) == {"Gaia DR4 class"} for o in other); sus = sum(all(c[3] == "suspected" for c in own(o)) for o in other)
    both = sum(src(o) <= {"Gaia DR4 class", "ZTF"} and all(c[3] == "suspected" for c in own(o) if c[1] == "ZTF") for o in other)
    rr = collections.Counter(tuple(sorted({s.rel(c[4], P(o)) for c in own(o) if c[3] != "suspected"} - {""})) for o in other)
    g = lambda v, x: sum(o["duet_grade"] == x for o in by[v])
    L = ["# 401 eclipsing giants against the published catalogues",
         "2026-12-27. The ids are Gaia DR4's; 11 have another DR3 id (`dr3_source_id`), used for every DR3 table. 1715734126450499712 has no P in the list; Gaia's 1014.2 d was used. A claim is the target's if it carries its Gaia id or lies within 1.5\"; 20\" cones otherwise.", "",
         "| Verdict | Rows | Solid | Tentative |", "|---|---|---|---|"]
    for v in ("new", "known-EB-same-P", "known-EB-other-P", "known-EB-no-P", "known-variable-other-type", "neighbour-only"): L.append(f"| {v} | {len(by[v])} | {g(v, 'solid')} | {g(v, 'tentative')} |")
    L += ["", f"- **SIMBAD: {'%d of 401 rows untested' % len(q) if q else 'asked for all 401'}.** " + (f"Its Harvard mirror answered nothing and CDS gives this machine 404, so those cells are `?` and `new` means new to the other catalogues only. When the mirror answers, in this folder: `python simbad_cones.py 20 && sh run_final.sh`." if q else "")]
    L += ["- Asked for all 401, no errors left: VSX (VizieR copy), ASAS-SN, ZTF (Chen 2020), IJspeert 2024, Prsa 2022, Kostov 2025 (its unvetted target list is not counted), Gaia DR3 and DR4 classes, eclipsing tables and orbit solutions. The 156 rows new at that point were asked again at VSX, ASAS-SN and ZTF on a second mirror: nothing there either.",
          f"- `known-EB-no-P` is an added verdict: Gaia DR4 class ECL and no published eclipsing period.",
          f"- `new`: {sum(P(o) > 100 for o in by['new'])} of {len(by['new'])} have P over 100 d. {sum('DR4' in o['gaia_var_flags'] for o in by['new'])} are in Gaia DR4's variability summary without a class, which is not counted as a claim.",
          f"- `known-variable-other-type`: {weak4} rest on a Gaia DR4 class alone, {sus} on ZTF's untyped suspected list alone, {both} on those two lists at most. {rr[('P/2',)]} have a period at P/2 and {rr[('P',)]} at P (types: " + ", ".join(sorted({c[3] for o in other for c in own(o) if c[3] != "suspected" and s.rel(c[4], P(o))})) + "); the first 48 showed the P/2 case too.",
          "- Two published eclipsers are a neighbour with the target's own period. 3347363477460944640 is known only that way (IJspeert's TIC 247523033, 7.0\"); 1863148880212026496 (Prsa's TIC 99813351, 19.5\") also has its own Gaia DR4 entry. Whose eclipse it is was not tested here.",
          "- In the csv the VSX, ASAS-SN and ZTF cells show the target's own row, or the nearest neighbour's if it has none; `claims` says which.",
          "- Three ASAS-SN rows 2.1–6.6\" away count as the target's, by brightness: 4264320780198503424, 2051687739661062400, 3034718445622184192.",
          "- 1977228984030969728 has a different Gaia source 2.8\" away with its own DR3 eclipsing entry (1.111 d).",
          f"- TIC: {sum(o['tic_source'] == 'vizier-tic' for o in O)} of the 20 filled from TIC v8.2, each by Gaia id within 0.2\".", "",
          "## Known eclipsers, period agrees within 1% of P, P/2 or 2P", "\"(no)\" marks a published period that does not agree.", ""] + table("known-EB-same-P") + ["", "## Known eclipsers, other period"] + table("known-EB-other-P")
    open(s.HERE + "SUMMARY.md", "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n"); print(len(L), "lines")
