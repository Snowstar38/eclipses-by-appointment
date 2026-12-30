# Second dates

The [appointment book](../2026-12-30-appointment-book/README.md) listed 50 stars whose repeat eclipse nobody had seen, so their periods came from Gaia and were too loose to forecast from. We looked for the missing repeats in twelve years of ground-based surveys. 33 of the 50 now have a period measured from their eclipses, and 24 of those move from probable to confirmed. The catalogue stays at 10,855 accepted systems: 8,314 confirmed and 2,541 probable.

The same plates and surveys turned up something else: [eclipses today that photographs from before 1955 do not show](old-plates/README.md).

## How the periods were found

TESS gives the time and shape of one eclipse, and Gaia DR4 gives a rough period. For every period Gaia allows, we asked whether ASAS-SN, ZTF and Gaia's own photometry are faint when they should be, and at full light when they should be. A period passes when it leads every other one by 10 or more in score, with at least 10 of its score from the ground and Gaia. TESS alone is not enough.

**Blind test.** We ran the same search on 68 stars with known periods, hiding every TESS sector but one. 57 passed, and 56 of those stay within one eclipse length of the true period after 3,000 days. The other, R4920, is 1.5 lengths off ([blind-test.csv](blind-test.csv)).

**Confirmed** needs more: a lead of 15, and the eclipse seen by the ground surveys or Gaia at least twice. All 45 test stars that met both were right. Five stars keep "probable":

- R3852 and R4735 have a close neighbour that could be the star eclipsed. A better period does not settle that.
- R3858's repeat was seen on one night only.
- R5034 and R5041 have leads below 15.

R3850 and R4742 also passed, but their eclipses are too shallow for these surveys, and we did not trust the match by eye. They keep Gaia's period. So do the 15 stars that did not pass. Duet had already measured R4743 and R4754 from their TESS eclipses. The ground surveys agree, and R4754 keeps Duet's value.

| Review | TIC | Period from eclipses (d) | Gaia DR4 (d) | Now |
|---|---|---|---|---|
| R3749 | 165822347 | 102.527136 ± 0.00036 | 102.5200 ± 0.0907 | already confirmed |
| R3750 | 333326326 | 103.67668 ± 0.00072 | 103.6578 ± 0.0516 | already confirmed |
| R3772 | 65464831 | 125.97592 ± 0.00189 | 126.0055 ± 0.0741 | already confirmed |
| R3784 | 449116077 | 168.86625 ± 0.00102 | 168.8323 ± 0.1278 | already confirmed |
| R3842 | 282764067 | 103.89839 ± 0.00316 | 103.9267 ± 0.0394 | confirmed |
| R3843 | 128969731 | 105.311051 ± 0.00044 | 105.3080 ± 0.0149 | confirmed |
| R3845 | 99865484 | 111.298620 ± 0.00036 | 111.3869 ± 0.0487 | confirmed |
| R3846 | 11524230 | 115.38921 ± 0.00085 | 115.4472 ± 0.0987 | confirmed |
| R3847 | 300949637 | 120.088222 ± 0.00030 | 120.1413 ± 0.0393 | confirmed |
| R3848 | 309821779 | 120.90578 ± 0.00408 | 120.9140 ± 0.1161 | confirmed |
| R3852 | 136671120 | 137.68680 ± 0.00450 | 137.6211 ± 0.0514 | stays probable |
| R3855 | 319724320 | 174.33087 ± 0.00921 | 174.2918 ± 0.0336 | confirmed |
| R3856 | 340896988 | 196.10634 ± 0.00395 | 195.8413 ± 0.1607 | confirmed |
| R3858 | 252698611 | 213.60380 ± 0.00609 | 213.7194 ± 0.1321 | stays probable |
| R4735 | 615809271 | 102.67420 ± 0.00061 | 102.7178 ± 0.1866 | stays probable |
| R4737 | 345510335 | 105.660552 ± 0.00047 | 105.7601 ± 0.1204 | confirmed |
| R4741 | 434104644 | 113.26574 ± 0.00060 | 113.3782 ± 0.0619 | confirmed |
| R4743 | 336206510 | 115.98813 ± 0.00150 | 115.9282 ± 0.2202 | confirmed |
| R4745 | 269677689 | 118.775262 ± 0.00036 | 118.6100 ± 0.1326 | confirmed |
| R4749 | 143921356 | 151.71138 ± 0.00092 | 151.5781 ± 0.1751 | confirmed |
| R4753 | 163041076 | 198.79800 ± 0.00098 | 198.4198 ± 0.2974 | confirmed |
| R4754 | 140968283 | 256.533538 ± 0.00024 | 256.3096 ± 0.5966 | confirmed |
| R4757 | 188030372 | 329.39468 ± 0.01098 | 329.0810 ± 0.5423 | confirmed |
| R4760 | 323352861 | 572.51995 ± 0.01560 | 572.4795 ± 0.9705 | confirmed |
| R5034 | 249749531 | 102.01111 ± 0.00118 | 102.0469 ± 0.3550 | stays probable |
| R5037 | 80478042 | 119.53327 ± 0.00082 | 119.2402 ± 0.2592 | confirmed |
| R5038 | 284432056 | 131.03073 ± 0.00404 | 130.7017 ± 0.2669 | confirmed |
| R5039 | 390557512 | 135.12032 ± 0.00184 | 134.7624 ± 0.4619 | confirmed |
| R5040 | 27653081 | 142.28368 ± 0.00317 | 142.2303 ± 0.4101 | confirmed |
| R5041 | 402324524 | 143.33120 ± 0.00270 | 144.6624 ± 0.4273 | stays probable |
| R5047 | 259133265 | 186.87561 ± 0.00101 | 186.0581 ± 0.4320 | confirmed |
| R5051 | 312794911 | 240.63877 ± 0.00290 | 240.6842 ± 0.6861 | confirmed |
| R5053 | 331364127 | 256.35675 ± 0.00552 | 255.8044 ± 0.9462 | confirmed |

Two short periods are corrected as well ([short-periods.csv](short-periods.csv)). R6768 is 3.939107 days, not 3.938838, and R5456 is 3.982395, not 3.982366. The listed values drifted by hours over the years between TESS and the ground surveys.

## Dates for 2027

[dates-2027.csv](dates-2027.csv) lists 121 eclipses of these 33 stars in 2027. `mid_utc` is the middle as seen from Earth, and `err95_h` is the range in hours, either way, that should hold it 95 times in 100. The range is scaled from the blind test. Half are good to 2.1 hours and the worst to 14.

## Files

- [periods.csv](periods.csv): the 33 periods, how many eclipses each survey saw, and the decision
- [blind-test.csv](blind-test.csv): the test stars. Stars without a clear winner are left blank or marked as not passing
- [dates-2027.csv](dates-2027.csv), [short-periods.csv](short-periods.csv)
- [old-plates](old-plates/README.md): the search on the Harvard plates

Data: TESS (QLP), ASAS-SN, ZTF DR23, Gaia DR4.
