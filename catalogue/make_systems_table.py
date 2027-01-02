"""Build the master table of every accepted eclipsing system.

Writes catalogue/systems-table.csv (one row per accepted system, 10,458 rows at
the time of writing) and catalogue/systems-table.pdf (the same table, landscape,
with a header page). Every value is copied from a file already in this
repository; nothing is queried online and nothing is imputed. Where the
repository holds no value, the cell is left empty. The `*_source` columns name
the file each value was taken from.

reviews/duet-findings/host-table/period-corrections.csv carries the periods and
durations a later re-analysis replaced; those rows show the new value and a note
naming the old one. A correction names the value it replaces, and the build stops
if a row no longer resolves to it.

reviews/2026-12-30-appointment-book/second-eclipses.csv and periods.csv fill the
second-eclipse depth where the review sheets left it empty.

Run from the repository root:

    python3 catalogue/make_systems_table.py

Needs Python 3 and reportlab (for the PDF only).
"""
import csv, glob, html, json, os, re, collections, sys

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
OUT_CSV = 'catalogue/systems-table.csv'
OUT_PDF = 'catalogue/systems-table.pdf'


def iglob(pattern):
    """Sorted glob matches with forward slashes, so the `*_source` columns read
    the same whichever platform builds the table."""
    return sorted(f.replace(os.sep, '/') for f in glob.glob(pattern, recursive=True))


def rows(path):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh))


def num(s):
    """First plain number in a string, or None."""
    if s is None:
        return None
    m = re.search(r'-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?', str(s))
    return float(m.group(0)) if m else None


def fmt(v, nd):
    if v is None or v == '':
        return ''
    try:
        return f'{float(v):.{nd}f}'.rstrip('0').rstrip('.') if nd > 0 else f'{float(v):.0f}'
    except ValueError:
        return str(v)


acc = rows('accepted-systems.csv')
reg = {r['review_id']: r for r in rows('scientific-review-register.csv')}

# ---------------------------------------------------------------- Table A1 (paper)
paper = open('paper.html', encoding='utf-8').read()


def paper_table(caption):
    pos = paper.find(caption)
    end = paper.find('</table>', pos)
    out = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', paper[pos:end], re.S):
        out.append([html.unescape(re.sub('<[^>]+>', '', c)).strip()
                    for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', tr, re.S)])
    hdr = out[0]
    return {r[0]: dict(zip(hdr, r)) for r in out[1:] if r and r[0].startswith('A')}


A1a = paper_table('Table A1a.')
A1b = paper_table('Table A1b.')
A1c = paper_table('Table A1c.')
A1d = paper_table('Table A1d.')

ORIGIN = {
    'App': ('Appointment windows', 'Eclipses by appointment: TESS checked at the conjunctions predicted by a Gaia DR3 spectroscopic orbit'),
    'Fold': ('Gaia-orbit period fold', 'Gaia-orbit period fold at P < 20 d'),
    'Batch': ('Gaia-orbit period fold', 'Gaia-orbit period fold at G 10-11.5, run in batch, then per-object re-analysis'),
    'MD': ('Other targeted searches', 'Nearby M-dwarf transit search'),
    'Ast': ('Edge-on Gaia astrometric orbit', 'Near-edge-on Gaia DR3 astrometric orbit'),
}

METHOD = {
    'Gaia spectroscopic-orbit period fold': 'Gaia-orbit period fold',
    'Gaia DR4 spectroscopic-orbit period fold': 'Gaia-orbit period fold',
    'Archival photometric screening of short Gaia spectroscopic orbits': 'Gaia-orbit period fold',
    'conjunction_windows': 'Appointment windows',
    'Gaia DR4 conjunction windows, astrometric orbits': 'Appointment windows',
    'Gaia DR4 conjunction windows, stacked': 'Appointment windows',
    'Gaia DR4 spectroscopic conjunction windows': 'Appointment windows',
    'Gaia spectroscopic conjunction windows': 'Appointment windows',
    'Faint-band conjunction and raw-event screening': 'Appointment windows',
    'Gaia epoch photometry at spectroscopic conjunctions': 'Appointment windows',
    'Gaia epoch photometry with wider eclipse windows': 'Appointment windows',
    'Period-free dip screening': 'Period-free dip screening',
    'Blind eclipse search of Gaia DR4 orbits, pairs inside wide systems': 'Period-free dip screening',
    'Re-measurement of unpromoted SPOC two-minute threshold-crossing events': 'Unpromoted TESS pipeline detections',
    'Re-measurement of unpromoted TESS-SPOC full-frame threshold-crossing events': 'Unpromoted TESS pipeline detections',
    'Eclipse search of ground-survey spectroscopic binaries': 'Ground-survey spectroscopic binaries',
    'Photometric screening of Gaia radial-velocity scatter targets': 'Gaia radial-velocity scatter targets',
    'Difference-image attribution of field variability': 'Other targeted searches',
}
METHOD_DETAIL_FIX = {'conjunction_windows': 'Gaia spectroscopic conjunction windows (G 11-11.5, P 20-60 d)'}

CATEGORY_TEXT = [
    ('Appointment windows', 'A Gaia DR3 or DR4 spectroscopic orbit predicts when an eclipse can happen (the conjunctions); TESS (or Gaia epoch photometry) is checked at those times. Includes the faint-band conjunction and raw-event screen.'),
    ('Gaia-orbit period fold', 'TESS light curves of stars with a Gaia DR3 or DR4 spectroscopic orbit are folded on the Gaia period and searched for repeating dips.'),
    ('Edge-on Gaia astrometric orbit', 'Stars whose Gaia DR3 astrometric orbit is close to edge-on, searched for eclipses.'),
    ('Period-free dip screening', 'Repeated dips found without assuming a period (mixed-method harvest, and the search for close pairs inside wide Gaia DR4 systems), then followed up individually.'),
    ('Unpromoted TESS pipeline detections', 'SPOC two-minute and TESS-SPOC full-frame threshold-crossing events that the pipelines never promoted to TOIs, re-measured in independent photometry.'),
    ('Ground-survey spectroscopic binaries', 'Spectroscopic binaries from LAMOST, APOGEE, GALAH, RAVE and Gaia-ESO with no Gaia orbit under 60 d, searched in TESS.'),
    ('Gaia radial-velocity scatter targets', 'Stars flagged by large scatter in their Gaia radial velocities, screened in TESS.'),
    ('Other targeted searches', 'Nearby M-dwarf transit searches, and eclipses reassigned to a neighbouring star by difference imaging.'),
]

# ---------------------------------------------------------------- Gaia source IDs (host-level tables only)
HOST_GAIA = [
    ('claim-adjudication.csv', 'tic', 'gaia_dr3'),
    ('reviews/2026-11-05-next100/accepted-ledger.csv', 'tic', 'gaia_dr3'),
    ('period-free-review.csv', 'tic', 'gaia_dr3'),
    ('reviews/2026-11-24-shared-stars/spectroscopic-overlap.csv', 'tic', 'gaia_dr3'),
    ('reviews/duet-findings/novelty/chopard-september-overlap.csv', 'tic', 'gaia_id'),
    ('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv', 'tic', 'source_id'),
    ('reviews/duet-findings/gaia-geometry/gaia-vs-eclipse.csv', 'tic', 'gaia_source'),
    ('reviews/duet-findings/circularisation/duet-teff-secondaries.csv', 'tic', 'gaia_dr3'),
    ('reviews/duet-findings/timing/gaia-ruwe-r-systems.csv', 'tic', 'source_id'),
]
tics = {a['tic'] for a in acc}
t2s = collections.defaultdict(collections.Counter)
for f, tk, sk in HOST_GAIA:
    for x in rows(f):
        t, s = x[tk].strip(), x[sk].strip()
        if f.endswith('gaia-ruwe-r-systems.csv') and (num(x.get('sep_arcsec')) is None or num(x['sep_arcsec']) > 1.5):
            continue
        if t in tics and s.isdigit():
            t2s[t][s] += 1


r2s = collections.defaultdict(collections.Counter)
for f, sk in [('reviews/duet-findings/gaia-errors/fable51-nss-appointments.csv', 'source_id'),
              ('reviews/duet-findings/gaia-errors/gaia-period-pulls.csv', 'sid')]:
    for x in rows(f):
        if x[sk].strip().isdigit():
            r2s[x['review_id']][x[sk].strip()] += 1


# Gaia DR3 orbit rows saved with each system's review evidence (reviews/<batch>/evidence/<TIC>/gaia-nss.json)
e2s = collections.defaultdict(collections.Counter)
for f in iglob('reviews/**/evidence/*/gaia-nss.json'):
    t = f.split('/')[-2]
    if t not in tics:
        continue
    try:
        d = json.load(open(f))
    except Exception:
        continue
    for x in (d if isinstance(d, list) else [d]):
        if isinstance(x, dict) and str(x.get('source_id', '')).isdigit():
            e2s[t][str(x['source_id'])] += 1


# TIC -> Gaia DR3 cross-match for rows no repository table identifies (catalogue/tic-gaia-dr3-crossmatch.csv):
# TIC 8.2's DR2 id carried to DR3 through gaiadr3.dr2_neighbourhood, or a cone at the TIC position where TIC has no DR2 id
x2s = {}
for x in rows('catalogue/tic-gaia-dr3-crossmatch.csv'):
    if x['source_id'].strip().isdigit():
        x2s[(x['review_id'].strip(), x['tic'].strip())] = x['source_id'].strip()


def gaia_id(a):
    if a['gaia_dr3'].strip():
        return a['gaia_dr3'].strip()
    c = t2s.get(a['tic'])
    if not c:
        c = r2s.get(a['review_id'])
    if not c:
        c = e2s.get(a['tic'])
    if c and len(c) == 1:
        return next(iter(c))
    return '' if c else x2s.get((a['review_id'], a['tic']), '')


# ---------------------------------------------------------------- Gaia orbit rows, keyed by source_id
nss = {}


def add_nss(sid, period, ecc, kind, k1, src):
    if not sid or not str(sid).isdigit() or num(period) is None:
        return
    nss.setdefault(str(sid), dict(P=num(period), e=num(ecc), type=kind or '', K1=num(k1), src=src))


# The solution each system's own review used comes first; other DR3 tables (DR4 files left out) fill the rest.
for f in iglob('reviews/**/gaia-nss.json'):
    try:
        d = json.load(open(f))
    except Exception:
        continue
    for x in (d if isinstance(d, list) else [d]):
        if isinstance(x, dict):
            add_nss(x.get('source_id'), x.get('period'), x.get('eccentricity'), x.get('nss_solution_type'), x.get('semi_amplitude_primary'), f)
for f in iglob('**/*.csv'):
    if f.startswith(('reviews/2026-12-20-orbit-recheck/', 'reviews/2026-12-20-next-400/', 'reviews/2026-12-20-next-400-second-look/', 'reviews/2026-12-20-second-look-screen/', 'reviews/2026-12-23-long-appointments/', 'reviews/2026-12-24-stacked-appointments/', 'reviews/2026-12-25-edge-on-appointments/', 'reviews/2026-12-26-wide-appointments/', 'reviews/2026-12-28-hidden-pairs/', 'reviews/2026-12-28-more-hidden-pairs/', 'reviews/2026-12-29-fainter-pairs/', 'reviews/2026-12-31-loose-appointments/', 'reviews/2027-01-01-waiting-room/', 'reviews/duet-findings/faint-giants/wide-giants-fits.csv', 'reviews/duet-findings/gaia-geometry/epoch-acceleration-short-orbit-controls')) or 'release-sha256' in f or f.startswith('catalogue/') or 'dr4' in f.lower():
        continue
    try:
        with open(f, encoding='utf-8-sig', errors='replace', newline='') as fh:
            r = csv.DictReader(fh)
            h = r.fieldnames or []
            sk = next((k for k in h if k in ('source_id', 'gaia_dr3', 'gaia_source_id')), None)
            if not sk or 'period' not in h or not ('eccentricity' in h or 'nss_solution_type' in h):
                continue
            # A file without a solution-type column that carries t_periastron, e and K1 only (no K2) is an SB1 solution.
            sb1 = 'nss_solution_type' not in h and {'t_periastron', 'eccentricity', 'semi_amplitude_primary'} <= set(h) \
                and 'semi_amplitude_secondary' not in h
            for x in r:
                add_nss(x[sk].strip(), x['period'], x.get('eccentricity'), x.get('nss_solution_type') or ('SB1' if sb1 else ''),
                        x.get('semi_amplitude_primary'), f)
    except (UnicodeDecodeError, csv.Error):
        continue
gve = {r['review_id']: r for r in rows('reviews/duet-findings/gaia-geometry/gaia-vs-eclipse.csv')}

# ---------------------------------------------------------------- photometry, keyed by TIC
tmag, gmag = {}, {}
for f, tk, col, store in [
    ('reviews/2027-01-01-waiting-room/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2027-01-01-waiting-room/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-31-loose-appointments/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-31-loose-appointments/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-29-fainter-pairs/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-29-fainter-pairs/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-28-more-hidden-pairs/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-28-more-hidden-pairs/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-28-hidden-pairs/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-28-hidden-pairs/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-26-wide-appointments/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-26-wide-appointments/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-25-edge-on-appointments/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-25-edge-on-appointments/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-24-stacked-appointments/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-24-stacked-appointments/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-23-long-appointments/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-23-long-appointments/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-20-second-look-screen/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-20-second-look-screen/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-20-orbit-recheck/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-20-orbit-recheck/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-12-19-dr4-adjudication/host-stars.csv', 'tic', 'tess_mag', tmag),
    ('reviews/2026-12-19-dr4-adjudication/host-stars.csv', 'tic', 'gaia_g_mag', gmag),
    ('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv', 'tic', 'Tmag', tmag),
    ('reviews/2026-11-24-fable-paired-review/fable-inputs/candidates.csv', 'tic', 'tmag', tmag),
    ('reviews/2026-11-24-fable-paired-review/fable-inputs/candidates-ffi.csv', 'tic', 'tmag', tmag),
    ('reviews/duet-findings/host-table/qlp-deblending.csv', 'tic', 'Tmag', tmag),
    ('reviews/duet-findings/masses/tic-records.csv', 'ID', 'Tmag', tmag),
    ('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv', 'tic', 'phot_g_mean_mag', gmag),
    ('magnitude-review.csv', 'tic', 'gaia_g', gmag),
    ('bright73-review.csv', 'tic', 'gaia_g', gmag),
    ('bright-followup-review.csv', 'tic', 'gaia_g', gmag),
    ('remaining-screened-review.csv', 'tic', 'gaia_g', gmag),
    ('reviews/duet-findings/circularisation/duet-teff-secondaries.csv', 'tic', 'g_mag', gmag),
    ('reviews/duet-findings/masses/tic-records.csv', 'ID', 'GAIAmag', gmag),
]:
    for x in rows(f):
        v = num(x.get(col))
        if v is not None and x[tk].strip() in tics:
            store.setdefault(x[tk].strip(), (v, f))
for x in rows('reviews/duet-findings/timing/gaia-ruwe-r-systems.csv'):
    if num(x.get('sep_arcsec')) is not None and num(x['sep_arcsec']) <= 1.5 and num(x.get('phot_g_mean_mag')) is not None:
        gmag.setdefault(x['tic'], (num(x['phot_g_mean_mag']), 'reviews/duet-findings/timing/gaia-ruwe-r-systems.csv'))
for x in rows('CHECKCARD.csv'):
    if x['mag_band'] == 'T' and num(x['mag']) is not None and x['TIC'] in tics:
        tmag.setdefault(x['TIC'], (num(x['mag']), 'CHECKCARD.csv'))

# ---------------------------------------------------------------- eclipse measurements
by_tic = collections.defaultdict(dict)
for f in ['appointments-review.csv', 'gap-review.csv', 'magnitude-review.csv', 'bright73-review.csv',
          'bright-followup-review.csv', 'remaining-screened-review.csv', 'faint-band-review.csv', 'period-free-review.csv']:
    for x in rows(f):
        if num(x.get('period_days')) is None:
            continue
        if x['tic'] in by_tic and 'P' in by_tic[x['tic']]:
            continue
        by_tic[x['tic']].update(P=num(x['period_days']), D=num(x.get('depth_ppt')), src=f)
# Per-batch review results (only rows whose own verdict is confirmed or probable)
P_COLS = ('period_days', 'period_d', 'phot_period_d', 'representative_eclipse_period_days')
D_COLS = ('depth_ppt', 'depth_median_ppt', 'raw_depth_median_ppt')
V_COLS = ('physical_verdict', 'physical_tier', 'tier')
for f in iglob('reviews/**/RESULTS.csv'):
    for x in rows(f):
        verdict = next((x[c] for c in V_COLS if x.get(c)), '').upper()
        if not ('CONFIRMED' in verdict or 'PROBABLE' in verdict):
            continue
        p = next((num(x[c]) for c in P_COLS if num(x.get(c)) is not None), None)
        t = (x.get('tic') or '').strip()
        if p is None or t not in tics or 'P' in by_tic.get(t, {}):
            continue
        by_tic[t].update(P=p, D=next((num(x[c]) for c in D_COLS if num(x.get(c)) is not None), None), src=f)
for f in iglob('reviews/**/evidence/*/fit-results.json'):
    t = os.path.basename(os.path.dirname(f))
    if t not in tics or 'P' in by_tic.get(t, {}):
        continue
    try:
        p = json.load(open(f)).get('ephemeris', {}).get('P')
    except Exception:
        continue
    if num(p) is not None:
        by_tic[t].update(P=num(p), D=None, src=f)
returned = {x['review_id']: x for x in rows('returned-review.csv')}

HOST_TABLES = {}
for f, pk in [('reviews/2026-11-22-eclipse-review/host-stars.csv', 'adopted_period_days'),
              ('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv', 'adopted_period_days'),
              ('reviews/2026-11-24-gaia-epoch-review/host-stars.csv', 'adopted_period_days'),
              ('reviews/2026-11-24-expanded-search/host-stars.csv', 'period_days'),
              ('reviews/2026-11-24-fable-paired-review/host-stars.csv', 'period_days'),
              ('reviews/2026-11-24-fable-shortlist/host-stars.csv', 'period_days'),
              ('reviews/2026-11-24-mixed-method-154/host-stars.csv', 'period_days'),
              ('reviews/2026-12-06-dr4-orbit-fold/host-stars.csv', 'period_days'),
              ('reviews/2026-12-13-dr4-orbit-fold/host-stars.csv', 'period_days'), ('reviews/2026-12-18-eclipse-review/host-stars.csv', 'period_days'), ('reviews/2026-12-19-dr4-adjudication/host-stars.csv', 'period_days'), ('reviews/2026-12-20-orbit-recheck/host-stars.csv', 'period_days'), ('reviews/2026-12-20-second-look-screen/host-stars.csv', 'period_days'), ('reviews/2026-12-23-long-appointments/host-stars.csv', 'period_days'), ('reviews/2026-12-24-stacked-appointments/host-stars.csv', 'period_days'), ('reviews/2026-12-25-edge-on-appointments/host-stars.csv', 'period_days'), ('reviews/2026-12-26-wide-appointments/host-stars.csv', 'period_days'), ('reviews/2026-12-28-hidden-pairs/host-stars.csv', 'period_days'), ('reviews/2026-12-28-more-hidden-pairs/host-stars.csv', 'period_days'), ('reviews/2026-12-29-fainter-pairs/host-stars.csv', 'period_days'), ('reviews/2026-12-31-loose-appointments/host-stars.csv', 'period_days'), ('reviews/2027-01-01-waiting-room/host-stars.csv', 'period_days')]:
    for x in rows(f):
        HOST_TABLES[x['review_id']] = (x, pk, f)

REPORT_P = re.compile(r'(?<![A-Za-z])P\s*=\s*(\d+\.\d+)\s*(?:\+/-|±)')
REPORT_P_SKIP = re.compile(r'Gaia|Secondary|secondary|SB1|SB2|orbit|stricter')


def report_period(text):
    """First eclipse period quoted as 'P = x +/- y' in a single-object review report,
    skipping Gaia, secondary and alternative-mask periods. Checked against the
    structured tables for 485 reports that also have one: all agree within 0.2%."""
    for m in REPORT_P.finditer(text):
        if not REPORT_P_SKIP.search(text[max(0, m.start() - 25):m.start()]):
            return m.group(1)
    return None
REPORT_D = re.compile(r'Median trapezoid depth\s+(\d+(?:\.\d+)?)\s*ppt')
PPT = re.compile(r'(\d+(?:\.\d+)?(?:\s*[–-]\s*\d+(?:\.\d+)?)?)\s*(?:±\s*\d+(?:\.\d+)?\s*)?ppt')


def a_depth(s):
    """Table A1c depths are in percent; convert to ppt, keeping ranges."""
    s = (s or '').strip()
    if not s:
        return ''
    parts = re.findall(r'\d+(?:\.\d+)?', s)
    if not parts:
        return ''
    vals = [fmt(float(p) * 10, 4) for p in parts[:2]]
    return '–'.join(vals) if re.search(r'[–-]', s) and len(vals) == 2 else vals[0]


def base_measurements(a):
    rid, tic = a['review_id'], a['tic']
    out = dict(P='', Psrc='', D='', D2='', dur='')
    if rid.startswith('A') and rid in A1b:
        p = re.match(r'\s*(\d+(?:\.\d+)?)', A1b[rid].get('P (d)', ''))
        if p:
            out.update(P=p.group(1), Psrc='paper.html Table A1b')
        c = A1c.get(rid, {})
        out.update(D=a_depth(c.get('Depth prim. (%)')), D2=a_depth(c.get('Depth sec. (%)')), dur=c.get('Dur. (h)', ''))
        return out
    if rid in HOST_TABLES:
        x, pk, f = HOST_TABLES[rid]
        out.update(P=fmt(x.get(pk), 8), Psrc=f, D=fmt(x.get('depth_ppt'), 3),
                   D2=fmt(x.get('secondary_depth_ppt'), 3), dur=fmt(x.get('duration_h'), 2))
        return out
    if rid in returned and num(returned[rid]['period_days_reported']) is not None:
        x = returned[rid]
        m, m2 = PPT.search(x['primary_depth_reported']), PPT.search(x['secondary_reported'])
        out.update(P=re.match(r'\s*([\d.]+)', x['period_days_reported']).group(1), Psrc='returned-review.csv',
                   D=m.group(1).replace(' ', '') if m else '', D2=m2.group(1).replace(' ', '') if m2 else '')
        return out
    if tic in by_tic:
        b = by_tic[tic]
        out.update(P=fmt(b['P'], 8), Psrc=b['src'], D=fmt(b['D'], 3))
        return out
    rp = reg.get(rid, {}).get('report', '')
    if rid.startswith('R') and rp and os.path.exists(rp):  # C reports can cover two objects; not used
        t = open(rp, encoding='utf-8', errors='replace').read()
        p, d = report_period(t), REPORT_D.search(t)
        if p:
            out.update(P=p, Psrc=rp, D=d.group(1) if d else '')
            return out
    if rid in gve:
        out.update(P=gve[rid]['eclipse_period_days'].split('|')[0], Psrc='reviews/duet-findings/gaia-geometry/gaia-vs-eclipse.csv')
    return out


# ---------------------------------------------------------------- later refits
# Periods, depths and durations that a later re-analysis replaced. The review
# sheets are dated records and keep their original values; this file carries the
# correction, so the row a reader sees is the current one and the superseded
# value stays recoverable beside it.
CORRECTIONS = {r['review_id']: r for r in rows('reviews/duet-findings/host-table/period-corrections.csv')}
CORRECTED = set()
# Depths of the other eclipse, scaled to the photometry of the listed one.
SECOND_FILES = ['reviews/2026-12-30-appointment-book/second-eclipses.csv',
                'reviews/2026-12-30-appointment-book/periods.csv']
SECONDS = {r['review_id']: (r['table_second_depth_ppt'], f) for f in SECOND_FILES for r in rows(f)}


def measurements(a):
    """The resolved measurements for a row, with any later refit applied.

    A correction names the value it replaces. If the row no longer carries that
    value the correction is stale -- its source file may have been superseded in
    turn -- and applying it silently would hide the disagreement, so it raises.
    """
    out = base_measurements(a)
    if a['review_id'] in SECONDS:
        d2, f = SECONDS[a['review_id']]
        if out['D2'] and f == SECOND_FILES[0]:
            raise SystemExit(f"{a['review_id']}: {f} fills a second depth that the row now has.")
        out['D2'] = d2
    c = CORRECTIONS.get(a['review_id'])
    if not c:
        return out
    was = c['superseded_period_days']
    if was and num(out['P']) is not None and abs(num(out['P']) - num(was)) > 1e-6:
        raise SystemExit(
            f"{a['review_id']}: the correction in period-corrections.csv replaces P = {was} d "
            f"but the row now resolves to {out['P']} d from {out['Psrc']}. Re-check the refit.")
    changed = []
    if c['corrected_period_days']:
        out.update(P=c['corrected_period_days'], Psrc=c['evidence_file'])
        changed.append('period')
    elif c['status'] == 'open':
        # The tabled period is excluded and nothing replaces it, so the column
        # has no value to hold. The note carries what it used to say.
        out.update(P='', Psrc=c['evidence_file'])
    if c['corrected_primary_duration_h']:
        out['dur'] = c['corrected_primary_duration_h']
        changed.append('duration')
    if changed or c['status'] == 'open':
        CORRECTED.add(a['review_id'])
    return out


def correction_note(rid):
    """The note a corrected row carries in the table, or None."""
    c = CORRECTIONS.get(rid)
    if not c or rid not in CORRECTED:
        return None
    if c['status'] == 'open':
        return (f"Period open: the tabled {c['superseded_period_days']} d is excluded and no single period "
                f"fits ({c['evidence_file']})")
    bits = []
    if c['corrected_period_days']:
        u = f" +- {c['period_uncertainty_days']}" if c['period_uncertainty_days'] else ''
        bits.append(f"period refitted to {c['corrected_period_days']}{u} d, superseding {c['superseded_period_days']} d")
    elif c['superseded_period_days']:
        bits.append(f"period {c['superseded_period_days']} d re-checked and kept")
    if c['corrected_primary_duration_h']:
        bits.append(f"duration remeasured to {c['corrected_primary_duration_h']} h")
    text = '; '.join(bits)
    return text[:1].upper() + text[1:] + f" ({c['evidence_file']})"


# ---------------------------------------------------------------- earlier identifications
overlap = {r['house_id']: r for r in rows('reviews/2026-11-24-shared-stars/spectroscopic-overlap.csv')}
THEO_TEXT = {
    'September Table 2; retained in November': "In his September Table 2; kept in his November table",
    'September Table 2; November unconfirmed': "In his September Table 2; moved to his November unconfirmed list",
    'September Table 2; removed under rule A0': "In his September Table 2; removed in November (rule A0)",
    'November B3 addition; house earlier per issue 1': "Added to his November table; he credits this project's earlier identification",
    'November online unconfirmed candidate': "On his November unconfirmed-candidate list",
}

PRIOR = {
    'previously accepted under the historical review standard': (
        'not tabulated',
        'Accepted by Nov 5 after the seven-source screen (VSX, SIMBAD, Gaia DR3 vari_eclipsing_binary, Prsa+2022, IJspeert+2024, Kostov+2025 vetted tables 3-4, ASAS-SN); membership in unvetted machine lists was not recorded'),
    'prior machine-candidate validation': (
        'yes',
        'Earlier unvetted machine candidate: Kostov et al. 2025 table 2 (ML) and/or Gaia DR3 variability classifier; the repo does not record which'),
    'no earlier eclipse candidate found': ('no', 'No earlier eclipse candidate in the sources checked'),
    'no earlier eclipse candidate in the sources checked': ('no', 'No earlier eclipse candidate in the sources checked'),
    'earlier public machine or TESS pipeline detection': ('yes', 'Earlier public machine or TESS pipeline detection'),
    'earlier public TESS pipeline detection': ('pipeline only', 'Earlier public TESS pipeline detection (threshold-crossing event)'),
}
NOV24_PRIOR = {}
for f in ['reviews/2026-11-24-expanded-search/host-stars.csv', 'reviews/2026-11-24-fable-paired-review/host-stars.csv',
          'reviews/2026-11-24-fable-shortlist/host-stars.csv', 'reviews/2026-11-24-mixed-method-154/host-stars.csv',
          'reviews/2026-12-06-dr4-orbit-fold/host-stars.csv', 'reviews/2026-12-13-dr4-orbit-fold/host-stars.csv', 'reviews/2026-12-18-eclipse-review/host-stars.csv', 'reviews/2026-12-19-dr4-adjudication/host-stars.csv', 'reviews/2026-12-20-orbit-recheck/host-stars.csv', 'reviews/2026-12-20-second-look-screen/host-stars.csv', 'reviews/2026-12-23-long-appointments/host-stars.csv', 'reviews/2026-12-24-stacked-appointments/host-stars.csv', 'reviews/2026-12-25-edge-on-appointments/host-stars.csv', 'reviews/2026-12-26-wide-appointments/host-stars.csv', 'reviews/2026-12-28-hidden-pairs/host-stars.csv', 'reviews/2026-12-28-more-hidden-pairs/host-stars.csv', 'reviews/2026-12-29-fainter-pairs/host-stars.csv', 'reviews/2026-12-31-loose-appointments/host-stars.csv', 'reviews/2027-01-01-waiting-room/host-stars.csv']:
    for x in rows(f):
        if x.get('prior_evidence'):
            NOV24_PRIOR[x['review_id']] = x['prior_evidence']

RECHECK = {x['review_id']: x for x in rows('reviews/2027-01-01-earlier-listings/listings.csv')}

WRONG_HOST = {'R1574', 'R1539', 'R1132', 'R1327', 'R1136', 'R1246', 'R1154', 'R1394'}
WRONG_HOST_NOTE = ('Listed host is an evolved star too large for this orbit; the eclipses are most likely on a '
                   'blended companion pair (reviews/duet-findings/README.md). Stays counted.')
UNRECONCILED = {'R682', 'R715', 'R737', 'R786', 'R809', 'R831'}


def build():
    out = []
    for a in acc:
        rid = a['review_id']
        sid = gaia_id(a)
        # method
        if rid.startswith('A'):
            code = A1a.get(rid, {}).get('Origin', '')
            cat, detail = ORIGIN.get(code, ('', ''))
        else:
            sm = reg.get(rid, {}).get('search_method', '')
            cat, detail = METHOD.get(sm, ''), METHOD_DETAIL_FIX.get(sm, sm)
        # Gaia orbit
        g = nss.get(sid)
        gtype = gP = ge = gK = gsrc = ''
        if g:
            gtype, gP, ge, gK, gsrc = g['type'], fmt(g['P'], 5), fmt(g['e'], 3), fmt(g['K1'], 2), g['src']
        elif rid in gve:
            v = gve[rid]
            gtype, gP, ge, gsrc = v['nss_type'], fmt(v['gaia_period_days'], 5), fmt(v['gaia_ecc'], 3), 'reviews/duet-findings/gaia-geometry/gaia-vs-eclipse.csv'
        if rid in HOST_TABLES and HOST_TABLES[rid][2] in ('reviews/2026-12-20-orbit-recheck/host-stars.csv', 'reviews/2026-12-20-second-look-screen/host-stars.csv', 'reviews/2026-12-23-long-appointments/host-stars.csv', 'reviews/2026-12-24-stacked-appointments/host-stars.csv', 'reviews/2026-12-25-edge-on-appointments/host-stars.csv', 'reviews/2026-12-26-wide-appointments/host-stars.csv', 'reviews/2026-12-28-hidden-pairs/host-stars.csv', 'reviews/2026-12-28-more-hidden-pairs/host-stars.csv', 'reviews/2026-12-29-fainter-pairs/host-stars.csv', 'reviews/2026-12-31-loose-appointments/host-stars.csv', 'reviews/2027-01-01-waiting-room/host-stars.csv'):
            h, _, gsrc = HOST_TABLES[rid]
            gtype, gP, ge, gK = h['dr4_solution'], fmt(h['dr4_period_days'], 5), fmt(h['dr4_e'], 3), fmt(h['dr4_K1'], 2)
        m = measurements(a)
        # prior flags
        flag, detail_prior = PRIOR.get(a['claim_basis'], ('', ''))
        if rid in HOST_TABLES and HOST_TABLES[rid][2] == 'reviews/2026-12-20-second-look-screen/host-stars.csv':
            detail_prior = HOST_TABLES[rid][0]['prior_evidence']
        if rid in NOV24_PRIOR:
            detail_prior = NOV24_PRIOR[rid]
        if rid.startswith('A'):
            notes_a = A1d.get(rid, {}).get('Notes', '')
            codes = {c.strip() for c in notes_a.split(';')[0].split(',')}  # leading note codes only
            if 'K' in codes:
                flag, detail_prior = 'yes', 'Kostov et al. 2025 table 2 (unvetted ML list), per paper Table A1 note K'
            else:
                flag = 'no K note'
                detail_prior = 'Paper Table A1 gives no K note (Kostov et al. 2025 table 2); Gaia DR3 classifier membership not recorded'
            if 'TCE' in codes:
                detail_prior += '; also an unvetted SPOC/TESS-SPOC threshold-crossing event (note TCE)'
        if rid in RECHECK:
            x = RECHECK[rid]
            flag = 'no' if x['result'] == 'no earlier listing' else 'yes'
            detail_prior = 'On no earlier list in the January 1, 2027 check' if flag == 'no' else '; '.join(
                f'{k}: {x[c]}' for k, c in (('Published as eclipsing', 'published_as_eclipsing_binary'), ('Candidate list', 'candidate_lists'),
                                            ('Machine list or pipeline', 'machine_lists')) if x[c])
        theo = ''
        if rid in overlap:
            theo = THEO_TEXT.get(overlap[rid]['credit_basis'], overlap[rid]['credit_basis'])
        if rid == 'A73':
            theo = (theo + '; ' if theo else '') + 'His October astrometric search records seven TESS dips on this star'
        notes = []
        cn = correction_note(rid)
        if cn:
            notes.append(cn)
        if m['D2'] and rid in SECONDS:
            notes.append(f'Second-eclipse depth from {SECONDS[rid][1]}')
        if rid in HOST_TABLES and HOST_TABLES[rid][0].get('reference_eclipse') == 'shallower':
            notes.append('Depth and duration in the primary columns describe the shallower eclipse, which sets the epoch')
        if rid in WRONG_HOST:
            notes.append(WRONG_HOST_NOTE)
        if rid in UNRECONCILED:
            notes.append("In Chopard-Vilhem's public September list; overlap not yet reconciled in the text")
        name = A1a.get(rid, {}).get('Name', '') if rid.startswith('A') else ''
        tm = tmag.get(a['tic'])
        if rid.startswith('A') and num(A1a.get(rid, {}).get('T (mag)')) is not None:
            tm = (num(A1a[rid]['T (mag)']), 'paper.html Table A1a')
        gm = gmag.get(a['tic'])
        out.append({
            'row_id': rid,
            'confidence': a['tier'],
            'tic': a['tic'],
            'gaia_dr3_source_id': sid,
            'other_name': name,
            'ra_deg': fmt(a['ra_deg'], 6),
            'dec_deg': fmt(a['dec_deg'], 6),
            'tess_mag': fmt(tm[0], 3) if tm else '',
            'gaia_g_mag': fmt(gm[0], 3) if gm else '',
            'eclipse_period_d': m['P'],
            'primary_depth_ppt': m['D'],
            'secondary_depth_ppt': m['D2'],
            'primary_duration_h': m['dur'],
            'gaia_orbit_type': gtype,
            'gaia_orbit_period_d': gP,
            'gaia_eccentricity': ge,
            'gaia_K1_kms': gK,
            'method_category': cat,
            'method_detail': detail,
            'added': a['release_cohort'],
            'prior_ml_flag': flag,
            'prior_flag_detail': detail_prior,
            'in_chopard_vilhem': theo,
            'notes': '; '.join(notes),
            'evidence': a['evidence'],
            'period_source': m['Psrc'],
            'gaia_orbit_source': gsrc,
        })
    return out


table = build()
assert len(table) == len(acc) == len({r['row_id'] for r in table})
COLS = list(table[0].keys())
with open(OUT_CSV, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=COLS)
    w.writeheader()
    w.writerows(table)

# ---------------------------------------------------------------- summary
tier = collections.Counter(r['confidence'] for r in table)
cats = collections.Counter(r['method_category'] for r in table)
cat_tier = collections.Counter((r['method_category'], r['confidence']) for r in table)
flags = collections.Counter(r['prior_ml_flag'] for r in table)
theo_n = sum(1 for r in table if r['in_chopard_vilhem'])
filled = {c: sum(1 for r in table if r[c]) for c in COLS}
summary = dict(n=len(table), tier=tier, cats=cats, flags=flags, theo=theo_n, filled=filled)
if __name__ == '__main__' and '--quiet' not in sys.argv:
    print(len(table), dict(tier))
    for c, n in cats.most_common():
        print(f'  {c}: {n} ({cat_tier[(c, "confirmed")]} confirmed, {cat_tier[(c, "probable")]} probable)')
    print('prior_ml_flag', dict(flags), 'chopard-vilhem', theo_n)
    print('filled', filled)


# ---------------------------------------------------------------- PDF
def make_pdf():
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

    page = landscape(letter)
    doc = SimpleDocTemplate(OUT_PDF, pagesize=page, leftMargin=0.35 * inch, rightMargin=0.35 * inch,
                            topMargin=0.4 * inch, bottomMargin=0.4 * inch,
                            title='Eclipses by Appointment: all accepted systems', author='Eclipses by Appointment')
    H1 = ParagraphStyle('h1', fontName='Helvetica-Bold', fontSize=16, leading=20, spaceAfter=6)
    H2 = ParagraphStyle('h2', fontName='Helvetica-Bold', fontSize=10.5, leading=13, spaceBefore=5, spaceAfter=2)
    B = ParagraphStyle('b', fontName='Helvetica', fontSize=8, leading=9.1)
    S = ParagraphStyle('s', fontName='Helvetica', fontSize=7.6, leading=9.4)
    C = ParagraphStyle('c', fontName='Helvetica', fontSize=5.4, leading=6.3)
    CB = ParagraphStyle('cb', fontName='Helvetica-Bold', fontSize=5.6, leading=6.6)
    E = html.escape
    story = [Paragraph('Eclipses by Appointment: every accepted eclipsing system', H1)]
    story.append(Paragraph(
        f'<b>Work in progress.</b> This is a snapshot of a working catalogue, not a submitted paper; values may still change. '
        f'Generated from the repository by <font face="Courier">catalogue/make_systems_table.py</font>; the same rows, with '
        f'more columns, are in <font face="Courier">catalogue/systems-table.csv</font>.', B))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        f'<b>{len(table):,} accepted systems: {tier["confirmed"]:,} confirmed and {tier["probable"]:,} probable.</b> '
        'Confirmed means a repeating eclipse localised to the target with a second measurement, sometimes from the same exposures; probable means a '
        'real repeating eclipse with one named limitation (see each row\'s evidence file). Plausible signals and refuted '
        'candidates are not in this table. 644 systems that others had published first are not in it either; reviews/2027-01-01-published-first names them.', B))
    story.append(Paragraph('How each system was found', H2))
    rowsm = [[Paragraph('<b>Method</b>', S), Paragraph('<b>What it means</b>', S), Paragraph('<b>Confirmed</b>', S),
              Paragraph('<b>Probable</b>', S), Paragraph('<b>Total</b>', S)]]
    for c, txt in CATEGORY_TEXT:
        rowsm.append([Paragraph(E(c), S), Paragraph(E(txt), S), cat_tier[(c, 'confirmed')], cat_tier[(c, 'probable')], cats[c]])
    rowsm.append([Paragraph('<b>Total</b>', S), '', tier['confirmed'], tier['probable'], len(table)])
    t = Table(rowsm, colWidths=[1.9 * inch, 6.0 * inch, 0.75 * inch, 0.7 * inch, 0.6 * inch])
    t.setStyle(TableStyle([('FONT', (0, 0), (-1, -1), 'Helvetica', 7.6), ('GRID', (0, 0), (-1, -1), 0.3, colors.grey),
                           ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8edf3')), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                           ('ALIGN', (2, 0), (-1, -1), 'RIGHT')]))
    story.append(t)
    story.append(Paragraph('Was it already flagged by someone else?', H2))
    fl = flags
    story.append(Paragraph(
        f'<b>ML flag</b> (column "ML"): <b>yes</b> ({fl["yes"]:,}) means the star was on a public list before it was added here: published as an '
        f'eclipsing binary, listed as a candidate, named in an unvetted machine list such as table 2 of Kostov et al. (2025), or detected by the '
        f'TESS pipeline. The CSV gives the lists. <b>pipeline only</b> ({fl["pipeline only"]}) means an earlier TESS threshold-crossing event and '
        f'nothing else. <b>no</b> ({fl["no"]:,}) means the star is on none of the lists checked. Every "no", and every system accepted by November 5, '
        f'was checked again on January 1, 2027 (<font face="Courier">reviews/2027-01-01-earlier-listings</font>). Full papers were not searched. '
        f'Every system in the "Unpromoted TESS pipeline detections" category began as an unpromoted SPOC or TESS-SPOC '
        f'threshold-crossing event by construction; the CSV names any further list. '
        f'The catalogue checks counted a match in the vetted tables 3 and 4 of Kostov et al. (2025) as an earlier identification, '
        f'so those systems are not counted here.', B))
    story.append(Spacer(1, 3))
    story.append(Paragraph(
        f'<b>Chopard-Vilhem</b> (column "TCV"): {sum(1 for r in table if r["row_id"] in overlap)} systems overlap Théo Chopard-Vilhem\'s independent survey with the same '
        'method (Zenodo 10.5281/zenodo.22998328 and later versions), taken from '
        '<font face="Courier">reviews/2026-11-24-shared-stars/spectroscopic-overlap.csv</font>. '
        'S = in his September Table 2 (S+ kept in November, Su moved to his unconfirmed list, Sx removed); '
        'N = added to his November table, crediting this project\'s earlier identification; U = on his November unconfirmed list. '
        'Ast = A73, whose dips he also records in his October astrometric search.', B))
    story.append(Paragraph('Columns', H2))
    story.append(Paragraph(
        'ID: row ID used throughout the repository. Conf: C = confirmed, P = probable. TIC, Gaia DR3 source ID. RA/Dec in degrees (J2000). '
        'Tmag: TESS magnitude where the repository records one (G: Gaia G is in the CSV). P: eclipse period in days. '
        'Dep1/Dep2: primary and secondary eclipse depth in parts per thousand (ranges where the source gives a range). '
        'Gaia orbit: Gaia DR3 two-body solution type, period (d) and eccentricity where the repository holds the row. '
        'Method: the category above. ML, TCV: flags above. Note: W = listed host star is too large for the orbit '
        '(eclipses most likely on a blended pair; stays counted); R = in Chopard-Vilhem\'s public September list but not yet '
        "reconciled in the text; F = a later re-analysis replaced this row's period or duration, and its CSV note gives the "
        'superseded value and the file that establishes the new one. The CSV adds names for the A-labelled systems, Gaia G, eclipse duration, Gaia K1, the detailed '
        'method, the date added, the detailed prior-flag text, the evidence file and the file each value came from. '
        'Blank cells mean the repository holds no value for that system; nothing is imputed.', B))
    story.append(Paragraph('Not in this table', H2))
    story.append(Paragraph(
        'Four eclipsing evolved stars proposed in Duet\'s findings (TIC 195525295, 398571726, 409052032, 273812442) are not yet '
        'counted. Plausible signals (29 in the orbit-informed archive, 69 in the period-free review) are excluded.', B))
    story.append(PageBreak())

    hdr = ['ID', 'Conf', 'TIC', 'Gaia DR3', 'RA', 'Dec', 'Tmag', 'P (d)', 'Dep1', 'Dep2',
           'Gaia orbit', 'Gaia P', 'e', 'Method', 'ML', 'TCV', 'Note']
    TCV = {
        "In his September Table 2; kept in his November table": 'S+',
        "In his September Table 2; moved to his November unconfirmed list": 'Su',
        "In his September Table 2; removed in November (rule A0)": 'Sx',
        "Added to his November table; he credits this project's earlier identification": 'N',
        "On his November unconfirmed-candidate list": 'U',
    }
    SHORT = {'Appointment windows': 'Appointment', 'Gaia-orbit period fold': 'Gaia fold',
             'Edge-on Gaia astrometric orbit': 'Astrometric', 'Period-free dip screening': 'Period-free',
             'Unpromoted TESS pipeline detections': 'Unpromoted TCE', 'Ground-survey spectroscopic binaries': 'Ground SB',
             'Gaia radial-velocity scatter targets': 'RV scatter', 'Other targeted searches': 'Other'}
    GTYPE = {'OrbitalTargetedSearchValidated': 'OrbitalTSV', 'AstroSpectroSB1': 'AstroSB1'}
    ML = {'yes': 'yes', 'no': 'no', 'not tabulated': 'n.t.', 'no K note': 'no K', 'pipeline only': 'TCE'}

    def short_p(s, n=10):
        return s if len(s) <= n else (fmt(s, 6) if num(s) is not None and '–' not in s else s[:n])

    data = [hdr]
    for r in table:
        th = r['in_chopard_vilhem']
        tcv = TCV.get(th.split('; His October')[0], '') if th else ''
        if r['row_id'] == 'A73':
            tcv = (tcv + ' ' if tcv else '') + 'Ast'
        note = (('W' if r['row_id'] in WRONG_HOST else '') + ('R' if r['row_id'] in UNRECONCILED else '')
                + ('F' if r['row_id'] in CORRECTED else ''))
        data.append([r['row_id'], 'C' if r['confidence'] == 'confirmed' else 'P', r['tic'], r['gaia_dr3_source_id'],
                     fmt(r['ra_deg'], 4), fmt(r['dec_deg'], 4), r['tess_mag'], short_p(r['eclipse_period_d'], 11),
                     short_p(r['primary_depth_ppt'], 9), short_p(r['secondary_depth_ppt'], 9),
                     GTYPE.get(r['gaia_orbit_type'], r['gaia_orbit_type']), r['gaia_orbit_period_d'], r['gaia_eccentricity'],
                     SHORT.get(r['method_category'], r['method_category']), ML.get(r['prior_ml_flag'], r['prior_ml_flag']), tcv, note])
    widths = [0.42, 0.3, 0.62, 1.13, 0.55, 0.55, 0.42, 0.72, 0.55, 0.5, 0.65, 0.55, 0.35, 0.8, 0.35, 0.38, 0.32]
    tbl = Table(data, colWidths=[w * inch for w in widths], repeatRows=1)
    style = [('FONT', (0, 0), (-1, -1), 'Helvetica', 5.9), ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 6.2),
             ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dde4ee')), ('LINEBELOW', (0, 0), (-1, 0), 0.6, colors.black),
             ('TOPPADDING', (0, 0), (-1, -1), 0.6), ('BOTTOMPADDING', (0, 0), (-1, -1), 0.6),
             ('LEFTPADDING', (0, 0), (-1, -1), 1.6), ('RIGHTPADDING', (0, 0), (-1, -1), 1.6)]
    for i in range(2, len(data), 2):
        style.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor('#f3f5f8')))
    tbl.setStyle(TableStyle(style))
    story.append(tbl)

    def footer(canvas, d):
        canvas.saveState()
        canvas.setFont('Helvetica', 6.5)
        canvas.drawString(0.35 * inch, 0.22 * inch, 'Eclipses by Appointment: all accepted systems (work in progress)')
        canvas.drawRightString(page[0] - 0.35 * inch, 0.22 * inch, f'page {d.page}')
        canvas.restoreState()
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == '__main__' and '--no-pdf' not in sys.argv:
    make_pdf()
