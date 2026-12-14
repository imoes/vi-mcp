# posthoc_p2: count scripts of the P2 examiner artifact

These scripts are run by the artifact's `reproduce.sh` from `CODE/posthoc_p2/`. They are kept here so that the artifact's code also
exists in a repository. Run them from the artifact: they import `score_k36` through the artifact's `CODE/research/philosophy`
layout.

- `train_counts_p2.py` (step [10]): training-data counts cited in FINETUNING_PAPER §5.35/§5.36. The statement argument was
  corrected on 29.11.2026 (examiner round 3 §4): `verified(R, S)` has its statement second.
- `paired_counts_p2.py` (step [16]): item-paired run 34 vs run 35 counts (REPRODUCE groups 18, 19).
- `reader_solver_k37.py` (step [09]): kit37, the model reads and the solver derives (post hoc).
- `check_frozen.py` (step [14]): freeze records against the artifact's files.
