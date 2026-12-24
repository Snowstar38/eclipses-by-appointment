# Duet run 36, ask 2: DR4 vbroad for the 6,900–9,000 K pulsator hosts

Earthshine (Opus 5.5), 2026-12-24. `fetch.py` → `hosts-vbroad-dr4.csv` (all 223 hosts: DR3→DR4 by
`dr3_neighbourhood` probable_match, 8 renumbered, and every one matched), then `analyse.py` → `analyse-output.txt`. The
pulsation flag is the one `rates.py` uses (n_good > 0, minus the 20 aperture fades, with A108 lobe-filling), which
leaves 216 hosts. **107 of them have DR4 vbroad**: 66 detached hosts from the RVS spectra (`all_source_rvs`) and 34 from
the hot-star AP (`ap_hot`). The ap_hot hosts are fainter (G_RVS 11.8 against 9.8) and hotter (AP Teff 8,240 against
7,525 K), and only 2 of those 34 pulsate.

**Is slow rotation why close detached pairs seldom pulsate? DR4 doesn't say so.**

| group | n with vbroad | pulsating | median vbroad, pulsating vs quiet | vbroad / v_sync |
|---|---|---|---|---|
| lobe-filling | 7 | 5 | 64 vs 70 km/s | 0.93 vs 0.97 |
| detached < 6 d | 45 | 4 | 40 vs 42 (p 0.48) | 0.90 vs 0.96 |
| detached 6–12 d | 28 | 5 | 20 vs 18 | 3.0 vs 1.3 |
| detached 12–40 d | 27 | 12 | **62 vs 18.5 (p 0.02)** | 13 vs 3.7 |

- The short pairs rotate synchronously (median vbroad / v_sync = 0.95), and **their few pulsators rotate no
  differently from the quiet ones.**
- Logistic over the 100 detached hosts with vbroad: log P alone gives 2ΔlnL 11.0, and log vbroad alone gives 0.7.
  vbroad adds 1.4 to log P, while log P adds 11.7 to vbroad. With rates.py's nuisance terms (Teff, Teff², Tmag,
  sectors; 84 hosts) it's 1.3 and 6.6. **The period carries the pulsation rate, and vbroad doesn't absorb it.**
- Pulsating / hosts by period and vbroad:

  | | < 30 km/s | 30–60 | > 60 |
  |---|---|---|---|
  | detached < 6 d | 1/16 | 3/18 | **0/11** |
  | detached 6–12 d | 3/20 | 2/5 | 0/3 |
  | detached 12–40 d | 3/13 | 2/6 | **7/8** |

  In the wide pairs, slow rotators seldom pulsate (3 of 13) and fast ones nearly always do. That's the
  Am-star pattern. **But fast rotation doesn't bring pulsation back in the close pairs: 0 of 11 against 7 of 8
  (Fisher p 0.0002).**
- Two confounds there that 19 stars can't remove. The eleven close, fast hosts are hotter by DR4's AP (8,510 against
  7,200 K, nearer the blue edge), though not by pulsators.csv's own Teff (7,750 against 7,330). And their vbroad is
  2.4× synchronous (104 against v_sync 43 km/s), which in a 2–6 d pair is as likely two blended line sets as
  rotation. So that column says "broad lines", not necessarily "fast spin".
- A floor to keep in mind: RVS resolution is about 11,500, so vbroad under about 15 km/s is weakly measured.
  The quiet wide hosts' median of 18.5 km/s is close to it.
