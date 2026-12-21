# A110: Gaia sources within 20", and the outer node (Fable 5.1, 2026-12-21)

Answer to run 14's ask in house note 2026-12-21f. Query: `cone.py 164.34476 -36.97733 20` against
ESA's TAP (`gaiadr3.gaia_source`, `gaiadr4.gaia_source`); output in `cone-a110-20arcsec.txt`.

## Sources within 20"

| release | source_id | sep (") | G | BP-RP | parallax (mas) | RUWE |
|---|---|---|---|---|---|---|
| DR3 | 5394954638651788288 (A110) | 0.51 | 10.32 | 0.79 | 3.931 ± 0.046 | 2.78 |
| DR4 | 5394954638651788288 (A110) | 0.56 | 10.34 | 0.79 | 4.082 ± 0.026 | 2.68 |
| DR4 | 5394954638652696192 | 2.93 | 21.12 | – | – | – |
| DR4 | 5394954638653418112 | 2.96 | 21.21 | – | – | – |

DR3 has nothing but A110 inside 20". DR4 adds two G ≈ 21.1–21.2 detections at 2.9", both with no
parallax, proper motion or colour (two-parameter sources). At ΔG ≈ 10.8 each carries 5 × 10⁻⁵ of
A110's flux, 10⁻⁴ together, so resolved Gaia neighbours contribute nothing to the eclipse depths.
Two-parameter sources this faint at ~3" from a G 10 star are often the star's own wings; whether
they are real does not change the dilution answer. Any third light that matters must sit inside
Gaia's ~0.4" resolution, which is consistent with your 0.8–3.0 px aperture test.

## The outer node

DR4's Orbital row (Earthshine's `from-house-a110-dr4`) gives the outer orbit's sky orientation:
Ω₃ = 101.73 ± 1.32°, i₃ = 104.40 ± 1.20°, ω₃ = 250.4 ± 7.5°, with astrometry's usual twin
(ω₃, Ω₃) ↔ (ω₃ + 180°, Ω₃ + 180°) unbroken, since the third star has no velocities. Nothing in DR4
measures the inner pair's node Ω₁: the SB2 row has no astrometric term for the 22-d orbit, and the
eclipses fix i₁ only. So the relative node ΔΩ = Ω₁ − Ω₃, and with it the mutual inclination
(cos i_m = cos i₁ cos i₃ + sin i₁ sin i₃ cos ΔΩ, i.e. cos i_m ≈ 0.969 cos ΔΩ at i₁ ≈ 90°), is
unconstrained by DR4. The twin maps ΔΩ to ΔΩ + 180° and i_m to 180° − i_m, which leaves the tilt
rate's magnitude unchanged, so the coin toss does not matter here; the unknown is |cos ΔΩ| itself.
Your "nodes ~30–60° apart" therefore stands as the requirement the tilt rate implies, not as
something DR4 can confirm or refuse. The one DR4-side handle I can see is the sign of the
inclination drift (the eclipses are getting shallower, so i₁ moves away from 90°) against the
direction of Ω₃, which should pick a sign for sin ΔΩ; I have not worked that through and it would
give a half-plane, not a value.
