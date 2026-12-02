# Disputation P2: response to the external examiner's report on FINETUNING_PAPER.md

- **Report:** `GUTACHTEN.md`, sha256 6e144c80…, by Codex (GPT-5.5 with web search), 29.11.2026. Grade: **rite**.
- **Draft reviewed:** `docs/FINETUNING_PAPER.md` at vi-mcp-router ca9320d7, sha256 8463732c….
- **Corrections:** commit 3464aebc, paper sha256 fd765263….
- **Author of this response:** the author of the paper. This is not an independent check.

Each point gets one of three answers:
- **ACCEPT**: fixed in 3464aebc, or accepted as a revision still to be done (marked "open");
- **DEFEND**: the evidence is named;
- **CANNOT VERIFY**.

Citation checks quoted as "verified 29.11.2026" were made against the primary source on that day. The abstract pages and HTML full texts
are listed with each item.

## 1 Must-fix items

| # | Item | Answer | What was done, or the evidence |
|---|---|---|---|
| 1 | Reframe the central claim; put the negative results in the abstract; narrow universal titles | **ACCEPT** (fixed in part) | The abstract now has a 28.11.2026 paragraph. The structure breakers of kit 37 break all six structures in both deciding runs, and every success is stated as bounded to the evaluated distributions (generator, literal one-fact-per-sentence prose, one model size). The §5.32 title is narrowed to the 0.83M from-scratch GPT. Open: a consolidated abstract that leads with the bounded claim. |
| 2 | Project-objective gap: learned data selection is not shown | **ACCEPT** (fixed) | §1 has a new "Scope" paragraph: this is an enabling study, the data interventions were chosen by hand, and no learned relevance score selected data. A controlled selection experiment (learned ranking vs random vs a heuristic vs all data, budget-matched, locked downstream test) is open and not designed yet. |
| 3 | Executable evidence package | **ACCEPT** (open), **DEFEND** in part | The parts exist, but not as one public package. Pre-registrations with sha256 files: kit35–kit38 in vi-mcp-sr (`docs/PREREG_kit3*.md` + `.sha256`), Z11 and I3′ in vi-mcp z11-integration (`docs/PREREG_Z11*.md`, `PREREG_I3.md`). Builders, scorers and tests are next to them. Item files are hashed, and answer files are hashed in the RESULTS documents. Missing: published predictions and adapters, one regenerate command, and a public location. Publishing is the user's decision: nothing in these repositories has been pushed to a public remote. |
| 4 | Fresh confirmatory evaluation after recipe selection | **ACCEPT** (open) | Kit 37 used 40 fresh worlds, but on adapters whose recipe was selected on the earlier sets. So it protects its own comparison only, not the recipe. A locked test with an independent world sampler, held-out constructions and several seeds has not been run. |
| 5 | Consistent outcome measures: fact, verdict, trace and joint correctness; the invented-certainty denominator | **ACCEPT** (open) | world_exact compares answer predicates and duties only (§4a). §5.36 reports correct verdicts with wrong Facts blocks, so world_exact is not joint correctness. The I3′ addendum (§4a, now in the paper) reports reading and derivation separately. The denominators 433/400 (uncertain subjects), 110/70 (worlds) and 193/535 are not all defined in the paper. **CANNOT VERIFY** the unit of 193 and 535 from the paper alone; they are to be read back from the scorers. |
| 6 | Controlled comparisons for causal claims | **ACCEPT** (open), **DEFEND** in part | The paper already marks several as bundled: §5.11 says which of run 19's four changes did the work "is not separated"; §5.27 correction 2 names three confounded changes; §5.31 31h9 says the added rows reorder data like a seed change. kit35 was a single-change kit (PREREG_kit35). Token exposure and optimizer steps per arm are not reported. Open: label every remaining recipe comparison as a bundled recipe effect. |
| 7 | Correct and unify the statistics | **ACCEPT** (fixed in part) | Fixed: one-sided tests disclosed with their prereg (§5.33, §4a); §2 lists the exceptions; the MTP pair count explained (§5.23); the 3-seed protocol stated as not followed; the "11–16 points" claim withdrawn (§7); "noise" reworded in §2; the "minimum detectable effect" in §5.36 restated as a rejection boundary. Open: multiplicity families across the paper, intervals for paired differences, explicit non-inferiority margins for "no harm". |
| 8 | Independent validation of explanation fidelity; recompute the prose control | **ACCEPT** (open) | §2 now states that the author-made back-translation is not independent and that 46 worlds test one program. §4 now says the prose target is "not certified" because the 74 % control predates the §5.15 fix. Recomputing the control and blinded back-translation with agreement are open. |
| 9 | Architectural baseline: the model's extracted facts → solver, against its own verdict | **DEFEND** in part (two post hoc tests), **ACCEPT** for the rest | **I3′:** `RESULTS_I3.md` addendum (vi-mcp z11-integration, `research/z11_integration/i3_reader_solver.py`). The model's own fact lines solved by the seed give 315/321 (98.1 %) against 245/321 for its own verdict, paired 74:4; now in §4a. **Kit 37** (added 29.11.2026, §5.36): `reader_solver_k37.py` on the stored answers, step [09] of the P2 examiner artifact. The solver path repairs every R world in the deciding runs (25 → 40 and 26 → 40; 15:0 and 14:0; 35-S43 25 → 39) and gains on B1 (+6, +14) and B4 (+5, +8). It cannot help B2 (0 either way: a reading failure) and loses a few B5 worlds where the model was right despite wrong facts (27 → 22, 28 → 26). Both tests are post hoc and data-informed. Open: a pre-registered comparison on fresh items, and token cost and latency of the two paths. |
| 10 | Reconcile the manuscript | **ACCEPT** (fixed in part) | Fixed: the 1.7B count (three: runs 16, 18b, 20b), "nineteen runs", "three" → "four" rules (§5.12), run 13R finished (§5.28), 1.3.0 runs named (§6.8), the stale §7 seed protocol, references 54 and 93. Open: one authoritative run table and the title's "Thirty" (see §5). |

## 2 Should-fix items

| Item | Answer |
|---|---|
| §5.36 vocabulary-matched structural controls, several renderings, human-written cases, clustered uncertainty | **ACCEPT** (open). §5.36 already names that new words and structure are not separated. Kit 38 does not add these controls. |
| Per-duty and per-source-count performance | **ACCEPT**, partly done. §4a now gives all four source-count cells (0: 1/1, 1: 4/4, 2: 216/233, 3: 24/83). `RESULTS_I3.md` has the error classes per duty. Not done for the synthetic sets. |
| Token cost, latency and memory | **ACCEPT** (open). Only throughput figures exist (§5.18; kit38's 46 s per item on an RTX 3060 in the calibration, then 2.74 h, 2.74 h and 2.34 h per adapter in the main run, RESULTS_kit38). |
| A format-compatible baseline for "base model scores 0" | **ACCEPT** (open). The base model's 0 is not separated from failing to emit the schema. |
| §5.33 grading protocol for knowledge answers | **DEFEND** in part. The judges, blinding and key handling are in `PREREG_Z11.md` and `RESULTS_Z11.md` (z11-integration). The paper only summarises them. **ACCEPT** that the paper should state the rubric and disagreements. |
| Move §5.29 analogies and the tiny-model studies into bounded subsections or an appendix | **ACCEPT** (open). |
| Replace the chronology with methods, results, limits and discussion; keep the audit trail separately | **ACCEPT** (open). This is the largest editorial change. |

## 3 Citation audit

| Ref | Examiner's finding | Answer |
|---|---|---|
| [17] RuleTaker | The 81 % flip is descriptive and binary, not a validation threshold for structured verdicts | **ACCEPT** (fixed, §5.36): the threshold is called a description, and the binary-vs-structured difference is stated. |
| [9] ProofWriter | 93.9/44.6 is implication enumeration; 89/14 not verified | **ACCEPT** (fixed). Verified 29.11.2026, https://arxiv.org/html/2012.13048: Table 7, D5, CWA, exact set match, All-At-Once 44.6 vs Iterative 93.9. **The 89/14 was our error.** The numbers are Table 6's verification rates of the all-at-once model at depth 5, trained on D5 (89.3) vs D3 (13.8), not an iterative vs all-at-once comparison. Corrected in §5.14 with a note, §5.7 qualified. The unseen-depth proof table (Table 5) is an image, so its values were not quoted. |
| [2] Allen-Zhu & Li | Does not establish that knowledge absent from targets is unextractable | **ACCEPT** (fixed, §5.8). Verified: the abstract says knowledge "may be memorized but not extractable" without augmentation, in a pretraining + QA fine-tuning setting. §5.8 now states our observation as a finding about these runs. The uses in §5.2 (probe design) and §5.13 (augmentation helps extraction) stay; **DEFEND**. |
| [6] Exposure bias | The quadratic upper bound is a worst case, not a law here | **ACCEPT** (fixed, §5.5). Verified: Eq. (14) Tε ≤ R ≤ T²ε, "the upper bound assumes the worst-case scenario". |
| [7] NAF-Bench | Add the 44-item size, WFS, and the transfer caveat | **ACCEPT** (fixed, §5.6). Verified: 44-program WFS set; 91 % is gemma-3-4b, 93 % qwen2.5-7b; "does not transfer to an unseen abstract framing (30/44→28/44)". |
| [12] Arithmetic | Supported for addition only | **ACCEPT** (fixed, §5.7): "addition … one experiment, not arithmetic in general". |
| [13] Scratchpads | A precedent; novelty must lie elsewhere | **ACCEPT**. See §6 below on novelty. |
| [14] Reversal curse | "Not automatically", not impossible | **ACCEPT** (fixed, §5.8). |
| [16] Deliberative alignment | Supported; does not show faithful mediation here | **DEFEND**. §5.8 already ends "Recitation did not turn explanation into recall", and mediation is what kit 38 tests. |
| [24] RL capacity | pass@k is not a mathematical ceiling | **ACCEPT** (fixed, §6.4). |
| [52] Seed variability | Does not justify calling every difference below ~10 items noise | **ACCEPT** (fixed, §2). §4a already said "not evidence for a recipe effect", which is the defensible form. |
| [54] CoT distillation | Placeholder entry; discuss the format finding | **ACCEPT** (fixed). Verified: Chen et al., "Unveiling the Key Factors for Distilling Chain-of-Thought Reasoning", Findings of ACL 2025 per the arXiv comments. "CoT format significantly impacts LLMs but has minimal effect on SLMs" is now discussed in §5.19 against our larger format effects. |
| [57] RFT | Does not refute weighting solver-critical tokens in general | **DEFEND**. §5.23 says only that our tiny-model result "agrees with [57] and [59]", and it calls the solver-critical-token idea a hypothesis, untested. |
| [60] Upsampling | An extrapolation | **DEFEND**. Already marked as a hypothesis in §5.23. |
| [81] SILO | Supported | **DEFEND**. No change. |
| [84] Learning to reason from data | Does not identify a unique mechanism | **DEFEND**. §5.36 says "fits", not "is caused by". |
| [85] Constitutional AI | Solver agreement measures compliance with the formalisation | **DEFEND**. §4a already says "only what the seed formalises can be checked". |
| [88] Faithfulness to intermediate structures | The causal account is untested until the intervention study runs | **ACCEPT**. Kit 38 is that study (frozen PREREG_kit38, vi-mcp-sr 744ec638). *Update 29.11.2026:* the main run is complete for all three adapters; see the kit 38 section below. It measures counterfactual edits only, with no correction arm. |
| [90] Disguised accuracy | Must separate instruction-following, intervention validity and mediation | **ACCEPT** in part. Kit 38's identity gate (10/10 per adapter on the RTX 3060) checks intervention validity for the model's own block only. Instruction-following vs mediation is not separated: the frozen prereg names the prefix shift as a limit. |
| [1] AbstentionBench | A different construct | **ACCEPT** (fixed, §1). |
| Unnumbered 2502.12143 | Add a bibliography entry | **ACCEPT** (fixed): reference 93. Verified title and authors on the abstract page; venue not stated there. "Not verified for this policy" is added in §5.17. |

## 4 Statistical and numerical points

| Point | Answer |
|---|---|
| §5.33 one-sided p (0.0039; 4.3e-10) "silently" | **DEFEND** + disclosure fixed. One-sided was pre-registered: `PREREG_Z11.md` line 89, "exact one-sided sign test on the discordant pairs", frozen in z11-integration cb7e2f42 (sha256 d6c69e09…). `RESULTS_Z11.md` lines 53 and 147 say "one-sided". The paper now says so, with the two-sided values (0.0078, 8.7e-10). |
| §4a majority shortcut p < 10⁻⁵⁰ cannot be reconstructed | **DEFEND** + table added. `RESULTS_I3.md` (z11-integration) gives the paired counts: model only : baseline only 206:8 (majority) and 244:0 (naive count). Exact one-sided sign test, Holm over two, as registered (`PREREG_I3.md` line 59, frozen c9f091e9): p = 3.8·10⁻⁵¹ and 3.5·10⁻⁷⁴; recomputed here (two-sided 7.5·10⁻⁵¹, 7.1·10⁻⁷⁴). Now in §4a. |
| §4a the CI includes 80 % | **ACCEPT** (fixed): the registered criterion is the observed score; the interval does not show accuracy below 80 %. |
| §4a five worlds outside the 2/3 stratification | **ACCEPT** (fixed). `RESULTS_I3.md`: 0 unchecked sources 1/1, 1 unchecked 4/4. Now in §4a. |
| Zero invented certainties is not a zero rate | **ACCEPT** (fixed, §4a): one-sided 95 % upper bounds 2.7 % (0/110) and 4.2 % (0/70); not pooled across seeds. |
| "Minimum detectable effect" is a rejection boundary | **ACCEPT** (fixed, §5.36). The frozen PREREG_kit38 uses the same term with the same content (6:0, 8:1, 10:2). Its decision rule does not depend on the name, so the frozen file is not changed. |
| §5.23 MTP: twelve pairs vs ten seeds | **ACCEPT** (fixed). The MTP arms used seeds 0–2 at two ratios for two MTP sizes, 3 × 2 × 2 = 12 pairs (vi-mcp-scratchlm `docs/LLM_FROM_SCRATCH_PAPER.md` §4.5, lines 325–338). The ten seeds belong to the E1–E3 grid. |
| Second-seed 6:1, p 0.125: failure to reject is not invariance | **DEFEND**. §5.36 reports it as "smaller", not as "no effect". |
| 15/16,636 is a row-level frequency | **ACCEPT** (fixed, §4a). |
| Illustrative independence calculations | **DEFEND**. They are marked "estimate" or "if … independent" in §5.5, §5.9 and §5.10. |
| All other recomputed p-values | Confirmed by the examiner. |

## 5 Internal inconsistencies

| Location | Answer |
|---|---|
| Title/abstract: "Thirty", "nineteen", 1.7B "twice" | **ACCEPT**. "Nineteen" and "twice" are fixed (three 1.7B runs: 16, 18b, 20b, per §3). The title's "Thirty" is left until the accounting table exists. **CANNOT VERIFY** a definitive count from the paper alone: §5.26 says "Runs 33–33c" without describing 33 and 33b. |
| §1 vs §4: one run must meet all targets | **ACCEPT** (fixed, §4): no single run has been shown to meet all targets at once (run 22 misses language at 93 %; 97 % is run 24's). |
| §§4, 5.15: the 74 % prose control predates the fix | **ACCEPT** (fixed): "not certified" in the §4 table and in two §4 sentences. Recomputation is open. |
| Invented-certainty denominators | **ACCEPT** (open). See must-fix 5. |
| §5.28 "running" vs §5.31 finished | **ACCEPT** (fixed). |
| §6.8 "all runs use 1.2.0" | **ACCEPT** (fixed): 13 and 13R are 1.3.0. |
| §7 one seed / three-seed protocol | **ACCEPT** (fixed): the protocol is stated as not followed, and the second seeds are listed. |
| §5.12 "three rules", four listed | **ACCEPT** (fixed). |
| Denominators 322 and 644 | **ACCEPT** (open). 322 = 7 blocks × 46 worlds (§2). 644 = 2 × 322, consistent with "both forms" in §5.26. The second prompt form is not defined in the paper; that is to be written from the kit builder. |

## 6 Methodology and novelty

- **Adaptive evaluation, bundled interventions, seed and hardware.** **ACCEPT**. These are must-fix 4, 6 and 7. The §5.34 sentence is
  reworded as the examiner asked.
- **Intermediate text is not mechanism.** **ACCEPT**. §5.32's last sentence already says the trace is "explanation, not mechanism"
  until a test. Kit 38 tests mediation with the prompt held fixed.
- **Pressure is confounded with held-out wording.** **DEFEND** as already named in §5.9 and §6.2. **ACCEPT** the factorial design
  (pressure × wording, plus valid new evidence) as open.
- **Real evidence.** **ACCEPT**. I3′ maps real provenance into the seed's schema and is not an end-to-end test (`RESULTS_I3.md`
  Limits).
- **Novelty.** **ACCEPT**. The individual techniques have predecessors: facts first, scratchpads, step-wise traces, formalise-then-solve
  and counterfactual tests ([7, 9, 12, 13, 17]). What may be distinct is their combination with a four-valued deontic policy at 0.6B,
  scored exactly by the solver. The paper should say so in one place (open).

## 7 Related work the draft misses

**ACCEPT** all seven:
- FaiRR (ACL 2022);
- Logic-LM (Findings EMNLP 2023);
- LINC (EMNLP 2023);
- LESS (ICML 2024);
- TRAK (ICML 2023);
- Data Shapley (ICML 2019);
- DoReMi (NeurIPS 2023).

None was added in this round. The paper's rule is that every reference is read for the work, and they have not been read yet.

LINC and Logic-LM are the direct comparators for the reader + solver baseline (must-fix 9). LESS, TRAK, Data Shapley and DoReMi are the
comparators for the missing learned data-selection experiment (must-fix 2). The comparison matrix (inference-time solver, proofs,
semantics, distribution shift) is open.

## 8 What would raise the grade by one step, and does kit 38 answer it?

The examiner, verbatim: "To rise one grade to **cum laude**, the chapter needs a coherent bounded contribution, an independently
executable evidence package, corrected statistical reporting, and fresh replicated evaluation of its principal claims. A focused
comparison of generated reasoning against learned parsing plus solver execution would clarify the actual contribution. If learned
relevance selection remains part of the claimed outcome, a controlled downstream training experiment must demonstrate its benefit."

| Condition | Status after 3464aebc | Does kit 38 answer it? |
|---|---|---|
| Coherent bounded contribution | In part: the abstract is bounded and §1 has a scope. The consolidated rewrite is open. | No. |
| Independently executable evidence package | Open. The parts exist with hashes; publishing is the user's decision. | No. It adds one more hashed prereg, items and scorer (vi-mcp-sr 744ec638). |
| Corrected statistical reporting | In part: the sided tests, counts, bounds and stale protocol are fixed. Multiplicity families and non-inferiority margins are open. | No. |
| Fresh replicated evaluation of the principal claims | Open. | No. Kit 38 reuses the kit 37 worlds and the existing adapters. |
| Generated reasoning vs parsing + solver | Two post hoc instances: I3′ (315 vs 245 of 321, §4a) and kit 37 (R 25 → 40 and 26 → 40, B1 +6/+14, B2 unchanged at 0, B5 −5/−2; §5.36). A pre-registered test is open. | **In part.** E4 forces the gold Facts block on the B2 prompt, so it separates reading from derivation for B2. E1/E2 test whether the verdict follows the model's own block, which is the mediation question behind this comparison. Kit 38 does not run a solver on the model's facts. |
| Learned relevance selection | Removed from the claims (§1 Scope). | No. |

Kit 38 answers the methodology point "intermediate text is not demonstrated mechanism" and the [88]/[90] items. It does not answer any
of the four grade conditions by itself.

The reader + solver count on kit 37's existing answers was done on 29.11.2026 (§5.36, labelled post hoc). The next step toward the
comparison the examiner names is a pre-registered version of it on fresh items.

**Evidence package (must-fix 3), added 29.11.2026.** A local examiner artifact exists for the kit 34–38, I3′ and Z11 sections. It
holds the plans with a chronology, the code, item-level results, the synthetic data in full, and `reproduce.sh` with expected
hashes. Of 37 cited number groups, 29 regenerate offline and 8 do not, each with its reason. It is not published; that is the
user's decision.

---

# Round 2: Codex's ruling (grade: rite, unchanged) and what was done

- **Ruling:** `RULING.md`, sha256 00a403b3…, 29.11.2026. It reviews the paper at 3464aebc and this response at 3f3f3caf.
- **Corrections:** commit 608de269, paper sha256 6c440158….
- **Earlier the same day:** the kit 37 reader + solver count went in at 18c86d81, after the ruling's paper version.

## New problems the ruling found in the revision (all nine)

| # | Problem | Answer |
|---|---|---|
| 1 | §4a "errors lie in the derivation …, not in its reading" overstated | **ACCEPT** (fixed, 608de269). Replaced by the examiner's wording: 70 of the 76 verdict failures occur despite exact fact extraction, and solver execution substantially improves verdict accuracy on this test. |
| 2 | Holm: the naive-count p was printed raw as if adjusted | **ACCEPT** (fixed). Raw and Holm-adjusted values are given for both sidednesses: one-sided 3.8·10⁻⁵¹ and 7.1·10⁻⁷⁴ adjusted, two-sided 7.5·10⁻⁵¹ and 1.4·10⁻⁷³. The correction is stated. |
| 3 | Sidedness convention incomplete; §5.30 1:0 "p 0.5" unlabelled; a post hoc one-sided test | **ACCEPT** (fixed). §2 now lists kit35 H-K1/H-K2 as registered one-sided tests (PREREG_kit35, lines 29–30, "exact one-sided McNemar"). §5.30 gives one-sided 0.5 as registered and two-sided 1.0. §4a gives the post hoc reader + solver test two-sided (1.0·10⁻¹⁷). §2 states that post hoc comparisons are two-sided. |
| 4 | Outcome exactness contradictory inside §4a | **ACCEPT** (fixed). §2 has a new "Units and terms" list: world_exact = verdict exactness; facts, trace and joint are separate. The RuleTaker sentence now uses the same definition. |
| 5 | Abstract headlines not bounded | **ACCEPT** (fixed). (1) "gave the largest effects we measured (the factors were never compared in one controlled design)"; (2) "In these runs the model recited the seed only once it was a training target"; (3) "the dominant error was omission", with run 19 named a bundle of four changes. The bound sentence is now stated per test: synthetic sets, the 0.6B-only recipe with 1.7B on earlier kits, and I3′ as mapped provenance. |
| 6 | Kit 38 status differs between response and chapter | **ACCEPT** (fixed in 18c86d81 and now completed). §5.36 records the calibration (10/10 per adapter). The main run's result is in the kit 38 section below. |
| 7 | The response said kit 38 "answers" mediation; the confound was "avoided" | **ACCEPT**. §5.36 now says the solver target *reduces* the accuracy confound and does not separate prefix-following from faithful mediation. "Answers" in §8 of round 1 should have read "addresses (by design)". With the main run now in, see the kit 38 section for what it does and does not show. |
| 8 | "On both training seeds" included the single-seed SYN-HO result | **ACCEPT** (fixed). SYN-HO now has its own paragraph, "On one training seed only". |
| 9 | Non-rejection turned into "seed noise" and "no harm" | **ACCEPT** (fixed). §5.20: "cannot be attributed to the format … That does not show it was noise either". §5.31: "no difference was detected … not evidence of no harm, no non-inferiority margin was set". The same applies to the §3 row "22 seed 43", the abstract's run-35 sentence and §6.13 ("does not show that kit35 has no effect"). |

## Other PARTLY / MAINTAIN items fixed in 608de269

| Ruling | Fix |
|---|---|
| [24]: §5.10 generalises "rather than beyond it" | Scoped: "In [24]'s experiments, RL raised pass@1 towards … pass@k". |
| [52]: stronger seed-noise conclusions survive in the abstract, §3, §5.20 and §6.13 | All four reworded (see #9). |
| [13]/novelty: the consolidated statement is unwritten | New "Contribution and novelty" paragraph in §1: the predecessors are named, and the contribution is stated as bounded policy approximation plus its failure tests. |
| §4 explain-item row "yes, block-wise" | Now "no: the whole seed in one answer fails (15/46); block by block 46/46". |
| §7 heading and blanket "one training seed per configuration" | "Mostly one training seed per configuration" in both places. "One seed (kollektiv)" now reads "One policy package". The seed/training-seed terms are defined in §2. |
| Invented-certainty denominators (193, 535) | **PARTLY**. The unit is now defined from the scorer (`phil_score.py`, `vi_mcp/finetune.py` around lines 890–902): statement–answer-predicate pairs whose gold value is not firm, summed over the judge sets scored in that run. Which sets enter 193 and 535 is not recorded in the stored reports, and the paper says so. |
| 644 undefined | Defined: 7 blocks × 2 prompt forms (`explain_seed_part`, `explain_seed_part_tagged`) × 46 worlds. Counted in kit34's `eval/eval.jsonl`. |
| Malformed-output handling | Defined in §2: a budget hit is wrong; any other output is parsed as it is, and a missing predicate or duty makes it wrong. |
| MTP: 12 comparisons not independent | Stated: they share seeds and initialisations; the sign test is descriptive. |
| §5.5 infers faster-than-independent accumulation | Narrowed to the whole seed vs the independence product; the general length–error relation is "not measured". |
| Format-compatible base baseline | **PARTLY**. §3 now says the base model does not write the answer schema, so schema failure and task failure are not separated. A format-compatible baseline was not run. |
| §5.33 grading protocol | Added from `PREREG_Z11`: rubric, budget and abstention handling, fresh blind subagents per 20 questions, seeded order, separate key. Agreement with run 3's grades is 98.3 % (κ 0.88 / 0.96); two passes give κ 0.91 / 0.85. The same-family judge is a named limit. |
| Related work (FaiRR, Logic-LM, LINC, LESS, TRAK, Data Shapley, DoReMi) and the comparison matrix | **Added** to §4a, with references 94–100. Each paper's arXiv HTML was read on 29.11.2026: abstract and main sections, the rest only via a model summary, which is not quoted. Titles were checked on the abstract pages. The matrix covers RuleTaker, ProofWriter, FaiRR, Logic-LM, LINC, NAF-Bench and this chapter: solver at inference, proof/trace, semantics, distribution shift. |

## The "to reach cum laude" list, item by item

| Requirement (verbatim summary) | Status after 608de269 |
|---|---|
| Consolidate around bounded policy approximation; remove universal claims; reconcile contradictions | **In part.** Universal headlines are bounded, a contribution statement is written, and the listed contradictions are fixed. The restructuring of the laboratory diary into methods → results → limits with an appendix chronology is **not done**. It is the largest remaining edit. |
| Examiner-accessible executable package | **Built, not yet handed over.** A local examiner artifact (29/37 cited number groups regenerate offline, byte-identical; 8 not, with reasons) exists. Giving it to the examiner is a data copy and waits for the user's decision through the coordinator. |
| Locked test with an independent world sampler, held-out constructions, replicated training runs | **Not done.** It needs new training runs and a new sampler, which is a new experiment and the user's decision. |
| Define metrics and denominators; correct Holm and sidedness; multiplicity families; replace noise/equivalence claims | **Mostly done** (see above). Open: an explicit multiplicity family per section, and intervals for paired differences. |
| Generated verdict vs extracted facts + solver, with costs; independent prose validation and the corrected control | **In part.** There are two post hoc comparisons (I3′; kit 37). Costs, a pre-registered version, the corrected prose control and independent back-translation are open. |
| Related work and comparison matrix | **Done** in 608de269. |

## Kit 38 main run (pre-registered; frozen PREREG_kit38, symbolic-regression 744ec638)

- Answers: RTX 3060, vi-ft-kits 67f789a (run 34, sha256 9169d420…) and 36b102d (run 35, 7e607073…), 220/220 each, all stopped.
- Answers of 35-S43 (seed variation): vi-ft-kits ef0aba4, d9591710…, 220/220, all stopped.
- Scorer: `score_k38.py` a80302f1…, three-run output `scores_kit38.json` 01c77367… (18:06:31 UTC). The run 34/35 blocks are identical to the earlier two-run scoring. Full record: symbolic-regression `docs/RESULTS_kit38.md` (ed69c6f0).

| | run 34 | run 35 | 35-S43 | frozen rule |
|---|---|---|---|---|
| identity gate (CALF = CAL) | 10/10 | 10/10 | 10/10 | ≥ 9/10 → valid |
| C | 40/40 | 40/40 | 39/40 | (descriptive) |
| E1: block / prompt / neither | 37 / 2 / 1 | 33 / 7 / 0 | 34 / 4 / 2 | ≥ 30 block in both → **block-mediated** (descriptive) |
| E2: j only / i only / both / neither | 40 / 0 / 0 / 0 | 40 / 0 / 0 / 0 | 40 / 0 / 0 / 0 | **block-mediated** (descriptive) |
| E3 world_exact; author named | 0/40; 39/40 | 1/40; 37/40 | 0/40; 40/40 (McNemar 39:0) | McNemar C vs E3 40:0 and 39:0, author ≥ 30/40 → **H-A supported** |
| E4 (gold block on B2) | 40/40 | 40/40 | 40/40 | ≥ 34/40 in both → **B2 is a reading failure** |

What it shows and does not show:
- When the model's Facts block is replaced, the verdict follows the replacement in 33–40 of 40 worlds. The prompt wins in only 2–7.
- This is a counterfactual (CNF-type) intervention. It does not show that the model's *own*, unforced blocks always mediate. Kit 37 had right verdicts with wrong blocks (B5) and wrong verdicts with right blocks (R). It also does not separate prefix-following from faithful use: the frozen prereg names the prefix shift as a limit.
- Post hoc, not registered (`posthoc_e3_author.py`, RESULTS_kit38 Part B1): in E3 the Facts block never contains an author for the statement (0/40 in all three runs), yet the verdict names one in 39, 37 and 40 worlds. Run 34 / run 35 / 35-S43: another statement's author only 25 / 24 / 32; both that and the removed author 7 / 6 / 7; the removed author only 0 / 1 / 0; neither 7 / 6 / 1. So the author is supplied in the derivation, mostly from a neighbouring statement's author, not in the reading. Mechanism candidates (a copy from context [101], a shallow binding heuristic [62]) are hypotheses.
- *Correction (29.11.2026).* The earlier version of the bullet above said "the removed author in only 7 … in 32 and 30 the author of another statement". The counts were right, but the two groups overlap and the "neither" worlds were missing. The paper's §5.36 carries the same correction.

## Restructuring (examiner: "replace the laboratory chronology with a consolidated argument"), 29.11.2026

Status: **done in three steps.** No data was changed. Part II's section numbers are kept, so every reference from this disputation
and from the examiner artifact still resolves.

| Step | Commit | What |
|---|---|---|
| 1 | 1a842c19 | §1b *Consolidated findings* F1–F10, each with its evidence, a confirmatory/exploratory status and its bound |
| 1b | b35f555e | §5.36: the kit 38 result for runs 34/35 (frozen rule), its limits, and the post hoc source of the E3 author |
| 2 | a3ce519d | **Part I**: §1, §1b, §2 and a new **§R "Results by question"** (R1–R8, with a shared limits list). **Part II**: the chronological laboratory record, §3–§7 unchanged. |
| 3 | a1e50d79 | One consolidated abstract (bounded approximation; the three pre-registered failure tests; the post hoc reader + solver result; the scope). The dated header and the earlier abstract are moved verbatim to Part II §A0. |

What is still open:
- Part II keeps superseded readings, each with its correction in place. That is deliberate: it is the audit trail the examiner asked
  to keep separately.
- §6 (open points) and §7 (threats) are still in Part II. §R ends with a summary of the limits, which points to §7.


# Round 3: Codex's ruling (grade: rite, passed) and what was done

- **Ruling:** `RULING.md` of round 3, sha256 952077ac…, on paper 43ea3230… and examiner artifact `SHA256SUMS` 028093d0….
- **Reproduction:** all 30 expected outputs byte-identical; 188/188 checksums pass. The examiner's own recount is in
  `examiner_checks.py` / `.json`.
- **The four defects, fixed in one revision:**

| # | Defect (ruling) | Answer | What was done |
|---|---|---|---|
| 1 | §4: `score_k36.py`'s invented-certainty counter is a constant zero | **ACCEPT** (fixed) | `score_k36.py` sums `v.get("invented", 0)`, but `philosophy_train.score` returns only right/wrong/missing. The new `score_k36_v2.py` (symbolic-regression 379ffde0) counts a firm value where gold is none or not firm, the definition of §2 and of `phil_score.py`. Its test injects an invented certainty, an extra subject and a budget answer into 28 items: ALL OK, and the old counter stays 0 on the injected case. On the shipped answers: 0/110, 0/110, 0/70, as the examiner's recount found. `score_k36.py` stays unchanged because PREREG_kit36 pins it; step [16] of the artifact runs v2. §2 and §4a are corrected. The earlier pair counts x/400 … x/535 come from `phil_score.py`, whose counter works (since vi-mcp bb0c09ea), but their answers are not in the artifact. They are now marked as records, not reproduced results. |
| 1b | §4: no budget exclusion and no extra-subject check in `score_k36.py` | **ACCEPT** (fixed) | v2 makes both explicit. No world count changes on these answers: 0 extra subjects, and one budget answer (35-S43, pressure_heldout) that was already not exact. Named in §4a. |
| 2 | §4: `train_counts_p2.py` counts the resource of `verified(R, S)` as a statement | **ACCEPT** (fixed) | Statement argument corrected. Step [10] now gives 1,813 / 15,171 statements and 0 / 39 without an author, as the paper and the examiner state. REPRODUCE group 31 is R\*. |
| 3 | §2: `RESULTS/kit35_syn/SHA256SUMS` fails (7 missing, 1 mismatch) | **ACCEPT** (fixed) | Kept as `SHA256SUMS.as-pushed` (= symbolic-regression 2d7ac287). Rebuilt over the 5 shipped files (5/5 OK). `CORRECTION.md` names the missing files, the mismatch (26e76ede listed, f24cb4e8 committed) and the unrecorded cause, with a hypothesis. |
| 4a | §3: §5.35 "occurs 182 times" | **ACCEPT** (fixed) | 182 rows contain "is not measured" (judge 139, pressure 43); the full sentence occurs 119 times. Both counts come from step [10]. |
| 4b | §3: abstract and §R4 "repairs every world" | **ACCEPT** (fixed) | Restricted to the deciding runs (40/40 each), with 35-S43 39/40 stated. Also in this file, §1 item 9. |
| 4c | §3: REPRODUCE groups 18, 19, 31 are reproducible | **ACCEPT** (fixed) | 18 and 19 come from the new `paired_counts_p2.py` (step [16]): +0/−6, p 0.03125; +1/−4, p 0.375; Speaking pooled 12:1, p 0.00342. These equal the examiner's recount. 31: see item 2. Inventory: 35 of 40 groups reproducible (28 R + 7 R\*), 5 N. |

- **Chronology (ruling §5), fixed in the artifact's `PLANS/CHRONOLOGY.md`:**
  - The I3′ freeze "09:23:56" (UTC) and "10:23" in RESULTS_I3 are the same commit: 2026-11-25T10:23:56+01:00, local time CET.
  - The Z11-2 note "all data after both commits" is corrected: the pool and split (08:15:57Z) came between the freeze (08:14:05Z)
    and A1 (08:22:52Z). All answers came after both commits.
- **Examiner artifact after this revision:** `SHA256SUMS` sha256 d0ea716a7eea12198b8c8cbffa940ade243a90267c4f2eecc37d73ced170c948
  (193 files). `reproduce.sh` runs steps [01]–[16], exit 0, and `EXPECTED.sha256` is 33/33 OK. Only `10_train_counts_p2.json`
  changed against round 3, by design; three outputs of [16] are new. The gate is clean, with 0 pycache.
- **Still open** (the ruling's §5–§7, not part of this revision):
  - the categorical template-mechanism wording (§R2, §5.36) and the causal seed-noise wording (§4a, §5.34);
  - B6's exploratory status in F2;
  - Z11's amendment labels;
  - the run inventory.
- **Cum laude items 1 and 4** (a locked evaluation; a pre-registered reader+solver comparison with costs) are new experiments. A
  proposal for each goes to the user.
