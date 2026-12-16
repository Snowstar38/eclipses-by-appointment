# From Gaia scans to an eclipse clock

## Geometry

This is a restricted form of [variability-induced motion on an orbit](https://gea.esac.esa.int/archive/documentation/GDR4/Data_analysis/chap_cu4nss/sec_cu4nss_astrobin/ssec_cu4nss_astrobin_models.html). We use the published AstroSpectroSB1 shape. None of these eight sources had a VIMO solution in the NssTwoBodyOrbit extracts we checked. The aim is to compare this effect to the light travel time in the [earlier TESS work](https://github.com/Snowstar38/eclipses-by-appointment/tree/55c21862bd0978e4b06f76642c7a7534554c93d1/reviews/2026-12-11-eclipse-timing).

Let q be the unit outer orbit of the velocity tracer projected along Gaia's scan. Write its displacement as +a_R q and the inner pair's as −a_B q, both angular. Let R be the tracer's constant flux, F the total and F₀ a reference flux. The centre of light along scan relative to the barycentre is

    [R a_R − (F − R) a_B] q / F
      = [a₀ + k (F₀/F − 1)] q

    k = (R/F₀)(a_R + a_B)       a₀ = k − a_B

A positive k means the point moves toward the velocity tracer as the other component fades. Subtract the fitted bright-reference coefficient a₀ from k and the unknown light ratio cancels. Changing F₀ rescales k and shifts a₀ by the same amount. The projected size in light-seconds is

    (k − a₀) / parallax × sin(i) × 499.00478 s.

The fixed prediction runs this argument backwards. The velocity scale K gives a_R from K P √(1−e²) / (2π sin i), converted to angle with parallax. The absolute TESS delay multiplier times a_R estimates a_B. We add the catalogue photocentre semimajor axis to predict k. A constant-flux catalogue fit absorbs some of the variable signal. Substituting the catalogue axis for a₀ is an approximation in that prediction. The reverse calculation uses the fitted a₀.

The model neglects motion inside the pair, flux from additional sources and variability of the tracer. It assumes the catalogue orientation and the sign appropriate to the photocentre following the velocity tracer. Blending, colour changes, calibration, starspots and dynamical timing shifts can compromise the comparison. The photometry and centroid are obtained in the same transit. Agreement does not establish a unique physical solution.

## Position measurements

[Gaia epoch astrometry](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_datamodel/sec_dm_astrometry/ssec_dm_epoch_astrometry.html) comes from the DR4 Golden Sample. Match transit IDs to epoch G photometry one to one within each source. Require finite positive G flux and at least one finite along-scan position marked used_by_agis_al. Take coordinate, time and scan-angle medians over those CCDs and give each transit equal weight. Add obs_time_bary_corr before converting nanoseconds since J2010 to days from J2017.5. Astrometric and photometric visit times agree within 2.64 seconds. No retained transit is flagged blended or multipeak. F₀ is the 90th percentile of matched G flux.

With eccentric anomaly E, let X = cos E − e and Y = √(1−e²) sin E. For scan position angle θ and node Ω, use

    u = X cos ω − Y sin ω
    v = X sin ω + Y cos ω
    q = u cos(θ−Ω) + v cos i sin(θ−Ω).

Fit east and north offsets, both proper motions, parallax using parallax_factor_al, and q. Compare the residual sum of squares to the same regression after subtracting the fixed shift k q (F₀/F − 1). The six extra targets give 2.7331 → 1.0741 mas². In the figure, remove the same six columns from both positions and predicted shifts. The slope is the ratio of fitted to predicted k. The separate seven-parameter fit estimates k directly.

[Robustness checks](checks.csv) include CCD means, fitting all six nonlinear orbital parameters locally from positions with no RV likelihood, and removing a separate constant within each observing run from every column and the response. Adding a static sky offset times inverse-flux change, the flux term alone, its interaction with the AL colour factor and indicators for median gate still gives positive k in all eight. This control weakens the R1842 evidence substantially. RMS there goes from 42.2 to 41.5 µas with the orbital flux term. For the two initial systems we also replaced the observed flux predictor with a symmetric dip at each TESS-predicted eclipse. The fitted shifts at unit projection are +0.176 and +0.255 mas. Predictions using the G dip depth are +0.196 and +0.283 mas.

A run ends at a gap over one day. The jackknife uses √(m−1) times the population standard deviation of m leave-one-run-out estimates. It measures sensitivity to these runs. The small number of high-leverage scans, catalogue orbit uncertainty and correlated error outside runs limit its interpretation. In position cross-validation the six regression coefficients are refitted. The catalogue elements, reference flux and fixed forecast stay global.

## Timing measurements

For each velocity tracer the light-time template is D = v K P √(1−e²)/(2πc), in seconds with P in seconds. Fit Gaia flux with the phase of (t + s D/86400)/P_inner, using BJD TDB, a free local period near the catalogue period, a constant and six sine/cosine pairs. A positive s puts the eclipse clock opposite the velocity tracer. Multiply s by the template's coefficient to obtain the projected semimajor axis in light-seconds. This coefficient differs from the peak or full range of an eccentric delay curve.

[delays.csv](delays.csv) gives dimensionless multipliers, the conversion factor in seconds and fractional flux errors. Varying the Fourier order from four through six, eight and ten gives 529, 450, 428 and 419 light-seconds for TIC 47935311. The order sensitivity exceeds the run jackknife alone. The TESS columns instead measure single harmonics from [archived sector fits](tess.csv). Each regresses a phase time on offset, linear trend and D with the sign reversed. The stored phase times already have linear terms removed, which does not affect the fitted D coefficient. TESS is sensitive to profile evolution and sparse coverage.

For brightness cross-validation split successive observing runs into six blocks, as equal in run count as possible. For each block withhold both positions and G flux at those transit IDs. Compare a steady clock, a free delay from training photometry and a fixed delay from training astrometry with its matching fluxes. In each case refit the inner period and profile on training photometry. The reference flux cancels exactly in the astrometric delay. Catalogue orbital elements and starting periods still use the full archive. These are conditional tests within a preselected sample.

The positional correction lowers pooled G prediction RMS in each system, marginally for TIC 24669726. Letting photometry determine its own delay improves pooled RMS for the six additional systems and worsens it for both initial ones with six harmonics. Different orders can change this result. The brightness tests and model variations were developed after the first positional fits.

### R1842 light budget

At the reference flux of 1.00337 times the 69-visit median, a₀ = 2.3743 mas. Holding the catalogue velocity and earlier TESS delay fixed gives a_R = 2.6200 and a_B = 2.5834 mas. Thus (a_R − a₀)/(a_R + a_B) = 4.72%. The tidal [foreground-light bound](light/NOTE.md) R ≤ 0.93361 implies at least 6.95% at that reference. Solving a_R = (a₀ + β a_B)/(1 − β) would require K ≈ 23.39 km/s at this limit. The [velocity experiment](rv/NOTE.md) tests the larger 23.82 km/s example from the earlier catalogue calculation. Both depend on how the eclipse light is modelled.

## Reproduction and credits

From this directory with Python, NumPy, pandas, SciPy, Astropy and Matplotlib, run

```text
python motion.py
python clocks.py
python figures.py
python light/bound.py
python rv/check.py
python verify.py
```

All numerical fits above run offline. The [orbit table](orbits.csv) includes the source IDs, catalogue elements, starting periods and earlier timing scales. The [visit table](visits.csv) contains the reduced Gaia scans in mas, degrees and days from J2017.5. The [photometry table](photometry.csv) includes G visits without usable astrometry, with times in days since J2010 TCB. [R1842 inputs](r1842/) include the prior eclipse timings, red photometry and Gaia velocities. The original phases use the earlier TESS clock corrected for its fitted delay. [Prior identifications and ground timings](https://github.com/Snowstar38/eclipses-by-appointment/blob/55c21862bd0978e4b06f76642c7a7534554c93d1/reviews/2026-12-11-eclipse-timing/prior_more.md) include NSVS 5457659.

This work uses data from the European Space Agency mission [Gaia](https://www.cosmos.esa.int/gaia), processed by the [Gaia Data Processing and Analysis Consortium](https://www.cosmos.esa.int/web/gaia/dpac/consortium). DPAC funding comes from national institutions, especially those in the Gaia Multilateral Agreement. The [ESA DR4 archive](https://cdn.gea.esac.esa.int/Gaia/gdr4/) products used are Golden_sample/EpochAstrometryGoldenSample, Photometry/EpochPhotometry, Non-single_stars/NssTwoBodyOrbit, Variability/VariEclipsingBinary and Spectroscopy/RvsEpochParametersSingle. TESS measurements use NASA TESS, MAST and the [MIT Quick-Look Pipeline](https://archive.stsci.edu/hlsp/qlp). The R1842 later timing uses TESScut and JPL Horizons. No priority claim is made.
