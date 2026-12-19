from fetch import targets
from pathlib import Path
import requests

extra = dict(tic="209135578", ra_deg="288.5748", dec_deg="11.7244")


def cones(batch, i):
    cond = [
        f"1=CONTAINS(POINT('ICRS',g.ra,g.dec),CIRCLE('ICRS',{x['ra_deg']},{x['dec_deg']},0.01666666666667))"
        for x in batch
    ]
    query = """SELECT g.source_id,g.ra,g.dec,g.phot_g_mean_mag,g.bp_rp,g.pmra,g.pmdec,g.ruwe
FROM gaiadr3.gaia_source AS g WHERE """ + " OR ".join(
        cond
    )
    r = requests.post(
        "https://gea.esac.esa.int/tap-server/tap/sync",
        data=dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=query, MAXREC=1000000),
        timeout=90,
    )
    print(i, len(batch), r.status_code, len(r.content), r.text[:250], flush=True)
    if r.status_code == 200 and "source_id" in r.text[:140]:
        Path("fields%d.csv" % i).write_bytes(r.content)
        return True
    r.raise_for_status()
    raise RuntimeError("Unexpected response from ESA TAP")


if __name__ == "__main__":
    if cones([extra] + targets[:10], 0):
        for i in range(10, len(targets), 50):
            if not Path("fields%d.csv" % i).exists():
                cones(targets[i : i + 50], i)
