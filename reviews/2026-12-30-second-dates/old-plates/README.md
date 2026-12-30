# Eclipses the old plates do not show

If a wide companion tilts a close pair's orbit, its eclipses can start or stop within a human lifetime. HS Hydrae is a [well-studied example](https://arxiv.org/abs/2107.10954), traced on the Harvard plates and with TESS. We asked the same of this catalogue: which stars with deep eclipses today showed none on plates taken before 1955?

![Left: old plates against today's eclipses. Right: the depth of both eclipses in TESS.](turning.png)

## The census

We took 131 stars whose plates from 1885–1954 (DASCH DR7) could show today's eclipse, and whose light is not mixed with a neighbour's. For each we searched the plates at every phase, allowing the period to drift. Then we hid 100 eclipses of today's depth in the same plates and ran the same search.

- **108 stars** already showed their eclipses.
- **18** did not, although at least 98 of 100 planted ones score higher. With 131 stars tested, two or three would land here by luck.
- **5** are unclear.

All are in [census.csv](census.csv). We then planted eclipses of only 60% of today's depth, 400 times per star. Five stars pass that too, with at most 5 of 400 plants scoring as low as the real plates:

| Star | TIC | Period (d) | Depth today | 60% plants scoring as low | Known third body (Gaia DR4) |
|---|---|---|---|---|---|
| R2958 | 54871511 | 6.9839 | 27% | 0 of 400 | eclipse times shift; orbit unknown |
| R5322 | 92009366 | 2.1716 | 14% | 0 of 400 | 676 days |
| R2675 | 466939322 | 5.5947 | 23% | 1 of 400 | none known |
| R5792 | 307487369 | 22.4761 | 32% | 5 of 400 | 2,208 days |
| R5223 | 6504623 | 1.3170 | 14% | 2 of 400 | 99 days |

Most plates date from 1920–1954, and that is the span they speak for. Taken alone, the plates of 1885–1919 are too few to decide for R2958 and R5792. For R5223, Duet has already [followed the last eclipse season](../../duet-findings/triples/README.md), from 2018 to 2024. The plates fit a star that is mostly out of season.

## Are they still changing?

The usual light curves can mislead here, because light from neighbours changes from one TESS sector to the next. So we measured the light lost directly in TESS pixels, which neighbours cannot dilute ([tess-pixels.csv](tess-pixels.csv)). Stars that should hold steady vary by 2–4% of their depth this way, so smaller changes mean nothing.

**R2958 (TIC 54871511) was getting deeper.** Its main eclipse went 25.8% → 27.5% → 27.9% → 29.0% from 2019 to 2025, and its second 14.2% → 14.8% → 15.1% → 15.4%. Sector 99 (2026) is uncertain: the star itself measures 7% brighter there. Those points are hollow in the figure.

**R5731 (TIC 344164828) is fading.** We measured it because its depth was already known to change. Its plates are not sensitive enough for the census. Its main eclipse went 21.5% → 19.9% → 15.9% → 15.2% between 2021 and 2025. The second eclipse has changed little. Gaia sees a third body on an 884-day orbit.

**R5792 (TIC 307487369) dropped all at once.** Its main eclipse held at 33% from 2018 to April 2021. By March 2023 it was 26%, and it was still 25% at the end of 2025. The second eclipse fell from 10% to 2% over the same gap. An ASAS-SN visit in January 2022 still found 30% missing, so the drop most likely came after that.

Gaia's orbit offers a reason. The third star swings round on a stretched orbit (eccentricity 0.67 ± 0.06), tilted at least 20° to the eclipsing pair. Its closest approach falls in 2022.8 ± 0.9. In a three-body simulation on that orbit, about nine tenths of each orbit's change in tilt comes within a year of closest approach: flat, a jump, then flat again. Gaia's date is loose enough that the match in time could be luck about one time in three. The test is the next passage, around 2028–2029, when the eclipses should jump again. The faint second eclipse may vanish.

R5322 and R2675 hold steady today, to within the scatter of this method.

Duet's table of [changing pairs](../../duet-findings/triples/hidden-pairs/changes-rows.csv) already listed R5731 and R5792. The plates, the pixel measurements and the sudden drop are new here.

## What this does not show

- "Not on the plates" means no eclipse near today's depth. A much shallower one could hide.
- We do not know when any of these eclipses began.
- R2958 has only one useful measurement near mid-eclipse from 2000–2005 (ASAS-3), so its empty look then means little. ASAS-3 does show the eclipse in 2008–2009.
- We searched the literature only briefly, and SIMBAD was unavailable.

Data: DASCH DR7 (Harvard plates), TESS, ASAS-SN, ASAS-3, Gaia DR4.
