# 401 eclipsing giants against the published catalogues
2026-12-27. The ids are Gaia DR4's; 11 have another DR3 id (`dr3_source_id`), used for every DR3 table. 1715734126450499712 has no P in the list; Gaia's 1014.2 d was used. A claim is the target's if it carries its Gaia id or lies within 1.5"; 20" cones otherwise.

| Verdict | Rows | Solid | Tentative |
|---|---|---|---|
| new | 156 | 131 | 25 |
| known-EB-same-P | 61 | 56 | 5 |
| known-EB-other-P | 26 | 23 | 3 |
| known-EB-no-P | 10 | 10 | 0 |
| known-variable-other-type | 136 | 105 | 31 |
| neighbour-only | 12 | 9 | 3 |

- **SIMBAD: 401 of 401 rows untested.** Its Harvard mirror answered nothing and CDS gives this machine 404, so those cells are `?` and `new` means new to the other catalogues only. When the mirror answers, in this folder: `python simbad_cones.py 20 && sh run_final.sh`.
- Asked for all 401, no errors left: VSX (VizieR copy), ASAS-SN, ZTF (Chen 2020), IJspeert 2024, Prsa 2022, Kostov 2025 (its unvetted target list is not counted), Gaia DR3 and DR4 classes, eclipsing tables and orbit solutions. The 156 rows new at that point were asked again at VSX, ASAS-SN and ZTF on a second mirror: nothing there either.
- `known-EB-no-P` is an added verdict: Gaia DR4 class ECL and no published eclipsing period.
- `new`: 86 of 156 have P over 100 d. 107 are in Gaia DR4's variability summary without a class, which is not counted as a claim.
- `known-variable-other-type`: 38 rest on a Gaia DR4 class alone, 9 on ZTF's untyped suspected list alone, 56 on those two lists at most. 14 have a period at P/2 and 12 at P (types: ROT, SR, SRS); the first 48 showed the P/2 case too.
- Two published eclipsers are a neighbour with the target's own period. 3347363477460944640 is known only that way (IJspeert's TIC 247523033, 7.0"); 1863148880212026496 (Prsa's TIC 99813351, 19.5") also has its own Gaia DR4 entry. Whose eclipse it is was not tested here.
- In the csv the VSX, ASAS-SN and ZTF cells show the target's own row, or the nearest neighbour's if it has none; `claims` says which.
- Three ASAS-SN rows 2.1–6.6" away count as the target's, by brightness: 4264320780198503424, 2051687739661062400, 3034718445622184192.
- 1977228984030969728 has a different Gaia source 2.8" away with its own DR3 eclipsing entry (1.111 d).
- TIC: 20 of the 20 filled from TIC v8.2, each by Gaia id within 0.2".

## Known eclipsers, period agrees within 1% of P, P/2 or 2P
"(no)" marks a published period that does not agree.

| source_id | P (d) | Catalogue | Name | Its P (d) | Its P is | Other EB periods |
|---|---|---|---|---|---|---|
| 1971965312635206784 | 10.0381 | Gaia DR4 EB | same id | 5.019 | P/2 |  |
| 2208870000656892544 | 10.58461 | Gaia DR4 EB | same id | 10.5845 | P |  |
| 201981389835213056 | 10.89083 | VSX EB: | ZTF J045743.89+421051.3 | 10.8888 | P | ZTF 10.8888; Gaia DR4 10.8911; Gaia DR3 10.8908 |
| 2003986248020008320 | 10.89612 | Gaia DR4 EB | same id | 10.8965 | P | Gaia DR4 orbit 10.8965; VSX 4.4259 (no); Gaia DR3 4.4259 (no) |
| 3347363477460944640 | 11.21424 | IJspeert 2024 candidate | TIC 247523033 (neighbour, 7.0") | 11.2186 | P |  |
| 3446391507613293952 | 11.72331 | VSX EA | ASASSN-V J052145.26+285814.4 | 5.8639 | P/2 | ASAS-SN 11.728; Gaia DR4 11.7243 |
| 2057429114507022336 | 11.84193 | ASAS-SN EB | ASASSN-V J201656.67+360419.7 | 11.844 | P |  |
| 2201982595402412544 | 12.75306 | VSX EA | ASASSN-V J222851.78+612254.8 | 12.757 | P | ASAS-SN 12.757; Gaia DR4 12.7503; Gaia DR3 8.47027 (no) |
| 213626454920537216 | 16.0776 | Gaia DR4 EB | same id | 8.0389 | P/2 | IJspeert 2024 16.1043; VSX 4.46717 (no); Gaia DR3 4.46717 (no) |
| 1863148880212026496 | 16.37792 | Gaia DR4 EB | same id | 32.7559 | 2P | Prsa 2022 16.3738 (neighbour); Gaia DR4 orbit 32.7559; VSX 47.08 (no); Gaia DR3 47.0753 (no) |
| 257933028310438528 | 16.91634 | VSX E | same id | 16.928 | P | ASAS-SN 16.905; Gaia DR4 16.9152; Gaia DR3 16.9284 |
| 558826235062466944 | 16.95707 | IJspeert 2024 candidate | TIC 418204002 | 16.9602 | P | VSX 7.1881 (no); Gaia DR4 60.0746 (no); Gaia DR3 7.18806 (no) |
| 1977228984030969728 | 17.21334 | VSX EA | ZTF J213942.22+460442.0 | 17.2057 | P | ASAS-SN 17.21; ZTF 17.2057; Gaia DR4 17.2119; Gaia DR3 17.2129; Gaia DR3 orbit 17.2129 |
| 1813606432444274432 | 17.82764 | VSX EA | ASASSN-V J205247.11+193417.4 | 17.823 | P | ASAS-SN 17.823 |
| 3123590493019374976 | 18.89826 | ASAS-SN EA | ASASSN-V J062057.34+011422.7 | 18.894 | P |  |
| 2193637989338511104 | 19.64397 | VSX EB | V3059 Cyg | 19.641 | P |  |
| 2167357737298995584 | 20.34916 | VSX EA | ASASSN-V J204121.50+463802.7 | 20.352 | P | ASAS-SN 20.352 |
| 2199775080987232128 | 20.86876 | VSX EA/EB | ASASSN-V J220804.35+585739.8 | 20.88 | P | ASAS-SN 20.88; ZTF 20.8772; Gaia DR4 20.8697 |
| 3047524285752327552 | 23.48614 | ASAS-SN EA | ASASSN-V J072723.53-090814.8 | 23.488 | P |  |
| 4307998987027322752 | 23.7584 | VSX EA | ASASSN-V J191509.56+080705.7 | 23.76 | P | ASAS-SN 23.76; ZTF 23.7454 |
| 4091341423358510592 | 25.56794 | VSX EA | ASASSN-V J181738.88-203429.8 | 51.13 | 2P | ASAS-SN 51.139 |
| 1969277247218411008 | 25.63096 | VSX EA | ZTF J210409.77+405547.0 | 25.6363 | P | ZTF 25.6363 |
| 2015515078422459136 | 26.21202 | VSX EA | ASASSN-V J233429.36+613111.5 | 26.21 | P | ASAS-SN 26.21 |
| 2162329528877443712 | 26.73795 | VSX EB: | ZTF J210727.91+435933.1 | 26.7362 | P | ZTF 26.7362 |
| 1855757447650646272 | 27.08124 | Gaia DR4 EB | same id | 27.081 | P |  |
| 425417580126193920 | 30.03351 | VSX EA | ZTF J003807.05+590547.8 | 29.8639 | P | ZTF 29.8639 |
| 4593999828437256704 | 30.09663 | VSX E | same id | 15.114 | P/2 | Gaia DR3 15.1138; Gaia DR4 11.1042 (no) |
| 3116057807580355584 | 31.66913 | VSX EA/RS: | ASASSN-V J070644.69+031802.7 | 31.6731 | P | ZTF 31.6731 |
| 470139803266683264 | 32.99047 | VSX EB: | ZTF J040418.19+580121.2 | 32.9883 | P | ZTF 32.9883 |
| 515994557749559680 | 33.17832 | VSX EA | ASASSN-V J023709.45+645940.2 | 33.17 | P | ASAS-SN 33.171; ZTF 33.0424 |
| 2936147468709089664 | 33.95483 | ASAS-SN EB | ASASSN-V J070427.67-154347.1 | 33.928 | P | Gaia DR4 33.9606 |
| 3370258711166472448 | 36.48983 | VSX EB | ZTF J061608.30+171006.4 | 36.5896 | P | ASAS-SN 36.44; ZTF 36.5896; Gaia DR3 36.5117 |
| 2021317678009952640 | 37.36044 | VSX EB | ASASSN-V J193459.84+243542.1 | 37.41 | P | ASAS-SN 37.415 |
| 1857477839754785920 | 37.49366 | VSX EA | ASASSN-V J203354.51+281909.7 | 18.747 | P/2 | ASAS-SN 18.75 |
| 2028428357147895552 | 37.56367 | VSX EA | ZTF J195257.15+281826.3 | 37.5657 | P | ZTF 37.5657; Gaia DR4 37.562 |
| 2077241558125153664 | 38.51295 | VSX EA | ASAS J194414+4240.1 | 38.5126 | P |  |
| 3334197027579628800 | 40.32164 | ASAS-SN EA | ASASSN-V J052858.07+072742.1 | 40.273 | P |  |
| 3052696040548455424 | 40.64903 | Gaia DR4 EB | same id | 40.596 | P |  |
| 212881982470380032 | 43.85503 | VSX EB: | ZTF J051153.37+472520.1 | 43.8433 | P | ASAS-SN 43.841; ZTF 43.8433; Gaia DR3 43.8458 |
| 438936453539993856 | 45.50457 | Gaia DR4 EB | same id | 45.4777 | P | VSX 3.47614 (no); Gaia DR3 3.47614 (no) |
| 247264565767463424 | 46.03186 | VSX EB: | ZTF J040444.06+492150.2 | 46.149 | P | ZTF 46.149 |
| 2126409897047507072 | 49.57344 | VSX E | KIC 8435232 | 49.5585 | P |  |
| 3116711050624412928 | 50.19549 | Gaia DR4 EB | same id | 50.4996 | P |  |
| 4285241089189564800 | 53.45935 | VSX EB | ZTF J184600.34+052812.4 | 53.4391 | P | ZTF 53.4391 |
| 2129270207827318144 | 53.74096 | VSX EA | KID 10920813 | 53.7419 | P | Gaia DR4 30.7514 (no); Gaia DR3 4.15965 (no) |
| 5601496660989185664 | 61.47456 | ASAS-SN EA | ASASSN-V J075004.76-274542.6 | 61.293 | P |  |
| 231706240014337024 | 63.8236 | VSX EA | ASASSN-V J035728.58+433215.5 | 63.89 | P | ASAS-SN 63.893 |
| 2166378312964576256 | 72.43608 | VSX EA | ZTF J205026.37+460104.8 | 72.564 | P | ZTF 72.564 |
| 3314905481891113088 | 73.22872 | Gaia DR4 EB | same id | 36.6181 | P/2 |  |
| 204353276932174080 | 75.8354 | VSX EB: | ZTF J044159.15+415752.1 | 75.889 | P | ZTF 75.889 |
| 5697387269075400576 | 82.00322 | VSX EA | ASASSN-V J080305.87-255052.8 | 82.05 | P | ASAS-SN 82 |
| 3444050956595443456 | 82.21499 | ASAS-SN EA | ASASSN-V J055609.95+304830.4 | 82.144 | P |  |
| 2241352705174394112 | 85.75924 | Gaia DR4 EB | same id | 42.8445 | P/2 |  |
| 4457351320746144256 | 107.22989 | Gaia DR4 EB | same id | 107.241 | P |  |
| 4309804419444663424 | 110.33422 | VSX EA | ZTF J191841.32+105049.0 | 111.037 | P | ZTF 111.037 |
| 431244510719552768 | 127.18058 | VSX EA/GS+SRD | AISV-ID J3.850+62.408 | 127.2 | P |  |
| 511791399671134080 | 140.0836 | Gaia DR4 EB | same id | 140.111 | P |  |
| 2101399134253276288 | 197.86925 | VSX EA | KID 05786154 | 197.921 | P |  |
| 4317213100640385920 | 200.70312 | Gaia DR4 EB | same id | 200.652 | P |  |
| 2031912920002801408 | 325.71335 | Gaia DR4 EB | same id | 326.335 | P | VSX 30.34 (no); Gaia DR3 30.3357 (no) |
| 2210473470866138112 | 555.83492 | VSX EA/GS | STSP J232443.70+663100.9 | 1110 | 2P |  |

## Known eclipsers, other period
| source_id | P (d) | Catalogue | Name | Its P (d) | Its P is | Other EB periods |
|---|---|---|---|---|---|---|
| 4298072355516412416 | 14.15737 | Gaia DR4 EB | same id | 6.23168 | 0.440 P |  |
| 1823525917141057408 | 22.4768 | Gaia DR4 EB | same id | 11.4439 | 0.509 P |  |
| 5713468107658949632 | 26.2589 | Gaia DR4 EB | same id | 12.6194 | 0.481 P |  |
| 4486957183152712832 | 32.33372 | VSX E | same id | 4.69228 | 0.145 P | Gaia DR4 77.6016 (no); Gaia DR3 4.69228 (no) |
| 2202586399092424320 | 37.47334 | Gaia DR4 EB | same id | 7.68574 | 0.205 P |  |
| 1328623295223254912 | 38.18831 | ZTF EW | ZTFJ161921.24+333936.7 | 75.4697 | 1.976 P |  |
| 3131827896697543168 | 42.0119 | Gaia DR4 EB | same id | 41.0431 | 0.977 P |  |
| 2488794665969700352 | 43.52558 | Gaia DR4 EB | same id | 7.96415 | 0.183 P | Gaia DR4 orbit 7.96415 (no) |
| 2014933123228856832 | 48.11954 | VSX EA | ZTF J231153.62+614257.5 | 83.592 | 1.737 P | ZTF 83.592 (no) |
| 1966348766714376320 | 48.2071 | Gaia DR4 EB | same id | 15.1227 | 0.314 P |  |
| 203280668980533504 | 49.08728 | VSX E | same id | 16.978 | 0.346 P | Gaia DR3 16.9784 (no) |
| 1808015793793092352 | 51.51659 | VSX E | same id | 6.418 | 0.125 P | Gaia DR4 77.2672 (no); Gaia DR3 6.41804 (no) |
| 1873310910276657536 | 52.59534 | VSX E | same id | 6.4064 | 0.122 P | Gaia DR3 6.40642 (no) |
| 6856952022921094912 | 52.75919 | VSX E | same id | 31.31 | 0.593 P | Gaia DR3 31.3063 (no) |
| 1816500931171453440 | 59.15396 | VSX EA | ASASSN-V J202037.73+193701.6 | 0.629947 | 0.011 P | ASAS-SN 0.62995 (no) |
| 2921039663544184576 | 60.68076 | VSX E | same id | 35.78 | 0.590 P | Gaia DR3 35.7806 (no) |
| 2061063275314799872 | 61.61244 | VSX EB: | ZTF J201916.14+380841.7 | 111.758 | 1.814 P | ZTF 111.758 (no); Gaia DR3 111.137 (no) |
| 266926964705424768 | 63.12798 | VSX E | same id | 7.5562 | 0.120 P | Gaia DR3 7.55618 (no) |
| 4470108541852301184 | 75.87401 | VSX E | same id | 5.3228 | 0.070 P | Gaia DR3 5.32276 (no) |
| 200803709801714944 | 82.77666 | VSX E | same id | 10.7955 | 0.130 P | Gaia DR3 10.7955 (no) |
| 4152889502970451072 | 101.47959 | Gaia DR4 EB | same id | 34.5731 | 0.341 P |  |
| 3604398303548997504 | 107.14336 | Gaia DR4 EB | same id | 26.7911 | 0.250 P |  |
| 3400107462562813056 | 123.69854 | VSX E | same id | 8.7524 | 0.071 P | Gaia DR3 8.75244 (no) |
| 243107041723486976 | 135.73733 | Gaia DR4 EB | same id | 24.4048 | 0.180 P |  |
| 1966873955314978176 | 182.30078 | Gaia DR3 EB | same id | 10.7972 | 0.059 P |  |
| 278099755190757504 | 497.0267 | Gaia DR4 EB | same id | 20.0517 | 0.040 P |  |
