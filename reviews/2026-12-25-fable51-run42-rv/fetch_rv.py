"""Pull Gaia DR4 epoch radial velocities for a list of sources from ESA's bulk CDN.

    python fetch_rv.py            # ids.csv (label,source_id) -> <label>.csv here

`pick.py` maps each source_id to its HEALPix region file(s) of RvsEpochParametersSingle
(listing in ls_RvsEpochParametersSingle.txt). Each file is opened over HTTP and only
the columns below are range-read, then filtered on source_id. A label whose csv already
exists is skipped, so the script resumes."""
import csv, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import fsspec, pyarrow.parquet as pq, pyarrow.compute as pc, pyarrow.csv as pcsv, pyarrow as pa
CDN = "https://cdn.gea.esac.esa.int/Gaia/gdr4/Spectroscopy/RvsEpochParametersSingle/"
COLS = ["source_id", "transit_id", "obs_time_rv", "radial_velocity", "radial_velocity_error",
        "rv_validity_flag", "rv_invalid_reason", "radial_velocity_status", "rv_assumed_sb2",
        "rv_outlier_probability", "outlier_status", "rad_vel_bary_corr", "rv_systematic_corr",
        "expected_sig_to_noise", "grvs_mag"]
HERE = os.path.dirname(os.path.abspath(__file__))
ids = {l.split(',')[0]: int(l.split(',')[1]) for l in open(os.path.join(HERE, 'ids.csv')).read().split() if l}
want = subprocess.run([sys.executable, os.path.join(HERE, 'pick.py'), os.path.join(HERE, 'ls_RvsEpochParametersSingle.txt'),
                       os.path.join(HERE, 'ids.csv')], capture_output=True, text=True).stdout.splitlines()
jobs = {}
for line in want:
    rel, size, labs = line.split('\t'); jobs[rel] = [l for l in labs.split() if not os.path.exists(os.path.join(HERE, l + '.csv'))]
jobs = {k: v for k, v in jobs.items() if v}
fs = fsspec.filesystem('http', headers={'User-Agent': 'house-gaia/1.0'})
parts = {}
def one(rel):
    for attempt in range(4):
        try:
            t0 = time.time()
            t = pq.ParquetFile(fs.open(CDN + rel.lstrip('./'), block_size=8 * 2**20)).read(columns=COLS)
            out = {}
            for lab in jobs[rel]:
                out[lab] = t.filter(pc.equal(t['source_id'], ids[lab]))
            print('%s  %d rows read, %s in %.0f s' % (rel.split('/')[-1], t.num_rows, {k: v.num_rows for k, v in out.items()}, time.time() - t0), flush=True)
            return out
        except Exception as e:
            err = e; time.sleep(5 * (attempt + 1))
    print('FAIL', rel, err, flush=True); return {}
with ThreadPoolExecutor(4) as ex:
    for out in ex.map(one, list(jobs)):
        for lab, tb in out.items(): parts.setdefault(lab, []).append(tb)
for lab, tbs in parts.items():
    tb = pa.concat_tables(tbs)
    if tb.num_rows: pcsv.write_csv(tb, os.path.join(HERE, lab + '.csv'))
    print(lab, tb.num_rows, 'epochs')
