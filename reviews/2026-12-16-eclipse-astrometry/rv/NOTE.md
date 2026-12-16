# Do the Gaia velocities track the 8.78-hour orbit?

**The 18 valid Gaia DR4 velocities of TIC 240075581 show no clear change with inner phase.** The fixed-shape 280-day orbit gives a measured semi-amplitude of **22.331 km/s** (conditional 95% interval 21.54–23.12 km/s). Letting the outer elements vary locally widens that interval to 21.56–23.83 km/s. The published Gaia solution used these same velocities.

## What the epochs can test

I folded the RV times on the earlier TESS eclipse ephemeris, including its fitted light-travel delay, and used the two Gaia G eclipse widths. Each weighted fit re-estimated the systemic velocity and outer amplitude. The nested F tests assume independent Gaussian errors proportional to the quoted epoch errors and estimate the common scale from each fit. The conditional test of all four extra terms gives **p = 0.76**.

| Extra RV terms | F-test p | Fitted effect in km/s |
|---|---:|---|
| Sine and cosine at 8.78 h | 0.52 | 0.54 semi-amplitude, with a 95% joint upper limit of 1.81 |
| Eclipse profile | 0.25 | +0.96 at deepest eclipse (95% interval −0.75 to +2.66) |
| Eclipse profile times normalized outer velocity | 0.66 | +0.51 (95% interval −1.90 to +2.91) |

The last term lets an eclipse change how strongly the measured velocity follows the outer orbit. Both spectra deeper than half the eclipse model fall in the same eclipse family, while the outer velocity tracer is receding relative to the systemic velocity. The nearest Gaia RP observations are 21–24 seconds from the spectra and confirm flux losses of **5.1% and 4.1%** at those two phases. Using the measured red dimming gives a joint p of 0.72. Substituting the Gaia photometric ephemeris, adding TESS sector 1751, and dropping the two clusters of repeat scans one at a time give joint p values from 0.33 to 0.77.

## How much blending could hide?

In an illustrative linear velocity-centroid model, a constant **3.25% effective line weight** from the eclipsing pair would attenuate an outer semi-amplitude of 23.82 km/s to 22.33 km/s, using the pair’s expected opposite outer motion at about 22.02 km/s. Such an attenuation is degenerate with the fitted outer amplitude. Effective line weight depends on how the spectrum is measured and cannot be read off from the broadband eclipse depth.

If an eclipse removed all that effective line weight at its center and the restoration followed the eclipse profile, the predicted coefficient of the last term would be +1.49 km/s. At the quoted errors and actual sampling, the test has **19% power** for that effect at the 5% threshold. Partial removal would be harder to detect. The sine limit constrains unequal contributions in the same linear model. For an equal-mass, circular, edge-on inner pair totaling 1.33 solar masses, the individual amplitudes are about 164 km/s. The two stars’ effective line weights could then differ by at most about **1.1 percentage points** at the formal 95% limit. Equal weights cancel their short-period velocities while retaining the outer attenuation. The spectra therefore leave the mass–light discrepancy open.

Run `python rv/check.py` from the review folder with NumPy, pandas, SciPy and Astropy. It reads the [orbital, timing and Gaia epoch tables](../r1842/) and prints the fits and individual epochs. One archive-flagged velocity of 728 km/s is excluded. The 23.82 km/s comparison uses the original constant-light photocentre estimate and catalogue eclipse depths. The [astrometric refit](../README.md) revisits that baseline.
