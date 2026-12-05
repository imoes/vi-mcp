# kit41 C9: the built items, the blind check and the smoke run (follow-up note to PREREG_kit41_c9)

This note records what `PREREG_kit41_c9.md` (3e02db59, sha256 91aae748…) said would be recorded after the freeze. It changes no
rule. It was written on 03.12.2026, before any C9 answer existed.

## Items

- `build_c9.py` (eb6c8c72…) ran twice in separate processes at 12:21 UTC (date -u). Both runs exited 0 with empty stderr, and their
  outputs are byte-identical: summary b51bae20…, items **ad0886024b38bacb0271791c792ae5d5f29d7fe3a231cba526a637c7a26240d1**.
- That is also the sha of the scratch dry run before the freeze, so the frozen build reproduced it byte for byte.
- `research/philosophy/kit41/c9/eval_c9.jsonl` is that file (vi-mcp-sr e2861d49).
- The build has **34 worlds and 136 items**: F1 10, F2 6, F3 8, F4 10, and per kind gold 34, drop:author 34, drop:closed 34,
  swap:author 34. The 16 skipped worlds are the ones named in the prereg.
- drop:author: the authorless statement has lines in 27 worlds and none in 7.
- Worlds: 0, 2, 10, 16, 20, 24, 37, 45, 49, 63, 64, 70, 75, 76, 82, 88, 92, 95, 96, 100, 102, 104, 111, 116, 122, 124, 126, 129,
  135, 136, 140, 141, 143, 159. None is a C4 world.

## Blind item check

- An independent agent worked in an empty directory that held only `sample.json` (9479bff1…). That file has 12 items: worlds 141,
  143 and 96 × the 4 kinds, chosen by `random.Random(4111)`.
- The agent was told not to read any other file and not to run a solver. Its report is `report.json` (83eb0ddb…).
- **12 of 12 pass, with no defect.** The agent checked:
  - the unchanged blocks line by line against the messages;
  - each drop removes exactly the stated atom, and the emptied line reads "[i] unknown";
  - each swap replaces the author on its own line with an instance that occurs nowhere else as that atom;
  - there are no duplicate atoms and no numbering shifts.
- **Observation by the agent, not a defect:** in item 4 (world 141, swap:author), the new author w is also the instance of a negative
  line for the same statement, `line(s1, neg, fam_d, w)`. So the swap also takes that line out of the count, because a member's own
  evidence does not count.
  - This is one way a swap changes the verdict, and the builder allows it: the candidate must change the verdict and keep the
    subjects.
  - So a swap:author item can change more than the duty step.
  - It is named here and reported descriptively. The secondary test is not changed.
- Both files are in `research/philosophy/kit41/c9/blind/`.

## Smoke run on the frozen items

`make_c9_synthetic.py` (8e35cad1…) wrote the synthetic answers. `score_c9.py` (e83d3dbc…) scored each mode twice, each run in its own
process, with stderr empty. The two outputs of each mode are byte-identical and equal to the dry run's:

| Mode | Output sha256 | Decision |
|---|---|---|
| follower | e6466428… | H9 and the secondary test "not decided" ×5; no pre-stated gate |
| author_ignorer | 8aa49438… | H9 and the secondary test "holds" ×5; G2 |
| swap_ignorer | b3babaf2… | secondary test "reverse" ×5, so "does not hold"; G1 |

## Next

- The C9 TASK is written only after C7's TASK is out and with the coordinator's OK.
- The kit holds `phil_answers_k38.py` (f329607b…), kit40's `run.json` (6e5c2ae9…) and `eval_c9.jsonl` (ad088602…). It passes
  `check_kit_clean.py` before the push.
- The kit holds no M item.
