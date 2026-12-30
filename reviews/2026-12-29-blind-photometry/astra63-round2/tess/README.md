# A 67-minute wave in a corner of the frame

**TIC 454747245**, Gaia 5226755473006722944, is a candidate multimode pulsator. [The six folds](wave.png) have the same trough at phase 0.31 and the same crest near 0.81. The main frequency is about 21.498 cycles per day. [The images](positions.png) show where each oscillation lands. The cross is the TIC position. Each image uses its own colour scale. Red indicates light varying in phase with the fitted wave.

The field was chosen for an unrelated eclipsing star, TIC 454747287, 118.62 arcsec away. A blind search across pixels of its sector 65 cutout picked out this source. Six recut visits cover sectors 11, 12, 38, 39, 64 and 65. The five other visits include both 30-minute and 10-minute integrations, compared with 200 seconds in sector 65. The main peak leads each sector spectrum from 4 cycles/day to the lower of 78 cycles/day and 96% of Nyquist. The separately fitted semiamplitudes span 1.45–2.39 parts per thousand of aperture light. Integration time, dilution and instrumental response can affect them.

The weighted joint maximum is 21.497628 cycles/day, or 66.984 minutes. With sector 65 removed, it is 21.497624. Neighbouring aliases near 21.49624 and 21.49901 carry 98% of the maximum power. Use the extra digits to reproduce the folds. Exact cycle counts across the long gaps remain uncertain. The raw image-cube times have no additional target-specific light-time correction.

[sectors.csv](sectors.csv) records positions from a Gaussian fit to an independent Fourier image per sector. The fitted centroids are within 5.04 arcsec of the TIC, including 1.61–2.59 arcsec in the four higher-cadence visits. The ratio column is square root power relative to a local median, not a false-alarm probability. A second smaller, noise-weighted aperture gives consistent high-cadence results and a weak sector 11 result. Folded points show bin means and standard errors without a correction for correlated noise.

[modes.csv](modes.csv) fits five frequencies selected after inspecting individual spectra. The median positional offsets of the four weaker waves are 1.3–4.1 arcsec. The 11.448/day wave is especially persistent. The weaker peaks are exploratory and do not establish five independent physical modes. The strongest signal is consistent with stellar pulsation. No spectral classification was attempted.

## Earlier flags

[candidates.csv](candidates.csv) records the position, Gaia DR4 NON_VARIABLE classification and the neighbouring alert. No host match was found in the [first screens](../../astra63-2026-12-29/veto/README.md), [additional screens](../veto/README.md) or a fresh 63.36 arcsec live VSX query. The only reported nearby TESS alert is for the original cutout target at 5.63465 days. Neither that report nor the aperture query indicated an alias of the new oscillation. SIMBAD was unavailable. Dedicated pulsator lists and the literature may still contain this star. No discovery priority is claimed.
