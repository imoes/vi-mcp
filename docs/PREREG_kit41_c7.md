# kit41 C7, multi-fact render rows — pre-registration (FROZEN)

**Status. Frozen on 02.12.2026** with the coordinator's OK. The candidate was fa5a63db (doc sha256 85233708…).
- The pinned file shas are in `PREREG_kit41_c7.sha256`.
- The builder ran on kit35 only, as dry runs and one local candidate build for the token audit. No M item and no model answer was
  read before this freeze.
- Nothing is trained yet. The C7 TASK goes to the 3060 only after C8 and C6, in the user's order.

**The coordinator's recount before the freeze: PASS.** It ran in the ct312 venv, a different environment from mine.
- The 8 file shas match.
- `build_c7 --dry 0` and the full build both give the summary cb97d509. The full build's logic.train is 270c40f4; `diff -rq` against
  the candidate kit shows no difference; 756 of 5,372 lines differ from kit35's.
- count_tokens gives the same table.
- The score_c7 smoke case "h2", rebuilt from make_c7_synthetic, gives the output sha 25948635, the same as mine.

**Names in the code.** The docstrings of build_c7.py and dedupe_c7.py still say "DRAFT_PREREG_kit41_c7", the name
this file had before the freeze. They are left unchanged so the recounted shas stay valid.

**Side effect found in the recount.** count_tokens.py imports training_runtime from the kit directory, so Python wrote
`__pycache__` into kit35 there.
- The coordinator removed it; kit35's logic.train is still 863f6970.
- From here on, every Python run inside or on a kit uses `-B` (or PYTHONDONTWRITEBYTECODE=1).
- The kit sent to the 3060 must contain no `__pycache__`. The C7 TASK checks this with `find KIT -name __pycache__`, which must
  print nothing.

**The user's decisions (02.12.2026):**
- C7 is its own arm, separate from C6 (Q2).
- The C8 sampler also wrote a blind multi-fact family M, as the out-of-design test (Q3).
- The order is C8 → C6 → C7.

**Seal.** M (`eval_c8_M.jsonl`, a68a04a9…) stays sealed until this prereg is frozen (PREREG_kit41_c8).
- I write C7's training constructions, so I do not read M's sentences, `FAMILY_M.md` or the M blind check before the freeze.
- The construction list is frozen in this file **before** anyone reads M.
- Nothing in this prereg and none of its code reads M.
- **Seal order.** The order is C8 → C6 → C7, so C7 trains last. **No M answer is generated or read by anyone before this prereg is
  frozen**: not by C6, not by C8 and not by any post-hoc analysis.
  - The coordinator checked on 02.12.2026 that the C6 draft, TASK-KIT41-C8 and build_c7.py do not use M.
  - The C6 TASK will state this rule too.

## Question

**The gap.** RESULTS_kit40_posthoc C2 measured how often the reader omits a fact, by facts per sentence (k): pooled, 0.010 at
k = 1, 0.133 at k = 2 and 0.318 at k = 3. C5 removed these omissions with a mechanical splitter, but only in-sample.

**The remedy and the question.** Do training rows in which 2–3 facts share one sentence, in constructions the model was never given,
make the reader keep all facts on a multi-fact family it has **never seen**? The family is M, written blind by an independent
sampler.

## Arms

**C7 (new).**
- kit35 with a seeded half of stage B's kollektiv judge rows re-rendered (§ Rows).
- Seeds 44, 45 and 46 on the RTX 3060.
- Same recipe, hyperparameters and runner as kit40's s44–s46 (`run_kit40.py train`, TASK-KIT40-TRAIN).

**Control.** The existing kit40 adapters s44, s45 and s46: same seeds, same GPU, the unchanged kit35. Nothing is retrained. C6 uses
the same control.

**No added training steps.** Rows are re-rendered in place, so stage B keeps its 5,372 rows. The facts, gold and verdict of every
row, and every byte after the Facts block, are unchanged. So unlike C6, C7 has no extra-steps confound.
- What changes: in the chosen rows, the one-fact sentences become fewer, longer sentences, and their Facts lines hold 2–3 atoms.
- Named effect: the one-fact rendering of those 756 rows is gone. The no-harm test on the literal family T is where any cost would
  show.

## Rows (`research/philosophy/kit41/c7/build_c7.py`, sha pinned at the freeze)

**Which rows.**
- `random.Random(4108).sample` of half of the 1,513 kollektiv judge rows in kit35 stage B: 756 rows.
- kit35 stage B is `logic.train.jsonl`, sha256 863f6970….
- Stage A and the 4,616 other stage-B rows stay byte-identical.

**Eligible sentences.** A situation line qualifies if its Facts line holds exactly **one** atom, its text ends with "." and it has
none of `; : ? " “ ” ( )`.
- Lines that read "unknown" (distractors, questions, quoted claims) stay as they are.
- So do the kit's 218 existing two-atom lines, which are ", and" pairs.

**Grouping.**
- The eligible sentences are shuffled with `random.Random(4108 + row index)`.
- They are cut into groups whose size is drawn uniformly from 2 and 3 while at least 4 remain. A remainder of 2 or 3 is one group,
  and a remainder of 1 stays alone.
- Groups ignore the statement, so one sentence may combine facts about different statements.

**Combining.** Each group becomes one sentence, at the position of its first member, by a construction drawn uniformly from K1–K5.
- The situation is renumbered.
- The Facts line lists the atoms in clause order, joined by "; " (the kit's own two-atom form).
- The answer is written by `recovered_1_2_0/trace120` (accepted 1,726/1,726) on v0.66.0's clingo_object with the cap lifted.

**Constructions (FROZEN LIST; frozen with this prereg, before anyone reads M).** Each joins whole clauses, with c1…c3 the original
sentences without their final full stop. A later clause gets a lower-case first letter, and so does every clause after "that".

| | 2 facts | 3 facts |
|---|---|---|
| K1 | `c1, while c2.` | `c1, while c2, whereas c3.` |
| K2 | `c1 — c2.` | `c1 — c2 — c3.` |
| K3 | `Two things hold: that c1 and that c2.` | `Three things hold: that c1, that c2 and that c3.` |
| K4 | `Besides the fact that c1, c2.` | `Besides the facts that c1 and that c2, c3.` |
| K5 | `Not only is it true that c1, it is also true that c2.` | `Not only is it true that c1, it is also true that c2, it is even true that c3.` |

- None of these is kit40 F2's form ("On statement sN: …; …"), F4's form ("There is …, and there is …") or the kit's ", and" pair.
- All five combine whole clauses. A construction that fuses facts into one clause (a relative clause, a shared subject, a
  participle) is **not** trained. If M fuses, it is the harder test.

**Builder self-checks (assert):**
- every chosen row is first reproduced by trace120;
- the new Facts block holds exactly the original atoms, as a multiset;
- everything after the Facts block is byte-identical to the original answer.

**Dry run on kit35, 02.12.2026.** The output has no kit and no timings.
- `build_c7.py` sha256 d43646e4…. Two dry runs and the candidate build give the same summary, sha256 **cb97d509…**, exit 0.
- An earlier dry-run output, d2380a86…, had the same counts but lacked the two per-row lines below. Those lines were added to
  report the dose.
- 756 of 756 chosen rows were re-rendered, and every assert passed.
- The combined sentences are 3,784 with 2 facts and 3,873 with 3 facts.
- Constructions: K1 1,578, K2 1,536, K3 1,499, K4 1,569, K5 1,475.

An earlier version of the grouping (3s first) gave 764 two-fact against 5,946 three-fact sentences. It was changed to the uniform
draw before any kit existed.

**Dose, made visible.** This is a large change per chosen row:

| Per re-rendered row (n = 756) | min | median | max |
|---|---|---|---|
| eligible one-fact sentences | 3 | 23 | 70 |
| combined sentences | 1 | 9 | 27 |

**Candidate kit.** Built locally, not sent anywhere: `split/logic.train.jsonl` sha256 270c40f4….
- Exactly 756 of 5,372 lines differ from kit35's 863f6970….
- `train.jsonl`, `test.jsonl`, `logic.test.jsonl`, `train.py`, `training_runtime.py` and `run.json` are byte-identical to kit35's.

**Token audit** (the kit's own `train.py --stage logic --tokenizer-only --fp32 --lora-rank 64` in the ct312 environment, offline
Qwen/Qwen3-0.6B tokenizer bbe1e356…): both kits report `rejected: {}` and `valid: true`, with 5,372 examples each and a longest
sequence of 5,806.

Stage-B tokens, counted with the kit's own `training_runtime.prepare`. Command:
`HF_HUB_OFFLINE=1 <ct312 venv>/bin/python -B -I c7/count_tokens.py KIT_DIR`. The `-B` keeps `__pycache__` out of the kit.

| Stage B | kit35 | C7 | difference |
|---|---|---|---|
| target tokens | 3,469,691 | 3,423,775 | −45,916 (−1.32 %) |
| prompt tokens | 3,515,727 | 3,508,815 | −6,912 (−0.20 %) |
| sequence tokens | 6,985,418 | 6,932,590 | −52,828 (−0.76 %) |

- The step count is the same.
- C7 trains on 1.3 % fewer target tokens. That is the only remaining dose difference, and it gives C7 slightly *less* training, not
  more.

## Test

| Set | Items | Role |
|---|---|---|
| M: `eval_c8_M.jsonl` a68a04a9… (sealed) | 320 | **H1**, never trained, blind |
| T: `eval_c8_T.jsonl` baf289d2… (literal) | 160 | **no-harm**, decides |
| kit40 F2 and F4 H items: `eval_kit40.jsonl` 4dedd298… | 80 | descriptive (F2/F4 are the families that showed the gap; not trained, but seen by me) |

**Answers.** `phil_answers_k40.py reader <adapter> <items> <out>`, the script unchanged (25c7b29e…), with kit40's `run.json`. Arm 2
needs the reader block only.
- C7 seeds: M, T and kit40 F2/F4.
- Control s44–s46:
  - M is answered in the same TASK as C7, after the freeze, so no M answer exists before it;
  - T comes from TASK-KIT41-C8;
  - F2/F4 come from the kit40 reader answers pinned in PREREG_kit40_posthoc.

**Time (estimate):**
- Training is as kit40, 7.5–7.6 h per seed, about 23 h for 3 seeds. Stage B keeps its row count and has 0.76 % fewer sequence
  tokens (token audit above).
- Answers at about 6.5 s per reader item: M 6 × 320, T 3 × 160, F2/F4 3 × 80, together about 4.8 h.

## Decision rules (frozen)

**H1, primary: C7 reads M better than its control.**
- Measure: arm 2 (`score_k40.arm2`, unchanged): the reader block's atoms solved by the seed solver; a budget answer is wrong.
- Per seed: exact McNemar over the 320 M items, paired by item, on (C7 right, control wrong) vs (control right, C7 wrong).
  - "holds": C7-only > control-only, p < 0.05 and ≥ 10 discordant pairs;
  - "reverse": the opposite, significant;
  - "no effect": otherwise;
  - "not decided": fewer than 10 discordant pairs.
- Over 3 seeds:
  - "holds": ≥ 2 hold and none reverses;
  - "seed-dependent": exactly 1 holds and none reverses;
  - "does not hold": 0 hold with ≥ 2 decided, or any reverses;
  - otherwise "not decided".

**H2, secondary, with direction: C7 omits fewer facts on M than its control.** This is the direct measure of the question ("keep
all facts").
- Omissions of an item = per original sentence, the gold atoms of that sentence not on its line (a multiset difference; C5's
  definition), summed over the sentences.
- A missing answer omits every gold atom. A budget answer is scored from the block it has.
- Per seed: d_i = control omissions − C7 omissions per M item.
- Test: the **exact two-sided sign-flip test on Σ d_i**, clustered by item. The signs of the nonzero d_i are flipped, and the exact
  distribution is enumerated over sums.
  - "holds": Σ d > 0, p < 0.05 and ≥ 10 nonzero items;
  - "reverse": Σ d < 0, p < 0.05 and ≥ 10 nonzero items;
  - "no effect": otherwise;
  - "not decided": fewer than 10 nonzero items.
- Over seeds: the same rule as H1.
- **Why this test and not McNemar on "any omission":** M items have about 3.9 sentences and 2–3 facts each (1,237 sentences over 320
  worlds). An item-level "any omission" would throw away how many facts are lost. Per-sentence McNemar would treat sentences of one
  item as independent. The sign-flip on per-item counts keeps the magnitude and clusters by item.
- **H2 decides nothing beyond the reading table:** it qualifies a row of the table, it never overrides H1 or no-harm.

**No-harm (decides): T literal.**
- Arm 2 on the 160 T items, per seed, exact McNemar, Holm over the 3 seeds.
- "Harm" = C7 significantly worse in any seed.

**Pre-stated readings:**

| H1 | No-harm (T) | Reading |
|---|---|---|
| holds | holds | multi-fact rows transfer to a never-seen multi-fact family, at no measured cost on literal reading |
| holds | harm | the transfer costs literal reading: a valid outcome, **not a success** |
| not holds | any | the rows did not transfer to M at this dose |

H2 qualifies each row:
- "**and** C7 keeps more facts" if H2 holds;
- "**but** without measurably fewer omissions" if H2 does not hold;
- "**while** C7 omits more" if H2 reverses.

A row with H1 holding but H2 reversing is reported as a verdict gain that is **not** carried by reading. It is not counted as the
remedy working.

**Descriptive (decides nothing):**
- On M:
  - strict facts_exact, facts_exact_dedup and dup_atoms (§ below);
  - omissions by facts per sentence (1, 2, 3).
- kit40 F2 and F4 H: arm 2, C7 vs control.
- M by overlap (§ After the freeze).

## After the freeze, before scoring: does M use a trained construction?

- **The coordinator runs the check, not the author.** I wrote K1–K5, so the checker must not report to me first.
- After the freeze, the coordinator spawns a checker agent in an empty directory. It gets `FAMILY_M.md` and the frozen K1–K5 table
  above, and nothing else.
- It classifies M's pattern as: **same as K_i** / **shares only a connective with K_i** / **different**.
- The coordinator sends me only the class and posts the sha256 of the checker's raw output.
- This is stated now:
  - if "same as K_i", H1 and H2 are reported as tests on a **trained** construction, not a held-out one, and the title says so;
  - otherwise, as held out.
- The class is reported before any C7 score is read.

## Scoring code

**The scorer.** `research/philosophy/kit41/c7/score_c7.py` (sha pinned at the freeze) uses `score_k40.arm2` unchanged and
`dedupe_c7.dedup`.
- Command, from the vi-mcp-sr root with /usr/bin/python3.12 and clingo 5.8.3:
  `score_c7.py kollektiv120.py eval_c8_M.jsonl eval_c8_T.jsonl eval_kit40.jsonl SEED=C7_M,CTRL_M,C7_T,CTRL_T,C7_K40,CTRL_K40 …` for
  s44, s45 and s46.
- Refusals:
  - exit 2 if clingo cannot be imported;
  - exit 3 if every item of one arm of one set of one seed is a solver error;
  - exit 4 if a gold holds an atom twice.
- The output has no timings. It is run twice and must be byte-identical, and the coordinator recounts.

**Smoke tests.** Synthetic answers from gold (`c7/smoke/make_c7_synthetic.py`: perfect, drop1, empty), with no model answers and
**no M items**. V (`eval_c8_V.jsonl` 2790620e…) stands in for M. Each expected result was stated before the run, and each case ran
twice, byte-identical:

| Case | Expected | Got | Output sha256 |
|---|---|---|---|
| perfect, 3 seeds | H1 and H2 not decided (0 discordant / 0 nonzero), no-harm holds, M omitted 0 | as expected | 5b99b395… |
| h2: control M drops one fact per item | H2 holds 3/3 (Σ d = 160, 160 nonzero, p = 2/2¹⁶⁰ = 1.37e-48); no-harm holds; H1 recorded | as expected; H1 holds (95/0 discordant) | 25948635… |
| reverse: C7 M drops one fact per item | H2 and H1 "does not hold" (reverse) | as expected | f710bcd5… |
| harm: C7 T with an empty block | no-harm = harm | as expected (T 0 vs 160, Holm p 4.1e-48) | b621e8b3… |
| multi-fact: kit40 H stands in for M, 1 seed | omissions counted at k = 1/2/3 (115/37/8 = 160); one seed holds → "seed-dependent" | as expected | a6a41100… |
| without clingo | exit 2 | exit 2, "refused: clingo cannot be imported" | — |

- Exit 3 (all solver errors) and exit 4 (a gold duplicate, which G2 case g already tests in dedupe_c7) are not separately smoked.
- **The M items are scored only after the freeze.**

## Limits

- **Three seeds.** Seed variance is large (RESULTS_kit40: literal 119–159).
- **Wording.** M's sentences use the independent sampler's own wording for every fact, not kit35's. H1 therefore tests the
  construction and the wording together. Both arms face the same wording, so the comparison stays paired, and T (literal, the same
  sampler) measures the wording alone.
- **The construction list was written after F2 and F4 were seen.** "Held out" holds for M only, and only if the overlap check says
  so.
- **My exposure to M:** 3 lines of `gen_kit41.py` (lines 271–274; sentence sizes 3 and 2) and M's counts (PREREG_kit41_c8_ITEMS:
  1,237 sentences; 2 with 1 fact, 541 with 2, 694 with 3). No wording and no construction.
- **Hardware** is the same as the control's (the 3060). Training date and order differ.

## Reading measures: ranks (agreed with the coordinator, 02.12.2026)

**The primary C7 decision stays arm 2 (the verdict) with its no-harm rule. Strict facts_exact stays the registered faithfulness
measure. facts_exact_dedup and dup_atoms are reported next to it and decide nothing.**

## facts_exact_dedup and dup_atoms (secondary, descriptive)

**Why.** In C5 (RESULTS_kit40_c5, a01e2cb6) the splitter cut one-fact ", and" sentences into two pieces. The model then wrote the
same atom again on the second piece line. Strict facts_exact failed on those items, while the verdict did not, because the solver
reads a set. The literature does two things:
- It counts a repeated fact as a visible error class: Aharoni & Goldberg 2018, arXiv 1805.01035, §1 and §5 Table 7; WikiSplit, arXiv
  1808.09468, §3.1 Table 6.
- Scoring code removes exact duplicates within one sentence only: FActScore, github shmsw25/FActScore f28272de,
  `factscore/atomic_facts.py:279`.

Both are taken over here: a duplicate is removed for the secondary measure **and** counted.

**Code.** `research/philosophy/kit41/c7/dedupe_c7.py`, `dedup(item, text)` → (facts_exact, facts_exact_dedup, dup_atoms). One rule
scores split and unsplit answers alike:
1. **Pool per sentence.** The atoms of every numbered Facts line whose number belongs to an **original** sentence are pooled per
   original sentence.
   - A split item pools the lines of that sentence's pieces (`meta.pieces[].orig`).
   - An unsplit item pools the sentence's own line.
2. **Remove copies within a pool.** In one pool, every copy of an atom beyond the first is removed and counted in `dup_atoms`.
   - So an unsplit answer that writes the same atom twice on its one line is deduplicated too (case e2 below).
3. **Never across sentences.** A copy under a **different** original sentence is never removed.
   - Atoms on lines that belong to no sentence, and atoms outside numbered lines, stay as they are.
4. **Compare.** facts_exact_dedup = (the strict multiset of the Facts block minus the removed copies) == the gold multiset.
5. **Strict stays.** Strict facts_exact (`score_k37.atoms_of == gold_atoms`) is reported unchanged.

**Precondition, enforced.** The gold has no atom twice, neither inside one sentence nor across sentences.
- An item that breaks this is refused (`GoldDuplicate`), because the rule could never reach its gold.
- This holds for all 320 kit40 worlds: 0 within a sentence and 0 across sentences, counted 02.12.2026.
- For M it is enforced by the refusal and not checked in advance, because M is sealed.

## Gate (decides only whether the measure enters the frozen C7 prereg)

**G1. Frozen before M is read.** The sha of `dedupe_c7.py` is pinned at the freeze.

**G2. Synthetic smoke tests.** `c7/smoke_dedupe_c7.py`: answers written from gold, no model answer read.
- Inputs: eval_kit40 H items and eval_c5.
- Each case's expected result was stated before the run.
- Two runs were byte-identical (output sha256 4474b40e…), exit 0. **PASS.**

| Case | Applied to | Expected (strict, dedup, dup) | Other result |
|---|---|---|---|
| a: perfect answer, split and unsplit | 266 | True, True, 0 | 0 |
| b: gold atom copied to a 2nd piece of the SAME sentence | 106 | False, True, 1 | 0 |
| c: gold atom copied to a DIFFERENT sentence | 260 | False, False, 0 | 0 |
| d: copy inside a sentence + another atom dropped | 150 | False, False, 1 | 0 |
| e1: unsplit, no duplicate | 160 | True, True, 0 | 0 |
| e2: unsplit, same atom twice on its one line | 160 | False, True, 1 | 0 |
| g: gold with an atom twice | 1 | refused | refused |

**G3. Code check on the stored C5 answers.** `c7/replay_c5_dedupe.py`. This is a check of the code, not a result.
- **Stated before the run, from diag_dup (f790c17e):** dedup-exact run35 31, run35s43 20, s44 24, s45 31, s46 31, together 137.
  The other 18 stay non-exact.
- **Run:** two byte-identical runs, output sha256 6a23669b…, exit 0. Dedup-exact run35 31, run35s43 **19**, s44 **23**, s45 31,
  s46 31, together **135 of 155**. Strict exact: 0 of 155. dup_atoms: 48, 35, 39, 43, 47.
- **G3 as stated does not match.** I examined both differences (`kit40c5:H:53` run35s43, `kit40c5:H:40` s44):
  - In each, the extra atom is a copy under a **different** original sentence.
  - H:53 has `author(s2, z)` on line 12 (sentence 10) and on line 14 (sentence 12).
  - H:40 has `source(s1, neg, doc_a, web)` on line 5 (sentence 5) and on line 9 (sentence 9).
  - Rule 3 never removes such a copy, and case c of G2 tests exactly that.
- **Cause.** The stated tally came from diag_dup's "dup-only", which ignores where a copy stands. So the statement was looser than
  the rule; the code is not wrong.
**G3 AMENDMENT 1, approved by the coordinator on 02.12.2026.**
- **Originally stated:** 137 dedup-exact (31/20/24/31/31) and 18 non-exact.
- **Why that was wrong:** the 137 came from diag_dup's "dup-only", which counts an item as dup-only when no gold atom is missing and
  every extra atom copies a gold atom, wherever the copy stands. The rule above removes copies only within one original sentence.
  So the stated value was looser than the rule.
- **Replayed:** 135 dedup-exact (run35 31, run35s43 19, s44 23, s45 31, s46 31) and 20 non-exact (the 18 "other" items plus
  H:53 in run35s43 and H:40 in s44).
- **Coordinator's independent count:** the coordinator's own implementation, using neither dedupe_c7 nor the diag code, pools the atoms per
  `meta.pieces[].orig`, takes a set per pool and compares with `S.gold_atoms`. It gives the same result:
  - dedup-exact 31/19/23/31/31 = 135 of 155; strict exact 0;
  - dup_atoms 48/35/39/43/47 = 212;
  - exactly H:53 and H:40 as the items that are set-equal but have a cross-sentence copy.
- The coordinator also reran G2 in the ct312 environment and got the same output sha, 4474b40e, PASS.
- **G3 now reads:** 135 dedup-exact and 20 non-exact. **G3 PASSES.**
- The gate was changed after its run on C5 data. No M item and no C7 answer was read or touched.

**If a gate fails:** C7 reports strict facts_exact only, and the reason is named in the prereg.

## Not in C7's scoring

- **A semantic split gate** (split only where each piece yields its own atom; Narayan et al. 2017 §3.2 partition; BiSECT, arXiv
  2109.05006, §3.3 shows that a syntactic rule is not enough).
- If wanted, it becomes its own arm with its own prereg.
