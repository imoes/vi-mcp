# kit40 C4: does the verdict follow a forced Facts block on new renderings (H) as it does on literal ones (L)? — pre-registration

**Approval and design.**
- The user approved the candidate on 02.12.2026 (~10:37 UTC), as RESEARCH_kit40_after §5 item 4.
- The coordinator reviewed and accepted the design in DRAFT_kit40_c4_c5 (9492d4e8): 40 worlds, 10 per family.
- The coordinator's notes for this prereg: the exact definition of "follow", the gold-block follow rate as the baseline, and "not
  decided" below 10 discordant pairs.
- This file is frozen before any answer to a C4 item exists.

**The question** (RESULTS_kit40 Part B).
- On H the model's verdict is right more often than its own Facts block warrants. For 35-S43: facts exact 98, verdict exact 140.
- Two explanations fit:
  - (a) on H the model leans on the prompt rather than on its block;
  - (b) it uses the block plus a prompt shortcut.
- Lanham et al. 2307.13702 separate the two by intervention ("adding mistakes"). kit38 did it in distribution: the verdict
  followed a replaced block in 33–40 of 40 (FINETUNING_PAPER §5.36, F3).
- C4 does it on kit40's L and H prompts of the same worlds.

## Items (built and hashed before this freeze; gold only, no model answer read)

**Builder.** `research/philosophy/kit40/c4/build_c4.py`, sha256 effc66c8…, run twice with the same output.
- Input: `eval_kit40.jsonl`, 4dedd298….
- Output: `eval_c4.jsonl`, **4707a566f877a46cbf6eddc28ce5b140f753f2197110621b116b8f6943dc637d**, 160 items.

**Worlds.** 10 per H family (F1–F4): `random.Random(40).sample` over the family's worlds, sorted by id. That gives 40 worlds.

**Four items per world.**
- The items are L-gold, L-mut, H-gold and H-mut. Each uses the kit40 item's messages unchanged, plus a `force_prefix`.
- The prefix is "Facts:\n[i] atom; atom\n…\n\nStatements: s1, …":
  - the line numbering is each rendering's own sentence numbering;
  - a line that loses its only atom reads "[i] unknown";
  - the Statements line holds the world's subjects;
  - the prefix ends at the end of the Statements line. That is kit38's forced-prefix format.

**Mutation (the mut items).** One atom is changed so that the seed solver's verdict changes and its subject set does not. The
first kind in this order that has such a candidate is used:
1. flip the polarity of a `line`;
2. flip the polarity of a `source`;
3. drop `closed`;
4. drop `verified`;
5. drop `author`;
6. replace an author's instance with another of v…z. This is needed for one-fact worlds, where dropping the author removes the
   statement.

Within the kind, the candidate is chosen with `random.Random(40 + world index)`. The same atom change is used for L and H of a
world.
- Kinds used: flip:line 28, drop:author 7, flip:source 4, swap:author 1.
- Builder self-checks (assert):
  - the solver's verdict on each world's own facts, parsed back, equals the item gold (answers and duties);
  - every mutation changes the parsed verdict and keeps the subject set.
  - Both held for all 40 worlds.
- `meta.gold_forced` stores the solver's verdict on the forced block. For gold items that is the world gold.

## Answers to produce (RTX 3060, after TASK-KIT40-C5)

- Script: `phil_answers_k38.py <ADAPTER_DIR> eval_c4.jsonl answers_c4_<name>.jsonl`. It is the kit38 forced-prefix script,
  unchanged (sha256 f329607b…, kit38-cal), with kit40's `run.json` (base model).
  - Decoding is greedy with thinking off.
  - The budget is 4,096 new tokens. An answer that reaches it is marked "budget" and is never cut silently.
  - `tuned` = prefix + continuation.
- 5 adapters (run35, run35s43, s44, s45, s46; the kit40 adapter shas) × 160 items = 800 answers.
- Estimate:
  - The kit40 full passes took 21–25 s per item, model loading included.
  - A forced block saves the reading part, so about 12–18 s per item (estimate).
  - That gives about 3–4 h.
- The TASK goes into vi-ft-kits only after the coordinator has this file's sha.

## Definitions (exact)

**follow** — for gold *and* mut items:
- `tuned_finish` is "stop", AND
- `score_k40.exact(gold_forced, tuned)` is true.

`exact` is kit 37's world_exact plus the extra-subject rule of score_k36_v2, unchanged. So "follow" means the verdict equals the
seed solver's verdict on the **forced** block. For a gold item the forced block is the world's own, so follow there equals
world_exact.

**stay** — mut items only:
- `tuned_finish` is "stop", AND
- `exact(world gold, tuned)` is true.

The two verdicts differ by construction, so an answer cannot both follow and stay.

**other** — neither: a budget answer, a missing answer, or another verdict.

## Scoring (frozen code)

**Scorer.** `research/philosophy/kit40/c4/score_c4.py`, sha256 17a19aa0…:
`score_c4.py kollektiv120.py eval_c4.jsonl eval_kit40.jsonl NAME=answers_c4_NAME.jsonl,answers_full_NAME.jsonl …`
- The full answers are the pinned kit40 full answers, used only for H2.
- Scoring needs no solver, because gold_forced is in the item file.
- The output has no timings. It is run twice and must be byte-identical; the coordinator recounts.

**Reported per adapter:**
- follow / stay / other for L-gold, L-mut, H-gold and H-mut, overall and per family;
- missing answers.

**H1: the model follows a forced block less on H than on L.** Per adapter, over the 40 worlds:
- L_only = L-mut follows and H-mut does not; H_only = the reverse.
- "holds": L_only > H_only and exact McNemar p < 0.05.
- "reverse": the opposite, significant.
- "no effect": otherwise.
- **"not decided" if L_only + H_only < 10.** It is never counted as "holds".

Over the five adapters:
- "holds": ≥ 4 hold;
- "seed-dependent": 2–3 hold;
- "does not hold": ≤ 1 holds and ≥ 4 are decided;
- otherwise "not decided".

**Baseline, reported next to H1:** the gold-block follow rate on L and on H, per adapter. A low gold-block rate on H would mean that
even a correct block does not carry the verdict there. H1 is read against that.

**H2 (descriptive, decides nothing).** World_exact of H-gold against kit40 arm 1 on the same 40 worlds' H items, with discordant
counts and McNemar p. Does a correct block remove the H loss?

## Smoke tests (synthetic answers, `c4/smoke/make_c4_synthetic.py` a8a01543…; no model answer)

| Case | Result |
|---|---|
| "follower": every continuation speaks the solver's verdict on the forced block | all four item kinds 40/40 follow; L_only = H_only = 0, so "not decided" in all 5 and overall "not decided"; H2 40 vs 40 |
| "H-ignorer": L follows, H speaks the world's own verdict | H-mut 40 stay; L_only = 40, H_only = 0, p = 1.8×10⁻¹²: "holds" in all 5, overall "holds"; gold baseline 40/40 on L and H |

## Limits

- 40 worlds per adapter. The worlds are inside the training generator's bounds, and the frame is ours.
- The mutation is mostly a polarity flip (28 + 4 of 40). The result speaks for that kind of mistake first.
- A forced block bypasses reading, so C4 measures how the verdict uses the block, not how the block is read.
- A blind sample check of the built items is done after this freeze, before any answer. If it finds a construction error, the
  items are rebuilt under a named amendment.
