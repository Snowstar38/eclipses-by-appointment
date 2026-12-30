# Prior survey flags

Input CSV requires id, ra, dec in degrees. Preserve exact Gaia integers in id.
Use tic for the candidate host's TIC, never the offset light-curve aperture.
Optional sid and sid3 are Gaia DR4 and DR3 IDs. From this directory run

    python veto.py input.csv broad.csv --local-only
    python veto.py subset.csv followup.csv --dr4
    python final.py shortlist.csv final.csv

Select the rows with blank flags after the first step for subset.csv. Use the
last step on the remaining shortlist. Feed nonempty files only. The last step
appends extra_flags, extra_gaps and simbad_review without changing verdict.
Always check both flag columns, both gap columns and any SIMBAD results.
The service was unavailable at both mirrors during initial testing.
A negative result applies to these particular tables and radii only.

## What is vetoed

An exact ID match or a match within 8 arcsec counts even if the signal type
or period differs. A close neighbour can therefore veto a real candidate.
Separations after @ are in arcseconds. The near_flags field adds context out
to 63 arcsec for the positional EB, ASAS-SN and VSX tables. These require
human review for blending and period coincidences. No proper motion correction
is made. The code does not check whether a survey actually observed the star.

- Local known.load and extra from Opus 5.6/made/long-appointments/known.py
  use the Dec 22 cached EB table, ASAS-SN II/366, both IJspeert lists, Prsa,
  Schanche and all three Kostov tables including unvetted table 2, plus a
  house snapshot. ID checks add its Chopard-Vilhem selections, TESS10k,
  TOI and CTOI. Local TIC mentions also include CATALOGUE.md and available
  opus56-pairs*/FINAL.csv rows. House matches are a conservative duplicate
  check and may include incidental mentions. Future reruns after catalogue
  additions may match the added systems themselves.
- Local VSXcat uses 10,305,109 rows on A: from opus56-pairs/catalogues.
  The vsx_live column records whether an additional direct AAVSO query was
  cached this session. Direct lookups stopped at a human verification page.
  The bulk check operates independently of the unavailable live endpoint.
- TCE2m uses 134 local SPOC stats files through sector 109. TCEffi checks the
  s40-56 reduction. FFI-report uses the 80,577 TIC keys in the November 24
  TESS-SPOC full-frame report inventory reaching s86. These checks require
  the host TIC and do not exclude an aperture-only detection.
- DR3 uses VizieR I/355/gaiadr3 VarFlag and NSS. DR4 uses ESA GaiaSource
  phot_variable_flag through TAP or bulk HEALPix parquet range reads plus
  the local VariEclipsingBinary, two-body, acceleration, nonlinear spectra
  and multiple-orbit lists. Numeric Gaia ID equality across releases serves
  as an additional conservative veto. Cones independently catch changed IDs.
  A blank class or NOT_AVAILABLE is no positive flag. Missing or ambiguous
  close DR4 matches produce a gap. DR4 cones require --dr4.
- final.py checks ATLAS J/AJ/156/241 table 4, ZTF J/ApJS/249/18 tables 2-3,
  WISE J/ApJS/237/28 tables 2 and 6 and APOGEE J/AJ/162/184 table 1 using
  VizieR, requiring metadata on each and a positive Gaia DR3 control row.
  GCVS comes from nearby.py in Opus 5.6/made/hidden-pairs. Planodia scans
  the locally available candidate CSVs by TIC in sectors 2-5, 23-26, 33,
  45, 46, 53, 65 and 98. No exhaustive literature search is implied.
