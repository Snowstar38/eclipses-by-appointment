"""Gaia DR3 field cones and DR4-to-DR3 match verification on ESA TAP."""
from shared import *
import hashlib,requests,io,time

def query(q):
    cache.mkdir(exist_ok=True,parents=True)
    p=cache/(hashlib.sha256(q.encode()).hexdigest()+'.csv')
    if not p.exists():
        for i in range(4):
            try:
                r=requests.post("https://gea.esac.esa.int/tap-server/tap/sync",
                 data=dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=q, MAXREC=1000000),timeout=90)
                r.raise_for_status()
                if "source_id" not in r.text[:200]:
                    raise ValueError(r.text[:500])
                p.write_bytes(r.content)
                break
            except Exception as e:
                print(e,flush=True)
                if i==3:raise
                time.sleep(3*i+2)
    return rows(p)

def cones(batch):
    cond = [
        f"1=CONTAINS(POINT('ICRS',g.ra,g.dec),CIRCLE('ICRS',{x['ra_deg']},{x['dec_deg']},0.01666666666667))"
        for x in batch
    ]
    return query("""SELECT g.source_id,g.ra,g.dec,g.phot_g_mean_mag,g.bp_rp,g.pmra,g.pmdec,g.ruwe
FROM gaiadr3.gaia_source AS g WHERE """+" OR ".join(cond))

def gaia4(batch):
    ids=",".join(x['dr4_id'] for x in batch)
    return query("SELECT dr3_source_id,source_id,angular_distance,magnitude_difference,probable_match FROM gaiadr4.dr3_neighbourhood WHERE source_id IN ("+ids+")")

if __name__=='__main__':
    targets=get_targets()
    print("Gaia DR3 cone centers",len(targets))
    allrows={}
    for i in range(0,len(targets),50):
        for row in cones(targets[i:i+50]):
            allrows[row["source_id"]]=row
        print(i,len(allrows),flush=True)
    write("gaia.csv",[allrows[k] for k in sorted(allrows)])
    print("DR4 IDs absent from cones:",[t["tic"] for t in targets if t["dr4_id"] not in allrows])
    matches=[]
    for i in range(0,len(targets),400):
        matches.extend(gaia4(targets[i:i+400]))
    write("crossmatch.csv",sorted(matches,key=lambda x:(x["source_id"],float(x["angular_distance"]))))
    x=next(r for r in targets if r['tic']=='320524760')
    q=f"""SELECT g.source_id,g.ra,g.dec,g.phot_g_mean_mag,g.bp_rp,g.pmra,g.pmdec,g.ruwe FROM gaiadr3.gaia_source AS g WHERE
1=CONTAINS(POINT('ICRS',g.ra,g.dec),CIRCLE('ICRS',{x['ra_deg']},{x['dec_deg']},0.03333333333333))"""
    write("wide320524760.csv",query(q))
