"""Expected outer radial-velocity semi-amplitude of the inner pair's centre of mass, from a
DR4 census row: K = 29.78 km/s * m3 sin i / (M12 + m3)^(2/3) / P_yr^(1/3) / sqrt(1 - e^2),
for the dark-body and near-twin masses the census carries. Reads ../census.csv rows passed
as labels; prints both expectations beside the measured K_out given on the command line."""
import csv, math, sys
rows = {r['row_id']: r for r in csv.DictReader(open(sys.argv[1])) if r['solution_type'] != 'OrbitalAlternative'}
for lab, kobs, kerr in zip(sys.argv[2::3], sys.argv[3::3], sys.argv[4::3]):
    r = rows[lab]; P = float(r['period']) / 365.25; e = float(r['eccentricity'])
    i = math.radians(float(r['inclination'])); M12 = float(r['M12'])
    def K(m3): return 29.78 * m3 * abs(math.sin(i)) / (M12 + m3) ** (2 / 3) / P ** (1 / 3) / math.sqrt(1 - e * e)
    kd, kt = K(float(r['m3_dark'])), K(float(r['m3_twin']))
    ko, ke = float(kobs), float(kerr)
    print(f"{lab}: P {float(r['period']):.0f} d e {e:.2f} i {math.degrees(i):.0f} M12 {M12}  dark m3 {float(r['m3_dark']):.3f} -> K {kd:.2f}   twin m3 {float(r['m3_twin']):.2f} -> K {kt:.2f}   measured {ko:.2f} +- {ke:.2f}  ({(ko-kd)/ke:+.1f} sigma from dark, {(ko-kt)/ke:+.1f} from twin)")
