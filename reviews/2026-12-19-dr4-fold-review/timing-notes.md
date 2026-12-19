# Eclipse times off a linear clock: primary against secondary

For five of the systems in [timing-scatter.csv](timing-scatter.csv), `scripts/etv.py` times the secondary eclipses the same way as the primaries and compares the two sets of residuals from the primary's linear clock, sector by sector. A light-travel delay from a third body moves both eclipses together. Apsidal motion and dynamical perturbations move them apart. The sinusoid periods come from a least-squares scan of 25 to 3,000 d on the primaries alone, on sparse sectors, so they are aliased and only show the time scale. These are leads, not orbits.

| TIC | P (d) | Gaia e | Primaries | Secondaries | What the residuals do |
|---|---:|---:|---:|---:|---|
| 97712001 | 5.9894 | 0.147 | 25 | 20 | Primaries swing by +91 to −46 min while the secondaries stay within about 30 min at the same epochs (one late outlier). Best sinusoids near 317 d and 424 d, about 65 min in amplitude. The two eclipses moving differently on a time scale of a year points to a close third body perturbing the orbit. |
| 334486349 | 13.8014 | 0.189 | 18 | 13 | Primaries oscillate within ±40 min and a 764 d sinusoid of 35 min removes nearly all of it (χ² 3,055 to 68). The secondaries drift one way, from +82 to −36 min over 1,800 d. An oscillation with a steady apsidal drift on top. |
| 234527336 | 13.2824 | 0.107 | 14 | 13 | Primaries stay within 22 min; secondaries drift from +75 to −91 min over 2,100 d. That is apsidal motion with a period of order 300 yr, fast for a 13 d pair unless a third body drives it. |
| 356677571 | 5.9283 | 0.231 | 16 | 14 | Both eclipses move together (correlation +0.95) by about 30 min over four epochs. A light-travel delay on an outer orbit longer than the 2,257 d baseline fits; the period is not constrained. |
| 401682856 | 6.1307 | 0.081 | 29 | 27 | Both move together (correlation +0.78) and jump by tens of minutes between consecutive sectors. No sinusoid fits. The eclipse is 8.6 h long and 28 ppt deep, so spots crossing the eclipse path could do this; treat as unexplained. |

Residuals are medians per 27.4 d epoch against the primary's linear ephemeris in `stars/<TIC>/phot.json`. Full-frame times for sectors 99 to 111 are included where the star was observed.
