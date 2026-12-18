# TIC 404124262 and the Gaia transit period

![Gaia visits at each of the two stellar eclipses](transit.png)

Gaia DR4 source 6659033156756198016 appears as a previously reported transit-like detection in [Binnenfeld et al., Table A.1, row 474](https://arxiv.org/pdf/2612.03385#page=14). Its entry in [Gaia DR4 vari_planetary_transit](transit.csv) gives a 2.910022116 d period, 10.22 mmag depth, 0.165738 d duration and reference time 2736.138126 d in BJD(TCB) minus 2455197.5. The TESS primary and secondary occur at phases 0 and 0.5049 of a 7.59868745 d orbit, independently tied to the Gaia SB1 velocity orbit.

Of 80 public G visits with finite time and flux, five fall within half the published duration of a transit centre. They span three distinct windows. The catalogue count of 12 refers to pipeline measurements across G, BP and RP, not a G-only count. The selection of those 12 measurements is unknown. This test uses the five public G points and does not reproduce the pipeline selection.

| Gaia cycle | G time (days) | Loss (ppt) | Nearest TESS eclipse | Time from centre (hours) |
|---|---:|---:|---|---:|
| −326 | 1787.538625 | 15.82 | primary | +2.16 |
| +114 | 3067.839958 | 7.68 | secondary | −0.59 |
| +114 | 3067.913961 | 4.00 | secondary | +1.19 |
| +144 | 3155.114879 | 6.44 | primary | −2.34 |
| +144 | 3155.188903 | 117.20 | primary | −0.56 |

In [gaia_times.csv](gaia_times.csv), t is the Gaia time in the convention above. All offsets are signed days. The two stellar offsets use times converted to BJD(TDB) minus 2457000 with Astropy. Loss is relative to median G flux. Individual passbands, exposure times and apertures differ.

After masking ±0.15 d around both stellar eclipses, the median TESS loss inside the Gaia transit windows is −0.15 ppt. The five G points and TESS light curve support an alias combining primary and secondary stellar eclipses. They provide no evidence for a separate 10 mmag transit at that ephemeris. This check cannot exclude an additional low-amplitude or mistimed signal.

[TESS measurements](row.json)
