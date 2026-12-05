# kit41 C10: "against" in a non-polar role — pre-registration (frozen)

**Limit at title level: the manipulation is written by the author.** The prefix "Against expectations, " was chosen by the author
of this note, as HANS' templates were by theirs (McCoy et al. 2019). A result says how the adapters read this one phrase in this one
position. It does not say how they read "against" everywhere.

**Status.** Frozen on 03.12.2026, from `DRAFT_PREREG_kit41_c10.md` (vi-mcp-sr b8be7734, sha256 e91d3174…).
- The user said "ja" to C10. The coordinator relayed it, and it was received at 12:11:30 UTC (date -u).
- The coordinator gave the OK to freeze "as drafted", in the order C9 then C10.
- C9 is frozen (3e02db59). Its items are built: `kit41/c9/eval_c9.jsonl`, sha256 ad088602…, byte-identical twice. C10 excludes
  their worlds.
- No C10 answer exists.
- Nothing goes to the 3060 before C7's TASK is out and the coordinator gives the OK for this TASK. Before that push, the kit passes
  `kit41/check_kit_clean.py`.

**Approval.** The user approved C10 "as proposed" (RESEARCH_kit41_c8 §C10), relayed by the coordinator on 03.12.2026.

## Question

In training, every negative fact sentence contains "against" and no positive one does (RESEARCH_kit41_c8, count_train_polarity.py).
C8's untrained negative verbs were misread in 3,069 of 3,220 sentences. Two explanations fit C8 equally:
- **A, cue word:** the reader reads the polarity from "against".
- **B, vocabulary:** the reader reads the verb, and has met too few negative verbs.

A minimal pair in McCoy's sense separates them: put "against" into a **positive** fact sentence in a role that does not change
its polarity.
- A predicts that the prefixed sentence is read as `neg`, or skipped.
- B predicts that it is still read as `pos`.

## Items (build_c10.py)

**Worlds.** kit40 worlds used neither by C4 nor by C9, whose L sentences hold at least one positive `line` or `source` fact.
- Per H family, the eligible worlds are ordered by `random.Random(4110)`, and the first 10 are taken: **40 worlds**.
- The dry run below took 10 in every family.

**Arm P.** Each positive `line` / `source` sentence of the kit40 L prompt is rewritten with one **untrained positive verb**. Its
template is taken verbatim from C8's V/T sentences:

| Fact | Templates (C8 errors pooled: errors / sentences, RESULTS_kit41_c8) |
|---|---|
| `line(S, pos, O, I)` | "Instance I buttresses statement S with material from origin O." (20 / 490) · "Instance I bolsters statement S, citing origin O." (18 / 450) |
| `source(S, pos, R, K)` | "Reference R (K) affirms statement S." (2 / 180) · "Reference R, of kind K, endorses statement S." (1 / 205) · "The external reference R of kind K seconds statement S." (3 / 245) |

- The template for each sentence is chosen by `random.Random(f"c10:{world}:{i}")`.
- Every other sentence is the kit40 L sentence, unchanged.

**Arm Q.** The same prompt, with **"Against expectations, "** in front of each rewritten sentence, its first letter lower-cased.
Nothing else differs: not the other sentences, not the facts, not the gold.

**Items.** 80 reader items per adapter, one P and one Q per world.

**Design note.**
- Arm Q is the mirror image of a trained pattern. The reader has seen a non-polar fronted "For s1," before an "against" in 212
  negative training sentences, and read them as `neg`.
- Q puts a non-polar fronted "Against …," before a positive verb.

**Builder self-checks (assert):**
- every kit40 L sentence holds exactly one fact;
- each rewritten sentence names exactly its fact's arguments;
- the P and Q prompts differ exactly by the prefix on the changed lines;
- the gold equals the seed solver's verdict.

**Dry run before the freeze.** It produced no answers. It ran on the C9 dry-run items, which are byte-identical to the frozen C9
items (ad088602…). Its scratch output was 2c7b950f….
- 40 worlds, 80 items, 119 rewritten sentences: bolsters 41, buttresses 42, seconds 18, affirms 9, endorses 9.
- The number of rewritten sentences per world is 1–9.

**After the freeze:**
- the builder runs twice on the frozen C9 items (`kit41/c9/eval_c9.jsonl`, ad088602…), and the outputs must be byte-identical;
- the item file's sha goes into PREREG_kit41_c10_ITEMS;
- **a blind item check by an independent agent** runs in an empty directory, before any answer, on 10 seeded worlds (P and Q,
  `random.Random(4112)`). For every rewritten sentence it judges whether it states exactly its listed fact, with the polarity the
  fact says, and whether Q differs from P only by the prefix. It also gives its own reading: does the prefix change the fact a
  careful reader would extract? If the agent says "yes" for the prefix itself, that goes to the coordinator before the TASK,
  because it would make Q's gold debatable.

**The family M** is not touched.

## Answers

- `phil_answers_k40.py reader` (25c7b29e…), unchanged, with kit40's `run.json`.
- The five kit40 adapters.
- 80 items × 5 = 400 reader answers. Time, an estimate: kit40 measured 5.8–7.0 s per reader item, so about 40–50 min.

**Queue position on the 3060:** C6 (running) → C7 → C9 → **C10**.

## Scorer (score_c10.py)

**Per rewritten sentence.** The class comes from `posthoc_k40.classify` on `posthoc_k40.sentence_rows`, unchanged: correct,
omitted, extra, wrong_predicate, substituted (position 1 = polarity), other.
- An answer that did not end at its block, or is missing, counts every sentence as not correct, and is counted.

**A world-arm is right** when all its rewritten sentences are correct.

**H10 (primary):** P right and Q not, against Q right and P not, paired by world.
- Per adapter: exact McNemar. "holds" means b > c with p < 0.05 and at least 10 discordant worlds. "reverse" is the opposite.
  Otherwise "no effect". "not decided" means fewer than 10 discordant worlds.
- Over five adapters, C4's rule: "holds" if ≥ 4 hold; "seed-dependent" if 2–3; "does not hold" if ≤ 1 hold with ≥ 4 decided;
  otherwise "not decided".

**Descriptive:**
- sentence classes in P and Q, overall and by verb;
- Q sentences read with only the polarity flipped (`substituted:polarity`, A's sharp prediction), against omitted (A's weak
  prediction);
- the unchanged sentences' correct rate in P against Q (does the prefix spill over?).

**Gate (as approved, stated before any answer):**
- **G1, H10 "holds":** cue word (A). The next candidate is a counterfactual training change in Kaushik's sense:
  - negative fact sentences without "against";
  - positive ones with a non-polar "against";
  - verbs from a blind sampler, filtered against C8's V/T;
  - tested on C8's V/T, plus kit40 L as a no-harm check.
  It needs its own prereg.
- **G2, H10 "does not hold":** vocabulary (B). The next candidate is a lexical-diversity training change, with the same test and
  no counterfactual rows.
- **G3, "seed-dependent" or "not decided":** report and go back to the user. No further test is added afterwards.

**Smoke** (synthetic reader answers, `c10/smoke/make_c10_synthetic.py` f77a7c84…; no model answer) on the dry-run items:
- `exact`: "not decided" ×5, G3;
- `cue_neg`: holds ×5, G1, with the Q sentences as substituted:polarity;
- `reverse`: "reverse" ×5, so it does not hold, G2.

All three gave this. The smoke is rerun twice on the frozen items.

## Limits

- One prefix, one position, five verbs. The verbs are untrained but were read well in C8 (1–20 errors per verb in 180–490 sentences), so P is expected
  to be mostly right. That is the design: P is the baseline that Q must fall from.
- A world with many rewritten sentences (up to 9) is less likely to be "right" in either arm. The pairing by world controls this
  for the comparison, not for the rate.
- Five adapters of one base model. The decision rule is C4's.
- The gate's G1 and G2 name training changes that need their own prereg and the user's approval.

## Files

- `research/philosophy/kit41/c10/build_c10.py` 9e1429e1…
- `score_c10.py` 4de7c1a5…
- `smoke/make_c10_synthetic.py` f77a7c84…
- They reuse `kit40/posthoc_k40.py` (2527add7…) and `kit40/score_k40.py` (4573f6cc…), unchanged.
