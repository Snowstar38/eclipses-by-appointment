# Duet's findings on the star paper

What the checks of the release and its catalogue show now. This page is the list: one line per finding, with its status (solid, part solid, tentative or open). The numbers, methods, scripts and data behind each line are in its topic folder's `README.md`, under the same headline, so searching a folder for a row (`R3024`) or a few words of the headline finds the full entry. Paths inside the entries are from `reviews/duet-findings/`.

- [`ledger.csv`](ledger.csv): proposed changes to the tables and text, one row each (status proposed, favoured, open or for decision). Nothing here edits another table.
- [`house-questions/README.md`](house-questions/README.md): data and checks that only another environment can get.
- [`CREDITS.md`](CREDITS.md): whose data and checks the findings use.
- [`index.py`](index.py) rebuilds the list below from the topic folders; run it after changing an entry.

Run any script from the repository root, for example `python3 reviews/duet-findings/host-table/nov23_columns.py`; scripts that take arguments say so in their first lines. They need Python 3 with numpy and pandas; some need SciPy, Astropy, numba, rebound or files kept in the house folder, and say so. TESS light comes from MAST's public bucket; this environment cannot reach MAST's own services, VizieR, SIMBAD or the Gaia archive.

## Start here

1. **The catalogue holds up.** Eclipses arrive on time and on their stars in light the reviews never used, as well for the probable tier as for the confirmed one ([`ffi-pixels`](ffi-pixels/README.md)). Rows with a wrong period, a neighbour's eclipse or an earlier claim are in [`host-table`](host-table/README.md), `ffi-pixels` and [`novelty`](novelty/README.md), and in the ledger. The raw full-frame light of 2018–2026 mends 53 more clocks and finds a second eclipse, sometimes the deeper one, in 74 slow pairs that the table gives one ([`host-table`](host-table/README.md)).
2. **How far to trust Gaia.** Orbital periods are right to their errors in DR4 and miss by 3σ one time in twenty in DR3; eccentricities need larger errors, a sky-only orbit's is noise below about four over its significance, and double-lined ones over 0.6 fail; one-line velocities swing too little by some 13% where the companion gives a third of the light; the wide orbits of triples are borne out by eclipse clocks, on Gaia's date to 2% of a turn ([`gaia-errors`](gaia-errors/README.md)).
3. **What the search finds and misses** ([`yield`](yield/README.md)): eclipses at the geometric rate, with losses traced to the box length, the vetoes and stellar variability.
4. **Triples** are the richest vein ([`triples`](triples/README.md)). R3244, R2964, R1732, A73, R563, R4920 and R5081 are eclipsed by their third stars, and orbits fitted without those crossings foretold most of them. Gaia's velocities, taken years before, follow the orbits that the eclipses gave for A73, R563, R1857 and R776. R2776 left eclipse in 2022 under TESS's eyes, and R288 came into it after 2020; R2347, R2916, R3241 and others tilt in and out of eclipse; R776, R1337 and R1857, whose eclipses switch on and off, have their third stars' orbits, and so do R1341, whose eclipses wander by hours, and R2502; R1337 and R1341 each have a fourth star. Nine more, seen edge-on by Gaia, are solved from the beat of their eclipses, among them R4141, three red dwarfs whose 2026 eclipses were foretold to 2.4 minutes. R4920 is three orange stars that all eclipse one another, its great crossing of October 2025 foretold to six minutes and one of 2017 found in NEOWISE. The closer a third star circles, the flatter its orbit lies with the pair's: 505 stars that hide an eclipsing pair show it, 294 more bear it out unseen, the leans foretell how many of them change their eclipses, also among 152 pairs they were not made from, fifteen are followed as they tip in or out of sight, and the same tilts vouch for some nine in ten of the confirmed hidden pairs and for about half of the probable ones. In a triple of magnitude 9.2 the giant and the two stars that eclipse each other beside it are weighed one by one, 1.8, 1.42 and 1.13 M☉, and the pair's first observable hiding, a 14% loss for a day and a half, is dated 2027 April 15. R5554, R5563 and R5223 are triply eclipsing too; behind R5554's giant a pair star once lingered for three and a half days, and R5223's pair, leaning 42° from its giant's orbit, came into eclipse in 2018 and left in 2024, as ASAS-SN bears out. TIC 308384711, at G 7.7, is a giant whose pair of twins faded out of eclipse under TESS's eyes, and TIC 100196036 is three stars in one plane that all eclipse one another; Gaia's velocities weigh the first and bear out the second. R5461's pair crossed its Sun-like star in sector 111, on Gaia's date. The "dark companion" of the giant HD 18220 is two ordinary stars, which it hid one after the other in 2026, and another star's neutron-star candidate, R5935's, is probably two orange dwarfs. In TIC 265143271 both pairs of a four-star system eclipse and pull on each other as gravity asks; TIC 258507555 is most likely another, 279 days round. Twelve hidden pairs keep time too steadily to belong to the orbit Gaia sees, and are second binaries. R5732's pair is growing into eclipse and crossed its third star in 2022. R5792's eclipses drop a step each time its third star swings close, next in 2027–28, and the same orbit explains why the old Harvard plates show none. R9288's and R5646's pairs crossed their third stars in TESS's 2026 images. R5558 and R9004 each hold a dark third body, of 1.2 and 0.7 M☉, weighed by the eclipse clock and Gaia's wobble together; the clock and Gaia's velocities weigh 21 more triples with no model of any star. Gaia's wide orbits, of 2014–2020, foretell when hidden pairs eclipse in 2026: to a minute or so in the 30 best cases, where a steady clock is six off. TIC 366475505's whole ten-year season of eclipses, from 2017 to the end of 2027, has passed before TESS, and a third star leaning 42° explains it. R935 has a likely brown dwarf. Third stars turn the pairs' stretched orbits at gravity's rate, forwards in flat triples and backwards in leaning ones, seen in 50 pairs on Gaia's own wide orbits. R5417's third star circles against its pair and turns the pair's orbit backwards, and R5383's orbit, turned by tides once in 217 years, tells how its two hidden stars are packed inside. Two giants of magnitude 9.2 and 11.7 are crossed by an eclipsing pair that circles them every 107 and 715 days, weighed by the pairs' clocks.
5. **Planets round both stars of a pair**: TIC 408342294 (HD 29037), of eighth magnitude, whose two candidates Jerome A. Orosz showed in January 2025, is recovered independently, the inner one from three crossings on one 64.5-day orbit, at the talk's size and under a third of Jupiter's mass, the outer from two dips 447 days apart, the first of them found only after reading the talk; and there are new planet candidates round R3024 and R611 ([`circumbinary`](circumbinary/README.md)).
6. **Weighing stars** ([`masses`](masses/README.md)): twenty-two pairs with both stars weighed and measured, whose distances agree with Gaia's to 1%, Sun-like stars whose edges brighten as they spin faster, red dwarfs on one mass–radius relation, as large 100 days from their partner as five, ringing giants, stripped giants still feeding their partners, tidally tilted pulsators, and vibrating stars whose beats come late and early with their orbits, a hidden companion's (A192) and four hidden pairs' ([`triples`](triples/README.md)) among them. A search for eclipses that last up to six days gives 155 slow pairs, 116 of them in no list asked, most with red giants and two of eighth magnitude, weighs nine giants by Gaia's velocities, and shows a hot star and the cool one it has stripped to a ninth of its weight ([`edge-on`](edge-on/README.md)). Two of the giants foretold to hide a vibrating star are seen to do it. Ninety-five bright red giants have a hidden vibrating star beside them whose beats run early and late on Gaia's orbit. With Gaia's tilts forty of them and their partners are weighed with no model of a star, typically 2.0 and 1.7 M☉, and the partner's light tells one hidden star from two; KIC 5620305's giant also rings, and its ringing gives the weight that its orbit does. AF Arietis, magnitude 6.4, hides its vibrating star every 153 days, and the vibrations stop each time. TIC 29510249's and TIC 378925584's giants and the vibrating stars they hide are weighed that way and by Gaia's sky orbits, four more slow pairs hide theirs, and R4599's beats give its whole orbit without a spectrum; where the beats do not swing, the vibrations belong to a neighbour.
7. **Tides** ([`circularisation`](circularisation/README.md), [`heartbeats`](heartbeats/README.md)): spins, orbits and light all follow the predicted strength, at about 0.8 of the textbook size. Red giants on stretched orbits beat once a turn, up to every three years, on the dates Gaia's velocities give, and all but fill their lobes when closest. Giants too far from their companions for tides still show who fed them: a quarter of those with light companions at 500–1,200 d are on rounder orbits than the rest.
8. **Ages** ([`clusters`](clusters/README.md), [`old-stars`](old-stars/README.md)): pairs that shrink as they grow up, pairs from the Galaxy's halo, and three old giants stripped by their companions.
9. **X-rays** ([`xrays`](xrays/README.md)): coronae that brighten as orbits shrink, no feeding compact companion, the giants that no longer ring glowing where the ringing ones are dark, and a stripped star caught in a ten-hour climb.
10. **Einstein in the timing** ([`timing`](timing/README.md)): the eccentric orbits turn at relativity's rate, and the second eclipses of the round ones run late by the seconds that light takes to cross them.
11. **The infrared, back to 2014** ([`infrared`](infrared/README.md)): triples found switching their eclipses on and off were doing so on schedule before TESS flew, what looks like R4022's disc shows at 3.4 and 4.6 μm, and two long periods that TESS alone left open come out wrong in the table (R1035, R2914). Twenty-two cool pairs hide beside hotter stars, and one short-period clock in twelve bends.
12. **K2, 2014–2018** ([`k2`](k2/README.md)): most of the catalogue's clocks foretell their eclipses of years earlier to about a minute; R1026 is a compact triple whose third star is the heaviest, R1692's vanishing eclipses are seen near their deepest, and volunteers had listed most of these stars first.
13. **Starspots seen through eclipses** ([`spots`](spots/README.md)): the way each eclipse leans as its star fades or brightens shows that the stars spin the way they are circled, whose spots a wave is made of, how far spots push the eclipse clock, and that red giants on stretched orbits turn at a few favoured rates, in steps much like those a theory of trapped spins foretells, and that the height of the tide alone says whether a partner holds a giant's spin; a quarter of the fastest spins turn out to be a neighbour's.
14. **The ultraviolet, back to 2003** ([`ultraviolet`](ultraviolet/README.md)): R947's eclipses are a white dwarf going behind a red dwarf, three times deeper in K2's light than in TESS's; a hot white dwarf keeps R801 company; giants on round orbits, and on long ones, hide the hot cores of the stars that once fed them, where theory puts them; and clocks set on TESS alone foretell eclipses that GALEX caught up to eighteen years earlier.
15. **The sky in 102 colours, 2025–2026** ([`spherex`](spherex/README.md)): SPHEREx finds 99% of the confirmed eclipses it can test on time, sides with every corrected period against the table, gives with NEOWISE and ZTF a second eclipse and a period to seventy-two stars that TESS caught once, with TESS's newest images a period to seven more of the slowest pairs, and draws the spectra of the red dwarfs hidden in the pairs from the light that goes missing when they pass behind their stars.

16. **Eclipsing giants on long orbits** ([`faint-giants`](faint-giants/README.md)): ZTF's six years, asked on Gaia's dates, give 401 more eclipsing giants, 155 with periods over 100 d, as many as geometry foretells; among them one that fills its Roche lobe and hides its partner for 38 days, and one whose heavy unseen companion turns out to be a hot star. Ten to fifteen others are crossed by thick, nearly dark discs round their partners, BG Gem and NY Cam among them; inside the heaviest, over 6 M☉, sits a hot star and not a black hole. A second reading adds forty, to 1,048 d, among them a giant that hides a star of over 4 M☉. Of 215 giants with partners of a mass function over 1 M☉, at least 45 partners shine, and one, at 43.75 d, is not seen where a single star should be. Half the partners known to shine would pass the usual colour test for a dark one; the tide measured in the infrared as well finds them, and rules out a hidden swollen star in that last system. Five giants show both the dark disc round their partner and the hot star inside it. About a third of the giants' partners too heavy to be one ordinary star are close pairs, and the clocks of 35 such pairs swing on Gaia's dates, foretold blind. One giant hides a pulsating star every 37 days, and the pulses, early and late round the orbit, weigh both; fast waves of their own are twenty times as common in giants with heavy partners. Among the 95,036 giants brighter than magnitude 12.5, 542 more eclipse, 435 of them in no list here, one of them a pair of red giants of magnitude 6.3; the naked-eye star A Boötis begins an eclipse on the last day that TESS watched it; two are twin red giants that hide each other every 48 days ([`edge-on`](edge-on/README.md)).

17. **Spectra from DESI, 2020–2022** ([`spectra`](spectra/README.md)): an outside check of Gaia DR4's orbits of red giants, 98% of which foretell velocities measured years later; 212 giants rich in barium, whose partners, wherever Gaia has the orbit, weigh what white dwarfs do; 1,061 Sun-like ones, whose unseen partners all weigh nearly the same, 0.62 M☉, give no light of their own and are white dwarfs, two of them only 10 and 15 days round; 32 more stars beside hot white dwarfs too light to have fed them; Hα that lights up in a giant only when its partner comes within eight radii, where big starspots begin too; 107 eclipsing pairs whose velocities follow the eclipse clock, 64 pairs not in the catalogue that DR4's orbits bear out; and masses for ten catalogue rows that had none.
18. **White dwarfs beside Sun-like stars** ([`white-dwarfs`](white-dwarfs/README.md)): Gaia DR4 weighs two kinds, and the lighter one, bared cores of helium, keeps to the weight that theory gives it at every period and stops where helium should light; barium appears in the neighbour only when the white dwarf weighs 0.59 M☉ or more, and the ones still hot are nearly all lighter than that. The stars beside the lighter kind move like far older ones than their weight allows: the dying giant fed them, and they kept about half of what it lost. It also spun them up: beside a white dwarf still hot three stars in four turn in days, and as it cools they slow down on the same law as newborn single stars. The eclipses that never come count them too: on orbits of 400–1,500 days rounder than e 0.2, seven in ten of the unseen partners cast no shadow, while on stretched orbits every one eclipses as an ordinary star should. Giants tell the same: on orbits over 80 days their heavy partners eclipse as often as they should, the light ones less than half as often. Three in four red giants on near-round orbits of 500–1,100 days have a white dwarf beside them, and those giants were fed too, but only on orbits up to about 1,100 days.
19. **The orbits Gaia cannot see** ([`orientations`](orientations/README.md)): DR4 lacks orbits near 47, 54, 75, 92–98, 183 and 365 days, by as much as its scanning law foretells, and near 47, 92 and 365 the kept ones turn mostly one way. Outside the gaps, 843,020 orbits face every way alike: binaries follow neither the Galaxy, nor their neighbours, nor their cluster. The same law, set on 696 real dates, tells when Gaia looked at any star, and shows nine catalogue rows whose Gaia period is an echo of their eclipses.
20. **Gaia's edge-on orbits, searched blind** ([`edge-on`](edge-on/README.md)): of 11,376 Sun-like stars whose DR4 orbits are nearly edge-on, 1,116 outside the catalogue eclipse repeatedly, all but two on Gaia's period, up to 913.6 days, and 378 more once or once of each kind, of which 75 have since come again on Gaia's dates, up to 319 days apart, and 49 are not theirs or not eclipses; 25 stars held back for want of a repeat now have one; two eclipse off Gaia's dates and have stopped, each with a pair hidden inside its orbit ([`triples`](triples/README.md)); 405 of the 1,116 have not been published as eclipsing. Where only one of a star's two eclipses was known, Gaia's orbit dates the other: 26 came in TESS's newest images and four in ZTF, half of them deeper than the known one, and eighteen deep ones that TESS has not seen are dated for 2027, nine of which ASAS-SN's archive shows in place. As many eclipse as the tilts foretell, so the tilts can be trusted, except on round orbits, a third short, where white dwarfs, heavy or old, may hide: the only two round ones where a white dwarf's lens could be seen both show it. In the full-frame images 89 more eclipse on Gaia's dates where QLP showed nothing, one of them of magnitude 6.7, up to 1,263 days apart. Slow eclipses, a day to nine days long, turn up in 155 stars and then in 147 more red giants, and in one of those systems two giants eclipse each other every 922 days.

<!-- list of findings: written by index.py -->

## Triples

In full: [`triples/README.md`](triples/README.md).

- A hundred bright red giants are circled by a close pair of stars, and the pair's own clock weighs the giant: its eclipses come early and late, by up to half an hour, exactly as Gaia's orbit of the giant says. *(solid)*
- R5160 is triply eclipsing: every 221.5 days its pair goes behind a red giant, one star after the other, and the pair's own eclipses stop until it comes out. *(solid)*
- R5209 is triply eclipsing too: every 89.86 days its pair crosses the face of a red giant for four days, and in between it goes behind. *(solid)*
- TIC 197066119's pair goes behind its giant for nearly five days every 115.6 days, one star after the other. *(solid)*
- A red giant hides its two partners one after the other, in steps, every 196 days, and the steps and the pair's late clock weigh all three: 3.6 ± 0.6, 1.9 and 2.0 times the Sun. *(solid)*
- TIC 86252824's hidden third star is found in Gaia's velocities: it goes round in 246 ± 2 days on an orbit that crosses the pair's at 45° or more, it tipped the pair out of eclipse by early 2020, and it is now pulling the pair's round orbit into a long ellipse. *(solid)*
- A red giant of magnitude 9.2 and the two stars that eclipse each other beside it are weighed one by one: 1.8, 1.4 and 1.1 times the Sun, with the heaviest grown to nine times its size. *(part solid)*
- Two more red giants are circled by an eclipsing pair that passes in front of them: one of magnitude 9.2 every 107 days, one of 11.7 every 715 days, and both pairs' eclipses run early and late as Gaia's orbits say they must. *(part solid)*
- TIC 178010808, a published triply eclipsing triple, is weighed anew with Gaia's velocities and seen to cross on eight laps since 2016: a nearly touching pair of two 1.5-M☉ stars crosses the face of a swollen star of 1.6 M☉ and 2.9 R☉ every 69.023 days, and the pair's own eclipses run early and late as it goes round. *(part solid)*
- TIC 366475505's eclipses last about ten years in all, and TESS has seen nearly the whole of it: 17% deep in 2019, 43% in 2022, 19% in early 2025, and gone by the end of 2027. *(solid)*
- Forty stars whose unseen companion would weigh what a white dwarf does hide an eclipsing pair, and eleven of those pairs are new here with settled clocks. *(part solid)*
- R5081 is triply eclipsing: a pair of like dwarfs goes behind a brighter star every 191.08 days, and both stars can be seen to vanish and come back one after the other. *(solid)*
- R7296 is two eclipsing pairs in one point of light, of 14.07 and 46.383 days. *(solid)*
- R2958 is three Sun-like stars, and the third, with a third of the light, explains four things at once: eclipses too shallow, a clock that swings by 15 minutes, a sky orbit in Gaia far too small, and velocities a quarter too low. *(solid)*
- Thuban, the North Star of the pyramid builders, has a third star, on a 20-year orbit that is tipping the bright pair into eclipse: seen from Earth the pair eclipses only from about 1829 to 2809, and never did while Thuban marked the pole. *(solid)*
- R10572's eclipses have been tipped out of sight by a third star, and come back between about 2032 and 2045. *(solid)*
- R9651 may eclipse for one year in several decades, and TESS happened to look in it. *(tentative)*
- R8974's clock jumps by an hour each time its third star swings past, next on 2027 January 3. *(solid)*
- R8989 is two eclipsing pairs with all but the same period, 5.68223 and 5.69162 days, in one point of light. *(solid)*
- R8512 is one eclipsing pair, not two: the second set of eclipses, every 3.06896 d, belongs to a neighbour. *(solid)*
- R8795 is four stars: its two eclipsing pairs circle each other, and their clocks swing opposite ways. *(solid)*
- R8866 is four stars, and its two eclipsing pairs run late and early by turns on the 1,072-day orbit Gaia sees. *(solid)*
- R8998 is four stars whose clocks hide it: the pairs' pull on each other mostly cancels the light's delay in one pair and doubles it in the other. *(solid)*
- Eight more stars listed with two eclipsing pairs, asked the same way. *(open)*
- R9284 is a Sun-like star with two red dwarfs, one every 8.5 days and one every 181 days, going round the same way in nearly one plane, and both cross its face. *(part solid)*
- Two hidden pairs cross their third stars in TESS's newest images: R9288 every 249 days, R5646 every 354. *(solid)*
- R8508 is triply eclipsing: two Sun-like stars, 3.004 days round, cross a hot star of 2.3 solar radii every 308 days, and what decided the side they pass on is a neighbour's light. *(part solid)*
- R8295 is three hot stars, and its pair takes 4.3115 days, twice the listed period: near-twins of about 2.1 and 2.2 M☉ that eclipse each other in turn, in Gaia's 444-day orbit with a star of about 4 M☉. *(part solid)*
- R9353's eclipses keep no steady clock because a brighter star pulls its pair about every 141 days, and one three-star model puts 30 of them, over eight years, within three minutes. *(part solid)*
- A body of 1.2 Suns that gives almost no light circles the eclipsing pair R5558, and one of 0.7 Suns circles R9004: their eclipse clocks and Gaia's wobble weigh both. *(part solid)*
- Gaia's wide orbits foretell when hidden pairs eclipse years later: set on TESS's eclipses to the autumn of 2025, the clocks of 30 triples put those of 2026 a middle 1.3 minutes from where they fell, where a steady clock is 6.3 minutes off. *(part solid)*
- Eclipse clocks and Gaia's velocities together weigh the stars of 22 hidden-pair triples with no model of any star: the lone star's path comes from its velocities, the pair's from light's travel time, and Kepler's law does the rest. *(part solid)*
- Hidden pairs' triples rarely have a fourth star close by: once Gaia's wide orbit is taken out, the clocks of 94 pairs keep time to their errors, and two at most still bend. *(solid)*
- Twenty-six hidden pairs whose clocks had stopped in 2021 for want of light follow Gaia's wide orbits through 2026, and their paths are the size that ordinary stars ask for. *(solid)*
- Infrared eclipses tell a bright third star from a dark one: of 53 hidden pairs whose light and wobble allow a dark companion of about a Sun, 33 eclipse too deeply at 3.4 microns for it. *(part solid)*
- Four hidden pairs take twice their listed periods: two like stars eclipse each other in turn, and only the small difference between one eclipse and the next gives them away. *(solid)*
- TIC 387238782 eclipsed for two and a half years, by up to half its light, and stopped in December 2019; it should not begin again before about 2040. *(solid)*
- TIC 153592466's hidden pair eclipses for some nine months in ten years, and TESS happened to look in one of them. *(solid)*
- R5722's eclipses, gone since 2022, should be coming back about now: about 4% deep in January 2027 and back to 13–17% in 2028. *(tentative)*
- R9427 lost a quarter of its light at every main eclipse until mid-2023 and loses none by early 2026: its third star has turned the pair out of our sight. R9547, R9113 and R7310 have stopped eclipsing too, and R5754's eclipses are still growing. *(part solid)*
- R9427 and R9547 stopped eclipsing because a third star tips each pair out of our sight; R9547's goes round the same way as its pair, and R9427's may circle backwards. *(part solid)*
- R7310's eclipses ran from 2014 to 2024 and come back in about 2044: the same three-star model, now with Gaia's own wide orbit in it. *(solid)*
- R5754's big star vibrates, and with the vibrations taken out its three stars make sense: a season of eclipses from about 2018 to 2042, now nearly at its deepest. *(solid)*
- Vibrating stars tell their own orbits: in R8617, R5705, R10047 and R5543 the star's beats come up to 20 minutes late and early in step with Gaia's wide orbit, and weigh the hidden eclipsing pair it circles. *(part solid)*
- R5792's eclipses go down a staircase, one step each time its third star swings close: the last step was in spring 2022, the next, around the first months of 2028, puts out its second eclipse, and the same orbit gives the dips of 2001–2026 in two other surveys their depths and leaves the Harvard plates of 1885–1954 empty, as they are. *(solid)*
- R5731's eclipses began in the 1970s, were total or nearly so around 2010 and are gone by about 2040: a half-solar-mass third star turns the pair, on the orbit Gaia measured. *(solid)*
- One look at every eclipse in the catalogue finds 152 stars whose eclipses have grown or faded by a quarter or more since 2018, 101 of them with no such note before, and the rate follows the clock of a third star's pull: one pair in eight where P₃²/P₁ is under 300 years, one in 26 from there to 1,000 years, one in 220 beyond, one in 240 where Gaia sees the pair's own orbit and no other. *(solid)*
- The closer a third star circles, the flatter the triple, down to about a degree inside 300 days: if every pair there leaned from its third star by 3°, 18% would change depth, and 7% do. *(solid)*
- Sixty-six of the changing pairs are solved as three stars, with the dates their eclipses begin and end: R5579, R9644, R9251, R9465 and, by Gaia's light of 2015, R9421 have stopped, R9669 has lost one of its two, R5569, R5581, R10639, R5537, R9615 and R5420 lose theirs by about 2028, and R6022, R9148, R5510, R5541 and nineteen others are still growing. *(solid)*
- Eleven pairs change fast though Gaia sees only a curved path and no orbit, and in five of them the curve cannot be the star that tilts them: a second, closer one must hide under it. *(solid)*
- R1565 (TIC 417701432, G 15.5, 9.366 d) has a third star that comes round in about 446 days and circles the same way as the pair, 11–14° from its plane; its eclipses alone show it, and Gaia gives it no orbit. *(solid)*
- Eight bright pairs with two Gaia orbits are tipping into, out of or along eclipse, and three stars under gravity give all their light: TOI-1366 began to eclipse about 2012 and TIC 336750115 in 2021, TIC 317868165 is stopping now, TIC 34040424 stops at the end of 2028, R5695 by about 2032 and TOI-946 about 2037. *(solid)*
- Seventeen hidden pairs are caught tipping into or out of eclipse, each explained by three stars under gravity: R5628 and R5441 are at their last eclipses now, R9684 loses its own within two years, and R5653, R9416 and R5510 are still growing.
- The lone dips of the 2,752 hidden pairs R7661 on: four triply eclipsing triples, the rest scattered light, spots, neighbours and pairs' own second eclipses. *(solid)*
- R10160 holds a second eclipsing pair, and its first one's stretched orbit swings right round in 33 years. *(solid)*
- Among 2,752 more hidden pairs, R10160 is the only new star shown to have a second eclipsing pair of its own; nearly all other second clocks are neighbours'. *(solid)*
- R10405's third star outweighs the pair it pulls on. *(tentative)*
- In 184 stars where Gaia DR4 reads two orbits at once the inner pair eclipses, 153 of them outside the catalogue, and the eclipses run early and late as the second orbit says they should. *(solid)*
- Six of Gaia's third bodies are close pairs, and each runs late when the bright pair runs early: six quadruple stars with their mutual orbits, 450 to 1,122 days, and the weights of both halves. *(solid)*
- A heavy third star is a pair: where Gaia's two orbits ask for a third body of more than 1.2 M☉, one in five shows the eclipses of a close pair, and below 0.8 M☉ none of 952 does. *(solid)*
- In these triples the two orbits share a plane, to within some 30°. *(tentative)*
- The drifts Gaia saw in 2014–2020 have mostly turned round since, so the third stars behind them take some 8 to 12 years. *(solid)*
- The "dark companion" of the seventh-magnitude giant HD 18220 is two ordinary stars: the giant hid them one after the other in October 2026 and they came out one at a time. *(solid)*
- A second neutron-star candidate, Gaia DR4 4858371279004216192, is most likely two near-twin orange dwarfs that eclipse each other every 4.4734 days. *(solid)*
- Both pairs of the four-star system TIC 265143271 eclipse, and each feels the other: the bright star's 8.879-day eclipses swing as the pull of the 1.58-day pair, 780 days round, says they should. *(solid)*
- TIC 258507555 is most likely two eclipsing pairs circling each other in 279 days. *(solid)*
- Twelve hidden pairs keep clocks too steady to ride the orbit Gaia gives their star, so these are two separate binaries on one point of light.
- R5859 eclipses on Gaia's own 25.35-day orbit; its 0.716-day pair belongs to neither star of it. *(solid)*
- R5349 is two separate eclipsing binaries, not a triply eclipsing triple: one of 2.408 days, one on Gaia's own eccentric 57.15-day orbit. *(solid)*
- R5732's 17-day pair has been growing into eclipse since about 2018 as its third star tilts it, and on Gaia's date in August 2022 it crossed that star for two days. *(solid)*
- Six of the hidden-pair stars show the eclipses of two separate pairs, and in one, R6438, the two clocks lean opposite ways, as they must if the pairs circle each other. *(solid)*
- R5954 is not triply eclipsing: its 22.18-d eclipses come from a second pair, separate from the 2.80-d one. *(solid)*
- R6232 hides one of the longest eclipse clocks in the catalogue: besides its 1.0-d pair, a 5.2% eclipse of 7.4 hours comes every 607.527 days. *(solid)*
- R6509's hidden pair crosses a third star, or is crossed by it, in three seasons 741 days apart, and then not in the fourth. *(solid)*
- R5461 is three stars in one plane that all eclipse: in the first day of TESS's newest images its hidden pair crossed the Sun-like star, on the date Gaia's orbit gives, and ground telescopes saw it do so in 2019, 2021 and 2022. *(solid)*
- TIC 308384711, a giant star just too faint for the naked eye, carries a pair of near-twin stars heavier together than itself, and the pair is tipping out of eclipse: 3.4% deep in 2018, half a percent in 2024, and due to be gone during 2027. *(solid)*
- TIC 100196036 is three stars in one plane, all eclipsing one another: two red dwarfs 21.6 days round, circling a Sun-like star every 346 days and crossing it, one after the other, on every lap; ASAS-SN's nights and Gaia's velocities, back to 2015, bear the orbit out. *(solid)*
- Stars that hide an eclipsing pair ride wide orbits seen edge-on, 10° off where others are 31°: about half of these triples are flat to a few degrees, and the closer the third star, the more of them. *(solid)*
- The leans pass a test of their own: they foretell that 25 of 389 hidden pairs should have changed their eclipses by over a third since TESS first looked, and 24 have. *(solid)*
- Third stars turn their pairs' stretched orbits at the rate gravity asks: forwards when the triple is flat, not at all or backwards when it leans. *(solid)*
- R5417's orbit turns backwards against its own tides, because its third star circles the wrong way round. *(solid)*
- R5383's orbit turns once in 217 years, and the speed tells how its two hidden stars are packed inside. *(solid)*
- Gaia's wide orbits, with the third star's weight, explain three more orbits that turn backwards eclipse by eclipse, and 2026 tells how two of them lean. *(part solid)*
- Eclipse times seldom tell which way round a third star goes: five of 29 tight triples decide. *(solid)*
- R5807's eclipses are a visit of some nineteen years, about 2014 to 2033, and a leaning third star is stretching and slackening its pair's orbit every 250 years. *(solid)*
- Gaia's velocities of 37 hidden pairs put the pairs' eclipses where TESS sees them, so the velocities, the eclipses and the wide orbit belong to one system; four pairs of 1.6 to 7.7 days are not as stretched as Gaia says. *(solid)*
- Stretched pairs ride leaning orbits. *(solid)*
- R5343 has one eclipse a turn, and its "second eclipse" is a starspot wave. *(solid)*
- The tilt of Gaia's orbit, which no review looked at, vouches for the confirmed hidden pairs: some nine in ten of them sit on their star, and about half of the probable ones do. *(solid)*
- TIC 259232393 is a Sun-like star with a hidden pair of red dwarfs, and its eclipses come early, late, long and short because the pair is turning as it passes: one took 9 hours and another 41. *(solid)*
- R5223 is a triply eclipsing triple whose pair leans some 42° from the giant's orbit: ZTF saw its whole eclipse season, from nothing in 2018 to a fifth of the light in 2021 and nothing again in 2024, and the next opens about 2037. *(solid)*
- R5918 is a giant that eclipses with one smaller, hotter star on Gaia's 90.1-d orbit, 32% deep and 8% deep in turn; the 1.72-d pair in its light belongs to a neighbour. *(solid)*
- R5554 is a triply eclipsing triple: every 413 days its 7.7-d pair goes behind a giant, once lingering there for three and a half days, and the pair is tipping out of eclipse. *(solid)*
- Two published triples, met here blind, show how good the three-star fits are: R5143 and R5074 come out with the published masses and radii to about 20%, and R5074's lean of 4.4° against a published 4.1 ± 0.8°. *(solid)*
- R5563 is a triply eclipsing triple of three stars not far apart in size: twice within 56 hours in 2024 a fifth to a quarter of the light went out as the 8.43-d pair and its companion on Gaia's 205.6-d orbit crossed. *(solid)*
- Two more triply eclipsing triples come from reading the light of 863 hosts for the wide companion's own eclipses; the other drops there are scattered light, spots, neighbours or already explained. *(solid)*
- Among ordinary stars, up to a third of the unseen partners that outweigh their star by half or more are close pairs, once flat triples are allowed for. *(solid)*
- R935 is an eclipsing pair circled by a dark body of about 54 Jupiter masses, most likely a brown dwarf, on a 4.25-year orbit. *(solid)*
- R1455 is a triple whose third star is about as small as a star can be, near 0.1 M☉: its eclipse clock follows Gaia DR4's outer orbit. *(solid)*
- R1677 is a triple whose eclipse clock and Gaia DR4 see the same 7–8-year orbit, with a third star of 0.35–0.5 M☉. *(solid)*
- R1150's third body is an ordinary star of about 0.35–0.55 M☉ that Gaia's orbit alone would pass off as a 0.2-M☉ red dwarf; the eclipse clock and Gaia's velocities close in on it from either side. *(solid)*
- An outer orbit's “dark” mass needs the eclipse clock before it is believed: of 16 DR4 orbits with a least third mass under 0.4 M☉ and times enough, three are shown to be faint stars and three are not. *(tentative)*
- R1511 is a triple: its eclipses run 45 minutes early and late on a 5.7-year orbit that Gaia DR4 also sees, with a third star of about 1.3 M☉ passing close to the pair. *(solid)*
- R113's third star takes nine years or more to go round, not the 6.5 that Gaia DR4 gives: the eclipses ran an hour early in 2014–2015 and have kept time since 2019, longer than the shorter orbit allows. *(solid)*
- R1364 is a triple with a nine-year orbit, 3,000–3,700 d, round something of at least 1.0–1.3 M☉, and its eclipses have just begun to run late again, as that orbit says they should. *(solid)*
- Gaia's outer orbits, set to TESS's eclipse times alone, foretell when eclipses fell in 2013–2018, years before TESS flew. *(solid)*
- Two more pairs have a third body near or below the hydrogen-burning limit, if it is dark; a third, R1296, more likely hides an ordinary star. *(tentative)*
- The closer a third star circles, the flatter the triple: among Gaia DR4's outer orbits shorter than 500 d about seven in ten lean less than 20° from the eclipsing pair, beyond 2,000 d three in ten, where orbits thrown at random would have one in seventeen. *(solid)*
- The stars whose eclipse times drift are the stars whose Gaia proper motion changes between DR3 and DR4: the two methods see the same third bodies. *(solid)*
- Where Gaia's epoch astrometry shows an acceleration, the eclipse times show the same third body's pull along the line of sight. *(solid)*
- For the walk's new candidates, Gaia's epoch acceleration, Gaia's proper-motion change and the eclipse times fit one dark third body in 21 of 26 rows timed in five or more sectors, and the eclipse times of six newly timed rows curve as Gaia's pull predicts. *(solid)*
- Eclipse-timing light-travel orbits fitted together with Gaia's DR3-to-DR4 proper-motion change recover R2025's DR4 outer orbit without using it, place R3143's third body on a 7.4–9.6-yr orbit tilted 20–57° from the sky, and say R2672's timing departure is not light travel. *(solid)*
- Gaia's proper-motion walk names 105 catalogue rows with a third body that nothing else here shows, DR4's epoch astrometry finds the pull itself in 43 of the 82 tested, and the eclipsing pairs with periods under 3 days carry third bodies about twice as often as those at 3–30 days. *(solid)*
- 62 catalogue sources have DR4 astrometry from the Source Environment Analysis, which resolved a companion 0.16–1.63″ away; their proper-motion walk can come from that resolution, and setting them aside changes none of the walk's statistics. *(solid)*
- Gaia DR4's outer orbits, put into the eclipse times with only an amplitude free, fit R1850, R969, R625 and A95, settle which body eclipses in R969 and R1842, and add a dynamical delay to R1608. *(part solid)*
- R2311's eclipse times follow Gaia DR4's 7.7-year astrometric orbit with no orbital parameter fitted, and the tertiary is a dark star of about 0.25 M☉. *(solid)*
- R2549's eclipse times and Gaia DR4's epoch velocities both follow DR4's 7.9-year astrometric orbit on the branch opposite the published ω, and the tertiary is about 0.55 M☉ if dark. *(solid)*
- Among the December 19 additions with a Gaia DR4 astrometric outer orbit, the eclipse times take DR4's published ω branch about as often as the opposite one, and DR4's periastron phases show in the times as a group. *(solid)*
- R2087's third body, 1.55–1.78 M☉, gives too little light to be one star; two K dwarfs fit its light, colour and Gaia's photocentre, which would make R2087 a 2+2 quadruple. *(tentative)*
- R2139 and R2320 are accelerated both on the sky and along the line of sight: Gaia DR4's jerk solutions and the curvature of their eclipse times both point to third bodies of at least about 0.2 M☉ on orbits of about a decade. *(tentative)*
- R2041's eclipse times and Gaia DR4's epoch velocities share one outer orbit of 7.7 years or more, which needs a tertiary of at least 1.0–1.2 M☉. *(solid)*
- A73 is an old, triply eclipsing triple of 0.85, 0.66 and 0.58 M☉: one three-body model fits 47 eclipses that fade from 34% to 13% and return, and the third star's crossings of 2024, and Gaia's velocities, five to ten years earlier, follow it and set its scale. *(solid)*
- R2912's eclipses come and go on a cycle of about 16 years, and they are going now: three Sun-sized stars in a nearly flat triple, solved from thirteen years of infrared and ground light around 13 TESS eclipses. *(solid)*
- R563 is a compact triple whose 0.24-M☉ third star, on a 93.6-d orbit tilted 26° to the pair's, turns the pair in and out of eclipse and crossed the bright star in 2024. *(solid)*
- A second eclipsing pair hides in the light of dozens of catalogue stars; most are neighbours, but R1997, R2872 and R1013 carry theirs on the target to within a few arcseconds and R1914 and R2354 on a bound companion, five candidate quadruples of two eclipsing pairs. *(solid)*
- R1003's eclipses switched on between 2023 and 2026 because the third star of Gaia DR4's 206-d orbit is tipping a pair of light young red dwarfs into view; TESS sectors 112–114 (from late December 2026) should find its primaries grown from 14% to 20–24%. *(part solid)*
- R755's eclipses were on in 2025 and off before and after it, an eclipse epoch shorter than 3.8 years, which Gaia's tilted outer orbit gives for mutual inclinations of about 20–30° or more. *(solid)*
- R776 blinks: a hot star on Gaia's 59-d orbit swings its 3.18-d pair through eclipse for about a year at a time; Gaia's velocities are the hot star's, and one model carries them and the eclipses. *(solid)*
- R1857's eclipses find Gaia's outer orbit by themselves: the third star, the brightest of the three at 1.27 M☉, goes round the pair every 260 d on an orbit tilted by 19°, and switched the eclipses on in 2019 and off in 2023; Gaia's velocities are that star's. *(solid)*
- R1341's wandering, deepening eclipses are the work of a 1.14-M☉ third star on a 66.46-d orbit, and one three-body model carries all 80 of them from 2019 to 2024: the primaries to 1.0 min through swings of six hours. *(solid)*
- R1337 is a quadruple: two red dwarfs eclipse each other every 9.55 d, a third of 0.21 M☉ goes round them every 200 d on an orbit tilted by 29°, and the K dwarf that gives 86% of the light is a fourth star further out. *(solid)*
- A search of the catalogue's QLP light curves for eclipses that come and go finds three more compact triples whose pairs precess through the eclipse band: R563, R1857 and R1337.
- R1732 is a triply eclipsing compact triple whose orbits are flat to within about half a degree and whose eclipse clock also carries a slower fourth body's pull: one flat three-body orbit with a steady line-of-sight acceleration of about +0.9 km/s/yr fits all eleven TESS pair eclipse times, TESS's tertiary eclipse and five more tertiary eclipses that ASAS-SN and ZTF caught in 2018–2025, and predicts each tertiary eclipse when it is left out. *(solid)*
- R3559 is a triple whose third star Gaia sees as well: DR4's 1,085-d astrometric orbit, its epoch velocities and the eclipses fit one three-body solution, a dark star of 0.37 M☉ on an orbit tilted 20–60° to the pair's, and the tilt makes the eclipses a passing phase that ends in the 2040s or 2050s. *(solid)*
- R3580's eclipses grow longer and deeper because the pair is tilting toward edge-on, and Gaia DR4 has the third star that can do it, on a 1,738-d orbit. *(solid)*
- R3595 carries a third star in Gaia DR4 as well, 0.64 M☉ on an 852-d orbit, and its steady eclipses say that orbit is nearly flat with the pair's or caught at a turning point. *(solid)*
- R3761's grazing eclipse on its 111.8-d orbit got a fifth shallower and 7% shorter between 2020 and 2026, as a slow tilt out of eclipse makes, and Gaia also calls for a third star there. *(tentative)*
- R3164 is a triple whose third star Gaia DR4 also sees: DR4's own astrometric orbit (1,592 d, e 0.29) matches the one the eclipse times found blind, and one model fits the 40 eclipse times, Gaia's 45 epoch velocities and DR4's outer elements together, with a 0.46-M☉ star on 1,629 d inclined 12–14° to the pair, the least tilt DR4's inclination allows: the timing and the eclipses' steady shape both rule out more. *(solid)*
- R3124's eclipse times, Gaia DR4's epoch velocities and DR4's acceleration and jerk together need a third body of 0.17–0.42 M☉ on an outer orbit of about 3,000 d or longer; Gaia's own transits then leave 3,150–4,200 d (0.17–0.27 M☉) or 9,500–15,000 d (0.35–0.49 M☉). *(solid)*
- R1996's eclipse-timing swing is the light travel of the outer orbit Gaia DR4 publishes for it: DR4's curve at its own size, with no free parameter, takes the TESS sector means from χ² 63 to 1.4, and a free scale comes back 0.96 ± 0.12, a dark third body of about 0.24 M☉ on a 3.8-yr orbit; TESS's 2026 eclipses, held out, land on its forecast within 0.13 min. *(solid)*
- Of the 30 new outer orbits Gaia DR4 publishes for catalogue rows, one more (R1996, entry above) is confirmed by TESS's eclipse clock at the photocentre's own size; R3091's DR4 orbit is not what moves its eclipses, and most of the rest are either dominated by the third body's pull or have too few TESS epochs to test. *(solid)*
- A Gaia velocity swing too small for the eclipse's depth marks a hidden bright third star: 25 of the catalogue's 1,119 single-lined systems with a dwarf companion show one, and as a group their eclipse shapes say the same without any velocity. *(solid)*
- R3091's third star is bright, about as bright as the eclipsed star itself, which explains why Gaia's velocity and photocentre orbits both read far too small. *(solid)*
- R3170's third star outshines the eclipsing pair: Gaia DR4's astrometric outer orbit fits six of its eight TESS sectors' eclipse times to within a minute once the pair is put on the far side of the photocentre, which needs a third star of about 1.6–1.9 M☉ giving about 70% of the light. *(tentative)*
- R3495's outer orbit from Gaia DR4 (7.0 yr) fits its three TESS timing epochs and puts its early-2027 primaries within 3 min of the line, which one ground eclipse can check against the longer and shorter orbits still open. *(tentative)*
- R2347 is a compact triple: a third star of about 0.3–0.4 M☉ on a 234-d orbit (e₂ about 0.2), 22–24° from the 13.28-d pair's plane, carries the pair through the eclipse band and moves its eclipses by up to 20 min within a month; the eclipses were grazing in 2018, central in 2023, and end about 2027.6–2028.0. The times also carry a slow term, common to primaries and secondaries: light travel across the orbit of a fourth star of about 0.45–0.9 M☉ on 9–16 yr, inclined 60–75° to the sky, which Gaia's velocities and its proper motions, changing from DR2 to DR3 to DR4, carry too. *(solid)*
- R2502's deepening eclipses and 40-minute jumps come from a 1.4-M☉ third star on an eccentric 788-d orbit tilted 36° to the pair's, and Gaia's velocities move in step with it. *(solid)*
- R3241 is a compact, nearly flat triple: Gaia DR4's astrometric 237-d companion of 0.6 M☉, 2–4° from the pair's plane, turns the 11.14-d pair into eclipse from 2021 and moves its eclipses by ±35 min. The eclipses alone pick that orbit out of every period tried, and they put the pair's velocity on the same astrometric branch as Gaia's epoch velocities. The eclipses keep deepening, to about 150 ppt by 2028.5. *(solid)*
- R3244 is a triply eclipsing triple: its 0.29-M☉ third star crosses the primary once every 142.6 days, and the orbit found from timing and Gaia alone foretold all three crossings TESS caught. *(solid)*
- R2964 is a triply eclipsing triple: a 0.31–0.33-M☉ third star on Gaia DR4's 99.35-d orbit crosses the primary once a lap, seen by TESS once, by ZTF on two other nights and by ASAS-SN on eight from 2015 to 2025, all where the orbit names them. *(solid)*
- A search of the catalogue's light for extra single dips finds the crossing that makes R2964 triply eclipsing (entry above), second eclipsing pairs in R1767 and R1787, two shallow dips in R3024 that a planet would make, and one dip of R563; the other clean ones belong to neighbours. *(solid)*
- R3244 is a flat triple: one 0.29-M☉ third star on Gaia DR4's 142-d astrometric orbit, within 5° of the pair's plane, fits its eclipse times, its lengthening eclipses, its drifting secondary eclipse, DR4's astrometry and DR4's epoch velocities together, and predicts each sector pair it is not fitted to within a few minutes. The same-signed curvature in every sector pair comes from when TESS looked: its two-year revisits fall about five outer orbits apart, each on the approach to an outer periastron. *(solid)*
- Run over 1890–2100, the three compact triples' solutions say R3244 never stops eclipsing, R3241 eclipses all but about 15 years of the two centuries, and R2347 eclipses in seasons of about ten years, two every 80 years or so: the last ran about 1973–1986 and the next starts about 2048–2053. *(tentative)*
- The catalogue's compact-triple solutions are dynamically stable over thousands of years, R2164's only about 10% outside the stability limit, and the two fits inside the Kozai–Lidov range of mutual inclination (R2916's steep 86°, R2502's uncapped 69°), each with a tamer rival that fits as well, drive their pairs to contact within decades. *(solid)*
- R2347's fourth star, integrated as a body, moves the eclipse seasons by years and leaves the fit to 2018–2026 as good as its light-travel term: the next season starts 2049–2057 (2052–2056 for the orientations the times favour), the last began 1967–1979, and the seasons before 1950 move by up to a decade, because the fourth orbit's node against the triple's is unknown. *(tentative)*
- TIC 241172889 (Gaia DR4 926779076903669504, a 12.71-d SB1 the house screened as GD371) is tilting out of eclipse: from 2020 to 2023 its eclipses get shorter as they get shallower, which a tilt does and dilution cannot, and they should stop around 2028. *(solid)*
- About one in eight of the catalogue's eclipsing pairs with a Gaia DR4 third star will stop eclipsing by 2050, and roughly two in five by 2500: an eclipse in a close triple is a passing season. *(tentative)*
- R1692's deep eclipses are vanishing: Gaia DR4's 1,581-d third star, a red dwarf of about 0.46 M☉ on an orbit steeply tilted to the pair's, is turning the 42.7-d pair away from us. Primaries were 54% deep when K2 watched in 2017, about 40% in 2018–2021 and 26% in 2023, should be 14–15% at the turn of 2027, and end between about 2034 and 2038. ZTF points that the fit never saw fall where it says. *(solid)*
- R2776's eclipses have gone: Gaia DR4's 509-d third star, a red dwarf of about 0.48 M☉, turned the 10.69-d pair out of our line of sight between 2019 and 2022. They hid 14% of the light in early 2019, 11–12% that summer, 8% in 2020 and 1.5% in 2021, and TESS sees none in 2024; around 2012 they should have hidden half of it. ZTF points that the fit never saw fall where it says. *(solid)*
- R288's eclipses have switched on: TESS finds none in 2018 or 2020, 13 ppt in 2025 and more in 2026, as a pair tilting into view at 0.12° a year would show. *(solid)*
- R3279's eclipses have been growing out of nothing since TESS first looked, and Gaia DR4's 654-d third star can turn the pair that fast. *(solid)*
- R4162's eclipses faded out in a year and should be back since the first half of 2026: a flat triple whose 6° tilt is enough to switch its close pair off for six years at a time. *(solid)*
- R4612 is a triply eclipsing triple that lies almost perfectly flat, and one three-star orbit gives all its light from 2018 to 2026: a K dwarf and an M dwarf circle each other every 8.67 d, and every 116 d both pass in front of a Sun-like star. The next big crossing is on 2027 January 23. *(solid)*
- R4152 eclipsed in early 2021 as a pair nodding through our line of sight under Gaia's 87.5-d third star, and which way it nods is open. *(tentative)*
- The 624 additions on edge-on astrometric orbits hold no further switching pair, extra crossing or bound second pair that QLP's light can show. *(solid)*
- No second eclipsing pair turns up on the star itself among the 294 additions of December 26, nor among 396 catalogue rows too faint or crowded for QLP, apart from R4920's own. *(solid)*
- R4770's eclipses are still growing. *(tentative)*
- R4726 is a triply eclipsing triple caught turning over: its close pair eclipsed in 2019, grazed in 2020, eclipsed again in 2023 and stopped, and by 2026 the third star was crossing instead. *(solid)*
- R3333's eclipses more than doubled in depth between 2019 and 2026: two Sun-like stars that began eclipsing about 2012 and are still turning edge-on. *(solid)*
- Among 62 more rows with a third body, carried from QLP's last look into the 2025–26 cubes, R3333 is the only new changer. *(solid)*
- Searched for eclipses that come and go, every catalogue row with a TESS clock gives eleven switching or fast-changing pairs, three of them new: R2776, R288 and R3279. *(solid)*
- R1296's eclipses are deepening, in TESS and ZTF alike, and Gaia's third star may be why. *(solid)*
- In ZTF's six years nearly every eclipse in the catalogue keeps its depth. *(solid)*
- R2916 is most likely a flat, lasting triple: a star of about 0.45 M☉ on Gaia DR4's 124-d orbit, tilted only about 4° from the pair's, has been turning the 3.28-d eclipses on since 2018, from 3 ppt and 1.1 h (2019.1) to 71 ppt and 2.7 h (2026.9). A near-perpendicular orbit (84–94°) fits as well, but it would ruin the pair within decades; the eclipse depth of 2029 tells them apart. *(tentative)*
- R3227's grazing eclipses deepen because the third star Gaia DR4 finds on a 786-d orbit, about half the Sun's mass, is tipping the pair toward edge-on: the primary goes from 3 ppt (2022.6) to 10 (2025.4), and should reach 18–20 ppt when TESS returns in spring 2027. *(tentative)*
- Among the December 19 additions, R2347 and R2502 are the only pairs whose eclipse durations clearly change between epochs. *(solid)*
- Among the December 20 additions, R3241 and R3244 are the only pairs whose eclipse durations clearly change between epochs. *(solid)*
- Eclipse depths over all 1,438 additions with two or more QLP sectors (December 19, December 20 and the second look) single out two new tilting pairs, R2916 and R3227, besides R3241, R2347, R2502 and R3285; the other flags are dilution. *(solid)*
- In 2025–26 the catalogue's eclipses keep their depths, and R755's is the only one that has switched since. *(solid)*
- Eclipse durations across 2018–2026 show five more pairs whose inclination is changing (R952, R1401, R1692, R1097, R114) and one whose periastron is turning (R692), six tentatively (R969, R793, A114, R1115, R1189, R216), and recover the three known ones. *(part solid)*
- A110's eclipses are shortening and fading because Gaia DR4's 1,076-d dark third star is tilting the pair, at the rate its photocentre mass drives; the eclipses end in the late 2040s. *(solid)*
- Gaia DR4's epoch velocities of the eclipsing pairs see R417's and R630's tertiaries, confine R423's to a long eccentric orbit, and rule out a fourth body behind R1842's slow timing term. *(solid)*
- R417's third body is Gaia DR4's 338-d companion, seen in both DR4's astrometry and its velocities: a dark star of about 0.12 M☉ on a nearly coplanar orbit, and it alone makes both the fading and the apsidal drift. *(solid)*
- R220's 2021–23 step is the periastron of Gaia DR4's eccentric 4.6-yr orbit, and the next step is due now. *(solid)*
- R417's eclipses are fading: a third body is tilting the pair out of view. *(solid)*
- A95's eclipse timing follows Gaia's 541-d astrometric orbit in phase as well as period. *(solid)*
- A119 is a triple: the pair's systemic velocity, epoch by epoch from Gaia DR4's double-lined velocities, follows DR4's 596-d astrometric orbit, so m3 ≈ 0.84 M☉. *(solid)*
- In A82, A95 and A119, Gaia DR4's double-lined velocities do not depend on which of its two fixed-width profiles fits the star. *(solid)*
- R1233's eclipse times and Gaia DR4's epoch velocities share DR4's 1,462-d orbit and give all three masses: a 1.39 M☉ eclipsing pair and a 1.02 M☉ tertiary that gives 85% of the light. *(solid)*
- R1571 is weighed by Gaia DR4: a 1.4 M☉ tertiary that outshines the 9-day eclipsing pair, on a 475-day orbit within about 3° of the pair's plane. *(solid)*
- TIC 316045876's 5.854-d eclipsing pair is the unseen companion on Gaia's 198.9-d orbit, and a three-body model with no free amplitude fits its eclipse times. *(solid)*
- R1125's tertiary in Gaia DR4: the velocities set the light-travel amplitude, and with it the eclipse times need a slow period change on top. *(tentative)*
- R623 has a tertiary on an eccentric orbit of about 2,500 days (6.8 years); Gaia DR4's epoch velocities favour the short branch.
- R1842's eclipses carry Gaia DR4's 280.14-d orbit of a 1.1 M☉ tertiary, on top of a slow term that turned over between 2020 and 2023 and that Gaia DR4's flat velocities put in the contact pair, not in a fourth body. *(solid)*
- R1850's eclipse times follow Gaia DR4's eccentric 895-d astrometric orbit with no orbital parameter fitted. *(solid)*
- R969's eclipses are in a faint 1.45 M☉ pair orbiting a G dwarf every 3.18 years, the R972 arrangement. *(tentative)*
- R972's eclipses are in a faint pair of K/M dwarfs orbiting a G dwarf, so its Gaia orbit needs no dark companion; R969 has the same arrangement.
- Third light in the timing third-star systems: in R972, R1318, R1608, R968 and R1314 the tertiary outshines the eclipsing pair, and in R1389 and R1262 its light matches the mass the timing asks for. *(tentative)*
- In R994 and R954 the eclipse times follow Gaia's 330- and 337-day orbits: each eclipsing pair is the faint, massive companion of a brighter single star, and the timing gives both masses. *(solid)*
- R756 checks the AstroSpectroSB1 reasoning against a known answer: its Gaia orbit is the eclipse orbit, and Gaia's inclination, eccentricity and photocentre all agree with the eclipses. *(solid)*
- R1549's eclipses jump by about an hour at every periastron of Gaia's 276-day astrometric orbit: a compact triple whose tertiary pulls the pair, not just moves it. *(part solid)*
- R1243's eclipse times follow Gaia's 1,020-day astrometric orbit, swinging by 25 minutes: a heavy, luminous tertiary. *(solid)*
- R1243's ASAS-SN seasons, at their measured mean epochs, sit on the same light-travel orbit as TESS: a slow period change is not required. *(solid)*
- R1678 is a compact triple: its eclipses swing with the dynamical pull of a tertiary on Gaia's 219-day orbit, only 23 times the inner period. *(tentative)*
- R2164 (TIC 97712001, 5.99 d) is a flat compact triple: a third star on an 82.86-day orbit (e₂ 0.34, a third of the pair's mass) turns the pair's periastron once in 14 years, moves its eclipses by up to an hour within weeks, and crossed in front of the primary once in sector 43. *(solid)*
- R1155 (TIC 412945441, 15.74 d) is a compact triple whose outer orbit Gaia measures three ways, and one three-body model fits all of them and all 17 TESS eclipse times: an edge-on 218-day orbit, 13.9 times the eclipse period, with a third star of about 0.6 times the pair's mass. *(solid)*
- R1485 (TIC 357041465, 4.80 d) is a compact triple whose third star Gaia DR4 also sees: its eclipses swing by 50 minutes within two sectors, a coplanar three-body model with a third star of a third of the system's mass on a 79-day orbit fits all 50 TESS eclipse times, and that star's light accounts for DR4's small photocentre orbit. *(solid)*
- R3340's outer orbit, which TESS's three sectors left anywhere between 146 and 412 days, is 354 days, nearly a circle, with a 0.36 M☉ red dwarf on it: ZTF had caught seven of the pair's eclipses. *(solid)*
- R4920 is three orange stars that all eclipse one another, in two orbits within a degree of one plane, and a solution fitted to 2018–2024 alone foretells the tangled double crossing of October 2025 to six minutes; NASA's infrared NEOWISE had already caught one in February 2017. *(solid)*
- Four more of Gaia's astrometric orbits are heard in eclipse clocks: R4763, R4776, R4768 and R4767, whose eclipses, with no help from Gaia, pick its outer periods of 55, 357, 420 and 202 days. *(solid)*
- R4777's second eclipse runs up to two hours early and two hours late, while its first keeps within half an hour: a light third star on Gaia's 184-day orbit turns the pair's slightly stretched path back and forth. *(solid)*
- R4141 is three red dwarfs in a tight, flat triple, 0.26 + 0.25 M☉ circling each other every 3.92 d and 0.40 M☉ going round them every 88 d, and its eclipses swing by forty minutes once a lap; the tabled 1.96 d is half the true period. *(solid)*
- R4769's third star has 0.59 ± 0.03 of its pair's mass and circles it every 154.8 d, and the beat it gives the eclipses is so regular that 17 eclipses of early 2026 are foretold to 2 minutes where a straight clock misses by 40. *(part solid)*
- Eight more of Gaia's edge-on outer orbits are solved from the beat of their eclipses: compact triples of 80 to 313 days, in most of which the clock and the starlight name the same third star. *(solid)*
- R1026 is a compact, flat triple: a 3.24-d pair of K dwarfs (0.61 + 0.51 M☉) and a third star of 0.68 M☉ on Gaia DR4's 58.4-d orbit, whose pull makes the eclipses swing by 40 minutes. *(solid)*
- R2102 is a coplanar compact triple on exactly the outer orbit Gaia DR4 publishes: a third star of about 0.7 Msun on the 363.7-day orbit pulls the pair's orbit round, so that its secondary eclipses ran 49 minutes against flat primaries from 2021 to 2024 and came back 11 minutes within two months. *(solid)*
- R2964's primaries wander by ±2.5 minutes as Gaia DR4's 99.35-d companion makes them. *(solid)*
- R2260's eclipse times are consistent with Gaia DR4's 406.7-day third body but hardly need it: at the mass that DR4's photocentre orbit gives it, the best fit is coplanar and lowers χ² only from 19.7 to 15.5–16.2. *(tentative)*
- The eclipse durations of R1485, R1155, R2164 and R1678 hold steady over years in which a tilted pair would have turned visibly, so each pair lies within a degree or two of its outer orbit's plane, R1485's within a quarter of a degree; R2102's eclipses lengthen by half a minute a year, as a tilt of a few tenths of a degree makes them. *(solid)*
- R1738's secondary eclipse came 6.3 hours closer to its primary between 2021 and 2025: its orbit turns once a century, at the rate Gaia DR4's 292-day third body gives it. *(solid)*
- R012 is a compact triple seen by two instruments: Gaia DR4's spectroscopic 274.9-day tertiary orbit, put into a three-body model, fits its 17-minute swings in eclipse time to 0.4 min, with every DR4 element within 1σ. *(solid)*
- R692's two eclipses trade length because a third star turns the pair's periastron by 4.2° a year; a coplanar three-body model with Gaia DR4's spectroscopic tertiary fits all nine eclipse times to 0.2 min and both eclipses' durations, and the tertiary mass the turning needs is the one DR4's velocities give. *(solid)*
- R752's eclipse times swing by about 15 min over 2019–2024, and Gaia DR4's 2,275-d tertiary moves them that way only on a steeply tilted, probably retrograde orbit. *(tentative)*
- Of the other eight Gaia DR4 spectroscopic tertiary orbits, two can be tested by light travel alone: R467's is not seen yet (2σ), and R1520's 902-day orbit is not on its eclipsing pair. *(tentative)*
- Three of Gaia DR4's second orbits in the catalogue cannot be a third star circling the eclipsing pair: A110's 48.2-d spectroscopic one and the 13.5-d and 24.3-d astrometric orbits of R2126 and R2101; every other DR4 outer orbit can. *(solid)*
- R4012's 192.5-d astrometric orbit in Gaia DR4 is probably the pair's own motion seen through Gaia's scanning, not a third star. *(tentative)*
- Nine eclipsing pairs cannot share a triple star with the orbit that Gaia DR4 gives for the same star: the two orbits are too close in size to last, and the clocks that TESS can test keep time to two minutes or better where a third star there would push them about by half an hour or more. *(solid)*
- R902's eclipse times rule out Gaia DR4's 47.7-day orbit as a third star circling its pair. *(solid)*
- Gaia DR4's outer orbits agree with the eclipse timing for R1549 and R1678, and sit about 3σ off it for R1243. *(solid)*
- R1253's eclipses move together by up to 18 minutes: light travel on Gaia DR4's eccentric 1,233-d orbit. *(solid)*
- R1271, R1646, R1066 and R952 have too few eclipses to test their Gaia orbits.
- Eleven of the sixteen Gaia outer orbits of R sources lie within 6° of edge-on. *(tentative)*
- Gaia DR3's single-lined orbits cannot carry a fast-moving systemic velocity, so the SB1 input misses the compact, massive triples. *(solid)*
- Gaia DR3's acceleration solutions agree with the timing tertiaries of R623, R630, R423, R1125 and R625, favour R623's short branch, and rule out pure light travel in R1608. *(solid)*
- Gaia DR4's jerk solutions see the eclipse-timing tertiaries of R596, R1831, R423 and R1259, and rule out outer orbits shorter than about 8 years. *(solid)*
- R1493's eclipses follow an eccentric 9–11-yr light-travel orbit that Gaia's acceleration also sees; most simply the eclipses are in a pair of K/M dwarfs orbiting the G star that gives most of the light.
- Timing the fourteen other Gaia-acceleration systems: R1081 curves gently and R1253 jumps between seasons.
- R1286's eclipses are in a faint pair of red dwarfs swinging round an ordinary star a little lighter than the Sun on Gaia DR4's eccentric 3.3-year orbit; nothing in it needs to be dark.
- R069 and R167 are hierarchical triples on outer orbits of years to decades: Gaia DR4 sees their pairs accelerate on the sky, the eclipse times give the line-of-sight part, and DR4's epoch velocities rule out the short light-travel orbits.
- Eclipse durations confirm that most Gaia DR4 tertiaries orbit close to their pairs' plane, and that R1602's shrink far faster than its DR4 tertiary could tilt them: its own orbit is turning. *(part solid)*
- The tertiaries that line up best are those of pairs longer than 3 d and of compact triples; pairs under 3 d more often have tilted tertiaries. *(tentative)*
- Measured the way Tokovinin (2026) measures eclipsing triples, the catalogue's DR4 tertiaries of pairs longer than a day are aligned with them 2.5 times as often as his. *(solid)*
- No tertiary has been caught crossing its eclipsing pair in TESS, which fits the edge-on tertiaries sharing their pair's plane.

## Planets around both stars

In full: [`circumbinary/README.md`](circumbinary/README.md).

- TIC 408342294 (HD 29037), an eighth-magnitude eclipsing star 84 parsecs away, has a planet that circles both of its stars every 64.5 days, and a second, larger one farther out: Jerome A. Orosz showed both as candidates in January 2025, and the raw light gives the inner one again independently and shows two crossings of the outer. *(part solid)*
- Among 1,230 brighter eclipsing stars outside the catalogue, whose orbits Gaia sees edge-on, no other lone dip looks like a planet's. *(solid)*
- R611 has a planet candidate that circles both of its stars: one clean dip of 1.1% on 2026 December 14 that is neither eclipse, the size of Jupiter, and too light to be a star on every orbit out to 600 days. *(part solid)*
- R3024 has a planet candidate that circles both of its stars: two shallow dips, two years apart, fit one Jupiter-sized body, and the pair's steady eclipse clock leaves no room for a star on most of the orbits that join them. *(part solid)*
- QLP's light of sectors 1–98 holds no second planet of this kind among 24,763 star-sectors, so at most a few per cent of its pairs have a Jupiter-sized one inside 300 d. *(solid)*
- No other pair in the catalogue's light has a slow crossing like A73's two-day one. *(solid)*
- Searched without dates, TESS's raw images of 2018 to 2026 show no unknown third star crossing a catalogue pair for a day or more; asked on Gaia's dates, they show two. *(solid)*
- The raw images of all 111 sectors, searched for dips that no eclipse explains, give R611's planet candidate, a new triply eclipsing triple and a second eclipsing pair, and nothing else unexplained at a phase of the pair that was watched twice. *(solid)*

## Masses from the eclipsing double-lined orbits

In full: [`masses/README.md`](masses/README.md).

- 34 accepted systems get dynamical masses. *(solid)*
- Twenty-two eclipsing pairs get both masses to 1–5% and their summed radii to 0.5–3.5% from Gaia's velocities and TESS's eclipses, one age fits both stars in every pair that the tracks cover, and the distances they give agree with Gaia's parallaxes to 1%; R143 is a pair of near-twins of the Sun, 0.95 and 0.97 M☉, each measured to 1% in radius.
- TIC 317690273, an eighth-magnitude pair 165 parsecs away, catches a star just after it has begun to swell: its two stars weigh 1.24 and 1.19 M☉, and the heavier is already 1.6 times as wide and a thousand degrees cooler. *(solid)*
- The locked Sun-like stars of the catalogue have brighter edges than a quiet star should, and the faster they turn the brighter: what magnetic fields are predicted to do, and what planet hosts of the same temperature do not show. *(solid)*
- The catalogue's eclipses are mirror images: beyond their errors the two halves differ by less than 0.3% of the depth. R1314's primary is the one steady exception, tilted by 6% in every sector for five years, as an eclipse of a fast-spinning star that leans across its orbit would be. *(part solid)*
- Forty bright red giants and the vibrating stars hidden beside them are weighed with no model of a star: the giant 2.0 and its partner 1.7 times the Sun in the middle case, seventeen partners to better than 10%; and the partner's share of the light tells whether one star hides there or two. *(solid)*
- AF Arietis, magnitude 6.4, is a red giant that hides a vibrating star every 153.04 days, and when the star goes behind, its vibrations stop dead. *(solid)*
- Two giants foretold here to hide their vibrating stars do hide them: ASAS-SN caught Gaia DR4 2198387123666741760 (G 9.87) in eclipse at all five passages it covered, and 489558415560241024 (G 10.47) at all three. *(solid)*
- KIC 5620305, a red giant of magnitude 9.2, rings like a bell beneath its partner's vibrations, and the weight that its ringing gives, 2.1 ± 0.3 M☉, is the one that its orbit gives, 2.22 ± 0.10. *(solid)*
- Ninety-five red giants brighter than magnitude 12.5 have a hidden vibrating star beside them, and its beats run early and late, by up to 17 minutes, just as Gaia's orbit of the giant says: that weighs both, and the giant is the heavier, as the first to swell should be. *(solid)*
- A192 is a giant and a vibrating star, and it is the hidden one that vibrates: its beats swing opposite to the giant, and they fade by almost half when the giant covers it for 30 hours. *(solid)*
- A27's beats alone give the orbit that Gaia measured from its velocities: 1.16 ± 0.10 times its size, on its dates. *(solid)*
- TW Cancri, of eighth magnitude, is a red giant that hides a vibrating star every 70.76 days, and the vibrations weigh both: a giant of 2.1 ± 0.5 M☉ and a vibrating star of 1.8 ± 0.2. *(solid)*
- Three more bright giants hide a vibrating star: the waves stop each time the giant covers it. *(solid)*
- TIC 29510249 is a red giant that hides a vibrating star every 59.7 days, and the vibrations and Gaia's sky orbit weigh both: a giant of 1.73 ± 0.20 M☉ and 7.5 ± 0.2 R☉, a vibrating star of 1.61 ± 0.10 M☉ and 2.34 ± 0.07 R☉. *(solid)*
- R4599's vibrations draw its whole orbit without a spectrum: 109 light seconds, e 0.48 ± 0.05, on a period and a date that agree with the eclipses. *(solid)*
- Five more slow pairs hide their vibrating star behind a giant or a bigger partner. *(solid)*
- A vibrating star that does not swing with an eclipsing pair is not in it. *(solid)*
- A104's vibrations are pushed once an orbit by more than light travel, each by its own amount, as the companion's tide would do at every close pass. *(tentative)*
- TIC 290964686 is a pair of near-twin red giants that eclipse each other every 22.244 d on Gaia DR3's double-lined orbit, so its masses and radii come out directly: 1.80 and 1.78 M☉, 16.0 and 15.7 R☉. *(solid)*
- Gaia's SB2 semi-amplitudes are unbiased on these systems. *(solid)*
- R1819's Gaia SB2 orbit is wrong. *(solid)*
- A45's 21.68-d Gaia SB2 is a real solar-mass pair, so its 31.15-d eclipses come from a second pair. *(tentative)*
- A108 is a semi-detached Algol whose gainer is a double-mode δ Scuti star. *(solid)*
- A28's Gaia SB2 orbit underweights the pair: its eclipses and parallax need 3–5 M☉, not Gaia's 1.72 M☉. *(tentative)*
- Gaia's SB2 separations fit the tabled durations of the other 30 accepted eclipsing SB2s at their eclipse period. *(solid)*
- A47's eclipses fix its radii at 1.83 and 1.26 R☉, so its fast apsidal motion is neither tidal nor from a coplanar stellar third body. *(solid)*
- A104's eclipses contradict Gaia's double-lined e and ω, and its light rises at the eclipses' periastron. *(solid)*
- The catalogue weighs 356 low-mass companions, over twice the published number, and they follow the published mass–radius relation from 0.1 to 0.5 M☉, with no dependence on orbital period from 2 to 40 d. *(solid)*
- A red dwarf is as large on a 100-day orbit as on a 5-day one, so its partner's nearness is not what makes it larger than models say. *(solid)*
- In 347 of 2,536 rows the tabled eclipse hides the companion, not Gaia's star, so its depth measures the companion's light and not its size; most of these hosts are evolved, and none of the companions is a white dwarf or other compact star. *(solid)*
- Fifteen companions on Gaia orbits are not dwarfs but stripped stars filling their Roche lobes: 0.2–0.7 M☉ at 1.8–3.8 R☉, feeding hosts of 1.1–2.4 M☉ on 1.4–3.9-d orbits (Algols), and four more rows with no Gaia orbit show the same shape. *(part solid)*
- Hot hosts pulsate where mass is falling on them and seldom where a detached companion holds them close: 8 of 11 beside a lobe-filling companion against 11 of 95 in detached pairs under 6 d (p 3×10⁻⁵), and the detached rate climbs back with period, to 9 of 58 at 6–12 d and 18 of 52 at 12–40 d. *(part solid)*
- In about three close pairs in ten with a pulsating star, the vibrations are carried round by the companion: 91 of 369 known pulsating eclipsing binaries have such modes, and 25 more pairs outside that sample, eight of them catalogue rows. Web searches turn up about ten published. *(part solid)*
- TESS sees the velocity that Gaia measured: across 430 rows the stars brighten as they come toward us, by the amount Doppler beaming asks. *(solid)*
- The red dwarfs give back about two fifths of the light their stars pour on them, less than the half usually assumed. *(solid)*
- Eclipsing giants weigh both their stars by the tide in their light, and one of them, R4022, is a giant stripped to about a third of a solar mass beside a companion five times heavier, which may wear a disc. *(part solid)*
- Twenty-two of the catalogue's eclipsing giants ring like the Sun, which weighs them without their orbits, and giants wider than about an eighth of their orbit do not ring. *(part solid)*
- Four stacked-appointment additions are double-lined in Gaia DR4 and weigh both their stars. *(solid)*

## Gaia geometry

In full: [`gaia-geometry/README.md`](gaia-geometry/README.md).

- Gaia's ω predicts which eclipse TESS sees. *(solid)*
- Gaia's astrometric orbits pass the eclipse test. *(tentative)*
- Gaia DR4's astrometric orbits of six eclipsing giants pass the same test, and their photocentre orbits are the size that their spectroscopic orbits and DR4's parallaxes give. *(solid)*
- The catalogue's eclipsers are edge-on in Gaia DR4's astrometry, about ten times more often than DR4's astrometric orbits at the same periods. *(solid)*
- On the 165 long-orbit additions with a DR4 AstroSpectroSB1 orbit, Gaia's inclinations allow every eclipse, and its photocentre orbits are as large as its velocities say to about 2%, shrinking as the companion brightens. *(solid)*
- The 74 stacked-appointment additions with such an orbit agree where the test is clean, and ten carry a companion bright enough to pull the light back. *(solid)*
- Six R-system Gaia orbits cannot host their eclipses. *(solid)*
- One allowed triple would have a substellar tertiary. *(tentative)*
- Companion size supports the association. *(solid)*
- The eclipse shapes need no light beyond the binary's, so they cannot pick out blends either. *(solid)*
- Eclipses on evolved TIC hosts run faster than the TIC radius and mass predict. *(solid)*
- The yield model's hosts and depths hold up against the shapes, bar a small offset for luminous dwarf-flag stars. *(solid)*
- The eclipses measure e sin ω on their own, and Gaia's agrees. *(solid)*
- The R systems' tabled depths are not diluted by neighbours. *(solid)*
- R490: has the sample's largest mass function (1.29 M☉) and a primary on the companion's conjunction: *(tentative)*
- Unconfirmed single dips near the ecliptic: : "plausible" verdicts are twice as common within 20° (13 of 36 against 56 of 344), but only 1.8σ once coverage is allowed for; *(tentative)*
- At least 269 of Gaia DR4's spectroscopic orbits of faint giants cannot be orbits: the partner would circle inside the star. On long stretched orbits the giants' light says that weak solutions are often false too. *(solid)*
- False orbits point one way, and Gaia DR4's possible orbits of giants under 80 R☉ do not: few of them, if any, can be pulsations like the ones Gaia recognises. *(solid)*
- About 80 main-search targets are M giants whose Gaia orbits cannot be binary orbits. *(solid)*
- TIC's Gaia DR2 distances make its radii at most a few percent too large. *(solid)*
- Gaia's mass functions put the eclipsing companions on the M-dwarf mass–radius relation. *(solid)*
- The December 19 additions put their companions on the same mass–radius relation, with seventeen below 0.2 M☉. *(solid)*
- Long boxes at Gaia's conjunctions find the main search's circularised giants eclipsing where its 14-h box could not: TIC 331825104 and 196915110 are new eclipsing giants with Sun-like companions, occulted and transited at both of Gaia's conjunctions; TIC 399188408 totally occults a hot companion every 45.14 d (VSX holds it at a wrong period); and R712 eclipses at both of Gaia's conjunctions. *(solid)*
- TIC 422151460 is a red giant transited every 41.94 d by an M dwarf on Gaia's eccentric orbit, and its eclipse times and Gaia DR4's epoch velocities fit one orbit; the long-box sweep's other shallow leads do not survive a whole-sector tide. *(tentative)*
- Run over every long-box giant, the orbit-coherent test recovers all 18 known eclipsers but its random-phase false-alarm probability is about four times optimistic, so it gives no clean candidate list. *(solid)*
- TIC 209577030 is a red giant that totally occults a hotter F-type companion every 37.19 d and is transited by it half an orbit later; of the orbit-coherent sweep's other 22 leads, one more (TIC 412108761) dips at both conjunctions on one clock and the rest show no eclipse. *(solid)*
- The 2026 full-frame images fix the clocks of three more uncounted period-free leads: T097 (TIC 29510249) eclipses on Gaia's spectroscopic period over 47 cycles, where Gaia DR4's own eclipsing-binary table holds it at a period TESS rules out; T093 (TIC 411613581) is the known eclipsing binary UZ Cru, now on its cycle count; and Q051 (TIC 373314632) eclipses on its review's 50-cycle option. *(solid)*
- T073 (TIC 102069549) eclipses on the shape of Gaia's eccentric orbit, so its 11σ period mismatch is a clock difference, not a different binary. *(solid)*
- Q005 (TIC 1535458) is an eclipsing giant: the 2026 full-frame images show a flat-bottomed 60-ppt occultation and a 20-ppt transit at Gaia's two conjunctions, on target, one clock with the review's sector 5, 32 and 98 troughs. *(solid)*
- Q080 (TIC 99243741) eclipses at both of Gaia's conjunctions: four flat-bottomed eclipses in the 2026 full-frame images, every half of Gaia's 33.38-d period, join the review's 2018 and 2020 troughs on one clock, 33.37161 ± 0.00070 d, which VSX's 65.8-d period does not keep. *(solid)*
- Gaia's evolved-star SB1 orbits show the ellipsoidal light their own elements predict, dimming at Gaia's conjunctions; where the light change is several times too large, the star is blue for a giant and its K₁ is large, the mark of a stripped low-mass giant beside a heavier, hotter companion. *(solid)*
- TIC 313323494 is a long-period Algol near the end of mass transfer: a Roche light-curve model with Gaia's K₁ weighs a 0.28 M☉, 10.1 R☉ stripped red giant filling 94% of its Roche lobe beside a 1.29 M☉, 3.8 R☉ subgiant, with no distance in it. *(solid)*
- TIC 313323494's one APOGEE spectrum sits on the Roche model's giant velocity, and a broadening function measures the giant turning synchronously, at 20.0 km/s. *(solid)*
- TIC 233530521, a large-amplitude ellipsoidal giant on Gaia DR3's 20.52-d SB1 orbit, is eclipsed at Gaia's conjunction A in every TESS orbit, by something darker and larger than a normal companion, and the eclipse deepens through 2019–2024. *(solid)*
- A scan of the 364 Gaia-orbit giants in `yield/ellipsoidal-main.csv` for dips at Gaia's predicted conjunctions finds 14 with a consistent dip; TIC 233530521 and 143328896 are the two not already known as eclipsers, and the same test at pseudo-conjunctions puts the false leads at about three over the scan, nearly all where Gaia's window is wide. *(solid)*
- TIC 236899970 is a red giant that totally occults a Sun-like companion at Gaia's conjunction B every 42.79 d and is transited by it at conjunction A; the long-box search missed it because one ramp-borne control box outvoted seven occultations. *(solid)*
- TIC 143328896 is a red giant transited by an M dwarf at Gaia's conjunction A every 21.69 d: a flat-bottomed 3.6 ppt, 27-h dip in every clean TESS orbit, which QLP's detrended flux erases. *(solid)*
- Gaia DR4's astrometric outer orbits predict the DR3-to-DR4 proper-motion change of their own sources, and bit 11 (2048) of DR4's `astrometric_params` marks a source whose `gaia_source` astrometry is its orbital solution. *(solid)*
- The same holds for the catalogue's older rows: DR4's outer orbits of 111 of them predict their DR3-to-DR4 proper-motion change, and bit 11 again tells which reading DR4 took. *(solid)*

## Search yield

In full: [`yield/README.md`](yield/README.md).

- Twenty stars left out of the catalogue because their eclipse was seen once do eclipse again, in light already on disk: the repeats fell outside the windows Gaia's period error allows for. *(solid)*
- Nine stars the reviews set aside or missed are eclipsing binaries: ASAS-SN and ZTF give the period, and TESS's full-frame images hold the eclipses on that clock. *(solid)*
- Against an outside list made without TESS, the main appointment search and its reviews miss an eclipsing binary only where TESS's light curves do. *(solid)*
- One star of the main appointment search brightens at Gaia's conjunction instead of dimming: TIC 382044802 is a self-lensing white-dwarf binary, 21.7 d, and a dip search passes it by. *(solid)*
- The S34EBs shortlist of Gaia DR4 orbits under 20 d holds 955 stars with recurring eclipses on the Gaia binary (814 confirmed, 141 probable), of which 876 were candidate additions; the house's adjudication (`reviews/2026-12-19-dr4-adjudication/`) accepts 900 additions from them and 44 ground-survey leads (R2021–R2920).
- R2849 (TIC 404516445) carries a second eclipsing signal, every 2.2523 d, that is not on its star. *(tentative)*
- Gaia DR4 publishes an EclipsingBinary solution for 6 of the 8,535 search targets (6,380 main-search, 2,155 fresh-band sources), all in the main search, and five are eclipsing binaries in TESS. *(solid)*
- At G 11.5–12 the appointment search finds deep eclipses on strong Gaia orbits at the geometric rate, and shallow or long ones rarely. *(solid)*
- The search and the triage sheets lose few of the model's eclipses, so the fresh-band shortfall arises after the sheets for deep and long eclipses and before the search for shallow ones. *(solid)*
- Counted with each target's own injection recovery, the inclination prior and every channel's finds, the fresh-band shortfall follows the Gaia orbit's significance, not the companion's mass. *(solid)*
- Gaia DR4 confirms most of the weak orbits, and the low-significance shortfall stays on the confirmed ones. *(solid)*
- DR4's periods time the G 11.5–12 review's plausible leads, and TIC 149477061 recurs nine times. *(solid)*
- Ten catalogued eclipsing binaries in the G 11.5–12 cohorts eclipse on their Gaia orbits; counted with the DR4-timed leads, they take most of the significance trend out of the fresh-band shortfall. *(solid)*
- Four of the review's 40 plausible leads are short-period eclipsing binaries, not Gaia's orbits, and three of them sit on other stars. *(solid)*
- A full-baseline search of the 60 likeliest unfound orbits accounts for the faint-band deficit with the giants' own variability and the re-search's depth floor, not missed windows. *(solid)*
- Four G 11.5–12 evolved stars eclipse with their Gaia companions at Gaia's period and conjunctions: TIC 195525295, TIC 398571726 and TIC 409052032 are transited at conjunction A by M dwarfs, and TIC 273812442 hides its companion at conjunction B. *(part solid)*
- In the G 11.5–12 cohorts the appointment windows add no system to the period-free dip harvest. *(solid)*
- The main search's band yields differ partly because bright eclipsers are already catalogued; geometry is the same in every band. *(solid)*
- A TESS fold on Gaia's period finds the Gaia orbit eclipsing in 15 catalogued targets whose catalogue entries could not show it: 7 of the 28 whose catalogue epochs Gaia's errors cannot place, 5 of the 14 with no catalogue period and 3 of the 19 with another signal. *(solid)*
- The appointment search's automated cuts, mostly the null-window veto, lost the period-free finds at Gaia's period. *(solid)*
- The null defect that the Limits paragraph names also lets a find veto itself, and that is half the null vetoes of the period-free finds at Gaia's period. *(solid)*
- The period-free finds at Gaia's period eclipse at Gaia's conjunctions, and two were missed by where their windows sat: R741's beyond the 7-d cap, R763's off-centre. *(solid)*
- Where ω is poorly known, `appoint.py` centres both windows on T_p + P/2, away from the conjunctions. *(solid)*
- For the 93 AstroSpectroSB1 targets `appoint.py` places the windows with ω = 0, though Gaia gives ω, so most of their windows miss both conjunctions. *(solid)*
- Weak Gaia orbits carry eclipsing binaries at the geometric rate and at the predicted phases; their lower yield is eclipse depth, prior cataloguing and, at G 11.5–12, single events they cannot time. *(solid)*
- Gaia's understated errors on poorly fitted SB1 orbits cost the appointment search no measurable yield; on SB2 orbits they probably do. *(solid)*
- The appointment test's null holds single windows, while the tested event is the best of all a star's windows, so its z and null cuts loosen as windows are added. *(solid)*
- The z test is blank for a quarter of the G < 11 sample, and what blanks it is the room left outside the predicted windows, not full coverage. *(solid)*
- The isotropic yield model overpredicts small companions and underpredicts near-equal ones, because a measured mass function constrains the inclination; conditioning on it removes the excess above 0.9 M☉ and half the low-mass deficit. *(solid)*
- Injected into their own light curves, day-long eclipses show the long-box search should find about 11 eclipsing giants with companions below 0.85 M☉ under the yield model's mass-ratio prior, and it finds none; the giants' ellipsoidal light says why: those companions are heavier and seen at low inclination. *(solid)*
- Gaia's goodness of fit and RUWE do not single out the SB1 orbits whose predicted eclipses are missing, and at these orbit sizes RUWE cannot vet an orbit. *(solid)*
- TIC 220635855 is a new eclipsing red giant with a Sun-like companion on its 55.5-d Gaia orbit, and its eclipses with Gaia DR4's orbit weigh both stars once the distance is set: at DR4's parallax the giant is 1.36–1.39 M☉ and 13.2 R☉ and the companion 1.04–1.05 M☉ and 0.98 R☉. *(solid)*
- Six more giants eclipse at both of Gaia's conjunctions: TIC 126448292, 142761762, 231922372, 283695353, 310212446 and 321441717, long-box leads whose QLP boxes sit on scattered-light ramps, confirmed on SPOC full-frame pixels. *(solid)*
- ZTF finds deep eclipses at Gaia's predicted conjunctions for 48 faint giant SB1s (G 12.5–14), and in almost all of them the giant is the Gaia star and hides a hotter companion.
- The faint giants' companions are F and G stars near the end of the main sequence, and the eclipses give the giants Gaia's spectroscopic gravities. *(solid)*
- TESS sees the faint giants' eclipses where ZTF and Gaia put them, fixes their periods to about four seconds, and shows that most of DR4's small eccentricities for them are noise. *(solid)*
- The faint giants' eclipses look 1.3 times deeper in TESS than the ZTF fits predict because the giants' ellipsoidal light dips at both conjunctions, not because of QLP; with the orbit's light divided out, TESS's depths match ZTF's. *(solid)*
- TESS finds three more faint giant eclipsers among the targets ZTF cannot see, all at conjunction B, which brings the count to 51. *(solid)*

## Gaia's edge-on orbits

In full: [`edge-on/README.md`](edge-on/README.md).

- 542 red giants brighter than magnitude 12.5 eclipse beyond doubt and stand outside the catalogue, 435 of them in no list here; 24 are brighter than magnitude 9, 300 stay in eclipse for over a day, and 182 go round in over 100 days. *(solid)*
- In the far south 165 red giants brighter than magnitude 12.5 eclipse beyond doubt and stand outside the catalogue, and Gaia's own dates, never used in the search, put 96 in 100 of the eclipses where they belong; 112 stay in eclipse for over a day and 104 go round in over 100 days. *(solid)*
- A Boötis, a star of magnitude 4.8 that anyone can see, is an eclipsing pair: on 2020 April 14 it lost 1% of its light in about five hours and stayed down, a day and a half before Gaia's orbit puts its second star squarely behind the giant. *(solid)*
- Of the 596 giants brighter than magnitude 7 with a Gaia velocity orbit, TESS was watching 161 on a day when their two stars stood in line, and nine eclipse. *(tentative)*
- V1375 Orionis, magnitude 6.3, a known eclipser at the edge of naked-eye sight, is two swollen stars of about twice the Sun's weight that hide each other every 146.30 days: 9% of the light goes for four and a half days flat, and 4% half a turn later. *(solid)*
- Twin red giants: Gaia DR4 436791306355197056 (G 11.9, Perseus) is two giants of 2.21 and 2.19 M☉ that hide a third of each other's light in turn every 48.30 days; thirty-one more of the bright eclipsers show both stars in Gaia's spectra, which weighs them with no model. *(solid)*
- Another pair of red giants, of magnitude 11.7 in Monoceros, take turns hiding each other for nearly nine days every 84.238 days: 28 and 12.5 times the Sun's width at the least, and 1.8 to 2.4 times its weight each. *(solid)*
- Two red giants eclipse each other every 922.26 days: Gaia DR3 2075716810381985152 (G 12.72, RA 300.6310, Dec +43.0298, Cygnus). *(solid)*
- Gaia's velocities and both eclipses weigh 72 of these bright giants, 45 of them outside the catalogue: 0.5 to 4.9 M☉ and 1.5 to 15.9 R☉, half of them good to 7% or better. *(solid)*
- 147 more red giants eclipse, 99 of them beyond doubt and 88 of those on the dates Gaia's orbits give; 66 of the 147 are in eclipse for over a day at a time, and 49 go round in over 100 days.
- Three of the new pairs have a partner that has swollen too, two of them into giants, and thirteen more giants are weighed: 0.7 to 2.5 M☉, 2.7 to 13.6 R☉. *(solid)*
- 155 stars outside the catalogue, 115 of them red giants, go through slow eclipses, 92 of them of a day to six days, that the searches here had missed; 116 stand in no list asked, 89 of those beyond doubt and on the dates that Gaia's orbits give.
- Five of them are measured from both eclipses, two at eighth magnitude: giants of 5 to 15 solar radii, for a pair of one solar mass, each hiding a small hot star completely. *(solid)*
- V1229 Cygni (Gaia DR3 1868957875022150528, G 12.5, RA 317.4084, Dec +38.2127) is the end of a great transfer of mass: a cool star worn down to a ninth of its partner's weight, drawn out by it, hides that hot partner completely every 35.9689 days, and half of the light goes out for two days. *(solid)*
- Gaia's velocities and the two eclipses weigh nine of these giants, 1.0 to 2.8 M☉ and 2.6 to 11 R☉; fourteen more have partners that have left the main sequence too. *(solid)*
- Eighty-nine more stars eclipse on the dates of Gaia's orbits, among them one of magnitude 6.7, and fifteen have orbits of over a year, up to 1,263 days: QLP's curves, which smooth long eclipses away and stop at sector 98, had shown nothing. *(solid)*
- Eight of the new eclipsers known by a single eclipse eclipse again within Gaia's error, which fixes their periods, 15.6 to 279.5 days, a median 80 times more closely. *(solid)*
- Two stars that seemed to hold a close pair inside Gaia's orbit are plain slow eclipsers with an eclipsing neighbour a few arcseconds off, and their slow clocks are now exact: 65.9533 and 27.33205 days. *(solid)*
- The raw light bears out the periods in `eclipsers.csv` and mends three. *(solid)*
- 1,116 stars outside the catalogue eclipse twice or more on the period Gaia DR4 gives them, 86 of them more than 100 days apart and one every 913.6 days. *(solid)*
- Seventy-five of the stars known by a single eclipse, or one of each kind, eclipse again on the dates Gaia gives, which fixes their periods: 17 to 319 days, 24 of them over 100. *(solid)*
- Two stars eclipse on dates that Gaia's orbit can't explain, and their eclipses came and went: each hides a pair inside the orbit Gaia sees. *(solid)*
- TIC 170372788 (G 9.0) eclipses every 47.976 days, 6% deep. *(solid)*
- Twenty-five more stars that the reviews kept out of the catalogue, because TESS had seen them eclipse once or not surely enough, eclipse again on Gaia's dates: 43 to 308 days, thirteen over 100. *(solid)*
- Gaia's orbits foretell eclipses nobody had seen: of 53 stars known by one kind of eclipse only, whose other one came due in TESS's newest images, 26 showed it, and four more show it in ZTF; for fifteen of the thirty it is the deeper of the two. *(solid)*
- Thirteen stars that had shown TESS no eclipse to sector 98 eclipse in the newest images on the dates Gaia's orbits give, six of them in no list at hand. *(solid)*
- 56 eclipses that TESS has not seen have dates, eighteen of them deep; ASAS-SN's archive shows nine of the deep ones, all where Gaia's orbits put them.
- Gaia's tilts can be taken at their word: of the stars whose orbits it says are edge-on enough, nine in ten eclipse, and of those it says are not, almost none do. *(solid)*
- Round orbits among them come up a third short of eclipses, and more so with heavier unseen partners, as they should if many of those partners are white dwarfs. *(tentative)*
- Fourteen of these stars, and one doubtful, eclipse on a clock that is not Gaia's: nine look like closer pairs inside Gaia's orbit, and TIC 134184415 holds two orbits that cannot share a star. *(tentative)*

## Eclipsing giants

In full: [`faint-giants/README.md`](faint-giants/README.md).

- About a third of the red giants' partners that are too heavy to be one ordinary star are two: TESS finds an eclipsing pair circling the giant in 35 of 389 cool giants with a partner over 2.2 M☉, against 6 of 5,697 with a light one. *(solid)*
- The eclipses of 35 of these pairs run early and late, by up to 40 minutes, just as the giant's own orbit in Gaia says they must, and forecasts sealed before TESS's newest light was opened came true to a few minutes. *(solid)*
- TIC 61504066 is a red giant that hides a pulsating star every 37 days, and the pulses weigh both: the giant is 1.2 ± 0.2 M☉ and the pulsator 1.45 ± 0.15. *(solid)*
- TIC 223841615 loses a 6.06-a-day wave in the same way: when the giant of its 22.05-d orbit passes in front (sector 54). *(solid)*
- Fast waves of their own are twenty to thirty times as common in giants with a heavy partner as in those with a light one, which points to pairs too tilted to eclipse and to pulsating partners. *(solid)*
- 401 more giants eclipse on Gaia DR4's orbits, 155 of them with periods over 100 d and up to three and a half weeks from first to last contact: ZTF saw them on Gaia's dates, and TESS sees 1,168 eclipses where ZTF's clocks put them and misses 4. *(solid)*
- Gaia DR3 2031283758848615168 is a red giant that fills its Roche lobe on a 276-d orbit and hides a big, hotter partner for 38 days at a time: 0.8 M☉ and 78 R☉ beside 0.9 M☉ and 22 R☉. *(part solid)*
- Gaia DR3 524923176282013824's heavy unseen companion is a hot star, not a dark one: the green light dips 14% and the red 4% for some two months every 542 d. *(solid)*
- Forty more giants hide their partners, nine of them in no catalogue asked, on orbits of 11 to 1,048 d; TESS sees 79 of the 81 eclipses that the new clocks put in its light. *(solid)*
- Gaia DR3 430640638318900096 (TIC 428412898) hides a hot star of at least 4 M☉ for three weeks every 513 d: another mass function fit for a black hole that belongs to an ordinary bright star. *(solid)*
- Of 215 giants whose unseen partner must be heavy, at least 45 have a partner that shines, five of those inside a dark disc; three more have a disc and no star seen, and in one only is a real search for the partner's light empty-handed. *(solid)*
- A tide of the right colour does not prove that a giant's partner is dark: of 19 cool giants whose partner is seen to shine, because the giant hides it, 11 have a green-to-red tide ratio that agrees with a lone giant's. *(solid)*
- Measured in the infrared as well, the tide does show the partner's light: half of 49 heavy partners that never eclipse shine by it, against one in sixty of the giants that should be alone. *(part solid)*
- The surface of a giant pulled out of shape darkens with falling gravity as T ∝ g^0.055, less than the 0.08 that light-curve codes take for stars with deep convection. *(part solid)*
- Gaia DR3 2009208966914852096 (TIC 318522357) has a partner too heavy for an ordinary star of so little light: 3.1 ± 0.3 M☉ beside a giant of 0.5 ± 0.1 M☉ that fills its lobe, every 43.75 d. Neither a hot star nor a warm swollen one fits. *(tentative)*
- The heaviest dark disc hides a hot star, not a black hole: when the giant Gaia DR3 4309152855728486272 passes in front of its partner of 8–10 M☉, 14% of the green light and 9% of the red go out, and TESS caught the source coming back over the giant's edge, about as wide as a star of that weight should be. *(solid)*
- In three more giants the disc and the hot star inside it are both seen: when the partner is hidden the blue light goes, and half an orbit later something dark covers a fifth of the giant, as deep at 4.6 μm as in green. *(part solid)*
- Four more giants are crossed by dark discs, and 20 more perhaps, on orbits of 39 to 948 d. *(solid)*
- Ten giants that fill or nearly fill their Roche lobes, and probably five more, are crossed once an orbit by something large that hardly shines: thick discs round the partner, on orbits of 44 to 369 d. *(part solid)*
- 1,003 giants show the tide their partner raises, two humps an orbit with the troughs at Gaia's own conjunctions, and the tide's colour tells whether the partner shines. *(solid)*

## Timing

In full: [`timing/README.md`](timing/README.md).

- Unseen third stars tip and turn the orbits of slow pairs, one of them 322 days long: among 2,956 pairs of 13 to 1,400 days whose every eclipse in TESS's raw light is now measured, seventy leave a steady clock, and eight of them had no third star on record here. *(part solid)*
- The catalogue's eccentric orbits turn forwards, as general relativity says they must: 51 of the 53 whose drift is seen at 2σ, and together at 1.27 ± 0.13 of Einstein's rate before tides are counted. *(solid)*
- R2368's orbit turns once in about 13,000 years, half of it relativity's doing and half the tides': the fast drift of its second eclipse needs no third body. *(solid)*
- Eight more rows have third bodies that no entry here had: both their eclipses leave the clock together, and Gaia sees the pull itself in five of them. *(part solid)*
- R3168's orbit goes round once in roughly 600 to 1,000 years. *(solid)*
- The catalogue's second eclipses run late by the time light takes to cross the orbit: over 514 pairs the delay is 1.04 ± 0.08 of the 6–28 s that the orbits' sizes and mass ratios predict. *(solid)*
- With light's delay taken off, seven in ten of these near-circular orbits are round to better than one part in ten thousand in e cos ω, and the rest spread evenly over the decades above, more of them at longer periods.
- Seven systems no sweep had timed have clocks that bend by 4 to 28 min: R924, R1934, R1381, R2428, R2705, R2603 and R1025. *(part solid)*
- Twelve of these rows keep a steady clock that the table's period leaves by 45 min to 10 h over eight years. *(solid)*
- Among the December 19 additions, TIC 234527336 (R2347) moves its secondary against its primary fastest; the eccentric pairs as a group drift a little, and the circular ones keep their separation. *(solid)*
- The long-orbit additions (R3504–R3858, P 20–545 d) keep time: with the QLP clocks corrected, one star in 72 with a timed second eclipse carries a visible third body, R3559. *(solid)*
- The house's QLP eclipse times carry five clock faults: sectors 14–15, 80, the second half of 85 on cameras 2 and 4, 100–101, and 102 on; every other sector to 98 keeps the full-frame images' own frame times to a few seconds. *(solid)*
- The clocks of the hidden pairs need QLP's faults taken out star by star: left in, they pass for fourth stars, and for stars a quarter or twice too heavy. *(solid)*
- QLP's detrended light is out of order in the second half of sector 26, and in no other half sector to 98. *(solid)*
- 82 of the 590 published ephemerides are built on the faulty s101+ times *(solid)*
- R1820's tabled period is 22σ off its own eclipses, and two expanded-search ephemerides use faulty clock sectors. *(solid)*
- A204's open timing variation is the clock, and so is A167's one-month swing. *(solid)*
- The eclipse times behind the light-travel orbits carry honest errors; R371's and R173's are too small. *(solid)*
- Most apparent eclipse timing variations are the clock. *(open)*
- Most apparent eclipse depth changes are QLP's sector calibration; durations are clean. *(solid)*
- The timing survey never timed most accepted systems, and its blind spot holds five new light-travel candidates: R968, R1608, R1259, R1125 and R1253. *(tentative)*
- R968's eclipses swing by 16 minutes on an eccentric outer orbit. *(tentative)*
- R423, R630 and R371 have real, curved timing variations; R660's is spot noise. *(part solid)*
- R596's eclipse times curve, and its secondaries follow the primaries. *(tentative)*
- R1831's eclipse times follow a parabola, and the parabola forecast 2026. *(part solid)*
- TESS's 2025–26 full-frame images extend eclipse timing a year past the light-curve products, and they agree with QLP to seconds. *(solid)*
- Gaia's astrometry flags the same three triples. *(part solid)*
- Apsidal motion fits the eclipse-interval drifts of A83 and A151, and cannot make those of A48, A49, A82 or A110. *(part solid)*
- Apsidal motion should be measurable in about 35 A systems by 2028, led by A154 and A151. *(tentative)*
- TESS times both eclipses, years apart, in 31 of the 86 other forecast systems, and only A82's interval departs from its forecast. *(solid)*
- Across the catalogue, the interval from primary to secondary eclipse holds still in most rows and drifts fast in eleven; the two best measured, R156 and R1370, turn at the rates general relativity and tides give. *(solid)*
- R156's orbit turns 0.061° a year, an apsidal period of about 5,900 years: a third from general relativity, the rest from tides on an evolved F primary of about 2.1 R☉ with k₂ near 0.002, and the turning reads Gaia's ω back to within a degree. *(solid)*
- Three more eccentric Gaia pairs, R161, R167 and R169, turn at the rate general relativity gives, with tides small; in each the interval reads Gaia's ω back to within 15°. *(tentative)*
- R1370 is a 6.26-day pair on an orbit of e ≈ 0.6 whose periastron turns about 0.17° a year, consistent with general relativity plus tides. *(tentative)*
- R1346 and R1094 swing their eclipses by 1.5–2.5 h, faster than light travel allows: the pull of a close third star. *(solid)*
- Re-timed on QLP's SAP flux, the long-eclipse timing verdicts hold. *(solid)*
- A82's primary-to-secondary interval shrinks by 10 min a year, which needs a third body on an orbit of a few years. *(solid)*
- A82's third body is Gaia DR4's 5.0-yr companion, and its pull, not light travel, moves the eclipses. *(tentative)*
- A55's eclipses measure its apsidal motion near the general-relativity rate, and its stars are 3.8–4.9 and 1.8–2.2 R☉, not one 6.56 R☉ giant. *(solid)*
- A44 eclipses only once per orbit, so it has no eclipse interval to time. *(solid)*
- Timing both eclipses sorts the timing candidates: R1608, R1259, R186, R1533, R1125 and R364 move both eclipses together, as a third star does; R1257 moves them apart, as starspots do. *(part solid)*
- R1608's eclipse times need its third star's pull as well as the light travel. *(tentative)*
- R1259's and R808's eclipse times bend, and one more sector decides between a period change and an orbit. *(solid)*
- R1533's eclipses arrive 16 minutes early in 2019 and both eclipses move together, as a third star's light travel moves them. *(solid)*
- R2593's eclipse-time scatter is a neighbour's 0.3996-day variability, not a third star: with it fitted out the eclipses keep a linear clock to 4.4 min. *(solid)*
- The systems with primaries of 10 ppt or more that the sweeps never timed, most of them left out because the table gives them no TESS magnitude, add a dozen eclipse-time curves, R1677, R1843 and R1846 the cleanest. *(solid)*
- The next band of untimed systems holds six more systems whose two eclipses move together: R972, R1262, R1389, R1318, R1314 and R1840. *(solid)*
- The 30–40 ppt band adds three light-travel candidates, R1233, R1386 and R1251, and a slow period change in R959. *(solid)*
- The 20–30 ppt band adds R1571, a 9.0-d pair whose eclipses jump by about an hour every 473 days, and a slow light-travel candidate in R1338. *(part solid)*
- The 10–20 ppt band adds R1188, whose eclipses swing by 31 min on a long eccentric orbit of 12 yr or more, and slower light-travel candidates in R1382, R1552 and R1238. *(tentative)*
- Below 10 ppt the sweep finds no new timing candidate. *(solid)*
- The short-baseline systems add R1576, whose eclipses jump 75 minutes later within 20 days at a close third star's periastron, and two light-travel candidates, R082 and R1600.
- The 162 bright systems with no tabled depth add R012, whose eclipses swing by 17 minutes and drift inside single sectors at up to 51 km/s, light-travel candidates in R069 and R167, and a primary-only arc in R003.
- A pipeline secondary can be noise that keeps perfect time. *(solid)*
- Secondary times from `timing/ruwe_all_sectors.py` carry one constant offset per system, up to 0.00125 P. *(solid)*
- The sweeps' secondary-against-primary slope tests light travel only where the secondary's fitting window clears the primary; in six systems it does not. *(solid)*
- The bright systems that TESS has seen in only one or two sectors show no fast triple. *(solid)*
- Fourteen stars of the December 19 fold review eclipse off their own QLP clocks in 2026, by 3 to 29 min in the same direction in two to four sectors; in eight of them the secondary moves with the primary, as a third body's light travel makes. *(solid)*
- The December 19 fold review's per-event eclipse times hold where a star's out-of-eclipse light is large next to its eclipse. *(solid)*
- Across all their sectors, 40 of the 575 December 19 additions timed in four or more sectors keep their eclipses off a line, and five more systems have a third body's light travel in them: R2087 swings by 45 min, R2041 by 23 min, and R2461, R2586 and R2466 move both eclipses together. *(part solid)*
- R3271's eclipses swing by 17 min over 2019–2026 with their secondaries moving alongside, the light travel of a third body; it is held at probable because its TESS clock sits 4.1σ from Gaia DR4's SB1 period, as R3244's does for its third star. *(tentative)*
- Swept for eclipse-timing changes like the December 19 additions, 27 of the 278 December 20 additions timed in four or more sectors depart from a line beyond any one sector, and in seven of the nine tested the secondaries move with the primaries: third bodies' light travel in R2958, R3048, R3072, R3091, R3143, R3197 and R3215. *(tentative)*
- The same test on the December 19 timing departures that the sweep could not split: eleven more have secondaries moving with their primaries (R2025, R2100, R2139, R2140, R2207, R2234, R2242, R2260, R2380, R2389, R2549), and R2215's move against them, an eccentric orbit turning. *(tentative)*
- Held out on TESS's 2026 full-frame cubes, two of the additions' timing departures run on past any smooth curve through their earlier sectors, R2586 and R2923, while steady rows timed the same way keep to their lines to 0.3 min. *(solid)*
- Ground eclipse times from ASAS-SN put the outer orbits of R1121 and R2586 at 2,900 and 2,500 days or longer for any eccentricity, and leave R2923 at 2,400 days or longer or in shorter eccentric islands (400, 580, 900–1,000 d) that Gaia DR4's velocities exclude. *(solid)*
- Gaia DR4's epoch velocities put R1903's outer orbit at 3,600 days or longer, where its eclipse times alone also allow islands near 400, 600 and 800–1,000 days, and R1121's at 3,600 days or longer (2,900 from its times); both show the eclipsing pair's own orbit at the eclipses' phase. *(tentative)*
- Gaia DR4's epoch velocities follow the eclipsed primaries of R2586 and R2923, and with the TESS and ASAS-SN eclipse times they leave each a single family of outer orbits: R2586's third body on a 2,500–3,100-day orbit that matches DR4's own astrometric orbit and passed periastron in early 2026, R2923's on 2,600 days or longer. *(solid)*

## Heartbeat stars

In full: [`heartbeats/README.md`](heartbeats/README.md).

- Thirty eclipsing stars swell and dim once a turn as their companions swing close, and the shape of their light alone gives the stretch of the orbit: where Gaia has measured it too, the two agree to 0.03 in five of seven. *(solid)*
- R1602's orbit is turning, once round in about 95 years, and that alone is why its eclipses shrink: its long side has swung from 118° to 138° between 2019 and 2024, and no hidden body need tilt it. *(solid)*
- R1138's ring died: a wave of exactly 11 to its 5.457-day orbit, 1.4 ppt strong in 2019 and 1.1 in 2021, was down to 0.26 by 2023 and under 0.1 in 2026, while the tide that should drive it did not weaken. *(solid)*
- R1058, a hot blue star, ripples 2, 3, 4, 5 and 6 times in every turn of its 3.578-day orbit, and the small companion that crosses it once a turn hides more of it every year, 0.9% in 2019 and 1.9% in 2024, without ever being early or late. *(solid)*
- 172 red giants swell and dim once an orbit as their partners pass closest, on orbits of 72 to 1,153 d, when and in the shape that Gaia DR4's velocities say: sixty of the orbits are longer than 500 d, and some giants change by a quarter. *(solid)*
- The catalogue's eccentric pairs brighten and dim through periastron as Gaia's orbits say they should: over 130 of them the tide is 0.84 ± 0.05 of the equilibrium size, the same as in near-circular pairs (0.78 ± 0.03). *(solid)*
- Five more giants beat once an orbit on long eccentric orbits. *(solid)*
- The equilibrium tide gives the two fitted heartbeat amplitudes, and TIC 438089101's open tensions are within errors. *(solid)*
- A144's eclipses fix its orbit; the tidal fit's eccentricity does not fit them. *(solid)*
- Gaia's orbits predict about a dozen more heartbeats among the main-search dwarfs than the search reports. *(tentative)*
- At Gaia's periastron TESS shows two new heartbeats of about 1 ppt, TIC 252527211 and TIC 180670084, and a likely 12-ppt one in TIC 245641254; the model's amplitudes run 2–4 times high. *(solid)*
- The next twelve, all SB2 dwarfs with e 0.69–0.87, give two more clean heartbeats at about a tenth of the model's amplitude; their pulse shapes agree with Gaia's high eccentricities. *(solid)*
- Half of the SB2 heartbeats' shortfall is the model's star: the pairs are twins, so each star has about half the light the model gives it, and Gaia's two velocity amplitudes set the inclination. *(tentative)*
- R493 (TOI-7584.01) is most likely a star at the hydrogen-burning limit, not a brown dwarf: its companion is 1.00 ± 0.02 R_Jup however the light is shared. *(tentative)*
- A104 brightens at periastron and oscillates at exactly 8 f_orb. *(solid)*
- Among the 96 eccentric A systems, A104's 8 f_orb oscillation is the one clear tidally excited oscillation; A189 and A78 are candidates. *(solid)*

## Flares

In full: [`flares/README.md`](flares/README.md).

- Eclipsing stars flare with no regard to where the companion is. *(solid)*

## Starspots seen through eclipses

In full: [`spots/README.md`](spots/README.md).

- Red giants on round orbits turn once an orbit; on stretched ones they turn faster than they orbit, 91 times in 98. *(solid)*
- Red giants on stretched orbits turn at a few favoured rates: the time to turn once is near 0.31, 0.45, 0.535, 0.64 or 0.885 of the time to orbit once, whether the orbit is a little or a lot stretched, and stars opened after the test was written down fall in the same places. *(solid)*
- One number says whether a partner holds a red giant's spin: the height of the tide it raises. Once that passes a fifth of a percent of the giant's radius the giant turns once an orbit, and the partner's weight counts just as tides say it should. *(solid)*
- Red giants wear big spots only when their partner comes within about eight of the giant's own radii: beyond eleven, 9 of 2,093 giants up to 16 R☉ show a steady spot wave; at three to six radii a quarter of the small ones do. *(solid)*
- The catalogue's stars spin the way they are circled: across the survey an eclipse leans one way when its star is fading and the other way when it is brightening, by the amount that spots on stars turning with their orbits should give, and no star is shown to turn backwards. *(solid)*
- Even stars that the tide has not yet brought into step turn the same way as their orbits. *(solid)*
- Seven hundred spins: pairs closer than 4 d turn in step, those of 4–8 d lag by about 15%, and beyond 11 d the spins that show are faster than the orbits. *(solid)*
- In a quarter of the fastest spinners the wave is a neighbour's, and in none of the stars that spin in step. *(solid)*
- An eclipse's lean says whose spots they are. *(solid)*
- Spots push eclipse times about, by 0.2 minutes for a typical wave, by over a minute in 147 of 1,603 rows and by several in R478 and R1632, and the eclipses' own shapes say by how much. *(solid)*
- The spots lie in the companions' paths: when a spotted star dims, its eclipse gets a little shallower, as spots strewn between the equator and 60° would make it, not deeper, as spots at the poles would. *(tentative)*
- A star's beamed light leans its eclipses by about the amount relativity asks, and pairs near contact carry a second lean that does not care which star is hidden; its cause is open. *(tentative)*

## X-rays

In full: [`xrays/README.md`](xrays/README.md).

- The catalogue's Sun-like pairs shine in X-rays the more the closer they circle: from 1.2 × 10⁻⁴ of all their light at 1–2 d to next to nothing beyond 12 d for stars over 5,500 K, because tides make close stars spin fast and spin makes coronae. *(part solid)*
- ROSAT, looking thirty years earlier at the other half of the sky, finds the pairs that eROSITA's law of period and temperature picks out: 58 of 1,599 cool dwarf pairs have a source where 54 ± 7 are foretold. *(solid)*
- No pair on the X-ray sky hides a black hole or neutron star that is feeding: none of 2,599 is brighter in X-rays than a star's own corona can be. *(solid)*
- The giants that have lost their ringing are the ones that shine in X-rays: 5.3 ± 1.0 × 10³⁰ erg/s on average for 22 silent giants bright enough to have been heard, against 0.20 ± 0.12 for 12 that ring. *(solid)*
- A87's lobe-filling companion was caught in a flare that climbed for some ten hours: XMM-Newton watched its X-rays rise ninefold through one 17.5-h look in May 2017 and still stand at their highest when it ended. *(part solid)*
- The X-rays do not dim in eclipse, so the glow comes from more than the part of the star that is covered. *(solid)*

## Ultraviolet

In full: [`ultraviolet/README.md`](ultraviolet/README.md).

- R947 is a red dwarf that hides a white dwarf every 18.9 hours: the small thing in this pair is not crossing the star but going behind it. *(solid)*
- Among Gaia's evolved stars on round orbits with a light companion, more than half of those seen in the far ultraviolet shine too brightly there: their companions are the bare, still hot cores of stars that handed their envelopes over. *(solid)*
- On long orbits too, hot companions sit where the law of cores puts them: of 6,582 fainter giants circled in over 150 d, those whose companion can be a bare core are seen in the far ultraviolet four times as often as those whose companion must be heavier. *(solid)*
- TIC 200436851 is a spotted Sun-like star circled every 52.4 d by a white dwarf of 0.59 M☉. *(solid)*
- TIC 85997715, a Sun-like star on a 21-d Gaia orbit, has a white dwarf 1,100 au away that dates the last death in the system to 90 million years ago. *(solid)*
- The stripped giant TIC 267903204 shows its hot companion. *(solid)*
- TIC 399340259, a giant with an FUV magnitude of 12.6, is too bright for its Gaia orbit. *(open)*
- R801's far-ultraviolet light comes from a hot white dwarf 860 au from the eclipsing pair. *(part solid)*
- Among 717 rows seen in the far ultraviolet, few others can hide a hot white dwarf. *(tentative)*
- GALEX caught eclipses of 2003 to 2012 where clocks set on TESS alone put them, eighteen years and up to 4,770 orbits earlier. *(part solid)*
- Cool dwarfs in close pairs glow brighter in the near ultraviolet the closer they circle, and the excess is gone by about 5 days. *(solid)*

## Infrared

In full: [`infrared/README.md`](infrared/README.md).

- The switching pairs were where their three-body orbits put them before TESS looked: NEOWISE caught R4162 in eclipse in January 2018 and R2776 in May 2014, on time, by solutions fitted only to light from 2018 on. *(solid)*
- The wide body in front of R4022's giant is there in the infrared too, the same size as TESS sees it and years earlier, and something cool shines around the star at its centre: a gas disc fits both. *(solid)*
- Two tabled periods are wrong, and years of light from two other surveys give the right ones: R1035 circles in 23.5508 d, not 31.7424, and R2914 in 29.3238 d, not 33.3225. *(solid)*
- The red dwarfs that eclipse in the catalogue shine in the infrared as single red dwarfs of their mass do, to a tenth of a magnitude, and their light weighs them without any help from the star they circle. *(solid)*
- The catalogue's eclipse clocks reach back to 2014: of 1,390 confirmed rows whose eclipses NEOWISE should show, 1,298 show them on time, and two thirds of the well-timed clocks hold to a quarter of an hour over a decade. *(solid)*
- Half of the short-period clocks run straight from 2015 to 2025, one in twelve bends, and eight are straight on a period that is a little off. *(solid)*
- R1087's eclipses hide behind a star that does not eclipse, and a slow swing in their clock shows the two circling each other over more than a decade. *(solid)*
- Two surveys that never saw each other correct fifteen tabled periods: ZTF and NEOWISE each pick the same new one, or TESS's own later sectors do. *(solid)*
- Twenty-two short-period rows are cool pairs hiding beside a hotter star that does not eclipse, and six more may be: their eclipses are one and a quarter to three times as deep in the infrared. *(solid)*
- R1711's, R1712's and R1802's eclipses belong to the brighter star beside the one listed. *(solid)*

## SPHEREx

In full: [`spherex/README.md`](spherex/README.md).

- The catalogue keeps its appointments in 2025 and 2026 as well: of 572 confirmed rows whose primary eclipse SPHEREx should catch at 7σ, 566 show it on time, and 93 of 122 probable ones do. *(solid)*
- A telescope that had no part in them agrees with every proposed period it can test: 14 for the proposed clock, none for the table. *(solid)*
- Three more periods are settled or nearly so by a third survey. *(part solid)*
- Thirty-one stars that TESS saw eclipse once get a period from three surveys together, and in all six that TESS can check the unused eclipses are where the period puts them. *(part solid)*
- Of the 50 slow pairs whose next eclipse the appointment book could not date, two searches made apart now date 38, and on the 17 stars that both measured they agree on 16 to within their errors. *(solid)*
- Thirty-eight stars left out of the catalogue because TESS saw them eclipse once eclipse again in SPHEREx, NEOWISE or ZTF, on one period within Gaia's error. *(part solid)*
- Three of the stars that the December reviews hold back as unsettled are eclipsing binaries with one clear period, and five more have a likely one.
- Folded on their new periods, seven of those thirty-eight stars show the other star's eclipse as well, and so do ten rows whose second eclipse TESS knew, each at the phase TESS has. *(solid)*
- Red dwarfs in eclipsing pairs have the spectra of single red dwarfs, read here in the light that vanishes when they pass behind their stars. *(solid)*
- The cool pairs that NEOWISE found hiding beside hotter stars deepen with wavelength here too. *(solid)*
- R490 glows beyond 2 μm: 10% brighter at 3 μm and 27% at 4.9 than stars with its light at shorter waves, and the glow is centred on the star. *(tentative)*
- Triples solved without SPHEREx were in eclipse for it when their orbits said. *(solid)*

## K2

In full: [`k2/README.md`](k2/README.md).

- Clocks set on TESS alone foretell the eclipses K2 saw 1.6 to 5.6 years earlier, to well under a minute as a rule, and the few that miss have third stars. *(solid)*
- R1026 is a compact triple whose eclipses swing by 40 minutes every 58 days, and its third star is no faint dwarf but the heaviest of the three. *(solid)*
- K2 caught R1692's vanishing eclipses near their deepest, in the spring of 2017, where orbits fitted to 2021–2023 had put them. *(solid)*
- R1449's eclipses follow Gaia DR4's 6.4-year orbit with nothing fitted but its size, which comes back 1.06 ± 0.04 of what Gaia's own photocentre gives: the third star is dark, about 0.43 M☉. *(solid)*
- R1188's third star passes close to the pair once in ten years or more, last in late 2021: K2's eclipses of 2016–17 sit 21 minutes late, on the long slow side of an eccentric orbit. *(solid)*
- Eleven tabled periods are off by one hour to two days over eight years, and K2 with TESS now holds them to about a second or better. *(solid)*
- On K2's sharper pixels the eclipses sit on their stars. *(solid)*
- R1013's second pair is there in 2017 as well, on the same clock. *(solid)*
- Volunteers had found nearly all of these pairs in K2's light by eye: 61 of the 69 rows are named in Planet Hunters' public threads of 2016–2018, most with the right period, and 14 of them stand in the catalogue as having no earlier candidate. *(solid)*
- The gap between R2335's two eclipses has closed by 0.67 ± 0.07 minutes a year since 2017: its eccentric orbit turns, faster than relativity's 0.38 alone. *(solid)*
- K2 shows no new third dip. *(solid)*

## Spectra from DESI

In full: [`spectra/README.md`](spectra/README.md).

- Gaia DR4's orbits of red giants hold: 98 ± 1% of them foretell where DESI finds the star one to two and a half years after DR4's data end. *(solid)*
- 212 red giants in DESI's spectra are barium stars, once fed by a dying partner, and those whose orbit Gaia DR4 knows circle something as heavy as a white dwarf. *(solid)*
- 1,061 Sun-like stars in DESI's spectra are rich in barium, and stars that Gaia DR3 sees wobble on the sky are six times as likely to be among them: the chemistry picks out the wobblers whose unseen partner is a white dwarf. *(part solid)*
- The barium dwarfs' unseen partners all weigh nearly the same, 0.617 ± 0.005 M☉, and give no light of their own: they are white dwarfs, the ashes of stars somewhat heavier than the Sun. *(solid)*
- Two barium dwarfs circle their white dwarfs in 15 and 10 days, far inside where the giant that fed them once stood, so they took their barium and were then swallowed. *(solid)*
- The barium dwarfs do not spin fast, eclipse or glow in the ultraviolet more than other stars: the feeding was long ago. *(solid)*
- Thirty-two stars that Gaia sees wobble have ordinary barium and yet a hot white dwarf beside them: most young white dwarfs never fed their neighbour what makes a barium star. *(solid)*
- A red giant's upper layers light up only when its partner comes within about eight of the giant's radii: Hα is filled with light in 13 of 96 such giants and in 2 of 648 with wider partners. *(solid)*
- Stars whose velocity jumps between DESI's visits eclipse five times as often as steady ones, and 107 of them move as their TESS eclipses say, which places the eclipse on the star and weighs the pair with no Gaia orbit.
- DESI weighs ten catalogue rows that had no velocity amplitude in this repository, and agrees with Gaia on the rows that both have. *(tentative)*
- DESI says which star eclipses in three of the close pairs found inside wide Gaia systems. *(part solid)*

## White dwarfs beside Sun-like stars and red giants

In full: [`white-dwarfs/README.md`](white-dwarfs/README.md).

- Light partners of red giants on wide orbits eclipse less than half as often as they should, while heavy ones eclipse exactly as often: about half of the light ones must be too small to hide anything, as white dwarfs are. *(solid)*
- Three in four red giants on near-round orbits of 500–1,100 days have a white dwarf beside them, some 17,000 in Gaia DR4's giants in all, and hardly one comes near its giant: inside 1.4 times the distance from Earth to the Sun their share drops to a few in a hundred or none. *(solid)*
- Giants beside white dwarfs move like older stars than their weight allows, so a dying star fed them; but only on orbits up to about 1,100 days, the widest that a giant can fill before its helium lights. Wider ones show no sign of it. *(part solid)*
- White dwarfs weigh Gaia's red giants: DR4's giant weights from RVS spectra are about two-thirds real, those from the XP spectra only about a quarter. *(solid)*
- The unseen partners of Sun-like stars on round orbits are white dwarfs of two kinds, and the lighter kind weighs what theory says at every period: 0.41 M☉ at 440 days, rising to 0.46 at 900, and none past 1,200 days, where the giant that made it would have lit its helium. *(solid)*
- The stars beside the lighter white dwarfs are too old for their weight: the dying giant fed them, and they kept about half of what it lost. *(solid)*
- A star fed by a dying partner is spun up and then slows down as a newborn one does: 50 of the 65 beside a white dwarf still hot turn once in 0.6–9 days, against 34 of 1,418 where none is seen, and their periods lengthen with the white dwarf's age on the law of young single stars. *(part solid)*
- A white dwarf must weigh at least 0.59 M☉ to have fed its neighbour barium: of 892 Sun-like stars on round orbits with a lighter one (under 0.57), five are rich in barium; of 262 with one of 0.61–0.70, 74 are. *(solid)*
- The hot white dwarfs on round orbits are light ones: 7.7% of the lighter kind still shine in the far ultraviolet, 4.0% at 0.52–0.59 M☉ and 0.9% at 0.59–0.75, none of 275 over 0.62. *(part solid)*
- Most unseen partners on round orbits cast no shadow: at 400–1,500 days, of 34 stars that should eclipse if their partners were ordinary stars, 10 do; on stretched orbits it is 37 of 38. That is what white dwarfs look like, counted without a spectrum and without a weight. *(solid)*
- Twenty Sun-like stars with a partner of a white dwarf's weight are eclipsed by it, on orbits of 246 to 1,160 days, and had no mention here: these partners are ordinary small stars. *(part solid)*
- On Gaia's own dates one of 1,755 stars shows its white dwarf's lens, TIC 272090787, found here blind and published as SLB5; no other does, where 1.4 more were due. *(solid)*
- Five of the stars searched for white dwarfs' lenses eclipse instead, on orbits of 379 to 993 days: their unseen partners are ordinary small stars. *(part solid)*

## Star clusters

In full: [`clusters/README.md`](clusters/README.md).

- Eleven catalogue rows belong to well-defined star clusters, which gives them ages; one of them, R999, is a double-lined binary with a published orbit that nobody had seen eclipse. *(solid)*
- R999 (TIC 372913432) is two stars of 1.24 ± 0.02 and 0.90 ± 0.01 M☉ at 138 Myr, and only the fainter one is eclipsed. *(solid)*
- R2473 (TIC 308538095), also in NGC 2516, has one grazing eclipse because its orbit lets the other miss. *(solid)*
- R1042 (TIC 388850827) is a pre-main-sequence eclipsing triple in Orion, in the 7-Myr-old cluster NGC 1980. *(solid)*
- R1084 (TIC 175385241) is a pair of M dwarfs in NGC 2451A still contracting at about 50 Myr, on 5.56026 d, twice the tabled period. *(solid)*
- Six cluster pairs of red and orange dwarfs trace young stars shrinking as they age. *(tentative)*
- A blind search of 7,994 cluster members finds 36 eclipsing stars that carry their cluster's age, only one of them (R1024) in the catalogue. *(solid)*
- TESS's 2-min light of 5,604 cluster members, most of them fainter red dwarfs, recovers the published low-mass eclipsers and adds a few that look new. *(solid)*
- R1024 (TIC 130279985) is EPIC 219394517, published as an eclipsing binary of Ruprecht 147 (NGC 6774) in 2018 with a period of 6.527 d. *(solid)*

## Wide companions

In full: [`wide-companions/README.md`](wide-companions/README.md).

- Eclipsing pairs that turn in under three days are twice as likely as ordinary stars to have another star travelling with them far out, and those beyond five days are not. *(solid)*
- 282 catalogue rows have a wide companion, 296 in all, and Gaia's velocities say that nearly all of them belong. *(solid)*
- Five eclipsing pairs travel with a white dwarf, which dates them. *(solid)*
- A close third body does not make a wide companion more likely, as far as this catalogue can tell. *(tentative)*

## Old stars

In full: [`old-stars/README.md`](old-stars/README.md).

- Seven catalogue systems move like the Milky Way's halo and 123 like its thick disc, and 47 rows are both fast and poor in metals, among them eclipsing pairs of some of the Galaxy's oldest stars. *(solid)*
- TIC 313323494 is a halo star, so its 1.29 M☉ component was built by the gas it took, and it kept at least about two thirds of what the giant lost. *(solid)*
- TIC 334799022 is another stripped giant from the old Galaxy: about 0.40 M☉ and 11.5 R☉, filling nine tenths of its Roche lobe beside an unseen star of about 0.66 M☉. *(solid)*
- Weighed by their tides, old giants come out at the 0.8 M☉ they should have, except three that have been stripped: TIC 337281755 joins TIC 313323494 and 334799022. *(solid)*
- Old dwarfs keep circular orbits out to longer periods than young ones. *(solid)*
- Eclipsing pairs under 4 days are seldom old. *(solid)*
- Eclipses, distance and evolutionary tracks weigh an old pair to about 6% without any velocity.
- Three red dwarfs around old, metal-poor stars are no smaller than ordinary ones of their mass. *(solid)*

## Tidal circularisation

In full: [`circularisation/README.md`](circularisation/README.md).

- Short binaries are circular. *(solid)*
- The expanded search's full-frame hosts fit the envelope once their secondaries' own times are used. *(solid)*
- Starspots do not care where the companion is: on 326 near-circular pairs the spot wave points along the line between the stars no more often than across it, and it slips forwards as often as back. *(solid)*
- Hot binaries stay eccentric closer in. *(tentative)*
- Gaia's giant orbits circularise at R₁/R_L ≈ 0.27. *(solid)*
- Eclipse lengths show the same edge directly: among the 355 long-orbit additions, giants past 0.3 of their Roche lobe are circular, with two exceptions once wrong and spurious orbits are set aside. *(solid)*
- Beyond the edge the appointment search's 14-h maximum box cannot hold the eclipse. *(solid)*
- The host table's evolved hosts show the same edge, and only the cool ones obey it. *(tentative)*
- Eccentric giant orbits keep periastron outside the Roche lobe, and five host rows break that. *(solid)*
- The host stars are locked to their orbits where the tide is strong and turn about 16% slow where it is weak, and the tide's own scaling, companion mass included, sorts them. *(solid)*
- The orbits' shapes do not care how big the host star is now, and its spin does. *(solid)*
- Between 500 and 2,000 days, a quarter or more of the giants whose companion is light circle it on rounder orbits than giants with heavier companions do, too far apart for any tide: the mark of white dwarfs that once fed them. *(solid)*

## Which way orbits face, and the ones Gaia cannot see

In full: [`orientations/README.md`](orientations/README.md).

- Gaia DR4 lacks some 26,000 of these orbits, near 47, 54, 75, 92–98, 183 and 365 days, because of how it scans the sky; near 47, 92 and 365 days the orbits it kept turn mostly one way. *(solid)*
- Binaries' orbits face every way alike: they do not turn with the Galaxy, nor with their neighbours, nor with their star cluster. *(solid)*
- Gaia's velocity orbits have a gap at half a year too, for stars within 30° of the ecliptic, as deep as the dates of its visits foretell; the deeper gap at a year is not from the dates. *(solid)*
- Nine catalogue rows whose Gaia period cannot belong to a third star carry an echo: the eclipse orbit itself, sampled on the days Gaia looked, shows up at the wrong period that Gaia lists. *(solid)*
- Gaia's nominal scanning law, with two numbers set, dates its visits to any star in DR4's 5¼ years to a few hours. *(solid)*

## Gaia errors and the appointment windows

In full: [`gaia-errors/README.md`](gaia-errors/README.md).

- The orbits of 46,000 red giants measure how far Gaia DR4's parallaxes fall short: 54 ± 3 millionths of an arcsecond at magnitudes 6 to 12.5, with no model of any star. *(solid)*
- Gaia's tilts can be trusted as printed: of 262 giants that TESS sees eclipse, all but two have a tilt within two errors of what an eclipse allows. *(solid)*
- 571 red giants have a partner of over 1.44 M☉ that is too dark to be one ordinary star: white dwarfs near their limit, neutron stars, black holes, or two lesser stars. *(tentative)*
- When the companion shines, Gaia's one-line velocities swing too little: by about 13% where it gives a third of the light, 7% at a quarter, and nothing measurable under a tenth. *(solid)*
- The velocities that Gaia DR4 leaves out of its orbits mostly belong to them: 34 of 36 lie within 3σ of the orbit drawn from the rest, and in R5081 the one that does not is the true close pass. *(solid)*
- Hidden pairs' eclipse clocks check Gaia DR4's wide orbits from outside, and the dates hold: of 142 clocks that swing, picked without asking Gaia, four in five put the orbit on Gaia's date, to a middle 2% of a turn. *(solid)*
- About one Gaia DR3 period in twenty misses by 3σ. *(solid)*
- Gaia's SB2 errors leave out their own poor fit; scaled by it, they are right. *(solid)*
- Gaia's correlated conjunction errors run small. *(solid)*
- Gaia's eccentricity errors are also about 1.4× too small, and near-circular fits run high. *(tentative)*
- Gaia DR4's e cos ω errors are right or wide in the core and carry a heavy tail: spurious eccentricity in near-circular SB1s, and a few eccentric orbits several sigma off. *(solid)*
- On the 900 December 19 additions, Gaia DR4's e cos ω errors are about 1.2 times too small for eccentric orbits with a twofold 2σ tail, and DR4's eccentricities are right where the eclipses show circular orbits. *(solid)*
- On the 355 long-orbit additions, too, Gaia DR4's e cos ω holds to about 1.2 times its errors, with a heavy 2σ tail. *(solid)*
- On the 280 stacked-appointment additions Gaia DR4's orbits place both eclipses within their stated errors. *(solid)*
- Most of Table 4's e cos ω contradictions are what Gaia's understated errors produce by chance. *(tentative)*
- Gaia's SB1 errors are right for well-fitted orbits and grow with the goodness of fit. *(solid)*
- Gaia's eccentricities on circularised giant orbits are noise, and the goodness-of-fit law fitted on conjunctions calibrates them. *(solid)*
- R716, R752, R787 and R789 are contradicted Gaia orbits. *(solid)*
- R750's secondary eclipses come 3.4 d before Gaia's orbit puts them. *(solid)*
- A29's conjunction B also misses at Gaia's epoch (1.7 d). *(solid)*
- R systems held at probable for conjunction tension: (R740, R816, R723, R755, R833) carry no more of it than a dozen confirmed A systems, and with Gaia's errors scaled by each orbit's goodness of fit all five are within 2σ at Gaia's epoch (R833 +1.9, R816 +1.6, R740 −1.6, R755 +1.3, R723 +0.1).
- R771's second eclipse fits Gaia's ω but needs a larger e. *(tentative)*
- R729's Gaia SB2 orbit is wrong. *(solid)*
- R729's eclipse separation swings by 57 min between sectors while the pair keeps time. *(tentative)*
- GD1 and GD2: fold cleanly onto Gaia's conjunction A with no odd/even difference. *(solid)*
- Gaia's SB2 orbits with e ≥ 0.6 fail where they are tested. *(solid)*
- TIC 143428987's e = 0.77 Gaia SB2 orbit is not its eclipsing pair's: two near-equal A stars eclipse each other every 3.8231 d. *(solid)*
- TIC 289060227's Gaia DR3 SB1 (24.73 d) is an alias of its eclipsing pair's 2.4232-d orbit, and DR4's own velocities follow the eclipse period. *(solid)*
- TIC 317283941's Gaia DR4 eccentricity (0.398 ± 0.104) is spurious: the eclipsing pair, which is Gaia's 3.76-d SB1, is circular. *(solid)*
- Gaia DR4's velocity-orbit periods carry honest errors: none of 92 misses the TESS period by 3σ. *(solid)*
- For the DR4 additions too, Gaia DR4's velocity-orbit periods agree with the TESS clocks to their stated errors, with a thin tail just past 3σ that third bodies do not explain. *(solid)*
- On orbits of 20–545 d, too, Gaia DR4's velocity periods are right to their stated errors. *(solid)*
- The 280 stacked-appointment additions (R3859–R4138, P 20–284 d) agree with Gaia DR4's periods too, and hold no clear third body. *(solid)*
- R3524's true period is 45.974 d, twice the tabled one: two near-twin giants of 2.33 ± 0.07 and 2.17 ± 0.06 M☉ eclipse each other twice per circular orbit, and Gaia DR4's epoch velocities follow the orbit that the eclipses gave before those velocities were read. *(solid)*
- A round orbit that Gaia DR4 follows on the sky alone comes out stretched: its e is noise of about 2 over the orbit's significance, and up to 4 over it one time in twenty. *(solid)*
- Gaia DR4's astrometric orbits fix ω only up to 180°, so conjunction times come from its spectroscopic solutions. *(solid)*
- DR4's second orbits under about 60 days are mostly not there: the eclipse clocks deny all seven they can judge, of 16 to 61 days. *(solid)*

## Host table (November 23 rows)

In full: [`host-table/README.md`](host-table/README.md).

- R10809 (TIC 318211644) eclipses on its clock: its main eclipse returns in sector 93, and a second eclipse of at least 26% is seen twice. *(solid)*
- Nineteen more rows of 13 days and longer show a second eclipse that the table lacks, and so do fifteen of the 114 rows added on December 31; in seven of the 34 it takes more light than the tabled main one. *(solid)*
- R7339's period is 28.2057 d and R2710's is 31.5597 d: each star's tabled period names dates in watched light when nothing happens. *(solid)*
- Seventy-four slow pairs (13 to 291 d, half of them over 46 d) show a second eclipse that the table lacks, and in 23 of them it is the deeper of the two. *(solid)*
- Eleven of the 50 edge-on additions whose period was still Gaia's have shown a second eclipse all along, and now have their own periods, good to between five seconds and ten minutes. *(solid)*
- Fifty-three more rows carry a clock that runs off their own eclipses, or a wrong period; one line through every eclipse in TESS's raw light, 2018 to 2026, mends each. *(part solid)*
- R1019, R1531 and R2802 have periods that miss most of their own eclipses. *(solid)*
- Twenty-one tabled periods walk 1 to 9 h off their stars' own TESS eclipses in eight years; one line through the eclipses replaces each. *(solid)*
- R3453's period is 17.2825 d and A40's 24.7484 d: ground photometry joins the single TESS eclipse each has. *(solid)*
- R1030's period is 23.18738 d and R2919's 28.27883 d; each row's two different eclipses had been read as one. *(solid)*
- R839 has a second eclipse where Gaia's eccentric orbit puts it, and its period is 41.4001 d. *(solid)*
- Fifteen rows adopt 2P with blank secondary columns. *(solid)*
- 101 double-lined rows argue for 2P in text but adopt P. *(solid)*
- 17 rows' secondary columns contradict their own rows. *(solid)*
- 25 rows say "no secondary, alternate dips equal" while their visual note describes one. *(solid)*
- Twenty-two rows with no tabled second eclipse are pairs at twice the tabled period, because their alternate eclipses differ in depth or fall off the beat; eleven of them are new here. *(solid)*
- Most equal-dip rows are twins at 2P; twelve are eccentric at P. *(solid)*
- At 10–21 d the rows with no secondary are what eccentric orbits at P produce; twins at 2P are at most a few. *(solid)*
- Gaia DR3 velocity spans read five equal-dip rows as twins at 2P and set apart twelve whose target star is not a twin. *(tentative)*
- Eight equal-dip SPOC rows carry a TCE at twice their period. *(solid)*
- R1117 is a near-twin at 2.636664 d with steady eclipses. *(solid)*
- `duration_h` is the detection box width, not an eclipse duration. *(solid)*
- R1505 is a near-twin at P = 14.347781 d on an orbit with e ≈ 0.5–0.75; 2P is excluded. *(solid)*
- R1648 is a near-twin at P = 11.896523 d on an orbit with e ≈ 0.37–0.43, periastron near the observed eclipse; 2P is excluded. *(solid)*
- The ground-survey hosts' unresolved periods settle: R1831 is 4.633 d, and R1827, R1828 and R1832 are eccentric at P. *(solid)*
- R1683's secondary is at phase 0.5, on a circular orbit at P = 6.28633 d; the tabled 6.292617 d is wrong. *(solid)*
- The double-lined rule ("SB2 means a secondary eclipse should exist, so the twin 2P is preferred") is on 123 ground-survey rows, and their own evidence splits it. *(solid)*
- Earthshine's secondary phases match the review sheets' folds, with four exceptions. *(solid)*
- Folds of every TESS sector settle four period and phase questions; R1352 and R1556 stay open. *(solid)*
- One survey spectrum per star still sorts the equal-dip rows: R1775 favours P. *(tentative)*
- R1497's period is 18.85190 d, twice the tabled 9.425934 d, with one eclipse per orbit. *(solid)*
- R1768's period is 21.78187 d on an eccentric orbit, with both eclipses seen; the tabled 12.623433 d is not an alias of it. *(solid)*
- R1775 is eccentric at P = 18.140942 d; twins at 2P are excluded. *(solid)*
- None of the other 31 "alternate dips equal" rows that Earthshine's parity test could not reach misses an eclipse. *(solid)*
- Of the 189 host rows with eight or fewer primary eclipses, 180 miss no eclipse their tabled ephemeris predicts; the eclipses of seven of the other nine contradict the tabled period. *(solid)*
- R978, R1680, R1697 and R1785 have the wrong period: 44.3337, 24.2916, 31.3054 and 29.2547 d, all eccentric. *(solid)*
- Half of the single-sector rows carry a tabled period their own eclipses reject, and for 22 the tabled period now misplaces the eclipse by more than its duration. *(solid)*
- Gaia DR4's G photometry of 2014–2020 holds the sector periods of six single-sector rows and moves R986's to 3.747542 d. *(solid)*
- R1737 is an eccentric 64.32857-d pair; the tabled 40.463836 d and its 2P are both wrong. *(solid)*
- R1643's eclipses last about 27 h at half depth, not 12 h, and its tabled period stands. *(solid)*
- QLP's detrended flux removes long eclipses; its SAP flux keeps them. *(solid)*
- Of the four rows whose cycle count the release leaves open, R1633 and R1724 settle; R1039 and R1778 keep long alias lists. *(solid)*
- Where the eclipsing companion gives under 2% of the TESS light, GALAH's second set of lines mostly belongs to another star.
- `depth_ppt` is the mean depth inside the box: : 24% below the deepest point for V-shaped eclipses, 2% for flat ones, 13% typically; *(solid)*
- The table's secondary depths match SPOC's where both measure them, except in eleven rows: R1512's and R1115's are far too shallow, and nine close binaries' are too deep. *(solid)*
- The host table's depths are diluted by exactly the light TIC assigns to neighbours. *(solid)*
- 22 rows mark the shallower eclipse as the primary. *(solid)*
- Depths measured on QLP light curves are already deblended. *(solid)*
- Eight rows' eclipses cannot be on the evolved star their host is, and Gaia's own radii agree. *(solid)*
- The eclipses of those eight rows set what the blended pair must be. *(tentative)*
- R1022's two TESS eclipses are the two conjunctions of one eccentric 13.6336-d orbit (e 0.599, ω 169.6°), and Gaia DR4's epoch photometry of the target falls inside both on the same clock, which places the eclipse on the target and fixes the period at 13.633594 d. *(solid)*

## Independent photometry (ZTF, Gaia DR4, TESS full-frame images)

In full: [`ffi-pixels/README.md`](ffi-pixels/README.md).

- In TESS's full-frame-image cubes the probable tier's eclipses arrive on time and on the target as reliably as the confirmed tier's; three probable systems (R731, R778, R1728) eclipse on another star, and no confirmed one does. *(solid)*
- 541 of the 549 probable systems now have their eclipse placed on the target by at least one check outside the review's own light curves; three sit on another star, and 5 are unplaced. *(solid)*
- Gaia DR4's epoch photometry places five more probable systems on their targets: the target's own Gaia source dims inside the TESS eclipses on the TESS clock (A7, A10, R752, R754) or, with no TESS light curve, varies at the catalogue period by itself (R1834). *(solid)*
- A40's eclipses are on the target in the one TESS sector that reaches it, and they sit where Gaia DR4's near-circular orbit puts them. *(solid)*
- On the clocks of their own QLP light curves, 13 of the 18 probable systems still unplaced eclipse on the target in the full-frame-image cubes. *(solid)*
- R1728's eclipse belongs to a neighbour about 40″ from the target. *(solid)*
- R731's and R778's eclipses belong to other stars, 62″ and 115″ from the targets; the targets' TESS light curves only borrow them. *(solid)*
- In the December 19 fold review, the confirmed row A20 and the probable row R1000 are saturated stars whose missing light only looks off the star, R788's neighbour is real, and R1539 stays open; 534 eclipses in 55 of the catalogue's rows are counted twice, which drops R1671, R1792 and R1796 below four timed eclipses and makes R733's scatter and doubled period. *(solid)*
- R1627's eclipses keep a 29.0973448-d eccentric clock, not the tabled 20.783596 d or its 41.567192-d alternative. *(solid)*
- The review sheets' period errors are honest to conservative over the 2026 baseline: for 170 systems eclipsing in the 2026 cubes, the median |O−C| is 0.33 times the period error propagated to that cycle, and 91% lie within 3 times it, at the same rate for both tiers (confirmed 141, median 0.34, 91%; probable 29, 0.28, 90%). *(tentative)*
- R1032's eclipses keep a 19.41952-d clock (38.8390 d if the stars are twins); the tabled 13.467878-d ephemeris predicts none of them. *(solid)*
- R360's and R552's periods are 6.547784 ± 0.000002 d and 14.170244 ± 0.000005 d. *(solid)*
- At TESS's own ephemeris, ZTF shows the eclipse on the target for 9 of the 19 probable systems its free-phase search does not; R1597's eclipses all fall in Palomar's daytime, and ZTF rules out R1778's tabled period. *(part solid)*
- ZTF resolves TESS's neighbours for 503 accepted systems north of −28°, and only two catalogue eclipses sit on another star: R1745 (17.6″ away) and R1763 (31.7″). *(solid)*
- Gaia DR4's own photometry sees the eclipse on the target, at the catalogue period, for 48 probable systems, 42 of them beyond ZTF's reach or not settled by it, and the probable tier turns up in DR4's eclipsing-binary table as often as the confirmed tier. *(solid)*
- ZTF puts the eclipse on the target, at the catalogue period, for 56 of the 77 testable probable systems, and its 1–2″ images settle the source-attribution and second-look limitations that keep most of them probable. *(solid)*

## Novelty

In full: [`novelty/README.md`](novelty/README.md).

- Three catalogue rows are in the Kepler eclipsing-binary catalogue, and one of them had counted as being on no earlier list; that one, R4988, is KIC 4054905, a published pair of 0.95-M☉ twins, and its period is 274.729 d. *(solid)*
- Three of the December 25 additions are triply eclipsing triples already published in journals: R4436, R4713 and R4144. *(solid)*
- 170 rows (141 confirmed, 29 probable), all added since December 13, had their eclipses claimed in public before they entered the catalogue, 60 of them listed here as having no earlier candidate. *(solid)*
- ASAS-SN and ZTF show the eclipses of 169 rows the catalogue had first, 13 of them probable, at the catalogue's period. *(solid)*
- 49 accepted systems are in Chopard-Vilhem's public September list *(solid)*
- His pipeline recovered A73 independently. *(solid)*
- R558 is TOI-7093.01, an open planet candidate that Gaia's orbit rules out as a planet. *(solid)*
- Thirteen of the paper's reviewed eclipsing binaries are open TESS planet candidates, and Gaia rules out a planet for every one. *(solid)*
- TOI-5156.01 is a grazing occultation of an M-dwarf companion, not a planet. *(solid)*
- R725's period is 59.92 d, not the published 65 d. *(solid)*
- The three TESS eclipsing binaries inside the search's windows were reached and set aside as known, and TOI-2008 is an occultation-only eclipser at Gaia's conjunction B. *(solid)*
- Where Gaia DR4's eclipsing-binary table names a different period, TESS sides with the catalogue's eclipse period in every testable case, and DR4's disagreements are a long-period, few-epochs effect, not a sampling alias. *(solid)*
- Kostov et al. (2025, ApJS 279, 50; The TESS Ten Thousand Catalog) include none of Q005, T097, Q051, TIC 331825104 or TIC 196915110. *(solid)*

## Paper text

In full: [`paper-text/README.md`](paper-text/README.md).

- The Discussion's yield paragraph is stale and repeated. *(solid)*
- The Abstract's method totals are one too many twice. *(solid)*
- The A-labelled table's status column lags the release. *(solid)*
- Appendix A's next-eclipse times follow from their own ephemerides to the minute. *(solid)*
- The note's precision list leaves out the widest predictions. *(solid)*
- The Supplement's next-eclipse lists sit on Table A1b's ephemerides. *(solid)*
- Table A1b's ephemerides keep time in the first TESS data taken after the paper, except A168's, whose eclipse times curve. *(solid)*
- Thirty-one eclipse times and two predicted absences for the new finds fall between 2026 December 8 and 2027 January 26; TESS observes the star at nine of the 33, so most are ground appointments.
- `CHECKCARD.csv` gives the other eclipse's depth and duration on ten footnote-g rows and A1. *(solid)*
- A108 lacks its HP note, and A37 can take the plates' period. *(solid)*
- The null planet search's single-transit shortfall is stated as 2.5σ for about 3 expected.
