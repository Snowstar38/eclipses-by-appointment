"""Revises the proper-motion walk's new third-body candidates (pm-walk-candidates.csv) with the house's DR4 counterpart
check (Earthshine, December 22): of the 35 loud rows whose DR4 source id differs from DR3's, 30 are DR4's own probable match
for the DR3 source (same star, new id; dG <= 0.14), and their higher walk rate comes from their higher RUWE, not from the new
id (at matched RUWE, renamed and kept-id rows are loud at like rates). Five are not the same star:
  R1379 and R918: DR4 kept only a faint SEAPipe component; the bright parent (in all_source_astrometry, not gaia_source)
     gives a walk chi2 of 4.1 and 19.9 (no frame correction, no inflation), below the cut of 23;
  R1096: the parent gives chi2 80, but its DR4 solution is poor; R739: no usable DR4 row;
  R1802: DR3's target id is a phantom; the host is DR3/DR4 4579312552116694528 (walk not yet recomputed).
Rows with SEAPipe astrometry (dr4-seapipe-origin.csv) are flagged: their walk can come from resolving a companion."""
import os, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
F = pd.read_csv(os.path.join(HERE, 'pm-walk-candidates.csv'))
sea = pd.read_csv(os.path.join(HERE, 'dr4-seapipe-origin.csv'))
sea = set(sea[sea.astrometry_origin == 'gaia_source_environment'].row_id)
NOT_SAME = {'R1379': 'parent walk chi2 4.1', 'R918': 'parent walk chi2 19.9', 'R1096': 'poor DR4 solution', 'R739': 'no usable DR4 row', 'R1802': 'phantom DR3 id; host to recompute'}
F['seapipe'] = F.row_id.isin(sea)
F['same_star'] = ~F.row_id.isin(NOT_SAME)
F['note'] = F.row_id.map(NOT_SAME).fillna('')
known = F.acc | F.outer | F.timing | F.bit11
N = F[~known].copy()
N['candidate'] = N.same_star & ~(N.dG.abs() > 0.3)
print(f'walk-loud rows with no other companion sign: {len(N)}; renamed {N.renamed.sum()} (same star {(N.renamed & N.same_star).sum()}); '
      f'not the same star: {", ".join(f"{k} ({v})" for k, v in NOT_SAME.items() if k in set(N.row_id))}')
C = N[N.candidate]
print(f'candidates: {len(C)} (was {N.clean.sum()} with every renamed row set aside); {(C.confidence == "confirmed").sum()} confirmed; '
      f'SEAPipe astrometry {C.seapipe.sum()} ({", ".join(C[C.seapipe].row_id)})')
back = C[C.renamed]
print(f'\nrenamed rows that return ({len(back)}), not in the house epoch test of the 82:')
pd.set_option('display.width', 200)
print(back[['row_id', 'confidence', 'tic', 'dr4_source_id', 'eclipse_period_d', 'g', 'dG', 'dr4_ruwe', 'chi2_corrected', 'swept', 'seapipe']].to_string(index=False))
F.to_csv(os.path.join(HERE, 'pm-walk-candidates-revised.csv'), index=False)
