r"""Is DR3's parallax systematically larger than DR4's for astrometric binaries like ours?

    python plx_shift.py > plx-shift.txt

Run 95 reads DR3 parallaxes 1.7-12.4% larger than DR4's in all four eclipsing giants where
both exist, and the photocentre-to-orbit ratio a0/a1 moves from 0.926 to 0.965 when DR4's
parallax is used. That is the right direction for a real effect, but four stars with the same
sign is also what a global recalibration would look like, so the shift is measured here
against two control samples in the same magnitude, colour and parallax box:

  binaries  stars carrying a DR4 orbital astrometric solution (Orbital or AstroSpectroSB1).
            DR3 fitted these as single stars, so unmodelled orbital motion is in its parallax.
  singles   stars with no DR4 two-body row at all. Any shift here is the release-to-release
            calibration, common to everything.

If the binaries shift and the singles do not, the difference is the orbit fit, and DR4's
parallax is the one to divide a0 by. Sources are joined through gaiadr4.dr3_neighbourhood
rather than on source_id, because DR3 identifiers are not stable into DR4.
"""
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tapschema import login, query          # noqa: E402

# box around the six eclipsing giants
G_LO, G_HI = 8.0, 12.0
BPRP_LO, BPRP_HI = 1.0, 2.0
TOP = 3000

GIANTS = {"236899970": 2244570219794054144, "220635855": 5358947728797966592,
          "143328896": 5518595477112147072, "231922372": 5566725361663329920,
          "126448292": 5601715841762710400, "283695353": 5695831872425213440}

# Two parallax bands, because four of the six giants sit below 1 mas where the fractional
# parallax error is several times larger and a double-digit shift is not by itself a signal.
BANDS = [(1.0, 6.0), (0.3, 1.0)]

RANDOM_CUT = 40_000_000      # gaia_source random_index subsample for the singles

# Both samples join DR3 to DR4 on source_id, not through dr3_neighbourhood. The
# neighbourhood join is too heavy for the control, and using it for one sample and not the
# other would bias the comparison; the ~3% of sources whose identifier changed simply drop
# out of both. The binaries are also run through the neighbourhood join as a check.
Q_BINARIES = """
SELECT TOP {top} s4.source_id, s3.parallax AS plx3, s4.parallax AS plx4,
       s4.phot_g_mean_mag AS g, s4.bp_rp
FROM gaiadr4.nss_two_body_orbit AS o
JOIN gaiadr4.gaia_source AS s4 ON s4.source_id = o.source_id
JOIN gaiadr3.gaia_source AS s3 ON s3.source_id = o.source_id
WHERE o.solution_type IN ('Orbital', 'AstroSpectroSB1')
  AND s4.phot_g_mean_mag BETWEEN {glo} AND {ghi}
  AND s4.bp_rp BETWEEN {clo} AND {chi}
  AND s4.parallax BETWEEN {plo} AND {phi}
  AND s3.parallax IS NOT NULL
"""

# No orbit-catalogue anti-join: astrometric binaries are a ~0.1% contaminant of a random
# sample and cannot move a median by the amounts in question.
Q_SINGLES = """
SELECT TOP {top} s4.source_id, s3.parallax AS plx3, s4.parallax AS plx4,
       s4.phot_g_mean_mag AS g, s4.bp_rp
FROM gaiadr4.gaia_source AS s4
JOIN gaiadr3.gaia_source AS s3 ON s3.source_id = s4.source_id
WHERE s4.random_index < {cut}
  AND s4.phot_g_mean_mag BETWEEN {glo} AND {ghi}
  AND s4.bp_rp BETWEEN {clo} AND {chi}
  AND s4.parallax BETWEEN {plo} AND {phi}
  AND s3.parallax IS NOT NULL
"""

Q_BINARIES_XMATCH = """
SELECT TOP {top} n.dr3_source_id, s3.parallax AS plx3, s4.parallax AS plx4,
       s4.phot_g_mean_mag AS g, s4.bp_rp
FROM gaiadr4.nss_two_body_orbit AS o
JOIN gaiadr4.gaia_source AS s4 ON s4.source_id = o.source_id
JOIN gaiadr4.dr3_neighbourhood AS n ON n.source_id = o.source_id
JOIN gaiadr3.gaia_source AS s3 ON s3.source_id = n.dr3_source_id
WHERE o.solution_type IN ('Orbital', 'AstroSpectroSB1')
  AND n.probable_match = 'true' AND n.angular_distance < 0.5
  AND s4.phot_g_mean_mag BETWEEN {glo} AND {ghi}
  AND s4.bp_rp BETWEEN {clo} AND {chi}
  AND s4.parallax BETWEEN {plo} AND {phi}
  AND s3.parallax IS NOT NULL
"""

SAMPLES = {"binaries": Q_BINARIES, "singles": Q_SINGLES,
           "bin-xmatch": Q_BINARIES_XMATCH}


def pct(rows):
    return [100 * (float(r["plx3"]) - float(r["plx4"])) / float(r["plx4"]) for r in rows]


def report(name, rows):
    d = pct(rows)
    if not d:
        print("%-10s no rows" % name)
        return None
    d.sort()
    med = statistics.median(d)
    mad = statistics.median([abs(x - med) for x in d])
    # standard error of the median, ~1.253 sigma/sqrt(n), sigma from the MAD
    se = 1.253 * (1.4826 * mad) / len(d) ** 0.5
    print("%-10s n=%-5d median %+6.2f%% +- %.2f   MAD %4.2f%%   "
          "quartiles %+6.2f / %+6.2f   frac > 0: %.3f"
          % (name, len(d), med, se, mad, d[len(d) // 4], d[3 * len(d) // 4],
             sum(x > 0 for x in d) / len(d)))
    return med, se, d


if __name__ == "__main__":
    op = login()
    print("box: G %.1f-%.1f, BP-RP %.1f-%.1f\n" % (G_LO, G_HI, BPRP_LO, BPRP_HI))
    print("(DR3 parallax - DR4 parallax) / DR4 parallax, per cent\n")
    for plo, phi in BANDS:
        print("--- DR4 parallax %.1f-%.1f mas " % (plo, phi) + "-" * 46)
        res = {}
        for name, q in SAMPLES.items():
            rows = query(op, q.format(top=TOP, glo=G_LO, ghi=G_HI, clo=BPRP_LO, chi=BPRP_HI,
                                      plo=plo, phi=phi, cut=RANDOM_CUT))
            res[name] = report(name, rows)
        if res.get("binaries") and res.get("singles"):
            mb, sb, _ = res["binaries"]
            ms, ss, _ = res["singles"]
            d, e = mb - ms, (sb ** 2 + ss ** 2) ** 0.5
            print("binaries minus singles: %+.2f%% +- %.2f  (%.1f sigma)\n"
                  % (d, e, abs(d) / e if e else 0))

    print("the six eclipsing giants, in per cent and in units of their own parallax error:")
    ids = ",".join(str(v) for v in GIANTS.values())
    rows = query(op, """
        SELECT s3.source_id, s3.parallax AS plx3, s3.parallax_error AS e3,
               s4.parallax AS plx4, s4.parallax_error AS e4,
               s4.phot_g_mean_mag AS g, s4.bp_rp
        FROM gaiadr3.gaia_source AS s3
        JOIN gaiadr4.gaia_source AS s4 ON s4.source_id = s3.source_id
        WHERE s3.source_id IN (%s)
    """ % ids)
    rev = {str(v): k for k, v in GIANTS.items()}
    pulls = []
    for r in sorted(rows, key=lambda r: -float(r["plx4"])):
        p3, p4 = float(r["plx3"]), float(r["plx4"])
        e = (float(r["e3"]) ** 2 + float(r["e4"]) ** 2) ** 0.5
        pull = (p3 - p4) / e
        pulls.append(pull)
        print("  TIC %-11s G %5.2f  plx3 %6.3f +- %.3f  plx4 %6.3f +- %.3f  "
              "%+6.2f%%  pull %+5.2f"
              % (rev.get(r["source_id"], "?"), float(r["g"]), p3, float(r["e3"]),
                 p4, float(r["e4"]), 100 * (p3 - p4) / p4, pull))
    if pulls:
        print("  %d read; pull mean %+.2f, rms %.2f" %
              (len(pulls), sum(pulls) / len(pulls),
               (sum(x * x for x in pulls) / len(pulls)) ** 0.5))
        print("  (a pull near 1 means the shift is the size of the quoted error and "
              "carries no information about the orbit fit)")
