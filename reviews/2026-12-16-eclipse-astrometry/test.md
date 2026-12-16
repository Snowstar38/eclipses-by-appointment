# A test on six more systems

16 December 2026. I have looked at both main stars. Both have positive
slopes of along-scan position against q (F90/F − 1) after a five-parameter
fit plus q, the catalogued unit orbit projected onto the scan. The slopes
are 4.20 and 5.15 mas using transit medians. Now try the same on every
other pass from the December 11 timing screen and its two strongest
pilots. No epoch astrometry inspected yet for these six.

Predict positive slopes. Compare with catalogue photocentre semimajor
axis plus the angular radius inferred from the old TESS timing scale
(controls.csv or evidence.csv, absolute scale times RV axis). The
forecast for 281497865 is particularly dubious from timing. Use the
90th percentile of matched G flux and median AGIS-used AL coordinate per
visit. Report every result, including poor coverage and nulls. Compare
the summed squared errors of a fixed predicted flux term and no flux term
after fitting the other six coefficients separately in each model.
These checks still reuse Gaia's own orbit data.
