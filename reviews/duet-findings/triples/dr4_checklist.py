"""What Gaia DR4 (2 December 2026) can test, one row per system: the Gaia DR3 source id (from
catalogue/systems-table.csv), what to look up in DR4, the prediction already in this repository, and the file it
comes from. Run from the repository root:  python3 reviews/duet-findings/triples/dr4_checklist.py
Writes triples/dr4-checklist.csv."""
import csv

ROWS = [
    # id, DR4 product, prediction, file
    ('A95', 'epoch RVs (systemic velocity of the eclipsing pair)', 'light-travel tertiary at 541.2 d: systemic velocity swings 16.9 km/s across DR4, highest 2017.09, lowest 2016.45, then every 1.48 yr', 'triples/dr4-gamma-predictions-output.txt'),
    ('A119', 'epoch RVs; the 601.2-d astrometric orbit refitted', 'systemic swing of 19.6 km/s or more across DR4, extremes at 2015.43 and 2019.90 (sign unknown)', 'triples/dr4-gamma-predictions-output.txt'),
    ('R630', 'epoch RVs', 'systemic swing of 10.2-13.4 km/s, lowest at the end of 2019, highest in 2017, at every allowed outer period (1440-2597 d)', 'triples/dr4-gamma-predictions-output.txt'),
    ('R423', 'epoch RVs; astrometric solution', 'systemic swing of 4.1-21.7 km/s (outer period 1440-7300 d)', 'triples/dr4-gamma-predictions-output.txt'),
    ('R623', 'epoch RVs; astrometric solution', 'the short outer branch falls by 1-3 km/s from 2016 to 2018 and turns up in late 2019; the long one rises by 10-13 km/s by 2019', 'timing/r623-gaia-branches-output.txt'),
    ('R371', 'epoch RVs', 'a systemic-velocity swing from the light-travel orbit (outer period still open)', 'README.md (Timing)'),
    ('R417', 'epoch RVs', 'a swing of a few km/s at most, outer period 60-820 d, covered at least twice by DR4', 'README.md (Open questions)'),
    ('R220', 'epoch RVs', 'a tertiary on an eccentric orbit', 'README.md (Open questions)'),
    ('R596', 'epoch RVs', 'if its curved eclipse times are light travel, the systemic velocity falls by about 0.25 km/s per year (about 1.4 km/s across DR4)', 'timing/r596-ffi-times-output.txt'),
    ('R1831', 'epoch RVs; RUWE, parallax and any astrometric acceleration solution', 'curved eclipse times as light travel: the systemic velocity rises by about 0.46 km/s per year (about 2.5 km/s across DR4); a tertiary of 0.2/0.5/1 Msun within 9/14/20 au', 'timing/r1831-ffi-times-output.txt'),
    ('R1850', 'astrometric orbit (Thiele-Innes, period error)', 'eclipse timing gives an outer period of 913.6 d against DR3 astrometry 910.1 d; a third star of about the pair mass with e about 0.35', 'README.md (Triples)'),
    ('R1842', 'astrometric orbit (Thiele-Innes, period error)', 'eclipse timing gives 274.0 d against DR3 astrometry 281.1 d', 'README.md (Open questions)'),
    ('R969', 'AstroSpectroSB1 refit; epoch RVs', 'DR3 orbit 1389 d, e 0.28, edge-on; timing wants periastron about 199 d later and a larger orbit; a bright tertiary dominating the spectrum predicts a clean single-lined orbit', 'triples/r969-times-output.txt'),
    ('R625', 'astrometric solution', 'RUWE 3.2 but eclipse times flat: a nearly face-on tertiary or a neighbour, not a companion seen in the timing', 'timing/astrometric-timing-floor-output.txt'),
    ('R114', 'astrometric solution', 'as R625: RUWE excess with flat eclipse times', 'timing/astrometric-timing-floor-output.txt'),
]


def main():
    sid = {r['row_id']: (r['tic'], r['gaia_dr3_source_id']) for r in csv.DictReader(open('catalogue/systems-table.csv'))}
    with open('reviews/duet-findings/triples/dr4-checklist.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['review_id', 'tic', 'gaia_dr3_source_id', 'dr4_product', 'prediction', 'source_file'])
        for r in ROWS:
            tic, g = sid.get(r[0], ('', ''))
            w.writerow([r[0], tic, g] + list(r[1:]))
    print(f'{len(ROWS)} rows written')


if __name__ == '__main__':
    main()
