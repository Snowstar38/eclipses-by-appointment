# Image checks and cross-survey timing

## Four TESS neighbours

[results.csv](results.csv) and [all_sectors.csv](all_sectors.csv) supersede the
initial candidates.csv and evidence.csv. Their periods and epochs use a
local box search of the recovered light. Depth is an aperture contrast.
Absolute flux and dilution change between visits.

| TIC | Dip spacing (d) | Dips above three times flank scatter / covered | Reading |
|---|---:|---:|---|
| 235673273 | 4.993052 | 162 / 163 | 38 sectors. The original period failed in later seasons. Refitting restored the signal, with every sector centroid within 4 arcsec. |
| 311224346 | 3.502376 | 19 / 20 | Unequal alternate depths suggest testing a 7.005 d orbit. |
| 272656085 | 3.224081 | 12 / 13 | Two DR4 sources within 1.42 arcsec. Crowded. The orbital period may be twice the dip spacing. |
| 30045416 | 4.894858 | 13 / 25 | Weaker individual events in sectors 62 and 89. A machine flag is only 8.86 arcsec away. |

[Folded light and alternate cycles](folded.png). These are recovered
positions near flagged stars. Do not treat them as untouched survey fields.

## Independent images for the 21 ground candidates

For each of ../ground/results.csv and ../extension/results.csv run
predict.py, compare.py and parity.py with the file as argument. Then run
windows.py. Cached image cutouts are in sky/data/astra63-1229-offset.

The ground-based epoch in HMJD is approximately BTJD after subtracting
56999.5 and adding 0.0008 d for the clock offset. This ignores small
solar barycentric terms and is intended for eclipse windows, not precision
timing. TESS full-frame images come from the public STScI cubes. These
observations were not used in the ZTF fits.

* tess_test.csv uses a Gaussian-weighted aperture with an outer sky estimate.
  decorrelated.csv uses the sum within 1.26 pixels minus a linear prediction
  from the other pixels in the 7 by 7 cutout. Three least-squares passes
  reject large residuals without access to the eclipse phase. The regression
  can remove some real target flux. Both products are in instrumental units.
* For a fitted width w, compare the median within w of a predicted centre
  to the average of the two medians 2.5 to 5 widths away. Require three
  samples in each window. Take the median over covered cycles. Shift the
  prediction to 129 trial phases from 0.08 to 0.92 cycles. Contrast is the
  loss above their median divided by 1.4826 times their median absolute
  deviation. The controls overlap. They are not independent trials.
* events.csv keeps single-cycle measurements and parity. folds.csv and
  comparison.png use 180 bins per cycle, scaled by each sector's median
  absolute residual. The comparison uses the primary width for both dips.
  A mismatched width can suppress the weaker signal. For TIC 715780338 a
  bright column spoils the simple sky estimate. Corrected contrasts of
  7.84, 3.87 and 4.86 in sectors 6, 33 and 87 depend on the regression.
* The additional windows in ../windows.csv use exploratory widths and lags.
  The 9.6 d feature of TIC 269204277 and the halfway dips of TIC 144665854
  recur clearly. The phase 0.71 feature of TIC 435932348 is marginal.
  These tests check timing, not which unresolved object lost light.
