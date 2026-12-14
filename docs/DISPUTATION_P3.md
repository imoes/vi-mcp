# Disputation P3 — answer to the external review of DIVISION_OF_LABOUR_PAPER.md

*Written 29.11.2026, between 11:54Z and the commit time (date -u). Branch clingo-think. Author: the CT strand (goal Z12).
Appendix A is the strand-72 answer for §2.10 (T1, L1), included verbatim.*

The review is GUTACHTEN.md, sha256 227f2dde2d09ef305afd6120ae4a30188852bc848d401a7baf77713a53426cf6. Its grade is **non sufficit**.
It read two versions of the paper:

- "main": vi-mcp-sr branch symbolic-regression at 0a52923c (2026-11-28T09:37:14Z), file sha256 cdafcdfd…;
- "branch": clingo-think at 3daae725 (2026-11-29T11:31:05Z), file sha256 e973f5e2….

Verdicts:

- **ACCEPT + fixed**: corrected in this commit.
- **ACCEPT, open**: we agree, but the fix needs a new run, a decision by the user or coordinator, or the owner of that section.
- **DEFEND**: the evidence is given (prereg file:line or sha, data path, script).
- **CANNOT VERIFY**: this author cannot check it from here. The owner is named.

The statistics marked "re-analysis" come from research/clingo_think/reanalyse_p3.py. It is exploratory, not pre-registered, and
makes no new run. Its output is research/clingo_think/results_p3/reanalyse_p3.json, and its inputs are hash-checked (§6).

## 1 Which version is canonical, and how the two are merged

**Canonical: symbolic-regression.** clingo-think forked from it at 8f63b34a. That fork's copy of the paper never received the 20
later paper commits of symbolic-regression, which include the CT §2.11 and §2.11.1. The reviewer's "branch" version is that stale
fork, plus a §2.8 that collides in number with main's §2.8. This is the divergence the review cannot resolve. It is our error.

What this commit does:

- docs/DIVISION_OF_LABOUR_PAPER.md on clingo-think is now 0a52923c's file (sha cdafcdfd…), plus the corrections below.
- The branch's former §2.8 ("Prose rules in a 4.8 M GPT") is now **§2.11.2**, next to the other CT sections. The branch numbering
  is gone.
- The diff against the canonical version touches only:
  - the header (evidence labels, scope note);
  - one clause of §0;
  - §0 item 5;
  - §2.11, §2.11.1 and the new §2.11.2;
  - the CT sentences of §3 and §4;
  - five reference entries.

**Correction (29.11.2026, after a dry run).** The merge plan first written here was wrong.
- `git merge-tree --write-tree symbolic-regression clingo-think` gives 11 conflict hunks in the paper. The merge base 8f63b34a
  predates §2.11, so both sides add the CT sections, and our side has edits inside them.
- The merge would also change 4,441 files against symbolic-regression. 4,231 of them are other strands' research/symbolic_regression/binder_g
  files from clingo-think's ancestry.
- The branch merge is therefore not done. The integration proposed instead: one commit on symbolic-regression that takes only this
  paper file (byte-identical) and this disputation. It waits for the coordinator's decision.

The first plan, kept as written (superseded):

- Merge clingo-think into symbolic-regression. The paper merges without conflict as long as symbolic-regression has not changed
  the file since 0a52923c, because every hunk outside the CT parts is identical on both sides.
- If symbolic-regression changed the file in the meantime, the merge takes their version and re-applies this commit's paper
  hunks. Every hunk is listed in §2–§5 below.
- After the merge, only symbolic-regression carries the paper. clingo-think stops editing it and sends paper changes as patches.

## 2 Must-fix items

**M1. Bounded conclusions; no causal necessity of pretraining.**

- CT parts: **ACCEPT + fixed.**
  - §0 item 5 and §2.11.1 "Part A against part B" now say that the two set-ups differ in pretraining, size (about 124×),
    architecture, tokenizer, optimiser and exposure at once. Part A's D and GR fail the learning guard. The contrast reads only as
    "under these two set-ups, only the pretrained one wrote the notation".
  - The pre-registered reading rule (PREREG_CT_S1B.md, sha 74b6c175…) is now called an interpretation, not an identification.
  - §3's CT sentence is bounded to the tested set-ups.
- Paper-wide (§0 opening, §3 "train the model only for translation"): **ACCEPT, open.** The thesis-level claim is the user's and
  coordinator's to reformulate. Proposed wording for §3:

  > "For the tasks, models (Qwen3-0.6B + LoRA, 4.84 M from-scratch GPT), distributions and budgets tested here, translation was the
  > job these models learned from verified examples; derivation and induction were done better by solver and binder. Whether larger
  > models or longer training change this is untested."

**M2. Contribution to training-data production and relevance selection.**

- **ACCEPT + fixed (scope)**, **ACCEPT, open (experiment)**.
  - The header now carries a scope note: no experiment here evaluates selection by the memory server or its learned weights
    against random choice, correctness filtering, DoReMi, LESS or DSIR under a fixed budget. The chapter is prerequisite evidence.
  - The selection experiment the review describes is not run. It needs a pre-registration and a user decision.
  - The data-selection references are named in the paper as "named by the review, not read".

**M3. Complete algorithm descriptions (binder ranking, grammar, covering, ties, verification); a consistent question-to-goal component.**

- Question-to-goal: **ACCEPT + fixed.** §0 now says what §1 says: the goal comes from templates induced from training questions,
  without a model (§1, "Goal" line, `goal_templates.py`).
- Binder: **CANNOT VERIFY.** Owner: the SR/binder strand (§2.3).

**M4. Reproducibility package and registration archive, with per-item and per-seed outcomes.**

- CT: **DEFEND (the records exist and are hashed), ACCEPT, open (not public).** The CT registration timeline is in §6, as commit
  times in UTC.
  - Per-item outcomes exist:
    - S0: 400 records, in ~/Dev/data/ct/s0a_shard{0,1}.jsonl on the analysis host;
    - S1B: nine eval.json files, checked against runs/SHA256SUMS and the pushed sums, see §6;
    - A2-cal2: the exchange repository, results/ct-s2a-cal2-3060.
  - The exchange repository is private, and the S0/S1B per-item files are local. A public package needs the user's go. Its content
    would be:
    - the per-item files of S0, S1A, S1B and A2-cal2 with their sha files;
    - the generators (ct_items.py, s2_data.py);
    - the frozen code sha files (CODE_S2.sha256 etc.);
    - the analysis scripts.
- Other strands: see Appendix A for T1/L1. Everything else: **CANNOT VERIFY** here.

**M5. The portfolio censoring ambiguity (§2.3, §0).** **CANNOT VERIFY.** Owner: the SR/binder strand. The paper already names
both readings (§2.3, commit 1c429a7f).

**M6. Deduction-level uncertainty where surfaces are paired; final-answer and validity outcomes for both arms; length and budget.**
**ACCEPT + fixed** (§2.11.1, new bullets; numbers from the re-analysis).

| comparison | item level (published) | deduction level (re-analysis) |
|---|---|---|
| S0 H1, C1 vs Pcot | 3 vs 14, p 0.0127 | 2 vs 12 of 50 deductions, 36 ties, p 0.0129 |
| S0 H4, C1 vs P | 5 vs 5 | 5 vs 5, 40 ties, p 1 |
| S1B H1B, testD7 seed 0, G vs D | 266 vs 42, p 5.7e-41 | 178 vs 22 of 300, p 1.6e-31 |
| S1B H2B, testD5 seed 0 | 207 vs 2, p 5.3e-59 | 146 vs 2, p 6.2e-41 |
| testD7 seed 1 / seed 2 | 468 vs 1 / 374 vs 0 | 271 vs 0 / 235 vs 0 |

- **Test.** The deduction-level test is an exact two-sided sign test over deductions, scored as the number of surfaces solved
  (0–2). Every conclusion is unchanged. S0 H1 stays "not shown, opposite direction"; ×4 Holm on 0.0129 gives 0.052.
- **Validity, both arms, testD7 seeds 0 / 1 / 2.**
  - D trace-valid: 97 / 12 / 74 of 600 (check_d_traces.py).
  - G program equal to the gold program: 518 / 594 / 599. This is a strict proxy, since a correct program that differs from the
    gold one counts as invalid.
  - Exact G vs valid D by deduction, seed 0: 262 vs 5.
- **Length and budget.**
  - D's gold targets are shorter than G's (testD7 means 287 vs 357 characters). The outputs match their targets' length: D 278,
    G 355.
  - Budget hits are 0 for every arm, set and seed (D 412, G 478 tokens; s1b.py:100–102, budget = 2 × the longest gold target).
  - So the review's "longer derivation" burden does not apply in S1B: D's output is the shorter one. The remaining difference is the
    kind of computation (transliteration vs derivation), which §2.11.1 already names.
- **S0 per arm.**
  - Pcot: 1 budget hit, mean 189 tokens.
  - C1: 59 hits, mean 1,343 tokens.
  - P: 76 hits, mean 1,391 tokens.
  - C1sim: 48 hits, mean 984 tokens.
  - These equal the published S0 figures (RESULT_CT_S0.txt:29–33), reproduced by the re-analysis.

**M7. Test direction, multiplicity families, intervals, units, planned effects; failure to reject ≠ equivalence.**

- **CT direction and families: DEFEND.**
  - S0: exact two-sided McNemar, Holm over H1–H4 (PREREG_CT_S0.md:49, :57).
  - S1B: exact two-sided McNemar on seed 0, Holm over H1B–H4B. A hypothesis holds only if seeds 1 and 2 go the same way
    (PREREG_CT_S1B.md:45–47).
  - The review's one-sided 0.998825 for S0 H1 is the registered direction tested one-sided. The registration is two-sided, and the
    paper reports it as registered.
- **Units: ACCEPT + fixed.** The deduction-level re-analysis is in M6, and the §4 CT sentence names the pairing.
- **Equivalence: ACCEPT + fixed.**
  - Part A "rep = perm" now reads "rep vs perm, Holm p 0.81; no difference shown, which is not evidence of equivalence".
  - §4 says the non-significant CT comparisons are failures to reject.
- **Planned detectable effect: ACCEPT, open.**
  - No CT pre-registration declared a minimum detectable effect.
  - In S1B the observed effects are far beyond any plausible threshold, so the gap matters for H3B/H4B. They sat at the ceiling
    and are reported as not shown.
  - The next CT stage (S2) calibrates difficulty so that G's first try lands at 40–70 % (PREREG_CT_S2.md, sha fb91be81…).
- **Other strands' one-sided tests: DEFEND, with a label fix proposed to the owners.**
  - The registrations of §2.1 and §2.2 are one-sided: PREREG_Q1_levers.md:42, PREREG_R3r.md:23, PREREG_R3m.md:21.
  - The reported p-values (6e-5, 0.0005, 0.0022) are the registered one-sided tests.
  - Fix: write "one-sided, as registered" next to each. Owner: the reader strand.
  - The R3m "vs reader alone, p 0.038" is one-sided and inside a Holm family of two (PREREG_R3m.md:21). The review is right that its
    significance rests on that prospective one-sided choice.

**M8. AlphaGeometry generator description, Self-Debugging, constrained decoding, below-1B claim; missing ILP and selection
literature.**

- Self-Debugging (§2.11.1): **ACCEPT + fixed.** See C16.
- AlphaGeometry, constrained decoding, below-1B: **CANNOT VERIFY.** Owners: the SR strand (§2.8, §2.9) and Z1 (§2.12).
- Missing literature: **ACCEPT, open.**
  - The selection papers are named in the scope note.
  - ILASP, MIL, ∂ILP and DeepProbLog belong to §2.3 and §2.8, owned by the SR strand.

**M9. Missing task classifications (§2.3: 9+8+5 = 22 of 25) and search-cost figures (32.7 vs 47).** **CANNOT VERIFY.** Owner: the
SR/binder strand.

**M10. Restructure around a few research questions; move incidents and session decisions to appendices.** **ACCEPT, open.**

- This is a rewrite of the whole chapter and a decision for the user.
- For CT, the technical incidents of §2.11.1 (WDDM sysmem fallback, the OOM retry) would move to an appendix. The kept-after-counts
  decision for G seed 2 stays in the main text (see §5 below).

## 3 Should-fix items

| item | verdict | evidence or plan |
|---|---|---|
| §2.2, §2.12 entailment and alias checks | CANNOT VERIFY | owner: the reader / Z1 strand |
| §2.3, §2.8 matched comparison with established ILP systems | CANNOT VERIFY | owner: the SR strand |
| §2.6 retrieval documentation | CANNOT VERIFY | owner: the sym-rag strand |
| §2.11.1 repair on a difficulty-calibrated set, keep the permutation control | ACCEPT, open (planned) | PREREG_CT_S2.md (sha fb91be81…) calibrates G's first try to 40–70 % and keeps a perm arm; Qwen part not run yet |
| Branch §2.8 (now §2.11.2) learning curves and token budgets; vary depth, size and duration independently | ACCEPT + fixed (budget), ACCEPT, open (curves, factorial) | token budget now in §2.11.2; held-out NLL exists only at 5k and 20k steps for A2-cal (research/clingo_think/DIARY.md:696); a size × depth × duration design needs a new prereg and user decision |
| §2.7 gloss experiment | CANNOT VERIFY | owner: the W-lab peer session |
| complete, versioned references | ACCEPT + fixed for the CT references (versions named: 2504.13837 v5, 2407.20311 v1, 2405.15071 v3, 2210.01240 v4, 2306.09896 v5, 2304.05128 v2); other sections: owners | — |

## 4 Citation audit (review items 1–20)

| # | source | section | verdict | what changed or why |
|---|---|---|---|---|
| 1 | Ho et al., 2Wiki | §1, §2.12 | CANNOT VERIFY | owner: reader / Z1 |
| 2 | STaR | §2.3 | CANNOT VERIFY | owner: SR strand |
| 3 | Popper | §1, §2.9 | CANNOT VERIFY | owner: SR strand |
| 4 | DreamCoder | §2.8 | CANNOT VERIFY | owner: SR strand |
| 5 | AlphaGeometry | §2.8, §4 | CANNOT VERIFY | owner: SR strand. The §4 "research history" sentence repeats the description the review questions |
| 6 | FunSearch | §2.8 | CANNOT VERIFY | owner: SR strand |
| 7 | LLM-SR | §2.8, §2.9 | CANNOT VERIFY | owner: SR strand |
| 8 | PAL | §2.9 (and §2.11 C1sim) | DEFEND for §2.11 | C1sim is named a "PAL §6 analogue", which the review confirms (§6, 23.2 vs 72.0) |
| 9 | LLASP | §2.11, references | ACCEPT + fixed | reference entry: 3.7 M tuples in total (Table 2), 80:20 split, about 2.96 M train; a semantic hit compares answer sets on one fact set from the gold instance (§5.2, Evaluation Protocol), not equivalence on arbitrary instances. Prose quote ("approximately 4 million") and Table 2 checked in arXiv 2407.18723 v1, 29.11.2026 |
| 10 | Logic-LM | §2.11.1 | DEFEND | the review confirms the correction, including "tends to stagnate" (§4.4), which is kept |
| 11 | LINC | §2.11.1 | DEFEND (citation), ACCEPT, open (novelty) | citation confirmed. That LINC is close prior art for the translation-and-solver design is a paper-wide novelty point (M1/M2), not fixed here |
| 12 | ProofWriter | §2.11.1 | DEFEND | confirmed. Our tiny-model iterative arm (D-iter, CT S2 part A2) was never run on 100k items, a named limit of the A2 report (research/clingo_think/DIARY.md, A2 report text, "Named limits") |
| 13 | PrOntoQA | branch §2.8, now §2.11.2 | ACCEPT + fixed | "GPT-3 scale" replaced: the profile is text-davinci-002's; smaller models make more invalid steps and only text-davinci-002 beats chance (v4, §5.3–5.4). The tasks differ, so this is a contrast, not a causal comparison |
| 14 | Ye et al. Part 2.1 | §2.11.2 | ACCEPT + fixed | both budgets now explicit. Ours: 640,000 rows × 503 tokens ≈ 322 M token positions (tokenizer of s1a_train.py:30, rows of train_D.jsonl). Theirs: 39.3 B / 52.4 B positions, our arithmetic from App. F.1's 100,000 × 512 × 768 and 200,000 × 256 × 1,024. Ratio about 120–160× |
| 15 | Wang et al. Grokked | §2.11.2 | ACCEPT + fixed | now says that neither source diagnoses our failure, and names App. B (scaling does not change the qualitative behaviour) |
| 16 | Self-Debugging | §2.11.1 | ACCEPT + fixed | now "on Spider (no unit tests) … on TransCoder and MBPP, with at least one unit test, simple feedback does improve" (v2, §5.1, both sentences quoted by the review and re-read 29.11.2026) |
| 17 | self-repair | §2.11.1 | ACCEPT + fixed | "has no permuted-feedback control" is now a scoped search result: full-text search of 2306.09896 v5 and 2304.05128 v2 including appendices (shuffl, permut, random feedback, mismatch, another/different task, unrelated, placebo) found none, 29.11.2026. Their feedback variants are named |
| 18 | Yue et al. RLVR | §2.11 | ACCEPT + fixed | "no edge of competence" removed. Greedy 5/100 does not measure pass@k. The quote is now v5 §7 ("rarely elicits"), which is an empirical finding and not an impossibility result. v1's stronger "does not elicit" is noted in the reference |
| 19 | The Constraint Tax | §2.12 | CANNOT VERIFY | owner: Z1 |
| 20 | BabyLM 2026 rules | §5, §2.12 | ACCEPT, open | the FAQ answer on external tools ("Yes, but if they are learned on language") contradicts §5's "outside the benchmark format" as a categorical statement. §5 belongs to the paper as a whole; proposed fix: "the solver and binder are not learned on language, so a competition entry would have to account for them under the FAQ's tool rule; we have not checked that they qualify". FAQ not re-read by this author (CANNOT VERIFY the quote itself) |

## 5 Recomputed statistics and internal inconsistencies

**Recomputed statistics (the review's table).**

- **CT rows (§2.11, §2.11.1): DEFEND.** The review's recomputations agree with the paper: 3 vs 14, Holm 0.0509; 266 vs 42, Holm
  1.7e-40; 5 vs 0, Holm 0.125. The re-analysis reproduces every published item count from the eval files (§6).
- **Branch §2.8, 13/300: ACCEPT + fixed.** Now printed as 4.33 %, Wilson 95 % [2.55 %, 7.27 %]. Our "[2.6, 7.3]" was the same
  interval, rounded too coarsely.
- **0/300: ACCEPT + fixed.** §2.11.2 now gives the two-sided Clopper–Pearson 95 % upper bound of 1.22 % and says that zero observed is
  not zero.
- **145/287 = 50.5 %: DEFEND.**
  - The classifier is research/clingo_think/classify_a2cal2_errors.py (sha c695962f…). The coordinator reproduced its counts.
  - The checker it relies on now has a mutation test: 1,986 / 1,986 targeted invalid steps were rejected at the mutated step;
    research/clingo_think/mutate_check_trace.py (sha 9e343874…). The coordinator reproduced it cmp-identical.
- **Seed variability (§2.11.1): ACCEPT + fixed.** The per-seed shares are now in §2.11.1: G 87.3 / 99.2 / 99.8 %, D 50.0 / 21.3 /
  37.5 %.
- **All other rows (§2.1–§2.6, §2.10, §2.12)**: see Appendix A for §2.10. Otherwise CANNOT VERIFY here. The review's own
  recomputations agree with the paper except for the one-sided labels (M7).

**Internal inconsistencies (the review's table).**

| location | verdict |
|---|---|
| §0 vs §1, goal construction | ACCEPT + fixed (M3) |
| §0 vs §2.3, portfolio summary | CANNOT VERIFY; owner: SR strand |
| §2.3, 9+8+5 = 22 of 25 | CANNOT VERIFY; owner: SR strand |
| §0 vs §2.3, model-first 32.7 vs 47 | CANNOT VERIFY; owner: SR strand |
| §2.9, "nothing below 1B" | CANNOT VERIFY; owner: SR strand |
| §2.11 vs §2.11.1, chronology | ACCEPT + fixed: §2.11's "next stage" sentence is now marked "written before S1; S1 is reported in §2.11.1" |
| §0, §3 vs §2.4, 72.6 % unseen-rule following | ACCEPT, open: thesis-level (M1); §2.4's owner is the R2-small/Z3 strand |
| §2.12, "teacher path is closed at this size" | CANNOT VERIFY; owner: Z1 |
| evidence label "B" for own measurements in §2.11.1 | ACCEPT + fixed: the header defines "(A, exploratory)"; §0 item 5 and §2.11.1 use it; B stays for literature. Other sections' use of B: owners |
| branch §§2.8, 3, broad prescription | ACCEPT + fixed: §3's CT sentence now bounds the claim, and §2.11.2 and §4 say there is no capacity, depth or duration test |

**Methodology points that concern CT.**

- **"The decision to retain an evaluation after its counts were known"** (CT S1B, G seed 2): **DEFEND, with the consequence spelled
  out.**
  - G seed 2 finished on the pre-Amendment-3 code without any OOM split (eval.json `oom_splits` [] in G_s2.eval.json, sha
    72117a60…, equal to the pushed file). It finished 51 s before Amendment 3 was frozen (PREREG_CT_S1B_AMEND3.md, sha 9cdb2dfa…,
    commit 3958262b).
  - Amendment 3 changes only the OOM recovery path, so with zero splits a rerun takes the same code path.
  - Seed 2 enters only the replication condition of H1B/H2B, not the primary seed-0 test (PREREG_CT_S1B.md:46–47).
  - Without seed 2 the primary tests are unchanged. Formally, the replication condition would then rest on seed 1 alone: 595 vs 128
    on testD7.
  - The decision is disclosed in §2.11.1 and stays in the main text.
- **"Pretraining is confounded with size and set-up"**: ACCEPT + fixed (M1).
- **"Program vs derivation mixes different burdens"**: ACCEPT + fixed (M6). Target and output lengths and budget hits are reported.
  D's target is the shorter one, and the transliteration reading is kept.
- **"Null results do not demonstrate equivalence"**: ACCEPT + fixed (M7).
- **Construct validity ("reading", "induction")**: ACCEPT, open. A paper-wide glossary is needed. For CT: "formalisation" in §2.11 vs
  "transliteration" in §2.11.1 are already distinguished there.

## 6 CT evidence index (registration timeline and data)

All research/clingo_think/… paths in this document are on branch clingo-think (from commit 3ea2f08f on), not on symbolic-regression.

Commit times in UTC, converted from the commit's +01:00 time. Every pre-registration has its own sha file in research/clingo_think/.

| file | sha256 (first 16) | frozen (commit, UTC) | first result (commit, UTC) |
|---|---|---|---|
| PREREG_CT_S0.md | d6567883722dbce5 | 3234659f 2026-11-24 18:06:24 | RESULT_CT_S0.txt b278cf78 2026-11-25 08:18:43 |
| PREREG_CT_S1.md | e6c18bc8508f860d | 204b1b12 2026-11-25 08:55:58 | RESULT_CT_S1A.txt 1b3962df 2026-11-26 06:33:18 |
| PREREG_CT_S1_AMEND1.md | 269a51513cd66677 | 8cea5b4e 2026-11-25 09:10:19 | before any part-A run (its status line) |
| PREREG_CT_S1_AMEND2.md | 1d9fdc1358094217 | b0941c59 2026-11-25 09:14:40 | before any scored job; one unscored timing smoke |
| PREREG_CT_S1B.md | 74b6c175d18e332f | b6fd9131 2026-11-25 09:18:19 | RESULT_CT_S1B.txt fc15c6cd 2026-11-27 17:17:32 |
| PREREG_CT_S1B_AMEND1.md | 6e99b0c72cb2a02e | 19ae7eba 2026-11-25 18:57:47 | after the unscored smoke's OOM, before any scored run |
| PREREG_CT_S1B_AMEND2.md | 855caa10e0ef49dd | f63ec283 2026-11-26 14:02:40 | before any scored run (hardware split only) |
| PREREG_CT_S1B_AMEND3.md | 9cdb2dfab8957eb6 | 3958262b 2026-11-27 14:39:32 | during part B. Scored runs then: GR_s0, GR_s1, GR_s2 try 2, all `oom_splits` [] (its status line). G_s2 had finished 51 s before |
| PREREG_CT_S2.md | fb91be815d230056 | 1764216c 2026-11-28 13:32:23 | Qwen part not run; from-scratch part A2 gated |
| PREREG_CT_S2_A2CAL2.md | e055f1936fa234b1 | d85f7960 2026-11-28 16:47:41 | gate result DIARY.md 28.11 18:58 entry (B1) |

Data checked for this answer, 29.11.2026:

- **S1B.** The nine eval.json files are in ~/Dev/data/ct/s1b_results/all on the analysis host. Six are byte-identical to the 3070
  run directories, whose sha256 equal runs/SHA256SUMS (D_s0 1de69fc5…, D_s1 60487996…, G_s0 0c30fc92…, G_s1 478ea1e0…, GR_s0
  dbdbe46f…, GR_s1 9c08acfe…). Three are equal to the decompressed pushed 3060 files: D_s2 b45ef00f…, G_s2 72117a60…, GR_s2
  1d56044c….
- **A2-cal2 eval sets.** calI 973b6eb1… and calT7 5bb1a7da… equal DATA_S2ACAL2.sha256 in the exchange repository at 87ac75e.
- **s2_score.py.** Its sha 7c6518e6… equals CODE_S2.sha256:2.

Re-analysis:

- research/clingo_think/reanalyse_p3.py, CPU, scipy 1.16.3.
- usage: `reanalyse_p3.py ~/Dev/data/ct/items_s0a.jsonl ~/Dev/data/ct/s0a_shard{0,1}.jsonl -- ~/Dev/data/ct/s1b
  ~/Dev/data/ct/s1b_results/all OUT.json`.


## 7 Round 2 (ruling ~/Dev/data/reviews/codex-thesis-20261129/round2/p3/RULING.md, 29.11.2026; grade still non sufficit) — the
## "to reach rite" list, item by item

Each fix below is in docs/DIVISION_OF_LABOUR_PAPER.md (this commit); "OPEN" names who must act.

1. **Bounded §§0/3, §2.12, delegation criterion: DONE.**
   - §0: "The answer is unusually clean" is now "Bounded to the tested tasks, models … and budgets, the evidence points this way".
     The three headings now say "in every set-up we tested / in our tests / the job the model learned best here".
   - §3: the prescription is replaced by the bounded statement. It adds the **delegation criterion**: reliability at cost. The
     registered 85 % goal for unseen-rule reading was missed even at the best 72.6 % (§2.4, PREREG_Z3_2/3), and the solver is
     exact at negligible cost, so this is "a decision for these set-ups, not a claim that a model cannot learn rule application".
   - §2.12: "the teacher path is closed at this size" is now "a no-go for this teacher (Qwen3-8B Q4_K_M with the 0.6B reader's
     prompt) … the teacher route as such is not closed".
   - §2.12: "Hard constrained decoding is not the remedy at this size" is now "We did not test constrained decoding for the reader
     … a reason for caution, not a result for this reader".
2. **Binder algorithm (M3): PARTLY DONE; M9 and the prior-art comparison: OPEN.**
   - §2.3 now ends with the binder-G2 algorithm as implemented: ranking, order and ties, covering and acceptance, grammar limits,
     recursion, helper templates, counting and verification.
   - It was written from binder_g2.py (sr-binder; file sha256 de646b44…, last commit 94816bc3, docstring :1–40, RANK :581,
     tie_contrast :624–693, learn_target :694–770, constants :56). Strand 72 gave the line references; the CT session read the
     docstring and the constants itself.
   - Whether every §2.3 number used exactly this version (kit R2 used binder_rank.py / binder_cover.py) is for the §2.3 owner to
     state.
   - Strand 72 does not own §2.3 or §2.8–2.9 and cannot verify M5 or M9. **The binder/SR strand has no living owner session**
     (coordinator, 29.11).
   - **M5 and M9: CANNOT VERIFY (owner ended).**
     - M5: §0 now carries both CENSOR readings from §2.3. A prospective re-evaluation cannot be run by the original author.
     - M9: 9+8+5 = 22 of 25 classifications, and 32.7 vs 47 calls. §0's "model-first 32.7 / enumeration 83.7" and §2.3's "47 vs
       84.7" are on different sets (§2.3: held-in 300 tasks; §0: not stated). The difference cannot be traced without the author.
   - §2.3 now maps each number to its binder variant and code (sha, commit), as named by each pre-registration:
     - H-BR1–3 → binder_rank.py + binder_cover.py (PREREG_binder.md:18/40/46);
     - G8d-1 → binder_g.py (PREREG_binder_g8d.md:12/94);
     - g8e and the g8f portfolio → binder_g2.py (PREREG_binder_g8e.md:11/152, PREREG_portfolio_g8f.md:35/38).
3. **Reproducibility package: PARTLY DONE.**
   - Two strands now have an examiner artifact, local and not published (publication is the user's decision):
     - CT: ~/Dev/data/examiner-artifact/p3_division/ct, SHA256SUMS 7c49333f…, gate v2 clean. Every cited CT number regenerates
       byte-identically; see its REPRODUCE.md.
     - T1/L1: …/p3_division/l1, SHA256SUMS 7fb28a7c….
   - OPEN for the binder/SR, reader/Z1, R2-small/Z3, W-lab and sym-rag strands (p3_division/README.md lists what each needs).
4. **Portfolio (M5): DONE as "exploratory and scoring-sensitive".** §0 now states both readings of the CENSOR sentence: P2 0.0094
   and P1 0.0247 under the frozen scorer's reading, P1 0.23 and P2 0.073 under the literal one, both already in §2.3. A new
   prospective evaluation is OPEN (owner: SR strand).
5. **Statistics: PARTLY DONE.**
   - §2.1 and §2.2 p-values are labelled "one-sided, as registered".
   - §2.11 now has the S0 deduction-level analysis: 2 vs 12 of 50, sign test p 0.0129, mean −0.22 surfaces per deduction, 95 %
     bootstrap [−0.38, −0.08]. The estimand is named: which arm wins more surfaces per deduction.
   - §2.11.1 now separates exact-program matching (518/524) from solved.
   - S1B deduction-level effect sizes, mean G − D surfaces per deduction, from RESULTS/paired/s1b_items.csv of the CT artifact,
     10,000 bootstrap resamples over deductions:

     | seed | testD7 | testD5 |
     |---|---|---|
     | 0 | 0.747 [0.647, 0.847] | 0.683 [0.593, 0.773] |
     | 1 | 1.557 [1.48, 1.63] | 1.013 [0.917, 1.11] |
     | 2 | 1.247 [1.16, 1.333] | 0.98 [0.887, 1.073] |

     These are in this answer, not yet in the paper.
   - OPEN: test directions, families and sensitivity in the non-CT sections (their owners).
6. **Appendix A corrections in §2.10: DONE**, with strand 72's agreement (29.11), in their wording and numbers (commit 3abd401c):
   - R1: the threshold reading and the 2/9 CI, plus the CI table, with the task-clustered interval [3.0 %, 17.6 %] for 40/418 from
     the p3_division/l1 artifact.
   - R2: the bounded complementarity statement, and "a threshold rule fired; this is not evidence that distillation will help".
   - R3: the teacher-identity limit and the generator hash-seed note.
   - R4: no hypothesis test, the units, no planned effect.
   - R5: the L1 chronology, the L1S2 gate FAIL 23/236 [6.3 %, 14.3 %], the smoke test as a smoke test, and the g8g qualification.
   - L1S3 appears only as "running, not yet scored".
7. **Literature, provenance, status, chronology, structure: PARTLY DONE.**
   - AlphaGeometry (§2.8 and §4): constructions are generated with the random premises and identified by traceback; no separate
     construction generator, and the generator's representational bias remains.
   - §2.9 below-1B: now "only Stream of Search (250M) and Searchformer (45M) are below 1B, and neither is a tool-calling agent".
   - Constraint Tax (§2.12): bounded, as in item 1.
   - BabyLM §5: tools only under conditions; the check is open. I did not re-read the FAQ myself.
   - Provenance: both "(B, exploratory)" headings in §2.11.1 are now "(A, exploratory)". The repair bullet separates our
     observation (A) from the literature (B).
   - Status:
     - §2.11.1's S2 bullet is now dated: written before the freeze; frozen 28.11 13:32 UTC, commit 1764216c; seed 0 ran 29.11.
     - §2.11.2 is now "a scored calibration (gating) run, excluded from confirmatory hypothesis tests".
     - The mutation test is bounded to its four classes.
     - The length claim is reduced to "truncation was absent and D's targets were not longer; other explanations remain".
   - Chronology and structure: a chapter-wide evidence cutoff (29.11.2026) and three research questions RQ1–RQ3 with their
     sections are in the header. The full reconstruction (methods before results, incidents to an appendix) is OPEN and needs the
     user's decision on the chapter's form.

## 8 Round 3 (ruling ~/Dev/data/reviews/codex-thesis-20261129/round3/p3/RULING.md, sha b4a6e7b3…, 29.11.2026; non sufficit)

What held (RULING §2): both manifests pass, and CT S0/S1A/S1B/A2 and all 1,278 answered T1 verdicts reproduce. The chapter fails
because its three-way argument rests on strands without a package. Split by the coordinator: RULING §3 items 1–5 (binder §2.3,
§0 costs and portfolio) go to strand 72; items 6–11 and the CT parts go to the CT strand.

**Scope (RULING §5 item 1): DECIDED by the user** (relayed verbatim by the coordinator, 29.11.2026):
- P3 (a)+(b) "Ja, Mittelweg (Empfohlen)": the CT strand packages Z1, Z3-1, H13 g3 (exploratory) and sym-rag; strand 72 packages
  the binder; the rest is marked "externally unverified (aggregates only)";
- P3 (c) "Ja, nur lesend (Empfohlen)": a read-only search of the two GPU hosts' data folders for missing raw files, with copies only
  into ~/Dev/data;
- P3 (d) "Ja, bereinigt": the Z1 step-0b teacher texts may go into the private package after sanitising, the check_clean v2 gate
  and SANITISED.md.

**Packages built (30.11.2026; ~/Dev/data/examiner-artifact/p3_division/; each re-run end to end in a fresh copy, CPU only; the
SHA256SUMS hashes are in the artifact README):**

| package | paper | what regenerates |
|---|---|---|
| binder/ (strand 72; rechecked by the CT strand 29.11) | §2.3, §2.8, §2.9 | the four registered results and the g8f check, byte-identical |
| z3_1/ | §2.4, Z3-1 paragraph | data 10/10; the 24 per-run scores byte-identical; RESULT_Z3_1 from 40 per-run outputs, byte-identical |
| h13_g3/ (exploratory: PREREG_H13s.md was never committed; Amendments 3/3a were) | §2.5 | a seeded 4-run sample re-scored byte-identically; g3_analysis.json |
| symrag/ | §2.6 | RAG-0 and RAG-1c byte-identical; the RAG-1 registered test file regenerates byte-identically from pool reads recovered from the GPU host; the November per-arm files were not found and ship regenerated, labelled |
| z1/ | §2.1, §2.2, §2.12 | §2.12 (both probes, diagnosis, bounds) byte-identical; R3r2 and R3m byte-identical; dev400 recall and EMs; the lever McNemar block |

- **Aggregates only (externally unverified):** the original binder H-BR1–3 and the kit-R2 call counts; R2-small B–H, Z3-2, Z3-3 and
  Z3-G; W1/W2 (§2.7); and PREREG_R3r on fresh2 (its R3r reads were lost with a cloud pod).
- **Paper corrections from the packaging** (clingo-think aa3584db, copied to symbolic-regression 7a26facb):
  - §2.6: the RAG-1c numbers were first committed in 5b6f5a3, not e0300c7;
  - §2.1: the gold ceiling is "about 94 %"; the 21.11 run gave 94.0 % (278/98/19/5, 22 not stated), and the regeneration gives 93.75 %
    (277/98/19/6, 23), because the 21.11 builder is not preserved;
  - PREREG_Q1_levers is frozen by commits 953dde4 and b2396a1 only and has no .sha256;
  - §2.12: the type guard changes no scored answer (five wrong predictions become empty);
  - the step-0 freeze 8b9158f (09:01:28 UTC) still exists as an object, and its reachable rebased copy b285f6f9 has identical content.

**CT items, done (clingo-think, this commit; the CT artifact rebuilt):**
- **S0 bootstrap (RULING §3).** research/clingo_think/bootstrap_p3.py records the original inline calculation (random.Random(1),
  10,000 resamples of the deductions, percentile bounds). Its output is −0.22 [−0.38, −0.08], output sha cc0cc79c…
  (REPRODUCE §4). §2.11 now cites it, not reanalyse_p3.py, and calls it exploratory and unadjusted. The S1B effect sizes are now in
  §2.11.1 as a table.
- **"No confirmatory A2 runs" (§2.11.2).** It replaces "unscored gate runs" and "no scored runs". The gate is described as
  prospective to its own run, after A2-cal and its diagnosis (also in §0).
- **UTC label of Amendment 3.** The artifact's CHRONOLOGY.md was wrong. Commit 3958262b is 15:39:32 +01:00 = 14:39:32 UTC, and the
  3060 log (exchange repository results/ct-s1b-3060/run_ct_s1b.log:18) has G_s2 ending at 14:38:41 UTC. The diary and this file
  were right. The row is corrected, and an audit section names the check. All 21 commit rows were compared with git; this was the
  only difference.
- **analyze_s1b.py identity.** The registered bytes (aec9d8b8…) come from git b6fd9131, the freeze commit of 25.11.2026 09:18:19
  UTC. They are shipped as CODE/…/history/analyze_s1b.frozen-b6fd9131.py.
  - The current file (06044de7…, Amendment 2, f63ec283, 26.11 14:02:40 UTC, before any scored part-B run) adds 18 lines of
    descriptive output.
  - Run on the artifact, the frozen file's output (1d26b278…) equals the current output without 19 added lines; no line is
    removed or changed (REPRODUCE §3).
- **T1 narration (§2.10; approved by strand 72 with two corrections, both applied and rechecked by the CT strand on exclusions_t1.csv: 96 retried_once rows, 50 in arm N, none in the two M1 tasks).** The retry, engine and truncation rules (amendments 4, 6–7, 9)
  are named as not prospective. The text also states the 5-row stage exposure of amendment 8 and the scorer committed at 19:22:54
  UTC, after "all done" at 19:21:25 and before scoring at 19:25:00.
- **G seed 2 (§2.11.1).** It was kept against Amendment 3's own instruction to drop it (PREREG_CT_S1B_AMEND3.md:86–88), so the
  inclusion is not prospective. The replication without it rests on seed 1 (595 vs 128).
- **Exploratory marker.** The 145/287 error-profile paragraph (§2.11.2) is marked exploratory.
- **Nested diag manifest.** The pushed manifest is kept as SHA256SUMS.as-pushed-20261128, and a rebuilt SHA256SUMS sits next to it
  with CORRECTION.md. No paper number comes from the log.
- **Also from the ruling's §1/§4.**
  - §0's "Formalisation must be trained…" is restricted to the tested model, prompt and decoding.
  - §2.11.1 part A has a chronology bullet (the 5,000-step budget followed a timing smoke, so not "before any data") and states
    that arm F was never run.

**Done since:** strand 72's items 1–4 (binder package; §2.3/§2.8 and the §0 clause merged byte-exactly, sr-binder 48717921 and
9a9890c1); the scope decision and the new packages (above).

**OPEN:**
- the restructure (the user's decision on the chapter's form);
- ILP and translation–solver prior art at matched expressivity (owner: strand 72 for the binder);
- Codex round 4 on this chapter (the coordinator starts it once the paper commit, the artifact README and all manifests are final).

## 9 Round 4 (ruling ~/Dev/data/reviews/codex-thesis-20261129/round4/p3/RULING.md, sha 96b59a74…, 30.11.2026; non sufficit) — item by item

**What held (RULING §3–4).**
- All 3,558 manifest entries pass, with 0 unlisted and 0 absent files.
- 83 of 85 output comparisons matched at once; the other 2 matched after the examiner's own invocation fixes.
- CT, binder-G/portfolio, T1/L1 (at their levels), Z3-1, H13, the RAG tests and the Z1 tests reproduce.
- The chapter fails because the agreed evidence boundary was in the README and in this file, not in the chapter.

**RULING §7, item by item.**
- **Ownership:** the CT strand covers every item except the binder and L1 parts, which strand 72 covers (§2.3, §2.8, §2.10).
- **Strand 72's blocks** are merged byte-exactly from sr-binder 106679b9 and ce96a3df:
  - P3_ROUND4_SECTION_2_3.md c9d89942…, P3_ROUND4_SECTION_2_8.md d43ff449…, P3_ROUND4_SECTION_2_9_TAIL.md cd57d2e7…;
  - P3_ROUND4_SECTION_2_10.md f40022ed…, P3_ROUND4_APPENDIX_P.md f4da8849…;
  - §0 item 2 from 51508961, 2ac14878….

1. **Evidence map inside the chapter, including §0 and §3.**
   - **Done in the chapter (clingo-think 68a92e3f):**
     - the header defines level U as "externally unverified (aggregates only)", never the basis of a conclusion;
     - the new §0.1 table gives every claim group its package and verification level;
     - §0 items 1–4 are rebuilt on the A rows (item 2 is strand 72's text, merged byte-exactly: sr-binder 51508961);
     - §3 argues derivation only from Z3-1, CT S1B and CT A2, excludes the 72.6 % Z3 result (U), and says induction is verified only
       against gp2.
   - **Marked U:** H-BR1–3, kit-R2 SFT/EI/calls, the proposer/control/oracle study, R2-small B–H, Z3-2/3/G, PREREG_R3r on fresh2 and
     W-lab.
2. **Corrections.**
   - Mine:
     - §2.6: the H-R2 margin is 5 points (RAG-1 and RAG-1c both fail it);
     - §2.2 and §0: R3m is given as raw one-sided p 5.7e-5 / 0.038 with Holm 1.1e-4 / 0.038 in the registered two-test family;
     - §2.5 and §0: H13 is exploratory.
   - Strand 72's: §0 item 2 (the reference-form classification, the 32.7 denominator unknown, the portfolio exploratory), and §2.3/§2.8
     (the "in" inversion, local exploratory status, U markings, G8d-1 "blind with limited exposure", misshelved and mosaic as solved
     anyway). Done.
3. **Attainable facts, the arbiter and "about 13."** §0 and §2.1 now call the 22–23 a string-presence proxy. §2.12 calls the arbiter
   one measured oracle intervention under stated assumptions, not a bound. The "about 13" is replaced by an uncoded informal reading
   that is not counted.
4. **Prior art, structure and bibliography.**
   - Strand 72 (done):
     - §2.8 has a new part, "Position against established ILP" (Metagol metarules, Aleph modes, Popper's bias, FOIL covering). No
       matched comparison was made and no advantage is claimed.
     - Translation–solver work is placed with §2.11. The superiority claim is withdrawn.
     - The helper proposer (§2.8) and the 0.6B search plan (§2.9) move verbatim to Appendix P.1/P.2.
   - Mine: the CT S1B operational incidents move to Appendix P.3; the G seed 2 inclusion against Amendment 3 stays in §2.11.1.
   - Mine: the references outside §2.3/§2.8/§2.9 are completed (RLIE, LLM-automated ILP bias, Işık et al., the CREAM paper, STaR, Ray;
     metadata checked on arxiv.org/abs, 30.11.2026).
5. **Reproduction limits and packaging.**
   - §4 lists the limits:
     - U results;
     - L1S2 table-verified;
     - Z3-1 24/40 raw runs;
     - two versions of the gold ceiling;
     - RAG-1 per-arm files regenerated;
     - commits not authenticable from the export.
   - The public 2Wiki dev inputs are now supplied beside the packages (p3_division/public_2wiki/, hash-checked), and the symrag/z1
     guides use them.
   - The ct guide's "other 46" now reads 44.
   - l1/SANITISED.md was added by strand 72 (l1/SHA256SUMS now 11f97a41…, 92 entries); §2.10 marks L1S2 table-verified and L1S3 as
     having no evidential weight.
   - §0.1 has rows for A2 (Popper vs gp2) and Phase 0 (both U) and L1S3, from strand 72's review of the map.

## 10 Round 5 (ruling ~/Dev/data/reviews/codex-thesis-20261129/round5/p3/RULING.md, sha 8c57608f…, 30.11.2026; non sufficit, narrowly) — item by item

**What held (RULING §4–5).** The CT, binder-G, T1, Z3-1, H13 descriptive, R3m and RAG-1c counts reproduce. The repaired retrieval
margin, the 25-task classification, the 32.7 conditioning statement, the R3m correction family and the portfolio/H13 status are
accepted. What remained were evidence accounting and the unfinished rewrite.

**RULING §9, item by item** (chapter docs/DIVISION_OF_LABOUR_PAPER.md, one revision on clingo-think):
1. **§3 opening.** Rewritten:
   - the verified derivation results come first (Z3-1, CT S1B, CT A2);
   - learned predicate choice is stated as **not answered** by the A evidence (the trained-proposer comparison is U, and the binder
     results compare two engines);
   - "cheap and exact" now applies only to deduction from correctly formalised rules;
   - the withdrawal of binder or trained-model superiority stays.
2. **§0.1 rows split.**
   - The gold ceiling has two rows: historical aggregate, not reproduced (94.0 %), and regenerated, reproduced (93.75 %). §2.1 and
     §4 say the same.
   - The fresh2 development merge (75.25 vs 70.75 %, 21 vs 3) has its own row: recomputed from stored per-question flags, not
     re-scored. §2.2 says so. fresh3, fresh4 and dev400 stay "re-scored".
3. **Phase 0, §2.12 and §4.**
   - Phase 0 is strand 72's corrected §2.8 block, merged byte-exactly (sr-binder 643419e3, P3_ROUND5_SECTION_2_8.md
     e7a6b245…). It keeps two denominators apart: 10 registered binder-unsolved g8e tasks × 10 seeds = 100 attempts (A), against
     9 tasks × 3 seeds = 27 exploratory trials (U). pottery_kiln_plan was excluded before the run, and the exclusion is named. The
     block also corrects "three … solved by neither engine" to two. The §0.1 row names both denominators.
   - §2.12's four classes are called proxies of z1_diag.py's string-presence and token-overlap tests, defined as the code
     classifies them, and are not entailment annotations. The 42-fact probe sample is labelled the same way.
   - The 31/44 count names its subset, the 38 "missed" questions. The examiner's 50/35 count over the wider set is cited. §0 item
     3 is aligned.
   - §4's "every claim above was re-tested on unseen questions" is restricted to the fresh-question reader confirmations (Q1
     levers, R3r2, R3m, RAG-1, RAG-1c), and the strands that were not re-tested are named. "Within noise" is limited to the one
     lead it was said of.
4. **Structure.**
   - The new §2.0 gives each research question a methods / results (A only) / answer sequence.
   - Appendix P is renamed "Proposals and operational history". The disclaimer "nothing in this appendix is a result" is limited
     to P.1/P.2.
   - The new P.4 "Research history" takes these passages, verbatim unless noted. Each source place keeps its methodological
     content and a pointer:
     - the §2.8 research history (from §4);
     - the DreamCoder/AlphaGeometry answers (from §2.8, strand 72's text, moved with its agreement);
     - the origin of §2.9;
     - why Z3 and Z1 stopped (from §2.4 and §2.12);
     - the S1 plan written after S0 (from §2.11);
     - the S2 design written before its freeze (from §2.11.1).
   - Substantive deviations stay in the main text: the G seed 2 inclusion against Amendment 3, the incidents' methodological
     consequences, and strand 72's goal rule, comparator exposure, engine change, identity limit and step-3 deviations.
5. **References.**
   - All 30 arXiv IDs that the body cited without an entry now have one. Author lists, titles, latest versions and venues come from
     the arXiv records (export.arxiv.org API, 30.11.2026 05:21 UTC); a venue is marked "per its arXiv comment" where only the authors
     state it.
   - The sources §2.9 names without an ID were added: Schmidt & Lipson and Operon via Crossref, s1, LIMO and ReST-EM via arXiv
     (ReST-EM marked not read).
   - Logic-LM, LINC, SatLM, self-repair, Self-Debug, Faith and Fate, Paradox, Let's Verify, PAL, Yue et al., Zhang et al., LLASP,
     PrOntoQA and the level-C entries were completed with full author lists and versions.
   - Check: every arXiv ID in the body now occurs in the reference list (comm over both ID sets, empty).

**No artifact data changed.** Only the chapter copy in ct/PLANS and the README's paper version follow.

## 11 Round 6 (ruling ~/Dev/data/reviews/codex-thesis-20261129/round6/p3/RULING.md, sha e8a9d438…, 30.11.2026; rite, passed) — copy-edits from RULING §7

None of these blocks the grade. All four are done:
1. **L1 pilot commit time (correction).** §2.10 and Appendix A R5 gave ba3ec51b as 2026-11-26T09:28:08Z, and l1/PLANS/CHRONOLOGY.md
   gave 09:28:01Z.
   - The git object (sr-binder) has author and committer time 2026-11-26T10:28:01+01:00 = **09:28:01Z**, so the chapter and this
     file were wrong.
   - Both now read 09:28:01Z and are marked as corrected. Appendix A is otherwise verbatim.
   - The other three rows of that chronology were checked against their git objects and are right: f19c557a 20:37:34Z, 94558431
     10:08:13Z and 0d7c1513 12:12:26Z.
   - Both times precede the L1S2 freeze, so the order of stages and the gate result are unchanged.
2. **§3 opening.** "Did not learn derivation" now reads "did not learn derivation reliably at the tested goals and budgets" (CT D
   solves 300 of 600 in seed 0). §0 item 1 is aligned.
3. **Artifact guides.**
   - symrag/REPRODUCE.md §0 and symrag/SANITISED.md now say that the public 2Wiki files are shipped beside the packages, in
     public_2wiki/.
   - z1/REPRODUCE.md says that "not reproduced" refers to the historical 94.0 %, and that the regenerated 93.75 % reproduces.
4. **z1 guide coverage (correction).**
   - The guide said that the gold and diagnosis files were byte-identical "on fresh4 and on fresh3". fresh3's gold per-question and
     diagnosis targets are not shipped.
   - The guide now names which comparisons cover both sets (PREF, arbiter, type guard) and which cover fresh4 only (gold, diagnosis,
     probes). The chapter's 83-question diagnosis is fresh4's.

## Appendix A — strand 72's answer for §2.10 (T1, L1), verbatim

*Included unchanged from the strand-72 session: vi-mcp-sr-binder worktree, docs/DISPUTATION_P3_L1T1.md, commit 3abd401c
(2026-11-29T11:49:03Z), file sha256 0254d9088d0193354649484f78da6dc1cdfc3df24a466e3bfe4da30d379cc7b9. Its paths are relative to
that worktree. The CT strand has not checked its content.*

# Disputation P3 — answer for main §2.10 (T1, L1) and the review points that touch them

Owner: strand 72 (symbolic regression, L1). Written 2026-11-29 for docs/DISPUTATION_P3.md (clingo-think), which includes it verbatim.
The review is GUTACHTEN.md, sha256 227f2dde2d09ef305afd6120ae4a30188852bc848d401a7baf77713a53426cf6. The reviewed paper is
docs/DIVISION_OF_LABOUR_PAPER.md at vi-mcp-sr 0a52923c (committed 2026-11-28T09:37:14Z), §2.10, lines 398–428.
All paths below are in this repository (the sr-binder worktree) unless stated otherwise. Commit times are converted to UTC.
Exact intervals are Clopper–Pearson, computed with `scipy.stats.binomtest(k, n).proportion_ci(method="exact")` (SciPy, 2026-11-29).

## R1 — recomputed statistic: 64/80, 74/80, novel 2/9 with exact 95 % CI ≈ [2.81 %, 60.01 %]

**Verdict: ACCEPT (the numbers are correct) + fix (the wording).**

- **The counts match the result file.** research/symbolic_regression/t1/RESULT_T1.json (sha256 5f322baf…, listed in T1_RESULTS.sha256)
  gives:
  - arm N: `tasks_solved` 64 of `tasks` 80, and `M1_engine_never_solved` 2;
  - arm D: `tasks_solved` 74 of 80, and M1 5 of 9.
- **The interval matches.** Recomputed: 2/9 = 22.2 %, exact 95 % [2.81 %, 60.01 %]. That is the reviewer's interval.
- **Defended part.** M1 was registered as a decision count on one fixed set of 9 tasks, not as an estimate of a population rate.
  - PLAN_T1.md:36 defines M1 as how many of the 9 tasks that no engine solved in any of its 10 seeds have ≥ 1 verified program in
    arm N.
  - PLAN_T1.md:51 gives the rule: M1 ≥ 2 → step 2 is pre-registered and put to the user.
  - PLAN_T1 was frozen at commit 62ef0993 (2026-11-24T10:51:00Z), sha256 22dfae8f….
  - The rule fired as written. RESULT_T1.json → `decision` shows the same verdict with old-engine rows only (`verdicts_differ`:
    false).
- **Fix for §2.10.**
  - Say: "M1 = 2 of 9 crosses the registered threshold of 2 exactly. As an estimate, the teacher's rate on such tasks is 2/9, exact
    95 % CI [2.8 %, 60.0 %]. One teacher, one prompt, k = 8, thinking off."
  - Add the CIs of the descriptive measures:

    | measure | value | exact 95 % CI |
    |---|---|---|
    | arm N tasks solved | 64/80 | [69.6 %, 88.1 %] |
    | arm D tasks solved | 74/80 | [84.4 %, 97.2 %] |
    | arm D M1 | 5/9 | [21.2 %, 86.3 %] |
    | train-exact but wrong on held-out, arm N | 40/418 = 9.6 % | [6.9 %, 12.8 %] |
    | train-exact but wrong on held-out, arm D | 4/503 = 0.8 % | [0.2 %, 2.0 %] |

  - Counts for the last two rows: RESULT_T1.json → `M4`.
  - These are sample-level shares. The 8 samples of one task are not independent, so these intervals are too narrow. Label them
    descriptive.

## R2 — must-fix 1 (bounded claims), applied to §2.10

**Verdict: ACCEPT + fix.** Four sentences in §2.10 go beyond the tested setting.

1. **"Teacher and engines are complementary."**
   - Bound it to: "on these 80 development tasks, 2 tasks are solved only by the teacher (arm N) and 9 only by the engines (7 of
     kind c)".
   - Source: RESULT_T1.json → `arm_N.teacher_not_engine`, `engine_not_teacher`, `by_kind`.
2. **"The teacher finds rules the engines do not"** (the PLAN_T1.md:51 reading).
   - Bound it to the two named tasks: plumbing_dry_taps (6/8 samples verified) and trapped_room (5/8).
   - Name the conditions: one quantised teacher, its engine change mid-run, and the engines' fixed search spaces.
   - The shape hypothesis (a recursive reachability predicate, negated) already says **Hypothese**. It stays one.
3. **"By the rule … step 2 is pre-registered."**
   - Keep it, and add: "a threshold rule fired; this is not evidence that distillation will help".
   - Later evidence, not in the reviewed version: the distillation stage L1S2 failed its gate (R5).
4. **L1: "The untrained model solved 0 of 3 development tasks in the loop and did not understand the format."**
   - The source is docs/PREREG_L1.md:217: "Smoke test of loop.py with base Qwen3-0.6B on CPU: 0 of 3 dev tasks; 13 of 18 replies hit
     the 256-token budget."
   - Three tasks with 13 of 18 replies cut at a local generation budget do not support "did not understand the format".
   - Replace it with the smoke-test facts and call it a smoke test, not a measurement.

## R3 — must-fix 4 (reproducibility package, registration archive), applied to §2.10

**Verdict: partly DEFEND (the records exist and are hashed), partly ACCEPT (not public yet), and one CANNOT VERIFY.**

- **The records exist** (DEFEND). In research/symbolic_regression/t1/:
  - the frozen plan PLAN_T1.md and its sha file;
  - amendments 1–9, each with a sha file;
  - per-sample rows T1_blind_g8e.jsonl (sha256 ce207718…) and T1_blind_g8d1.jsonl (3bb3f7d7…);
  - T1_request_failed.jsonl (5c1367c7…);
  - the scorer score_t1.py (75b40d72…), the result RESULT_T1.json (5f322baf…), and the requester with its prompts, teacher.py.
- **Registration timestamps** (DEFEND). These are the commit times. "Visible before" means which data existed when the amendment
  was committed.

  | commit (UTC) | content | visible before |
  |---|---|---|
  | 62ef0993 2026-11-24T10:51:00Z | plan frozen, pilot (plain mode chosen by its fixed rule) | pilot rows on G8b-1 only |
  | 4f228253 12:04Z, 1cb10f41 14:31Z, a7481967/5af755d0/c4c56762 17:47–17:48Z | amendments 1–3: load guard, environment, launcher | no scored rows |
  | 65dea927 2026-11-24T18:31:14Z | amendment 4: retry HTTP 503 rows once after the run | the failure count, not outcomes |
  | 1a1361c1 2026-11-25T05:30:22Z | amendment 5: run until done, hard stop | time only |
  | 02b80964 16:16Z, 190551ca 17:54Z | amendments 6–7: server engine changed mid-run; old-engine-only sensitivity fixed before the remaining rows | row counts |
  | 25e641e7 2026-11-25T17:56:18Z | amendment 8: an accidental look at the stages of 5 written rows, disclosed; not counted, not used | those 5 stages |
  | df5c5f00 2026-11-25T17:58:40Z | amendment 9: truncation check before scoring (0 of 1,179 truncated) | finish reasons, not outcomes |
  | 4b72c683 2026-11-25T19:25:00Z | scoring, after every amendment | — |

- **Not public yet** (ACCEPT). This branch is local. Publishing it needs the user's explicit go: no push without confirmation.
- **Cannot verify the teacher's identity** (CANNOT VERIFY for outside readers). The teacher ran on a production server: Strata
  0.1.47 for 1,179 rows, then llama.cpp b12726 for 101 rows (RESULT_T1.json → `rows_by_engine`).
  - Its exact weights and quantisation are recorded only in a local, unpublished file. An outside reader cannot re-request it.
  - The old-engine-only sensitivity gives the same M1 (`sensitivity_old_engine_only`).
  - Fix: name the model revision and quantisation in the paper, or call T1 non-reproducible at the teacher level.
- **Known generator limit** (ACCEPT). PREREG_L1 amendment 2 (4f20b650, 2026-11-25T21:22:22Z) says the task generator is not
  reproducible across processes (hash seed), while the rows built from it are deterministic and stored. §2.10 must say so.

## R4 — must-fix 7 (test direction, multiplicity, units, equivalence), applied to §2.10

**Verdict: DEFEND for T1's design, ACCEPT + fix for the missing statements.**

- **No test in T1** (DEFEND). T1 has one primary measure with a threshold rule, and no hypothesis test (PLAN_T1.md:36, 51).
  - No multiplicity family arises.
  - Arm D is an upper bound only, descriptive, never tested against N. Fix: say this in §2.10.
- **Units** (ACCEPT + fix).
  - The unit of M1 is the task: 9 tasks.
  - The unit of coverage is the task: 80 tasks, from two sets (g8e, G8d-1).
  - The 8 samples per task are repeated draws, not units.
  - The 640 samples per arm must not be read as 640 observations.
- **Equivalence wording** (ACCEPT + fix). PLAN_T1.md:53 reads M1 = 0 or 1 as "adds no or almost no new solutions". That is an
  equivalence reading of a non-crossing. It did not trigger, because M1 = 2, but the rule text must say "did not reach the
  threshold" instead.
- **Planned detectable effect** (ACCEPT). None was declared. With 9 tasks the design could only detect a large rate. Say so.

## R5 — §2.10 L1 is out of date in the reviewed version

**Verdict: ACCEPT + fix.** The reviewed commit (2026-11-28T09:37Z) still says "state 25.11.2026" and "PREREG_L1 … draft, not
frozen", and it names Qwen3-0.6B as the proposer. The record by then said otherwise:

| commit (UTC) | event |
|---|---|
| f19c557a 2026-11-25T20:37:34Z | PREREG_L1 stage S frozen: a small from-scratch proposer (4.8 M parameters, 10 seeds), not Qwen3-0.6B |
| ba3ec51b 2026-11-26T09:28:01Z (corrected 30.11.2026 from 09:28:08Z, see §11) | L1 pilot: setup failure by the frozen rule (best share 1/94); no main runs |
| 94558431 2026-11-26T10:08Z | PREREG_L1S2 frozen: from-scratch student on qwen3.8-distilled programs. This answers "whether T1's teacher rows enter" (they did). Qwen3-0.6B is a named alternative only (PREREG_L1S2.md:19) |
| 0d7c1513 2026-11-28T12:12:26Z | L1S2 gate FAIL: 23/236 = 9.75 % < 10 % (exact 95 % [6.3 %, 14.3 %]), after the reviewed commit |

Two later records are not in the reviewed version:
- the repair-history diagnostic, with no significant effect (docs/PREREG_L1S2_diag_hist_result.md);
- L1S3 (frozen at 308e4ed7, 2026-11-28T14:51:07Z, running): HB / HP versus the B / P engine arms on C, with task medians as the unit.

Fix: update §2.10 to this chronology with the gate result as the L1 outcome, and drop "Qwen3-0.6B as the proposer".

- **g8g** (DEFEND, with a qualification). The strand has not read g8g's references; tasks_l1s3.py documents that "g8g is not read".
  PREREG_L1 amendment 3 (1e58da59) ran the engine gp2 U on g8g. What that run exposed beyond counts is CANNOT VERIFY in this
  answer. The g8g owner should state it.

## R6 — points that are not mine

- **"Nine teacher-plan amendments … deserve scrutiny"** (Methodology). These are T1's amendments; R3 gives the table.
- **"The decision to retain an evaluation after its counts were known".** In T1 the closest event is amendment 8: 5 rows' stages
  were seen by accident, not counted, not used. If the reviewer means another evaluation, CANNOT VERIFY here.
- **§2.12 "The teacher path is closed at this size"** and "one quantised teacher using the student's prompt". These are goal Z1
  (reading), not T1/L1. That owner should answer.
- **§0 / §3.** No L1 or T1 statement is in §0 or §3 of the reviewed version (checked with grep for teacher, qwen3.8, propos,
  distill, Z2 and complement).
