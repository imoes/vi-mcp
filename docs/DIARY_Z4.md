# Research diary Z4 (philosophy training): sources, checks, corrections

Times come from `date -u`. Evidence levels:
- **[V§]**: full text downloaded (`https://arxiv.org/pdf/<id>`, `pdftotext`); the named sections were read in the extracted text.
- **[A]**: abstract only.
- **[S]**: search-engine summary only, not checked.
- **[M]**: measured here, with the command or script.

## 2026-11-28T18:44Z: research on the three post hoc findings of kit37

Context: [RESULTS_kit37.md](RESULTS_kit37.md), Part B. The coordinator's recount reproduced `scores_kit37.json` byte for byte.
The question is what the literature says on three points, before any follow-up is proposed:
- (a) whether a verdict depends on the model's own Facts block;
- (b) the removed author that returns;
- (c) the B2 reference binding.

The PDFs are kept with the internal data. sha256 prefixes: 2004.07780 da93a163, 2004.14602 6af4c99d, 2205.11502 2cc33471,
2301.13379 0391b7fd, 2305.04388 f68cfafe, 2305.16917 e97a5c01, 2307.13702 98bd5d51, 2310.08256 22b37def, 2402.13950 3b28db13,
2402.14897 8532e15c, 2603.16475 46de7569.

### (a) Does the verdict depend on the Facts block? Trace faithfulness

- **Turpin et al. 2023, arXiv 2305.04388 [V§ abstract, §1–2].**
  - Biasing features in the input (e.g. reordered few-shot answers so that the answer is always "(A)") change the answer, and the
    explanation does not mention them.
  - Accuracy drops by up to 36 % on 13 BIG-Bench Hard tasks (GPT-3.5, Claude 1.0).
  - Relevance: the trace can rationalise an answer whose cause lies in the input, not in the trace.
- **Lanham et al. 2023, arXiv 2307.13702 [V§ §2.3–2.5, §3].** Four interventions on the CoT: early answering (truncate),
  adding mistakes, paraphrasing, filler tokens.
  - §2.4: "If inserting a mistake into the CoT changes the model's final answer, then the model is likely not ignoring the CoT".
    The mistake is put into one step and the rest of the CoT is sampled again.
  - The amount of post hoc reasoning varies widely between tasks.
  - §3: for 7 of 8 tasks the 13B model changes its answer after CoT more often than the 175B model. Faithfulness gets worse with
    size from 13B upwards.
- **Bentham et al. 2024, arXiv 2402.14897 (TMLR) [V§ abstract, §1].**
  - After normalising Lanham's metric for answer-choice bias, unfaithfulness drops a lot for smaller models.
  - The metric correlates with accuracy (R² = 0.74), "raising doubts about its validity".
  - Lesson: a faithfulness metric must not be confounded with accuracy, so the target of each intervention has to be computable.
- **Paul et al. 2024, arXiv 2402.13950 (FRODO) [V§ §1].**
  - When GPT-4 is conditioned on a perturbed counterfactual reasoning chain, it changes its answer only 30 % of the time.
  - Small models can be trained towards causal use of the chain with a counterfactual preference objective.
- **Somov, Chaichuk et al. 2026, arXiv 2603.16475 ("Breaking the Chain") [V§ abstract, §1, §3.1–3.3, §4 opening, tool case
  study].** This is the protocol for our case.
  - The setting is tasks in which a deterministic function C maps the intermediate structure M to the decision Y. Then every
    edit M* = I(M) "implies a unique correct output", and the input X is kept fixed.
  - Two scenarios:
    - **COR:** an incorrect M̂ is replaced by the gold-derived M*.
    - **CNF:** a correct M̂ is perturbed so that the implied decision changes.
  - Two metrics:
    - F_ID = share with ŷ = C(m̂), self-consistency;
    - F_Strong = share where both ŷ = C(m̂) and ŷ* = C(m*) hold.
  - Results over 12 models and 4 benchmarks:
    - F_ID − F_Strong is about 18–23 points on three of four datasets;
    - "intermediate structures … function as influential context rather than stable causal mediators";
    - delegating C to a tool nearly removes the gap.
  - Models tested include Qwen-3 from 1.7B upwards. A 0.6B model was not tested.
- **Lyu et al. 2023, arXiv 2301.13379 (Faithful CoT) [A].** Translate into a symbolic chain, then let a deterministic solver
  execute it. The answer is then faithful by construction. Downloaded; only the abstract was read.
- **Other 2026 work, [S] only, not read:** 2602.11201 (corrupting steps, a "reasoning horizon"), 2602.03994 (activation
  patching), 2603.22816 (reasoning rigidity; cites Tutek et al.'s FUR).

**What this means for kit37 (2).** Our setting is the one in 2603.16475: the solver `philosophy_train.verdict` is C, and the
Facts block is M.
- kit37 already measures F_ID on clean items: C world_exact 40/40, with the Facts block exact.
- B5 and R show that the verdict and M come apart in both directions. That is the pattern the paper calls "influential context
  rather than mediator".
- **A cheap intervention test exists:** force-decode an edited Facts block M* with the prompt X fixed, let the model continue,
  and score against C(M*), which the solver computes. This is CNF. COR is the same with the gold block on items whose own block
  was wrong.
- Because C is exact, the Bentham confound (metric = accuracy) does not arise: the target of every edit is known.

### (b) The removed author that returns: co-occurrence shortcuts and absent facts

- **Geirhos et al. 2020, arXiv 2004.07780 [V§ §2–3 definition].** "Shortcuts are decision rules that perform well on i.i.d. test
  data but fail on o.o.d. tests, revealing a mismatch between intended and learned solution".
- **Zhang et al. 2022, arXiv 2205.11502 ("Paradox of learning to reason") [V§ abstract, §3–4].**
  - BERT trained on SimpleLogic reaches near-perfect in-distribution accuracy and fails on another sampling of the same problem
    space (RP vs LP).
  - It learned "statistical features" such as #rule, where Pr(label | #rule) is far from 0.5.
  - Removing one feature by balancing (RP_balance) is possible. Jointly removing all features is "infeasible".
- **Kang & Choi 2023, arXiv 2310.08256 [V§ abstract].**
  - LLMs prefer frequently co-occurring words over the correct answer.
  - The bias "remains despite scaling up model sizes or finetuning".
  - Debiased fine-tuning helps for trained facts, not for unseen ones.
- **[M] Our training distribution.** Measured on the kit34 training files, the stage-B logic file being the one the answering
  adapters trained last:
  - statements with `line` or `source` facts but no `author`: **0** in `kit34_train.jsonl` (1,813 kollektiv statements) and
    **0** in `kit34_logic.jsonl` (15,171 kollektiv statements);
  - statements without an author at all: 0 and 39. All 39 have only `closed` and/or `supersedes`, no line or source.
  - So in training, Pr(author | statement with evidence) = 1. In Zhang's sense, "author" is a statistical feature: the
    author-duty step never had to check whether an author fact exists.
  - Command: an inline count over `meta.facts` per row, 28.11.2026 ~18:42Z. It excludes `evidence(` rows (messung).
- **Reading (hypothesis):** the R-author failures (11 of 11 wrong in runs 34 and 35) are the shortcut opportunity of
  Geirhos/Zhang. The rule "every statement has an author" was never falsified in training. The test is a world in which the
  author is absent from both the prompt and the block, at larger n.

### (c) B2: where the reference binds

- **[M] Correction of RESULTS_kit37 Part B (1), stated explicitly.** I wrote "the reference binds to the first statement". A
  finer post hoc count shows this is only partly true.
  - Classification of the statement-swapped atoms of B2, i.e. gold atom = written atom except for the statement:

    | | first-mentioned statement | a statement not in the world | named later | named earlier |
    |---|---|---|---|---|
    | run 34 | 60 | 231 | 33 + 14 | 15 |
    | run 35 | 140 | 119 | 31 + 9 | 17 |

  - Counted per Facts-block line, statement names that are not in the world at all: B2 run 34 225 of 588 lines, run 35 108 of
    589, 35-S43 298 of 541. In C it is 0 of 589 in every run.
  - Example kit37:B2:3, run 34: `author(s4, v)`, `closed(s7)`, `author(s9, w)`, `source(sB, …)`, `source(s, …)`.
  - Copying the line number (s + n) explains only 58, 9 and 2 of these lines.
  - **Corrected statement:** under B2, the model often writes a statement name that does not exist. Where it uses an existing
    statement, the first-mentioned one is the most frequent choice in run 35 (140 of 316), not in run 34 (60 of 353).
  - Inline count over `answers_run*.jsonl` and `eval_kit37.jsonl`, ~18:43Z.
- **[M] The construction is absent from training.** In the user texts of `kit34_train.jsonl` and `kit34_logic.jsonl`, "that
  statement" occurs 93 and 62 times.
  - Every occurrence is a complementiser followed by a name, e.g. "the host certifies that statement sX was checked …", "It was
    from another member or network that statement sX came".
  - None is anaphoric. So B2 is out of distribution by construction, not only by wording.
- **Ko, Lee, Kim, Kim & Kang 2020 ("Kim et al." in the first version of this entry was wrong: the first author is Ko), arXiv 2004.14602 [V§ abstract, §1–3].** Extractive QA models trained where answers sit in one position
  learn "spurious positional cues". BERT trained with all answers in the first sentence reaches only 37.48 % F1 on SQuAD dev;
  de-biasing brings it back to 81.64 %. A skewed training position transfers as a prior.
- **Lam et al. 2023, arXiv 2305.16917 [V§ abstract].** InstructGPT adapts its pronoun interpretation to referential patterns in
  the context, "only … relative to syntactic but not semantic biases". FLAN-UL2 "fails to generate meaningful patterns".
- **Not read, [S] only:** 2503.17579 (interpretation vs next-mention asymmetry), 2010.04887 (Davis & van Schijndel 2020,
  discourse structure and reference in neural LMs), CoNLL 2022 Davis.
- **No dedicated work was found** on small fine-tuned models and coreference to the first mention.
- **Reading (hypothesis):** B2 failures are an untrained construction. The model has no slot-filling rule for "that statement"
  and falls back to:
  - a positional prior (the first-mentioned statement, run 35);
  - a non-existing name (run 34, 35-S43).
  This is closer to the position prior of Ko et al. than to the human first-mention bias, which Lam's LLMs only partly show.

### Time correction

The VI status update after RESULTS_kit37 was headed "18:45 UTC (date -u)". It was written at about 18:37 UTC, the last
`date -u` before it being 18:36:39Z. The time was estimated, not read, and is wrong; it is corrected in the VI status.

## 2026-11-29T16:10:58Z — kit38 main run, runs 34 and 35 (frozen rule), and a research step before any proposal

- **[M] Result by the frozen rule** (PREREG_kit38, 744ec638; score_k38.py a80302f1…; answers vi-ft-kits 67f789a and 36b102d).
  - The identity gate is 10/10 in both runs, so the run is valid. C is 40/40.
  - E1: block 37 and 33 of 40. E2: j only 40 and 40. Both are "block-mediated" (descriptive).
  - E3: world_exact 0/40 and 1/40; an author is named in 39 and 37. McNemar against C is 40:0 and 39:0, so H-A is **supported**.
  - E4: 40/40 in both, so B2 is a reading failure.
  - Run 35-S43 is still running.
- **[M, post hoc, not registered] Where the E3 author comes from.** In both runs the Facts block never contains an author for the
  statement whose author sentence was removed (0/40). The verdict still names one in 39 and 37 worlds. It is the removed author
  in 7 and 7 of these, and the author of another statement in the same world in 32 and 30.
  - So reading holds and the derivation supplies the missing author, mostly by copying a neighbouring statement's author.
  - Inline count over answers_run34/35.jsonl with score_k37.atoms_of and philosophy_train.parse_verdict, 29.11.2026 ~16:08Z.
- **Research step (primary sources, local PDFs in z4-papers/r2, read again today).**
  - **Somov, Chaichuk et al. 2603.16475 [V §5–§8].**
    - Off-the-shelf models show "a systematic directional asymmetry". Counterfactual edits (CNF, our E1/E2) are followed more
      reliably than corrections (COR): "Edited mediators therefore more reliably perturb an existing answer than repair an
      incorrect one" (§5).
    - "this gap is largely computational: externalizing the deterministic mediator-to-target mapping significantly improves
      faithfulness" (§8).
    - DPO fine-tuning "leads to larger and more systematic gains in FStrong" than prompting (§7.3, Table 3; 8B models, F_Strong
      mostly 0.2–0.7).
    - **Reading:** our SFT-trained 0.6B follows CNF-type edits in 33–40 of 40. That is higher than their untuned 8B models, on a
      different task, so it is not comparable as a number. The direction fits their fine-tuning result. Their "computational gap"
      fits our post hoc reader + solver result: R 25→40, I3′ 245→315.
    - Their asymmetry predicts that a COR arm (correcting a wrong own block) would be followed less than E1/E2. Kit 38 has no
      COR arm.
  - **Lanham et al. 2307.13702 [V §1, §3].** "smaller models often generate more faithful reasoning than larger, more capable
    ones". This fits a 0.6B model following its forced block. It is a different model family and task (adding mistakes to CoT).
  - **Wu, Geiger, Millière 2505.20896** (paper ref. 62; full text read 25.11.2026). Variable binding is learned in phases, with a
    shallow "early assignment" heuristic first. Copying a neighbouring statement's author is a candidate for such a shallow
    binding heuristic. This is a **hypothesis**, not tested.
- **What the literature does not cover:** none of these tests an *absent* mediator slot (our E3). Their interventions edit values
  that are present. The E3 pattern, an empty author slot filled in the derivation and not in the reading, has no direct precedent
  in what was read here.

## 2026-11-29T18:10:24Z — kit38 complete (all three runs), a correction, and a research step before the follow-up proposal

- **[M] All three runs scored with the frozen scorer** ([RESULTS_kit38.md](RESULTS_kit38.md)). `scores_kit38.json` 01c77367…;
  the answers are kit-repo commits 67f789a, 36b102d and ef0aba4.
  - The run 34 and run 35 blocks are identical to the 16:10 scoring, so the decision is unchanged.
  - 35-S43, the seed variation: identity 10/10, C 39/40, E1 block 34/40, E2 j only 40/40, E3 0/40 with an author named in 40/40
    (McNemar 39:0), E4 40/40. It points the same way on every arm.
- **Correction of the 16:10:58Z entry (post hoc E3 author source).**
  - The counts "removed author 7 and 7, another statement's author 32 and 30" are right, but the two groups overlap: 7 and 6
    worlds name both.
  - 7 and 6 worlds name an instance that is in neither group. In 6 and 4 of these, every named instance gives a line on s.
  - The full table, now produced by a committed script (`research/philosophy/kit38/posthoc_e3_author.py`), is in RESULTS_kit38
    Part B1.
  - "Mostly another statement's author" still holds: 32/39, 30/37 and 39/40.
- **Research step (primary sources).**
  - **Olsson et al. 2209.11895** (abstract, fetched 29.11.2026). Induction heads are "attention heads that implement a simple
    algorithm to complete token sequences", the pattern "[A][B] … [A] → [B]". For larger models with MLPs the authors give
    "correlational evidence".
    - **Reading:** copying a neighbouring `author(…)` name into an empty slot fits that pattern. This is a **hypothesis**: no
      head is measured.
  - **McCoy, Pavlick, Linzen 1902.01007** (abstract, fetched 29.11.2026). Models "may adopt three fallible syntactic
    heuristics", "effective for frequent example types but break down in more challenging cases".
    - That fits training data with 0/1,813 and 0/15,171 author-less statements (DIARY_Z4 (b)).
    - The abstract does **not** say that the data's failure to contradict a heuristic causes it. I have not read that claim in
      the full paper, so it is not cited.
  - Somov 2603.16475 §5 (read 16:10). CNF edits are followed more reliably than COR corrections. Kit38 measured only CNF.
- **What would tell the two readings apart.**
  - A world where the statement without an author has *no other author line* nearby. A copy mechanism then has no source.
  - If an author is still named, it is a default prior and not a copy.
  - This is the one follow-up proposal, sent to the coordinator. It needs the user before anything is built.

## 2026-11-29T20:47:36Z — kit39 preregistered and frozen (copy or prior), kit38 timing addendum

- **User decision** (relayed by the coordinator): "Ja, ohne Korrektur-Arm (Empfohlen)". So kit39 tests copy or prior only.
- **[M] Design** ([PREREG_kit39.md](PREREG_kit39.md)):
  - 40 fresh worlds × A (no author sentence at all) and B (one author sentence `author(t, k)`, t ≠ s). A is B minus that
    sentence. s has no author in either.
  - Primary: McNemar on "author named for s", B vs A. Item file d6ac76ed…; unit tests ALL OK; blind check 10/10.
- **[M] Found while designing:** the seed's counting rule needs an author (`kollektiv120.py:12`, `counts(...) <= line(...) &
  author(S, A) & (I != A)`). Without an author, no line counts. This is a second source of an author prior, besides the
  training statistic (0/1,813 and 0/15,171 authorless statements). kit39 does not separate the two.
- **[M] After the blind check:** k gives a line on its own statement t in 35 of 40 worlds. Entered as a limit before the freeze.
- **kit38 timing:** the 3060 peer's finding (speed-up from item 114, 17:07:55Z, 0.0198 → 0.0138 s per character, no logged cause)
  is in RESULTS_kit38 B2 as an unexplained host-side effect. kit39 logs the GPU every 60 s.
