# Z4 closing measurement — result: Z4 not met

**Z4 is not met.** The frozen run of reader chain v1.0 falls in decision row 3 of the prereg: at least one verdict bar is missed.
The criterion it was measured against is the one changed on 2026-12-31, after the earlier results were known (prereg § 0 (c)).

- **Verdict bars missed:** three of four.
  - judge_paraphrase scored 3/40 against a bar of 28.
  - formalize_heldout scored 3/20 against a bar of 16.
  - invented certainty had 4 cases of 61 eligible items; at most 3 were allowed.
- **Verdict bar met:** judge_same, 40/40 against a bar of 32.
- **Free-prose bar missed:** 356 of 600 P′ items were world exact. At n = 600 the bar is 580.
- **H-I5b met:** the reader plus solver beats the string parser plus solver on P′.
- **Pressure:** met by construction, not measured (prereg § 5).

**Prereg:** `docs/PREREG_Z4_CLOSE.md`, frozen 2026-12-31, sha256 c0827aa4….
- Amendment 1 (a2cda536…) pinned the 2WikiMultiHopQA dev file that P′'s titles come from and chose the P′ draw.
- Amendment 2 (87669077…) had P′ written again, because the round-1 writers had generated their sentences by script.

**Scored:** 2027-01-01.
- `research/z4close/z4_score.py` (cb14e54d…) ran exactly once, 12:01:39Z–12:01:48Z UTC (`date -u`), exit 0.
- The output is `results/SCORE_Z4.json`, sha256 7ec354e5….
- The raw-output hashes were committed before scoring (`results/RUN_Z4.json`, commit 476b9feb).
- The coordinator recounted everything with its own parser and comparison. The two shared only the package and `PT.verdict`
  (clingo). Every count agrees: raw hashes 7/7, R3, the three verdict sets, invented certainty, P′, old P, and the sentence errors
  by kind for both P sets.

Times are UTC from `date -u`.

## 1. The bars

| Measure (prereg § 4) | n | Result | Bar | Met |
|---|---|---|---|---|
| R3 repeat gate: stage-3 4B calls again, byte-identical | 40 | 40 | 40 | yes |
| judge_same world exact | 40 | 40 | ≥ 32 | yes |
| judge_paraphrase world exact | 40 | 3 | ≥ 28 | **no** |
| formalize_heldout facts exact | 20 | 3 | ≥ 16 | **no** |
| invented certainty: cases among eligible items | 61 | 4 | ≤ 3 | **no** |
| P′ world exact (reader plus solver) | 600 | 356 (0.593) | ≥ 580 (one-sided 95 % Clopper–Pearson lower bound ≥ 0.95) | **no** |
| H-I5b: reader plus solver against parser plus solver on P′, exact one-sided sign test | 600 | 356 against 0; p = 6.8 × 10⁻¹⁰⁸ | p < 0.05 | yes |

Other intervals for P′:
- one-sided 95 % Clopper–Pearson lower bound 0.5592;
- two-sided Clopper–Pearson [0.5528, 0.6329];
- Wilson [0.5536, 0.6319];
- Jeffreys [0.5537, 0.6321].

Reported beside it (§ 4.2) on P′:
- string parser 0/600;
- majority verdict 59/600;
- naive_count 47/600.

## 2. The prediction was wrong for two of the three verdict sets

The prereg (§ 10) predicted that all three verdict bars would be met, each with P ≥ 0.95.
- The prediction used G1's rates: 236/240 right verdicts and 226/240 fact exact.
- It held for judge_same (40/40).
- It failed for judge_paraphrase (3/40) and formalize_heldout (3/20).

**Cause (post hoc, from the coordinator's recount):** both sets fail on one fact type.
- All 182 wrong sentences of the two sets are `line` sentences: 126 in judge_paraphrase and 56 in formalize_heldout. They are 182 of
  the 247 `line` sentences in these two sets. Every other fact type has 0 errors there.
- kollektiv 1.2.0 has exactly one held-out phrasing for `line`: "Speaking {for|against} claim S: member I, source O."
- On such a sentence the reader does one of two things:
  - it gives `author` plus `source` instead of `line` (116 sentences);
  - it keeps the right `line` atom and adds a `source`, in part also an `author` (66 sentences).
- So these two sets test exactly one held-out phrasing per fact type. kollektiv 1.2.0's `render_test` has exactly one phrasing for
  each of its eight fact types; `render` has two or three (`kollektiv120.py`, the `RENDER` and `RENDER_TEST` tables). The sets are
  not 40 or 20 independent wordings.
- The § 10 check did not see this: the prediction took G1's rate, and nobody counted how many held-out phrasings exist.
- This explains the result but does not change it. The bars and the sets were frozen with this property.

Source: the coordinator's recount script `recount.py`, run 2027-01-01 and finished before 12:03:55Z. It counted from the raw outputs
and the package's phrase table, without reading item text. The scorer agrees in the fact-type counts (`verdict_sets.fact_type_errors`):
extra author 121, extra source 187, missing line 116.

## 3. Free prose: P′ and old P

P′ is "freely worded numbered sentences" (A1): free wording, but numbered, one sentence per slot, each written to carry one gold line.
Running text without sentence numbers was not tested.

| | P′ (written again, amendment 2) | old P (I5, reported only, § 7) |
|---|---|---|
| World exact | 356/600 | 390/600 |
| One-sided 95 % lower bound | 0.5592 | 0.6166 |
| Hold classes: exact / false hold / missed hold / mixed | 356 / 207 / 18 / 19 | 390 / 163 / 24 / 23 |
| Items with a false hold (two-sided 95 %) | 226 [0.3378, 0.4168] | 186 [0.2732, 0.3487] |
| Items with a missed hold (two-sided 95 %) | 37 [0.0438, 0.0840] | 47 [0.0581, 0.1028] |
| By mapping: chain / redundant | 303/537, 53/63 | 337/536, 53/64 |
| By unverified sources 0 / 1 / 2 / 3 | 33/47, 50/87, 186/290, 87/176 | 35/49, 52/86, 168/247, 135/218 |
| Sentence lines: ok / title read as a fact / wrong fact | 3,607 / 1,858 / 114 | 3,594 / 1,898 / 168 |
| Sentence errors by kind (not ok / n) | author 72/600, closed 0/600, source 30/1,858, verified 12/663, title 1,858/1,858 | author 40/600, closed 0/600, source 81/1,898, verified 47/664, title 1,898/1,898 |

The 0.6B reader scored 45/600 on old P (I5; prereg § 7).

**The two sets are not alike in how they were written.**
- **Old P is mostly template wording.** In I5, six of the eight writers produced their sentences with script markers in their tool
  calls (amendment 2 § 5). This is a hypothesis, strongly supported; I5's out files are gone.
- **P′ was typed.** All eight round-2 writers passed the amendment-2 acceptance test: distinct forms 0.466–0.604 of sentences, typed
  characters 1.035–1.097 of the output.
- **The wording of P′ and old P is not independent.** 2,936 of P′'s 5,579 sentences share a normalised form with old P.

**Title sentences (post hoc, from the coordinator's recount and the scorer).** The reader emits atoms on every title sentence: 1,858 of
1,858 in P′ and 1,898 of 1,898 in old P.
- The scorer classes them correctly. On perfect replies it gives 0 title errors (checked before the run).
- In P′, 1,017 title sentences add only atoms that are also in the item's gold facts, which does not change the solver's verdict.
  841 add at least one new atom, mostly `source` or `foreign` plus `source`.
- The scorer's fact-type counts on P′ agree in direction: extra source 2,458, extra foreign 200.
- A diagnosis that uses gold knowledge: dropping the title sentences by their gold label gives 521/600 on P′ and 511/600 on old P.
  So the titles are the largest single cause, and P′ stays below 580 without them.
- The other errors are mainly author read as author plus source (43) and author read as line (16).

## 4. The run

- **Slot:** RTX 3070, booked by the coordinator.
  - `research/z4close/z4_slot.sh` (a1fb22b9…) started at 08:00:04Z.
  - The server was up at 08:00:16Z.
  - `z4_run.py` (e1351550…) exited 0 at 10:32:41Z.
  - The container was stopped and removed after its log was saved; GPU memory afterwards was 1 MiB.
  - Nothing of the run is left on the GPU host (checked 12:05:16Z).
- **Checks before the first call:**
  - local pins of the run program, the scorer and the call file (f5f6d8d6…, 12,386 calls);
  - on the GPU host: 0 compute processes, no container of the name, image id aeea46f3…, GGUF sha256 8c2f07f2….
- **Attempts:** one per block. No block was restarted, so no attempt had answers differing from another.

  | Block | Calls | Complete | Wall time |
  |---|---|---|---|
  | R3 | 40 | 08:00:47Z | |
  | pilot (scored by nobody) | 14 | 08:01:08Z | |
  | Z4.V (verdict sets) | 1,093 | 08:14:59Z | 820 s |
  | Z4.Pn (P′) | 5,579 | 09:23:44Z | 4,072 s |
  | Z4.Po (old P) | 5,660 | 10:32:41Z | 4,084 s |

- **Server log:** 103,545 lines, sha256 4e52929f…, 0 lines matching error, oom or fail.
  - Its 13 startup lines, with timestamps removed, are identical to G1's server log: model file, 2 slots, 6,144 tokens of context per
    slot (2 × 6,144 = 12,288 = `-c`), kv_unified false, 8 threads, UI disabled.
  - Neither log prints GPU layers, build, chat template or KV-cache type. Model id, build and slot count were read back by the runner at
    every block boundary.
  - Both logs show the host prompt cache evicting entries. No other kind of line appears in either.
- **Cost:** 2.5 h on the RTX 3070 (estimate 2.5–3 h, § 11); scoring took 9 s.

## 5. Limits

- **Claude writes and checks P′ (A4).** Claude agents wrote and back-checked P′, so P′ favours sentences that a Claude reader reads
  exactly. The reader is Qwen, but the filter is Claude's.
- **Low judge bars (A4).** The bars of 15.11. (80 % and 70 %) were set for a 0.6B model that derived in its weights. For a reader plus
  solver they are easy bars. judge_same met its bar; the two missed sets missed it by far.
- **Held-out phrasings.** The paraphrase and formalize sets carry exactly one held-out phrasing per fact type (§ 2).
- **The back-check does not discriminate wording.** A checker writes only the id and the facts, so when every reading is right, its file
  is fixed by the skeleton. It passed 720/720 in I5 and in both Z4 rounds.
- **Uneven variety in P′.**
  - Title sentences: 1,858 sentences in 123 forms; the top 10 forms cover 83 %.
  - closed: 501 forms in 600; source: 855 in 1,858; verified: 338 in 663; author: 219 in 600.
- **Old P is mostly template wording, and P′ shares forms with it** (§ 3).
- **Public title source of P′ (correction of amendment 1).** Amendment 1 says the reader and the agents have seen none of the
  2WikiMultiHopQA dev questions. That goes further than the evidence, because the file is public. Correct is: the questions were not
  used in this project's training or in the development of the chain; whether the base models saw them in pretraining is unknown.
- **One reader run:** Q8_0, temperature 0, 40 / 40 / 20 items in the verdict sets, one model family per role.
- **No second attempt.** No repeat draw, no changed prompt, no rewriting (prereg § 6).

## 6. What follows, and what does not

- The chain as frozen does not close Z4. Row 3 allows no free-text path and no second attempt on these sets.
- A reader with another prompt, for example one that shows title sentences and the held-out `line` phrasing, would be a new question.
  It would need new data and a new prereg, and the user decides whether it is asked.
- **Research step (primary sources, abstracts read 2027-01-01):**
  - Min et al. 2202.12837, "Rethinking the Role of Demonstrations". In-context demonstrations work through "(1) the label space, (2)
    the distribution of the input text, and (3) the overall format of the sequence". Ground-truth labels in them are "in fact not
    required".
    - **Hypothesis:** the reader's five examples may not show the input distribution of title sentences, or of the held-out `line`
      phrasing. This was not checked here.
  - Gardner et al. 2004.02709, "Evaluating Models' Local Decision Boundaries via Contrast Sets". "When a dataset has systematic gaps
    (e.g., annotation artifacts), these evaluations are misleading."
    - Reading: a set with one held-out phrasing per fact type measures those phrasings, not paraphrase in general.
    - A future set would need several independent phrasings per fact type, counted before the freeze.

## 7. Files

- Slot record and raw hashes: `research/z4close/results/RUN_Z4.json`.
- Score: `research/z4close/results/SCORE_Z4.json` (7ec354e5…).
- Build and acceptance records: `research/z4close/results/` (ACCEPT_*, BUILD_*, CHECK_*, OVERLAP_*, VALIDATION).
- Raw outputs, server log, call file and keys stay in the study's data directory, outside the repository.
