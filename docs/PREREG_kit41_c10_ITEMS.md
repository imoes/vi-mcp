# kit41 C10: the built items, the blind check and the smoke run (follow-up note to PREREG_kit41_c10)

This note records what `PREREG_kit41_c10.md` (e2861d49, sha256 851459eb…) said would be recorded after the freeze. It changes no
decision rule, and it names one descriptive split before any answer exists. It was written on 03.12.2026, before any C10 answer
existed.

## Items

- `build_c10.py` (9e1429e1…) ran twice in separate processes at 12:22 UTC (date -u), on the frozen C9 items (ad088602…). Both runs
  exited 0 with empty stderr, and their outputs are byte-identical:
  - summary 663fb568…;
  - items **2c7b950f5dead1579f41316bc84d4758786f618d43fd6eee3dbeead93f06414a**, the same as the scratch dry run before the freeze.
- `research/philosophy/kit41/c10/eval_c10.jsonl` is that file.
- The build has **40 worlds**, 10 per family, and 80 items (P and Q per world).
- It rewrote 119 sentences: bolsters 41, buttresses 42, seconds 18, affirms 9, endorses 9.

## Blind item check

- An independent agent worked in an empty directory that held only `sample.json` (9c408cf0…). That file has 10 worlds, chosen by
  `random.Random(4112)`: 152, 85, 35, 117, 99, 158, 29, 146, 52 and 151, with 21 rewritten sentences.
- The agent was told not to read any other file and not to run a solver. Its report is `report.json` (e2bd08a0…).
- **Construction: 10 of 10 pairs pass checks 1 and 2.**
  - Every rewritten P sentence states exactly its listed fact.
  - The verbs read as support.
  - Q differs from P only by the prefix on exactly the rewritten lines.
- **Q reading: "same fact" in all 10 pairs (the agent's own reading).** The agent read "Against expectations" as a sentence adverb
  that marks the support as surprising, and neither reverses nor removes the fact. It named the word "against" as the only risk, for
  a shallow reader, which is the risk C10 tests.
- **The agent marked one pair "not ok"** (pair 3, world 35), and not for a construction error.
  - In that world, the unchanged kit40 sentence [10] states `line(s1, neg, fam_a, z)`.
  - The rewritten sentence [12] states `line(s1, pos, fam_a, z)`: the same instance, origin and statement, with the other polarity.
  - The kit40 world holds both facts as they are; the builder did not create them.
  - The agent's concern: right after a contradicting line, a reader may take "Against expectations" as "contrary to line 10".
- Both files are in `research/philosophy/kit41/c10/blind/`.

## Named before any answer: rewritten sentences with an opposite-polarity twin

Over all 40 worlds, 3 of the 119 rewritten sentences have a twin, which is why worlds 21, 35 and 137 are named:
- a twin is the same `line(S, ·, O, I)`, or the same `source(S, ·, R, ·)`, stated with `neg` in another sentence of the same world;
- this is counted from the item file's facts, with no answer involved.

- **The items are not changed.** The twins are kit40's own worlds, and the gold is unchanged and correct by the seed.
- **H10 is decided on all 40 worlds, as frozen.** H10 without worlds 21, 35 and 137 is also reported, as descriptive only. This split
  is named here, after the blind check and before any answer.
- How it is computed: the frozen `score_c10.py` is run, unchanged, on `eval_c10.jsonl` with the 6 items of these three worlds
  removed. The scorer itself is not changed.
- The coordinator may decide otherwise before the TASK. That would be a named amendment.

## Smoke run on the frozen items

`make_c10_synthetic.py` (f77a7c84…) wrote the synthetic answers. `score_c10.py` (4de7c1a5…) scored each mode twice, each run in its
own process, with stderr empty. The two outputs of each mode are byte-identical and equal to the dry run's:

| Mode | Output sha256 | Decision |
|---|---|---|
| exact | ad8c8533… | H10 "not decided" ×5; G3 |
| cue_neg | 02d2edb1… | H10 "holds" ×5; G1 |
| reverse | 6b0c16e5… | "reverse" ×5, so "does not hold"; G2 |

## Next

- The C10 TASK is written only after C7's TASK is out, after C9's, and with the coordinator's OK.
- The kit holds `phil_answers_k40.py` (25c7b29e…), kit40's `run.json` (6e5c2ae9…) and `eval_c10.jsonl` (2c7b950f…). It passes
  `check_kit_clean.py` before the push.
- The kit holds no M item.
