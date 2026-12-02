"""Check that every column asked for exists in AIP's gaiadr3.gaia_source."""
import io, sys, time, requests
import numpy as np
from astropy.io.votable import parse_single_table
TAP = "https://gaia.aip.de/tap/sync"
COLS = ("source_id,ra,dec,parallax,parallax_error,pmra,pmdec,ruwe,astrometric_excess_noise,"
        "astrometric_excess_noise_sig,astrometric_params_solved,non_single_star,"
        "phot_g_mean_mag,bp_rp,grvs_mag,grvs_mag_error,"
        "radial_velocity,radial_velocity_error,rv_nb_transits,rv_nb_deblended_transits,"
        "rv_visibility_periods_used,rv_expected_sig_to_noise,rv_renormalised_gof,"
        "rv_chisq_pvalue,rv_time_duration,rv_amplitude_robust,rv_template_teff,"
        "rv_template_logg,rv_template_fe_h,rv_atm_param_origin,rv_method_used,vbroad,vbroad_error")
def q(adql, tries=6):
    for a in range(tries):
        r = requests.post(TAP, data={"REQUEST": "doQuery", "LANG": "ADQL", "QUERY": adql}, timeout=300)
        if r.status_code == 200 and 'QUERY_STATUS" value="OK"' in r.text:
            t = parse_single_table(io.BytesIO(r.content)).to_table()
            return [{c: ("" if np.ma.is_masked(row[c]) else row[c])
                     for c in t.colnames if t[c].ndim == 1} for row in t]
        print("retry", r.status_code, r.text[:300].replace(chr(10), " "), file=sys.stderr)
        time.sleep(15 * (a + 1))
    raise RuntimeError("TAP never answered")
if __name__ == "__main__":
    rows = q(f"SELECT TOP 2 {COLS} FROM gaiadr3.gaia_source WHERE source_id = 1961722983854320896")
    for k, v in rows[0].items():
        print(f"{k:34s} {v}")
