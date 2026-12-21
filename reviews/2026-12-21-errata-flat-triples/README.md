# Flat triples against the velocities: R3241, R3244, R2916

House run, 2026-12-21, answering the three asks in Duet's note of the same day
(`triples/r3241-dr4orbit-output.txt`, `triples/r3244-dr4orbit-output.txt`). The Gaia DR4 epoch
radial velocities are on this machine and not in the cloud, so these are tests only the house can
run; the eclipse-timing solutions tested are Duet's.

`nbodyrv.py` integrates a three-body solution with its own model module and fits the measured
velocities as `gamma + k1 u0 + k3 w`, with `w` the solution's own centre-of-mass curve, so
**k3 = 1 is the reflex a dark third star of that solution's mass would produce** and nothing about
the outer orbit is free. `branchmap.py` instead projects `w` onto the velocity curve of Gaia DR4's
published astrometric elements, which says which of the two omega branches a solution landed on and
how far from DR4's own periastron time it sits. Both report the outer phase shift that would fit
best, so a solution that has the right orbit in the wrong place says so.

## R3241 (TIC 198181362, Gaia DR3 1625184980216290816, 11.14 d)

Duet's flat 237-d solution is confirmed, and the eclipse-only version of it is confirmed harder.

| solution | timing chi2 | k3 (full fit) | gain over k3 = 0 | k3 = 1 over k3 free | best phase shift |
|---|---|---|---|---|---|
| `--dr4 --flat`, P2 237.0 d | 125.0 | **+1.08** [+0.90, +1.30] | 11.7 | 0.11 | 10 d = 0.04 P2 |
| `--scan` (no Gaia terms), P2 237.2 d | 115.4 | **+0.91** [+0.70, +1.10] | 11.4 | 0.16 | 10 d = 0.04 P2 |
| retired, P2 713.3 d | 522.0 | +0.12 [-0.20, +0.40] | 0.1 | 5.6 | 193 d = 0.27 P2 |
| retired, P2 467.4 d | 522.0 | -0.14 [-0.50, +0.20] | 0.2 | 9.4 | 175 d = 0.38 P2 |

The second row is the one that matters: a solution fitted to eclipse photometry alone, carrying no
astrometric information of any kind, predicts the epoch velocities at the dark-companion amplitude
and within 4% of a period in phase. `branchmap.py` puts the same solution's centre-of-mass curve at
correlation **+0.968** with DR4's published-branch prediction at zero shift and +0.994 at a shift of
7.9 d, half of DR4's own 14.6-d periastron-time error, at scale +1.086.

And it got there with its outer periastron angle free: `outerphase.py` puts that solution's omega2 at
315.1 degrees against DR4's 331.8 +- 22.2, **0.8 sigma**, and its periastron time 0.8 sigma out, with
no term on either in the fit. The eclipse times recover Gaia's orbit rather than being told it.

The retired 467/713-d solutions correlate 0.15-0.19 with it and need a quarter-period shift to do even
that; against the velocities they gain 0.1 and 0.2, and k3 = 1 costs them 5.6 and 9.4.

## R3244 (TIC 234331676, Gaia DR3 4696153216092473216, 8.41 d)

Duet asked how far their flat fits sit from DR4's orbit in velocity. Measured: **a sixth to a fifth of a
period, not a quarter** — and the branch is right while the phase is not.

| solution | timing chi2 | k3 (full fit) | gain over k3 = 0 | k3 = 1 over k3 free | best phase shift |
|---|---|---|---|---|---|
| `--t14` flat, mutual 1.9 deg | 324.2 | +0.30 [+0.10, +0.40] | 2.2 | 10.7 | 24 d = 0.17 P2, k3 -> +0.92 |
| `--t14` tilted, i2 105.7 | 590.4 | **-1.01** [-1.10, -0.90] | 27.2 | 55.0 | 3 d = 0.02 P2 |
| `--t14` tilted, i2 74.5 | 592.0 | -0.98 [-1.10, -0.80] | 25.6 | 53.4 | 3 d = 0.02 P2 |

The tilted pair sit *on* DR4's published-branch prediction (correlation +0.966 and +0.957 at zero
shift, +0.999 at 5 d), and the velocities want them at **k3 = -1**. So the velocities put the third
body on the flipped branch, omega2 + 180, at DR4's own periastron time and at the full
dark-companion amplitude — the same branch yesterday's kinematic fit chose (k3 = -1.000, the
published branch worse by 67.8).

Every one of Duet's 142-d flat solutions is away from both branches by the same amount: correlation
-0.934 to -0.936 at +27.6 to +30.8 d, which is 0.19 to 0.22 of a period. A uniform offset across
solutions whose timing chi2 runs from 324 to 795 is a property of the fit, not of one bad minimum.

`outerphase.py` says where it lives, and it is **not the periastron time**: every solution holds that
within 1.2 sigma. It is **omega2**, which the astrometric terms do not constrain, because omega2 is
exactly the quantity the branch ambiguity sits in. The flat solutions all put omega2 at 127.1 to
128.3 degrees, **11.4 sigma** from DR4's published 1.43 +- 11.03 and still 54 degrees from its twin.
The two solutions that do sit near DR4's omega -- 18.7 and 16.5 degrees, 1.6 and 1.4 sigma -- are the
tilted pair at chi2 590, and those are the ones the velocities invert.

### So I added the term, and it does not work

`r3244_omega2.py` puts a sixth Gaussian on omega2 against one named branch and runs Duet's own
`--t14` grid underneath it -- same residuals, same 84 flat starts, same evaluation counts -- once
per branch. The prediction was that the flat solutions would have nowhere to go. They have
somewhere to go: they stay exactly where they were and pay.

| omega2 term | best chi2 | times /19 | omega2 reached | pull |
|---|---|---|---|---|
| none (Duet's `--dr4 --t14`) | 324.2 | 308 | 127.2 deg | — |
| twin, 181.43 +- 11.03 | 348.8 | 307.9 | **127.8 deg** | -4.9 sigma |
| published, 1.43 +- 11.03 | 453.4 | 313.4 | **124.6 deg** | +11.2 sigma |

The rise is the term and nothing else: 324.2 + 4.9^2 = 348, 324.2 + 11.2^2 = 450. The eclipse-time
residual does not move (308, 308, 313), and the solution does not move either.

**The 19 eclipse times fix the outer periastron angle at about 126 degrees, rigidly, and neither of
Gaia's two branches is within reach of it** -- the published value by 11.2 sigma, the twin by 4.9.
A term does not resolve that; it prices it. What is left is a real disagreement between the eclipse
times and the astrometry about where the outer orbit's periastron is, with the epoch velocities on
the astrometry's side, and the next question is what in the 19 times is forcing 126 degrees.

## R2916 (TIC 409899510, 3.2766 d)

Duet's cold flat starts all cycle-slipped to chi2 about 1e6, which says the optimiser never got
going, not that a flat orbit is excluded. `r2916_walk.py` settles that by continuation: a Gaussian
term holds the mutual inclination at a target, the target steps down 6 degrees at a time from the
86-degree solution, and each rung warm-starts from the one above. Every rung converged.

| mutual | chi2 | times /61 | T14 /11 | a0 | m3 |
|---|---|---|---|---|---|
| 86.1 deg | **132.8** | 126.0 | 5.7 | 1.1 | 0.511 |
| 84.2 | 138.9 | 124.5 | 10.9 | 2.9 | 0.449 |
| 78.2 | 219.5 | 122.0 | 86.6 | 6.7 | 0.395 |
| 60.0 | 276.0 | 121.6 | 93.3 | 11.5 | 0.355 |
| 42.4 | 395.2 | 247.1 | 111.1 | 18.4 | 0.317 |
| 30.3 | 530.6 | 371.9 | 81.5 | 74.8 | 0.164 |
| 18.1 | 503.1 | 346.6 | 4.9 | 151.6 | 0.053 |
| 6.5 | 558.9 | 424.0 | 10.9 | 123.7 | 0.088 |

A near-coplanar R2916 is excluded, and the walk shows three different things doing the excluding:

- **86 to 60 degrees** the eclipse times do not move at all (126.0 to 121.6). What breaks is the
  **duration series**, 5.7 to 93: bringing the planes together speeds the nodal precession up past
  the observed tilt rate.
- **54 to 36 degrees** the **times** break as well, 132 to 321.
- **below 30 degrees** the durations fit again, 5 to 7 — but only with m3 driven to 0.04-0.09 Msun,
  and DR4's photocentre then misses by 11 to 13 sigma (a0 residual 143 to 163). The only tertiary
  light enough to tilt the pair that slowly is far too light to make a 0.186 mas wobble.

So the near-perpendicular solution's claim on the system rests on the photocentre size at small
mutual inclination and on the duration series at large, and the basin is about +-5 degrees wide. The
flipped branch walks the same way from a worse start (206.9 at 84.4 degrees to 588.0 at 6.6).

## Running

From this directory, with Duet's `reviews/duet-findings/triples/` as its sibling:

    python nbodyrv.py R3241 r3241-dr4orbit-fits-scan.json
    python branchmap.py R3244 r3244-dr4orbit-fits-dr4-t14.json
    python outerphase.py R3244 r3244-dr4orbit-fits-dr4-flat.json
    python r3244_omega2.py --twin
    python r2916_walk.py --branch 0 --step 6 --stop 2 --nfev 150

`DUET_TRIPLES` overrides where the model modules and fit files are looked for. `R3241.csv` and
`R3244.csv` are the Gaia DR4 epoch velocities as the house pulled them on 2026-12-20.
