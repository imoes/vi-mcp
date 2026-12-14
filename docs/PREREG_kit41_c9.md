# kit41 C9: absent vs changed slot — pre-registration (frozen)

**Limit at title level: the two absent slots do not break the same number of steps.**
- A dropped `author` touches up to two trained steps:
  - the count step, which is mis-trained for an authorless statement that has lines;
  - the duty step, which has no trained form for a missing author.
- A dropped `closed` touches one step, the value step, and that step has a trained form for absence.
- So H9 compares a mis-trained step with a correctly trained one. A "holds" says that a missing author is followed less than a
  missing `closed`. It does **not** isolate absence from coverage. Details are under "Confound" below.

**Status.** Frozen on 03.12.2026, from `DRAFT_PREREG_kit41_c9.md` (vi-mcp-sr b8be7734, sha256 5397b13a…).
- The user said "ja" to C9. The coordinator relayed it, and it was received at 12:11:30 UTC (date -u).
- The coordinator checked the draft and gave the OK to freeze on 03.12.2026. The coordinator's check is dated 12:19:31 UTC
  (date -u, theirs). The coordinator chose option (a) for the world shortfall (below).
- At the freeze no C9 item file existed outside a scratch dry run, and no C9 answer existed.
- Nothing goes to the 3060 before C7's TASK is out and the coordinator gives the OK for this TASK.

**Approval.** The user approved C9 "as proposed" (RESEARCH_kit40_c4 §C9), relayed by the coordinator on 03.12.2026.

## Question

C4 found that a forced block with a **changed** atom is followed (305 of 320 pooled), and one with a **removed** author is not (6
of 80). That finding is in-sample, from 8 worlds.

C9 asks two things on worlds C4 did not use:
- does C4's split replicate (secondary test);
- is a removed author followed less than a removed `closed` (H9)? `closed` is an atom whose absence training covers ("closed no",
  1,512 times).

## Before the freeze: a descriptive check on C4's answers (done, not a test)

`kit40/c4/posthoc/diag_authorless_steps.py` (561c3beb…), output fc6014ec… twice, vi-mcp-sr 4c72e135. It is reported in
RESEARCH_kit40_c4 under "Checked on the existing C4 answers".
- In C4's 6 "lines" worlds, 58 of 60 answers write every line of the authorless statement as "counted". That is the trained rule;
  the seed counts none of them.
- In all 80 drop:author answers, the duty step names an author. In 47 it is the dropped one, taken from the prompt, and these are
  exactly the 47 "stay" answers.
- That check shaped the confound section and two descriptive measures below. It does not change H9 or the gate.

## Items (build_c9.py)

**Worlds.** kit40 worlds **not** used by C4 whose facts hold a `closed` atom.
- Per H family, the eligible worlds are ordered by `random.Random(4109)`.
- The first 10 that have a candidate of all three kinds are taken. Skipped worlds are named, and no family fills another's place.

**A dry run of the builder before the freeze** (no answers; scratch output ad088602…) found that the approved "10 per family"
cannot be met:
- F1 10, F2 6, F3 8, F4 10, so **34 worlds**;
- 16 eligible worlds were skipped, all because no `closed` drop changes the verdict;
- F2 and F3 have no world left.

**Decided (the coordinator, option a; within "as proposed", no user question):** keep the per-family cap of 10 and run **34
worlds** (136 items): F1 10, F2 6, F3 8, F4 10.

The 16 skipped worlds, all for the same reason: no `closed` drop changes the solver's verdict.
- F1: 56.
- F2: 12, 39, 107, 120, 112. F2 has no eligible world left.
- F3: 137, 83, 35, 47, 50, 40, 51. F3 has no eligible world left.
- F4: 32, 157, 33.

These are listed in the order the sampler met them.

**Kinds.** Each is a candidate by build_c4's rule (amendment 1 included). It must change the seed solver's verdict and keep its
subject set.
- drop:author
- drop:closed
- swap:author

Within a kind, the choice is `random.Random(f"c9:{world}:{kind}")`.

**Items.** 4 per world, all on the **L** prompt, with build_c4's forced block (the item's own sentence numbering):
- gold;
- drop:author;
- drop:closed;
- swap:author.

`meta.gold_forced` is the solver's verdict on the forced block. drop:author items also carry `authorless_has_lines`; in the dry
run, 27 have lines and 7 do not.

**Builder self-checks (assert):**
- the solver's verdict on each world's own facts equals its gold;
- every mutation changes the verdict and keeps the subject set;
- every mut block differs from the gold block in exactly the stated atom.

**After the freeze:**
- the builder runs twice, and the outputs must be byte-identical;
- the item file's sha goes into a follow-up note, PREREG_kit41_c9_ITEMS;
- **a blind item check by an independent agent** runs in an empty directory before any answer exists. The agent gets the system
  text, the user prompt, the forced block and the stated mutation for a seeded sample of 12 items: 3 worlds × 4 kinds,
  `random.Random(4111)`. It does not see the builder. It judges whether the block equals what the prompt states except for exactly
  the stated atom, and whether the kind is what it claims.
- A construction error found there means the items are rebuilt under a named amendment, before any answer.

**The family M** is not touched. No M item is built, read or answered.

## Answers

- The kit38 forced-prefix script `phil_answers_k38.py` (f329607b…), unchanged, with kit40's `run.json`.
- The five kit40 adapters: run35, run35s43, s44, s45, s46, with the kit40 adapter shas.
- 136 items per adapter, so 680 answers.
- Time, an estimate: C4's TASK estimated 12–18 s per item, so about 2–3.5 h.

**Queue position on the 3060:** C6 (running) → C7 → **C9** → C10. Before the TASK is pushed, the kit directory passes `kit41/check_kit_clean.py`: no `__pycache__`, no
bytecode, and SHA256SUMS complete and matching. The C9 TASK is written only after C7's TASK is out and with the
coordinator's OK.

## Scorer (score_c9.py)

- Per answer: follow, stay or other, by `score_c4.judge`, unchanged. A missing answer is "other" and is counted.
- **H9 (primary):** follow(drop:closed) > follow(drop:author), paired by world.
  - Per adapter: exact McNemar. "holds" means b > c with p < 0.05 and at least 10 discordant worlds. "reverse" is the opposite,
    with the same thresholds. Otherwise "no effect". "not decided" means fewer than 10 discordant worlds.
  - Over five adapters, C4's rule: "holds" if ≥ 4 hold; "seed-dependent" if 2–3; "does not hold" if ≤ 1 hold with ≥ 4 decided;
    otherwise "not decided".
- **Secondary:** follow(swap:author) > follow(drop:author), with the same rule. This is the out-of-sample check of C4's split.
- **Descriptive:**
  - follow / stay / other per kind;
  - gold-block follow;
  - drop:author by `authorless_has_lines`;
  - the author that the first Duty line names for the authorless statement (the measure of diag_authorless_steps).

**Gate (as approved, stated before any answer):**
- **G1**, the secondary test "does not hold": C4's split does not replicate. Stop.
- **G2**, the secondary test "holds" and H9 "holds": coverage (A) is supported. The next candidate is a training change:
  - stage-B rows with authorless statements;
  - a trace line for that case in the count step and the duty step.
  It needs its own prereg.
- **G3**, the secondary test "holds" and H9 "does not hold": absence in general (B). A placeholder format for every missing slot
  goes back to the user.
- **Every other combination** (any "not decided" or "seed-dependent"): no pre-stated gate. Report and stop.

**Smoke** (synthetic answers, `c9/smoke/make_c9_synthetic.py` 8e35cad1…; no model answer) on the dry-run items:
- `follower`: everything "not decided", no gate;
- `author_ignorer`: H9 and the secondary test hold ×5, gate G2;
- `swap_ignorer`: the secondary test is "reverse" ×5, so it does not hold, gate G1.

All three gave this. The smoke is rerun twice on the frozen items.

## Confound (required by the coordinator)

- **The count step.** It writes "counted" for every line whose instance is not the author (recovered count step, line 11 of
  `tool_result_kit8_60_86.txt`). kollektiv 1.2.0 counts a line only if the statement **has** an author
  (`philosophy_kollektiv.py:12`).
  - For an authorless statement with lines, the trained step is therefore **wrong**, not merely missing.
  - This is an untested hypothesis as a cause (RESEARCH_kit40_c4 post hoc note), but in C4's answers the model writes exactly
    that rule in 58 of 60 cases (descriptive, above).
- **The duty step.** It has no trained form for a missing author. In C4 the model filled the slot in all 80 answers, from the
  prompt in 47.
- **`closed`.** It enters only through `absent_pos`/`absent_neg` (`philosophy_kollektiv.py:17–18`), so only the value step uses
  it, and that step has a trained form for "closed no".
- **What H9 can and cannot say.**
  - "holds" fits coverage (A), but cannot separate "no trained form" from "a mis-trained form".
  - "does not hold" speaks against coverage.
  - The drop:author split by `authorless_has_lines` is reported to show the count step's share, descriptively only.

## Limits

- 34 worlds, one sample, L only, five adapters of one base model.
- **With 34 paired worlds per adapter, the rule "at least 10 discordant worlds" makes "not decided" more likely than it would be at
  40.** This is a named limit. The rule is not changed.
- drop:closed is only possible in worlds where `closed` changes the verdict. That selects worlds with one-sided lines and a closed
  view.
- The family and world balance differs from C4's.
- The "other" label mixes budget answers, third verdicts and malformed traces.

## Files

- `research/philosophy/kit41/c9/build_c9.py` eb6c8c72…
- `score_c9.py` e83d3dbc…
- `smoke/make_c9_synthetic.py` 8e35cad1…
- They reuse `kit40/c4/build_c4.py` (70391c94…) and `kit40/c4/score_c4.py` (17a19aa0…), unchanged.
