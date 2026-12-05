# Who should learn what? A 0.6B model, a solver and a binder on multi-hop questions and rule induction

*Working paper, vi-mcp research branch symbolic-regression, draft written 21.11.2026 20:33 UTC. Intended as the basis of a BabyLM
workshop paper (non-competition track: language modelling × cognitive science). Every number names its pre-registration or
analysis and the commit that holds it; "exploratory" marks what was not pre-registered. Evidence levels as in EXAPTATION_PAPER.md:
**A** own measurement, reproducible from the files of the examiner artifact (§0.1 says at which level: re-scored, recomputed from
stored flags, or table-verified); **U** own measurement whose per-item outputs are not available — **externally unverified
(aggregates only)**: reported as historical evidence, never as the basis of a conclusion of this chapter; **B** read in the cited
paper; **H** hypothesis. Provenance and status are separate: "(A, exploratory)" is an own measurement that was not pre-registered;
B is used only for literature.*

*Evidence cutoff: 29.11.2026. Each section states the date of its last update; §2.10 and §2.11–2.11.2 are updated to the cutoff,
the other sections carry their own earlier state, marked where it is older. Added after the cutoff, with their own date: Z1 step 1
(§2.12), Z3-F, Z3-F A, the exploratory Z3-F research note, Z3-F B and Z3F-Z13 (§2.4, state 02.12.2026), the Z2-HY CPU arms
(§2.10, state 02.12.2026), the Z2-HY and Z2-TR results with the research and development after them (§2.10, state
04.12.2026), CT S2's Qwen part, seeds 0–2 (§2.11.3, recounted 01.12.2026; an exploratory failure anatomy added and recounted
04.12.2026), and logic core step 2 (§2.13, recounted 01.12.2026). §2.11.1 carries a corrected table number (04.12.2026).*

*Research questions (the sections answer them; the chronology of the work is kept in the research diaries):*
- *RQ1 — Translation: can a small model learn to translate text into facts and goals for a solver, and where does it fail?
  (§2.1, §2.2, §2.6, §2.11, §2.11.1, §2.12)*
- *RQ2 — Induction: does a learned proposer or a symbolic binder find rules more reliably, at what cost? (§2.3, §2.8–2.10)*
- *RQ3 — Derivation: can a small model apply rules itself, and how does that compare with handing derivation to a solver?
  (§2.4, §2.11.1, §2.11.2)*
- *Supporting results: §2.5 (names as retrieval keys), §2.7 (meaning from use).*

*Scope (added 29.11.2026 after the external review P3, docs/DISPUTATION_P3.md): this chapter does not evaluate training-data
selection. No experiment here compares training on examples chosen by the memory server, or by its learned weights, against
random choice, correctness filtering or an established selection method (DoReMi, arXiv 2305.10429; LESS, arXiv 2402.04333; DSIR,
arXiv 2302.03169) under a fixed data and compute budget. The chapter is prerequisite evidence: it shows which jobs a small model
learns from verified examples. Whether a selection beats these baselines is untested.*

## 0 Summary
We built a question-answering and rule-learning system in which a small language model (Qwen3-0.6B, LoRA) translates between
English and logic (paragraph → facts; the question's goal comes from templates induced from training questions, without a
model, §1), the answer-set solver clingo derives, and rules come from search. Over
one week we tested, mostly pre-registered and on fresh data, which of the three jobs — **translating, inducing, deriving** — a model
of this size should be trained for. Bounded to the tested tasks, models (Qwen3-0.6B + LoRA; tiny GPTs of 0.8–4.84 M parameters)
and budgets, the evidence points this way:
1. **Deriving: in the verified set-ups, the models did not apply rules they were given reliably at the tested goals and budgets; the solver does this exactly.** A 0.83 M tiny GPT
   trained on recall plus counterfactual rows does not read unseen rules from its prompt: on unseen rule bodies under trained names
   every arm stays at 0.0002–0.017 faithful, and unseen names or depth 4–5 give 0 in all 40 runs (A, PREREG_Z3_1, pre-registered; the
   result combines 40 per-run scores, of which 24 runs were re-scored from their raw generations and 16 survive as scores only).
   Trained for one epoch, Qwen3-0.6B writes the derivation of depth-7 deductions far less reliably than a clingo program for them
   when the text spells the rules out (300 vs 524 of 600; item 5) (A); with rules only in varied English and a held-out phrasing,
   the registered test of the same comparison did not hold on its primary seed (item 5, §2.11.3) (A). A from-scratch 4.84 M GPT fails its prose-rule gate at 100,000 items (item 5) (A). Earlier and
   later derivation studies point the same way but are **externally unverified (aggregates only)**: R2-small Parts B–H (a tiny GPT
   applies prompt rules in 16.6 % of in-distribution items, 0 % at depth 4–5) and Z3-2/Z3-3/Z3-G (a pretrained 0.6B model reads unseen
   rules in 55.7 %, with 60 training bodies 72.6 %, goal 85 % missed) (U, PREREG_Z3_2/3).
   - **With a clingo program as the output, the goal Z3 is met (Z3-F, pre-registered; recounted within the project, not yet in
     the examiner artifact; §2.4).** The same Qwen3-0.6B + LoRA recipe, trained to write the program instead of the derivation,
     reaches testCFN 1.000 and testI 0.9997 over 5 seeds (per-seed minima 1.0 and 0.9983; goal ≥ 0.85).
     - This is the division of labour, not a model that derives: the model recalls or copies the rules and restates the goal, and
       clingo derives.
     - In testI the generated program is byte-identical across different facts for all 74 goals that occur more than once (all 5
       seeds; exploratory, recounted).
     - Every wrong answer carries a solver signal (error, no answer, several answers). Abstaining on it leaves 0 wrong among
       14,879 answered items (Z3-F A, pre-registered, one-sided 95 % upper bound of the risk ≤ 0.00104 on every file).
     - **The model does not derive its answer itself (Z3-F B, pre-registered, TRANSCRIBES; recounted within the project; §2.4).**
       Asked for its own answer line after the program, it is right in 0.533 (testI) and 0.526 (testCFN) of the items, while clingo on
       its own program is right in 0.9993 and 1.000.
     - **Writing Z13-2's goal atom instead of the large model (Z3F-Z13, pre-registered, CANNOT REPLACE; recounted within the
       project; §2.4).** The level is met (pooled 0.985, CI lower bound 0.978 ≥ 0.97), but the safety bound is not (wrong goals 1.31 %
       of the item-seed pairs, limit 1 %). A parser built from the generator's templates is exact on all 490 template questions.
2. **Inducing: on the verified evidence the binder is not shown to beat a genetic program search; its comparison with a trained
   model rests on unverified aggregates.**
   - **Verified (A).** On 40 blind tasks written by an independent author (default negation, invented helpers, arity 3), binder-G uses
     fewer evaluations than a genetic program search (gp2) on 22 tasks and more on 12 (one-sided Wilcoxon p 0.074; the registered
     hypothesis is not shown). PREREG_binder_g8d was frozen before the binder runs but after all 400 gp2 runs existed; task names and
     comparator medians had been seen.
   - Extending the grammar from those references did not carry over to the next author: on a second blind set binder-G2 is fewer on
     14 and more on 18 (p 0.589), so binder-G ended under the two-failures rule (A, PREREG_binder_g8e).
   - Of the qualifying tasks, 8 of 18 (G8d-1) and 10 of 25 (g8e) fall into reference-form classes outside the binder's grammar. This
     classifies the reference solutions; it does not prove the tasks inexpressible. Two of them are solved anyway:
     mosaic_repeated_colour (g8e, classified (i)) by an equivalent form inside the grammar, and misshelved (G8d-1, classified (ii))
     through a constant workaround, each in all 10 seeds. Another 3 and 6 lie inside the grammar but are lost on the order of candidates
     (SR_BINDER_G8D.md, SR_BINDER_G8E.md).
   - A portfolio of the two engines on a third blind set is **exploratory and scoring-sensitive** (§2.3):
     - under the frozen scorer's reading of the censoring rule, gp2's start phase then binder-G2 then gp2 is fewer on 18 and more on 7
       (Holm-adjusted p 0.0094; binder-first p 0.0247);
     - under the literal reading of the prereg's CENSOR sentence neither holds (p 0.23, 0.073).
   - The goal Z2 (an ordering cheaper than gp2 on 35 of 40 tasks) is missed under both readings: 19 / 18 and 14 / 13 (A,
     PREREG_portfolio_g8f).
   - Z2-HY puts a teacher model in front of the binder on a fourth blind set, g8h (pre-registered; recounted within the project,
     not yet in the examiner artifact; §2.10, state 04.12.2026).
     - Z2 is missed: the teacher-ordered binder TH beats gp2 U on 26 of 40 tasks, and the repair arm of PREREG_Z2_TR on 27. 35 were
       needed.
     - The teacher's samples as an ordering never beat them as a filter (H-HY p 0.966).
     - The best of all five arms per task would reach 29, and 4 tasks are solved by no method.
     - A two-teacher combination counts 35 on the seeds both teacher runs covered, but it was chosen post hoc on g8h and is not
       a test.
   - **Externally unverified (aggregates only; U).**
     - A fine-tuned 0.6B model writes exact rules for 17 / 300 synthetic tasks, and expert iteration does not raise that (17 → 15).
     - The original training-free binder solves 450 / 450 fresh tasks of the trained shapes (5.7 vs 83.7 solver calls), 150 / 150 of two
       new shapes, and 374 / 375 kinship tasks (PREREG_binder).
     - On kit R2's 300 tasks the model's own shapes solve 269 / 300 in 32.7 calls on average; whether that mean is over the 269 solved
       tasks or over all 300 is not recorded. With enumeration added they solve 300 / 300 in 47.0.
     - The learned-proposer / permuted / static / oracle study (§2.3, §2.8) has no shipped per-run outputs except the 400 runs of the
       gp2 comparator with uniform proposals.
   - **What this does not show.** On the verified evidence alone, this chapter does not claim that the binder finds rules more reliably
     than a trained model, or than established ILP systems at matched grammar and resources (§2.8 positions it against them).
3. **Translating: the job the model learned best here — and the bottleneck.** The pipeline answers 70.75 % of 400 fresh 2WikiMultiHopQA questions
   with its own reads and about 94 % with gold facts (A, recomputed from stored per-question flags; §2.1). In 22–23 of the 98
   reading-loss questions a gold object does not occur as a string in its subject's paragraph — a string-presence proxy, not an
   annotation of what is attainable. A dedicated reader (read rows only, demonyms, kin-role contrast) plus a primary-first merge with
   the base model's reads raises this to 75.5 % on a further fresh set (vs 70.0 % for the plain union, 27 vs 5 questions, raw one-sided
   p 5.7e-5, Holm-adjusted 1.1e-4 over the two registered tests; vs the dedicated reader alone 73.5 %, 12 vs 4, p 0.038 raw and
   adjusted; PREREG_R3m) (A, re-scored). Fine-tuning pays exactly here. What is left is recall: of the 44 gold facts missed in the
   38 fresh4 questions classed "missed", 31 are in neither read; one gold-filtered oracle arbiter between the two readers (single-valued relations, token-overlap matching) adds
   0.25–2 points; sampled reads with an answer vote gain 10 questions for 1 lost on development data but rarely produce a missing fact;
   and teachers (8B and 177B, two prompts) stay no-go by their frozen rules (§2.12). A blind second annotation (κ 0.920) shows that
   the coverage measure counted about half not-stated facts; on the corrected measure the teachers read 60–64 % of the facts both
   readers miss, and the loss moves to conversion (merge harm, name binding), not reading (§2.12; correction of an earlier reading).
4. **Names are retrieval keys.** Fixed names make tiny models recall instead of read (H13s g3, exploratory: its base registration was
   never committed and an amendment followed a look at scoring output; trap recall 99.8 / 99.4 / 92.7 % at name doses 100 / 90 / 50 %,
   chance floor 4.6 %); for symbolic retrieval the same property is an asset: looking up the titles
   named in a question and one mention hop finds all gold paragraphs for 90.5 % of questions at k = 4 vs 35.0 % (BM25) and 43.8 %
   (bge-m3; the dense rankings are stored, the embeddings are not) (A). End to end, a reader-guided second hop answers 61.5 % vs 56.75 %
   without it (19 vs 0 questions, p 2e-6), 4.5 points below the gold paragraphs, which fails the registered 5-point non-inferiority
   margin (pre-registered, RAG-1c) (A).
5. **Thinking in clingo needs teaching first.** Untrained, Qwen3-0.6B solves 5 of 100 multi-step deductions by writing a clingo
   program for the solver, against 16 of 100 in step-by-step prose (3 vs 14 discordant, p 0.0127, Holm 0.0509; pre-registered
   hypothesis not shown, opposite direction); 77 of its solver calls fail on syntax or grounding, and the solver's report repairs
   nothing (A, PREREG_CT_S0, §2.11). For this model, prompt and greedy decoding, an untrained solver loop did not pay off; S0
   alone cannot show that formalisation must be trained in general.
   - Trained for one epoch with LoRA, the same model writes the program far more reliably than the derivation: depth 7, 524 vs
     300 of 600, Holm p 1.7e-40, replicated in two more seeds (A, PREREG_CT_S1B, §2.11.1).
   - A 4.84 M model trained from scratch for 5,000 steps shows the opposite (A); its D and GR arms fail the learning guard. The
     two set-ups differ in pretraining, size (about 124×), architecture, tokenizer and training exposure at once, so this does
     not show that pretraining is necessary. It shows that, of the two set-ups tested, only the pretrained one wrote the notation.
   - The task was transliteration, since the text spelled out rules and goal (A, exploratory).
   - 67–91 % of the derivation arm's right depth-7 answers rest on invalid steps (A, exploratory).
   - Prose rules in a 4.84 M from-scratch GPT (CT part A2): the gate, frozen before its own run but after A2-cal and its diagnosis, failed at 100,000 items (13 / 300 valid
     derivations at depths 1–3, 0 / 300 at depth 7). No capacity test was made, so this bounds only the tested size and budget
     (A, §2.11.2).
   - When the rules are only varied English, depth lives in the facts and one phrasing family is held out (CT S2, §2.11.3), the
     registered primary test does **not** hold: on held-out-template depth-7 items, seed 0's program arm is right alone on 22 items
     and the derivation arm on 106 (p 2.2e-14). Seeds 1 and 2 point the other way (174 vs 51, 229 vs 29), which the registered rule
     cannot count. Seed 0's program arm drops the asked property from its answer line under the held-out question phrasing in 503
     of 600 items (H: seed-dependent transfer of that phrasing). Depth itself costs the program arm nothing on trained phrasings
     (600 / 600 at depth 7 in every seed; H4 held). (A)
     - Where the program arms lose on the held-out phrasing (A, exploratory): 188 of the 600 depth-7 items have an inverse link,
       held out as "Turning an A arrow around gives an R arrow." The repair-trained program arm writes that clause without
       swapping its arguments in 204 of 207 clauses in every seed and loses those items. On the other 412 items its first try is
       right on 387, 315 and 295 (seeds 0–2). In most failures the predicate names are right (78–96 %). So the loss is in reading
       one new wording of argument order, not in the solver, the notation or the names (H for the general reading).
6. **Translating text into typed facts from scratch did not reach the gate.** A 5 M parser trained from random initialisation for
   100 M positions fails the pre-registered feasibility gate in all four arms (templates or natural paraphrases × meaningful or
   opaque predicate names); natural paraphrases add 4.3 points on natural test passages, below the registered 5 points, and opaque
   names give no exact parse at all. By the registered reading this is a failure of this parser with these data at this budget, not
   of the architecture (A, §2.13).

### 0.1 Evidence map (what an examiner can check; artifact ~/Dev/data/examiner-artifact/p3_division, README there)
| claim group | sections | package | verification level |
|---|---|---|---|
| CT S0, S1A, S1B, A2 (program vs derivation; gate) | §2.11–2.11.2, §0 item 5 | ct/ | A: all analyses recomputed byte-identically from stored per-item records; checker mutation tests |
| CT S2, Qwen part, seeds 0–2 (01.12.2026; failure anatomy 04.12.2026) | §2.11.3, §0 item 5 | — (branch clingo-think, research/clingo_think/results_s2/; not yet packaged) | A: analysis recomputed byte-identically by the coordinating session from 20 hash-checked per-item files; failure anatomy (z12_anatomy.json) likewise, exploratory; the per-item eval files are on the local data store, not yet in the artifact |
| Logic core step 2 (01.12.2026) | §2.13, §0 item 6 | — (branch clingo-think, research/logic_core/results_step2/; runs in the exchange repository b5f897d; not yet packaged) | A: analysis recomputed byte-identically by the coordinating session from the hash-checked run files |
| T1 teacher measurement | §2.10 | l1/ | A: all 1,278 answered rows re-scored with the solver; teacher re-sampling not possible |
| L1 pilot; L1S2 gate | §2.10 | l1/ | pilot: frozen documents only; L1S2: A, **table-verified** (the gate table aggregates exactly; the loops and checkpoints are absent) |
| L1S3 | §2.10 | — | running, not scored; no evidential weight |
| binder-G (G8d-1, g8e), binder-G2, portfolio g8f | §2.3, §2.8, §0 item 2 | binder/ | A: the four registered results recomputed byte-identically; three runs re-executed field by field. The portfolio is exploratory (two readings) |
| original binder H-BR1–3; kit-R2 SFT / expert iteration / call counts; learned-proposer / control / oracle study | §2.3, §2.8, §0 item 2 | — | **U, externally unverified (aggregates only)** |
| A2: Popper vs gp2 on Popper's own tasks | §2.8 | — | **U** |
| Phase 0: oracle helper ceiling (9 of the 10 registered binder-unsolved g8e tasks × seeds 0–2 = 27 exploratory trials) | §2.8 | — | **U**; the registered denominator (10 tasks × 10 seeds = 100 unsolved attempts) is A from the binder package |
| Z3-1 | §2.4, §0 item 1 | z3_1/ | A: 24 of 40 runs re-scored from raw generations; 16 pod runs survive as per-run scores only; the scores of all 40 combine byte-identically |
| R2-small Parts B–H; Z3-2, Z3-3, Z3-G | §2.4, §0 item 1, §3 | — | **U** |
| Z3-F (goal Z3 with programs as output), Z3-F A (abstention) | §2.4, §0 item 1, §2.0 | — (not yet in the artifact) | **recounted by the coordinating session** from the five stored gen.json files, which match their raw hashes: RESULT_Z3F.json 72fc18fc…, SELECTIVE_Z3F_A.json 1ef1b680… (each scored twice, identical sha) |
| Z3-F research note (fact invariance, testD anatomy) | §2.4 | — | **exploratory**. Recounted by the coordinating session: the anatomy file TESTD_ANATOMY_Z3F.json 940ea091… (run twice with the same sha) and the 74 / 74 fact-invariance count (testI, 5 seeds) |
| Z3-F B (does the model also derive?) | §2.4, §0 item 1, §2.0 | — (not yet in the artifact) | **recounted by the coordinating session** with its own scorer from the five stored gen.json files (raw hashes in scores_z3f/RAW_RESULTS_FS.sha256): RESULT_Z3F_B.json 5e30d111… (scored twice, identical sha) |
| Z3F-Z13 (the Z3-F model writes Z13-2's goal atom) | §2.4, §0 item 1 | — (not yet in the artifact) | **recounted by the coordinating session** on aggregates with its own parser: z3f_z13/test_score.json 59239ab7… (scored twice, identical sha); the per-item test outputs stay off the repository (their hashes are in z3f_z13/test_runs.sha256) |
| Z2-HY CPU arms (gp2 U; binder part of TB) on g8h | §2.10, §0 item 2 | — | counts **recounted** from the runner logs and the raw result files (RESULT_Z2_cpu.md, symbolic-regression) |
| Z2-HY and Z2-TR results; post hoc descriptive findings | §2.10, §0 item 2, §2.0 | — (not yet in the artifact) | **recounted by the coordinating session**: both scorers rerun with byte-identical output (z2hy_result.json 93c75a6b…, z2tr_result.json f0c13ef6…) and every count recomputed with its own code; the oracle, vocabulary and union counts of the research notes recounted too (the union's bootstrap was not) |
| H13s g3 | §2.5, §0 item 4 | h13_g3/ | A, **exploratory**: the analysis recomputed; a seeded 4 of 40 runs re-scored |
| W lab (meaning from use) | §2.7 | — | **U**; not used for any conclusion |
| RAG-0, RAG-1, RAG-1c, reader-guided hop | §2.6, §0 item 4 | symrag/ | A: retrieval recomputed; RAG-1c per-question files and RAG-1's test file reproduce. RAG-1's per-arm files are **regenerated** from the pool reads (the November files were not found); the dense embeddings are not stored |
| Q1 levers, dev400 readers, fresh3 R3r2, fresh4 R3m, Z1 probes and diagnosis | §2.1, §2.2, §2.12, §0 item 3 | z1/ | A, **re-scored** with the frozen scorer from the stored reads (the public 2Wiki dev files are supplied beside the packages) |
| fresh2 development merge (75.25 vs 70.75 %, 21 vs 3) | §2.2 | z1/ | A, **recomputed from stored per-question flags** only: the committed per-question files aggregate to these numbers; the fresh2 R3r reads are lost, so the merge cannot be re-scored |
| Z1 step 1 (fresh5 2×2), base-set audit, blind annotation, coverage v2, conversion diagnosis | §2.12, §0 item 3 | — (not yet in the artifact) | **recounted by the coordinating session** from the stored files: step-1 cells and decision, the audit labels, κ, coverage v2 shares, the diagnosis classes and gold ceiling (rerun, same sha); the name-binding split is post hoc and **not recounted**; the reads are on the authors' machine |
| §2.1 gold ceiling, regenerated (93.75 %; 277 / 98 / 19 / 6; 23) | §2.1, §0 item 3 | z1/ | A, **reproduced**: rebuilt with z1_diag.py and re-scored |
| §2.1 gold ceiling, historical (94.0 %; 278 / 98 / 19 / 5; 22; 21.11.2026) | §2.1 | — | **historical aggregate, not reproduced**: its gold-read builder and per-question file are not preserved; one question differs from the regenerated version |
| PREREG_R3r on fresh2 | §2.2 | — | **U**: the R3r fresh2 reads were lost with a cloud pod |

Commit times are cited from git; they cannot be authenticated from the exported packages, which are not repositories. Interpretation
(§3) uses only rows marked A.

## 1 System
- **Reader:** Qwen3-0.6B reads a paragraph into `relation("Subject", "Object").` lines over the 34 relations of 2Wiki
  (`d0_docs.py`, `q1_read_v2.py`: greedy, no token cap, loop guard). Deployed reader since 22.11.2026 = R3r (LoRA, 0-shot) merged
  primary-first with the base model (2-shot): a base triple is kept only where R3r gives none for that relation and subject
  (`reader_merge.py`, PREREG_R3m).
- **Goal:** the question's goal is a template induced from TRAIN questions (`goal_templates.py`, no model).
- **Solver:** clingo derives the answer (`q1_oracle.py`); kinship rules from Popper on train worlds (`kin_selected.jsonl`).
- **Pipeline levers (pre-registered, PREREG_Q1_levers):** tie-break (shortest contained value) and title anchoring.
- **Metric:** official 2Wiki evaluator v1.1 EM with aliases and demonyms (`official_score.py`, sha 7f9170e9…).

## 2 Results
### 2.0 Each research question: methods, results, answer (added for examiner round 5, ruling §9 item 4)
The sections after this one report each study in full. This section gives the sequence per research question. Results here are
level A only (§0.1); U results are named as such and carry no answer.

**RQ1 — Translation.**
- *Methods.* Qwen3-0.6B readers (base 2-shot; LoRA readers R1-full, kit R2, R3r) read 2Wiki paragraphs into facts. clingo answers,
  and the official 2Wiki EM scores the answer (§1). The confirmatory tests use fresh sets of 400 questions under pre-registrations:
  the Q1 levers (§2.1), R3r2 and R3m (§2.2), RAG-1 and RAG-1c (§2.6). The diagnosis and two probes use the spent sets (§2.12). For
  formal languages, CT compares writing a clingo program with writing the derivation, untrained (S0, §2.11), after one epoch of
  LoRA training (S1B, §2.11.1), and with rules in varied English and a held-out phrasing (S2, §2.11.3). The logic core trains a
  5 M parser from scratch to translate passages into typed facts (§2.13).
- *Results (A).*
  - Tie-break lever 71.0 vs 67.5 % (14 vs 0).
  - Primary-first merge 75.5 % vs union 70.0 % (27 vs 5) and vs R3r alone 73.5 % (12 vs 4); R3r alone vs union does not hold
    (70.25 vs 71.0 %).
  - Regenerated gold-fact ceiling 93.75 %. Of the 44 gold facts missed in the 38 "missed" fresh4 questions, 31 are in neither read.
    Sampling covers 9 of the 42 such facts in the probe sample. Teachers (8B, 177B) cover 31–33 % on step 0's measure, 60.7–64.3 %
    on the blind-audited measure (κ 0.920, §2.12); all teacher probes stay no-go by their frozen rules.
  - Symbolic retrieval: 90.5 % top-4 recall vs 35.0 % (BM25) and 43.8 % (bge-m3). Reader-guided hop 61.5 vs 56.75 % (19 vs 0), 4.5
    points below gold paragraphs.
  - Untrained, 5 vs 16 of 100 deductions solved (program vs prose). Trained, 524 vs 300 of 600 at depth 7.
  - S2 (varied English, held-out phrasing, depth 7): the registered H1 does not hold, seed 0 reversed (22 vs 106); seeds 1–2
    descriptively 174 vs 51 and 229 vs 29. On trained phrasings the program arm is 600 / 600 at depth 7 in every seed.
  - Logic core step 2: all four arms fail the feasibility gate; natural paraphrases +4.3 points on test_nat, not shown.
- *Answer.* Yes for the tested reading and transliteration tasks: the model learned to read paragraphs into facts, and after
  training to transliterate rules that the text spells out into clingo. With rules only in varied English, formalisation under a
  held-out phrasing fails in every seed on one wording of argument order (the inverse link; the repair-trained program arm copies
  204 of 207 clauses without the swap in each seed; A, exploratory) and is seed-dependent on the rest (§2.11.3). It fails at recall
  (facts missing from every read) and, untrained, at writing the formal language at all; a 5 M parser from scratch did not reach
  the translation gate (§2.13).

**RQ2 — Induction.**
- *Methods.* binder-G and binder-G2 against a genetic program search (gp2), on blind task sets by independent authors (G8d-1,
  g8e). The registered test is a one-sided paired Wilcoxon on evaluations, censored at 15,100 (§2.3). The g8f portfolio is
  exploratory.
- *Results (A).* binder-G fewer on 22 tasks, more on 12 (p 0.074). binder-G2 fewer on 14, more on 18 (p 0.589). The portfolio holds
  under one reading of the censoring rule and not under the other. The goal Z2 is missed under both. Z2-HY on g8h (§2.10,
  recounted within the project) misses it too: TH 26 of 40, TR 27 of 40, and 29 for the best arm per task.
- *Answer.* On the verified evidence the binder is not shown to beat gp2. Whether a learned proposer finds rules more reliably than
  the binder is **not answered**: that comparison exists only as U (§2.3, §2.8).

**RQ3 — Derivation.**
- *Methods.* Z3-1: a 0.83 M tiny GPT trained on recall plus counterfactual rows, tested on unseen rule bodies, unseen names and
  depth, 40 runs (§2.4). CT S1B: derivation against program at depth 7 (§2.11.1). CT S2: the same with varied English rules
  (§2.11.3). CT A2: a 4.84 M from-scratch GPT against a frozen prose-rule gate (§2.11.2).
- *Results (A).*
  - Z3-1: 0.0002–0.017 faithful on unseen bodies; 0 on unseen names and at depth 4–5.
  - CT S1B: 300 vs 524 of 600 (derivation vs program).
  - CT S2, testD7: trace-valid derivations 111 / 146 / 135 of 600 (seeds 0–2); the step-checked D-iter arm 0 of 600 (seed 0,
    below its learning guard).
  - CT A2: 13 of 300 valid derivations at depths 1–3, 0 of 300 at depth 7; the gate fails.
- *Results, recounted within the project (not yet in the examiner artifact).*
  - Z3-F: written as clingo programs, testCFN 1.000 and testI 0.9997 (5 seeds). Goal Z3 is met, and so are H-F1 and H-F2 against
    Z3-3 qb60 (§2.4).
  - Z3-F A: 0 wrong among 14,879 answered items when the system abstains on the solver's error, no-answer or several-answers signal.
  - Z3-F B: the same recipe with an answer line after the program. The model's own answer is right in 0.533 (testI) and 0.526
    (testCFN); clingo on its program in 0.9993 and 1.000. Verdict TRANSCRIBES (§2.4).
- *Answer.* In the tested set-ups the models did not apply given rules reliably; clingo derives the consequences of correctly
  formalised rules exactly. When the model only writes the rules and goal for clingo (Z3-F), the Z3 level is reached for
  recalling library rules and for copying the rules given in the prompt. Asked to state the answer itself after the program
  (Z3-F B), the same model is right in about half the items, far above chance (0.125) and far below its program. No capacity,
  depth or duration test was made.

**Supporting.** §2.5 (A, exploratory) and §2.7 (U) answer no research question.

### 2.1 Pipeline on fresh questions (PREREG_Q1_levers, frozen by commits 953dde4 and b2396a1 only, no .sha256 file; result commit 4e9f10f; analysis 72f4ff7, bb579a0)
400 fresh dev questions (100 per type): no lever 67.5 %, tie-break 71.0 % (14 vs 0, one-sided p 6e-5, as registered), both 70.75 % (14 vs 1, one-sided p 0.0005). With
gold facts as reads the same pipeline answers about 94 %. Per question: about 278 right both ways, 98 right only with gold facts (inference 48,
compositional 39), 19 wrong both ways, about 5 right only with read facts; 22–23 of the 98 contain a fact whose object is not in the paragraph
(Wikidata only): a string-presence proxy, not an annotation of what reading could attain. (Gold-ceiling note: the 21.11.2026 run gave 94.0 %, cells 278 / 98 / 19 / 5 and 22;
its gold-read builder is not preserved, so these are a historical aggregate, not reproduced. Regenerated and reproduced 30.11.2026 with the Z1 builder z1_diag.py, which reproduces §2.12 exactly: 93.75 %,
277 / 98 / 19 / 6 and 23. One question differs; the 98 and their types agree. Examiner package z1/, REPRODUCE.md §4.) Three symbolic object-linking rules were rejected on the development set
(71.5 / 69.25 / 72.25 vs 72.5 %): relatives share name tokens.

### 2.2 Readers (exploratory, development 400; commits d690247, 5b3c816)
Stated-fact recall / conflicting values: R1-full 80.5 / 10.0 %, kit R2 81.5 / 9.8 %, base 2-shot 83.6 / 18.3 %, union R1-full + base
90.9 / 21.4 %. Pipeline EM: single readers 58.75 / 57.75 / 62.0 %, union 72.5 %. R1-full omits nationalities because its targets
lacked demonyms (country of citizenship 8 / 55 vs base 43 / 55); kit R2 repairs that (40 / 55) but reads father less (83 → 53 / 97;
cause untested — H: rows with father as a rule target). Every reader confuses kin roles (mother: up to 33 of 52 stated facts with a
competing wrong value). A dedicated reader (R3r: read rows only, demonyms, kin contrast; pre-registered, PREREG_R3r) raised the
pipeline on a new fresh set (fresh2) from 66.0 % to 70.75 % as part of the reader union (30 vs 11 questions, one-sided p 0.0022, as
registered), with stated-fact recall 91.3 % and 9.8 % conflicting values. **This fresh2 result is externally unverified (aggregates
only; U):** R3r's fresh2 reads were lost with the cloud pod that made them. The later sets carry the reader evidence at level A.
Its descriptive lead ALONE on fresh2 (73.0 %, U) did not replicate on a further fresh set (PREREG_R3r2, A: alone
70.25 % vs union 71.0 %, 20 vs 23, p 0.73): the union recalls more (94.3 vs 89.2 %) but contradicts more (18.9 vs 11.3 %). Merging the
two readers primary-first (a base-reader triple only where R3r has none for that relation and subject) gave 75.25 % vs 70.75 % on
development data (21 vs 3; A, recomputed from the stored per-question flags of the committed fresh2 development files, not
re-scored, because the fresh2 R3r reads are lost; §0.1) and, pre-registered on a fourth fresh set (PREREG_R3m, A), 75.5 %
vs 70.0 % (27 vs 5) and vs R3r alone 73.5 % (12 vs 4). Both are exact one-sided McNemar tests in the registered two-test Holm family:
raw p 5.7e-5 and 0.038, Holm-adjusted 1.1e-4 and 0.038; both hold. The dev400 numbers of this section are exploratory. Where the
merged reader still loses, and what the measured interventions over the two reads gain, is §2.12.

### 2.3 Rule induction (kit R2 + PREREG_binder; commits 09f4c33 … 35343f2, 498fe23, 457d7f3, dae9bbe, d559aca)
*Evidence levels in this section (revised 30.11.2026 for examiner round 4, ruling §5.1–5.2):*
- *Verified (A):* binder-G on G8d-1, binder-G2 on g8e and the g8f portfolio. The examiner regenerated all four registered results
  byte for byte from the binder package (p3_division/binder).
- *Externally unverified (aggregates only):* the kit-R2 learning results, the kit-R2 call counts, the original binder (H-BR1–3) and
  the learned-proposer study on G8d-1. For each of these the repository holds the frozen plan and the aggregate result, not the
  per-task outputs. They are historical reports. The examiner could not recompute them, and no conclusion of this chapter rests
  on them alone.

- **Kit R2, a fine-tuned 0.6B model as rule writer (externally unverified, aggregates only).**
  - Run 1 (SFT): exact rules held-in 17 / 300 (base 0), unseen shapes 0 / 200. Kinship with meaningful names 368 / 368, with
    randomly numbered symbols 17 / 368 (names are recalled, not induced).
  - Expert iteration (pre-registered addenda 3/5): the gate passed (442 / 1,800 samples exact at k = 8), but solve@1 after one round
    was held-in 17 → 15 (p 0.79), kinship 625 → 593, random-symbol kinship 17 → 24 (p 0.059). By family only recursion was ever
    solved (15 → 10). This matches STaR's precondition that the start model must be above chance (Zelikman et al. 2022) (B).
- **Solver calls on kit R2's 300 held-in tasks (descriptive; externally unverified, aggregates only).**
  - The model alone (greedy shape plus K = 8 sampled shapes, each re-bound by clingo) solves 269 / 300 in 32.7 calls on average
    (median 24). **The diary does not record whether 32.7 is the mean over the 269 solved tasks or over all 300**, so its
    conditioning is unknown (docs/P3_ROUND3_SECTION_2_3_TEXT.md).
  - The model's shapes followed by enumeration solve 300 / 300 in 47.0 calls.
  - Fixed enumeration of the six trained shapes solves 300 / 300 in 84.7 calls.
  - These are not the 450 fresh H-BR1 tasks. Our reading at the time was that the model's value lies in the ORDER of its proposals,
    not their content (H). It rests only on these aggregates.
- **Original binder (pre-registered, fresh tasks, no model; externally unverified, aggregates only).** The H-BR1–3 generators, the
  per-task outputs and combo_calls.py are not in the repository. The frozen plan (PREREG_binder.md) and the aggregate files
  (binder_summary.json, binder_test.json, cover_kin61.json) are:
  - H-BR1: 450 / 450 at 5.73 vs 83.68 calls (fewer on 448 tasks, more on 1; sign test p 3e-133);
  - H-BR2: chain3 + join 150 / 150 (one-sided 95 % Clopper–Pearson lower bound 0.980) at 18.1 calls;
  - H-BR3: fresh kinship (random symbols) 374 / 375 at 2.7 calls (bound 0.987).

  These tasks come from our own generators, over the shapes the binder enumerates. They show that ranking by marginal statistics
  orders such a space well (H). They are no comparison with an ILP system at the same language bias (§2.8).
- **A learned proposer for the program search (G8d-1, pre-registered, 40 blind tasks, 1,600 runs; externally unverified, aggregates
  only).** Only the 400 runs of the comparator arm U (uniform proposals) are in the binder package. The learned, permuted and static
  arms and the oracle runs are not.
  - The learned proposer does not beat its permuted control (p 0.70) or uniform proposals (p 0.69), only a static prior (p 0.009),
    at 4.4× the run time.
  - Even an oracle proposer beats uniform proposals only 1.41× on the hard tasks (pre-registered bar 1.5×), so guided search was
    abandoned.
  - The oracle's gain shrank from 2.76× on 12 hard development tasks (G8d-0b) to 1.41× on 16 hard blind tasks. A gain measured on
    tasks one has looked at did not carry to tasks one had not.
  - The same division of labour appears in RLIE (an LLM proposes, regularised logistic regression selects; arXiv 2510.19698) and in
    LLM-built language bias for ILP (arXiv 2505.21486) (B). On these aggregates the learned proposer added nothing measurable over
    its controls. That is a result about this proposer on these tasks, not about learned proposers in general.
- **binder-G on blind tasks (A; no model; PREREG_binder_g8d, PREREG_binder_g8e; docs/SR_BINDER_G8D.md, SR_BINDER_G8E.md on branch
  sr-binder).** binder-G adds to the binder a grammar of helper templates (closures, reach from a unary start, undirected reach,
  negated guards, union closure) and negated sub-conjunctions. Measure: evaluations to the first verified exact program, task
  medians over 10 seeds, against gp2 with uniform proposals (U); CENSOR = 15,100. Test: one-sided Wilcoxon over the 40 task medians.
  - **Blind with limited exposure.** No reference text of a blind task was read before scoring. But PREREG_binder_g8d was frozen
    after all 400 gp2 U runs on G8d-1 existed, and its author had seen the 40 task names, gp2's per-task medians (numbers only), part
    of the task builder and the field names of one gp2 run record (PREREG_binder_g8d.md:49–53).
  - PREREG_binder_g8e was frozen after the g8e comparator had finished (399 runs + 1 CENSOR). The binder-G2 grammar was adapted on
    G8d-1, then tested on a new author's set.

  | | G8d-1 (binder-G) | g8e (binder-G2) |
  |---|---|---|
  | fewer / more / tie | 22 / 12 / 6 | 14 / 18 / 8 |
  | Wilcoxon one-sided | p 0.074 (fails) | statistic 276, p 0.589 (fails) |
  | solved runs binder / gp2 | 302 / 315 | 295 / 306 |
  | kind a / b / c fewer | 4/10, 12/15, 6/15 | 0/10, 8/15, 6/15 |

  Two failed pre-registrations end the approach (goal rule).
  - **Classification after scoring.** After scoring, the references of the qualifying tasks were read. A task qualified if binder-G2
    solved it in fewer than 5 of 10 seeds or needed more evaluations than gp2. Each task went into one of the classes (i)–(ix), fixed
    before the G8d-1 run (PREREG_binder_g8d.md:78–85; unchanged for g8e, PREREG_binder_g8e.md:138).
  - **What the classes mean.** They classify the **reference program's form**: whether the author's solution, as written, is
    expressible in the binder's grammar. They are not proofs that no equivalent program exists inside the grammar. One of them is
    solved inside the grammar on each set:
    - on g8e, mosaic_repeated_colour (class (i)) is solved in 10 / 10 seeds by an equivalent form;
    - on G8d-1, misshelved (class (ii)) is solved in 10 / 10 seeds through a constant workaround.
  - G8d-1 counts (SR_BINDER_G8D.md:55): (viii) 7, (iii) 7, (vi) 3, (ii) 1.
  - The g8e per-task table is in SR_BINDER_G8E.md:88–112, the counts at :114: (viii) 9, (iii) 8, (ix) 5, (i) 2, (vi) 1. The classes
    (ii), (iv), (v) and (vii) are empty:
    - (viii), 9 tasks: inside the grammar and solved, only slower than gp2's start-phase luck (trivial kind-a tasks).
    - (iii), 8 tasks: the reference uses a helper mechanism outside the templates. These are reach with a negated guard on an EDGE,
      closure over the projection of a ternary predicate, reach from a derived start set, same-generation recursion on pairs,
      pairwise closure over symmetric edges, pairwise closure with a negated node guard, recursion through a disjunctive invented
      predicate, and an inequality to a head variable inside a negated sub-conjunction. Seven of the eight were not on the first
      attempt's gap list (SR_BINDER_G8E.md:123).
    - (ix), 5 tasks: in the fixed list (ix) is "other (named)". Here it is named "solved inside the grammar, slower than gp2's
      search beyond its start phase" (SR_BINDER_G8E.md:116).
    - (i), 2 tasks: the reference has more than 3 positive literals.
      - In mosaic_repeated_colour (4 positive literals and `T != U`), binder-G2 nevertheless found an equivalent program inside its
        grammar, late (median 7,064 evaluations vs gp2's 961.5, paired_tasks_g8e.csv).
      - In pottery_kiln_plan, `kiln_conflict` needs 4 positive literals; it is unsolved in all 10 seeds.
    - (vi), 1 task: inside the grammar but not reached within the budget (a ranking failure). In webshop_coupon_scope, spurious
      clauses were ranked first, and the budget ran out at size 5.
  - Summary in the classification's own terms:
    - by reference form outside the grammar: 10 of 25 on g8e ((iii) 8, (i) 2) and 8 of 18 on G8d-1 ((iii) 7, (ii) 1), each
      including one task solved anyway;
    - inside the grammar but lost on order: 6 on g8e ((ix) 5, (vi) 1) and 3 on G8d-1 ((vi) 3);
    - inside the grammar and solved, only slower than gp2's start phase: 9 on g8e and 7 on G8d-1 (class (viii)).

  The engineered grammar built from one author's references did not carry over to the next author. 20 g8e runs (two tasks, all
  seeds) were killed by the registered 6 GB memory scope (A).
- **Portfolio on a third blind set (g8f; exploratory and scoring-sensitive; PREREG_portfolio_g8f.md on sr-binder, sha256 16bbbb8b…,
  commit 7f810e4; result docs/SR_PORTFOLIO_G8F.md, commit 3977b57).** Status first: the registered test passes under one reading
  of the prereg's censoring sentence and fails under the other. Both readings are reproducible, so the result is **exploratory**
  and is not used as confirmatory evidence anywhere in this chapter.
  - Result (A, scored 23.11.2026 20:30:43 UTC with the frozen script, recounted independently with identical p values):
    - Scored ("portfolio") reading, the frozen scorer: P2 is fewer on 18 tasks, more on 7, tie 15 (raw p 0.0047, Holm-adjusted
      0.0094). P1 is fewer on 19, more on 14, tie 7 (raw p 0.0247, adjusted 0.0247). Under this reading both pass Holm.
    - Literal reading of the CENSOR sentence ("if gp2 is unsolved or missing … CENSOR"), found 24.11.2026 by the coordinating
      session's recount: it censors runs that binder-G2 solved within B. Then P1 is 14 / 14 / 12 (p 0.23) and P2 13 / 7 / 20
      (p 0.073), and neither holds. Solved runs are 287 per ordering against 288 for gp2 U (examiner package,
      literal_reading_g8f.json).
    - The frozen scorer follows the portfolio reading (gp2 never runs after a binder solve), which the P1 rule states. Both readings
      are in SR_PORTFOLIO_G8F.md (commit fb414bb).
    - P2 was the registered candidate. Because the result depends on the reading, nothing is adopted on this evidence.
    - Z2 is missed under both readings: tasks with a lower median than gp2 U are 18 / 40 for P2 and 19 / 40 for P1 (scored reading),
      13 and 14 (literal reading), and 35 were needed. This counts cheaper tasks, not solved tasks. Solved runs under the scored
      reading are 334 / 400 for both orderings against 288 for gp2 U.
  - Descriptive:
    - On g8f, binder-G2 alone is fewer than gp2 U on 19 tasks, more on 14, tie 7 (p 0.028, not a registered test). On g8e it was
      p 0.589. P1's task-level counts equal binder-G2's own in every kind, so the effect rests on the blind set more than on the
      schedule.
    - P2's gain over P1 is in kind a (one-rule tasks), where gp2's start phase ties: SATzilla's pre-solving pattern, as predicted.
    - VBS is fewer on 21 of 40, so no schedule of these two engines reaches Z2 here either.
    - 6 kind-c tasks are unsolved in every run of every arm.
    - binder-G2 had no memory kill on g8f (20 on g8e).
  - Design, as registered:
    - Two co-primary orderings against gp2 alone, Holm at α 0.05:
      - P1: binder-G2 interrupted at B = 3,200 evaluations, then gp2;
      - P2: gp2's start phase, then binder-G2, then gp2's search.
    - B was chosen on G8d-1 + g8e by a rule fixed before the computation.
  - A bound found while preparing it (A, descriptive): the virtual best solver (per run, the cheaper of the two engines) beats gp2 on
    only 25 of 40 (G8d-1) and 15 of 40 (g8e) tasks. No schedule of these two engines reaches the goal of 35 of 40.
  - Portfolio theory predicts gains only for uncorrelated engines where neither dominates (Gomes & Selman 2001; SATzilla, Xu et al.
    2008) (B, read for the pre-registration).

**Binder algorithm, as implemented (binder-G2; added 29.11.2026 for review P3, M3).** Written by the CT session from the code.
Strand 72 checked it for examiner round 3: the bullets Order, Covering and NEGSUB are strand 72's text (the g8e class list
above was too, and is revised for round 4), merged byte-exactly (docs/P3_ROUND3_SECTION_2_3_TEXT.md on sr-binder, commit 48717921, sha256 c17e4fa1…). The source is research/symbolic_regression/binder_g/binder_g2.py on sr-binder: file sha256 de646b44…,
last commit 94816bc3, docstring lines 1–40, RANK at :581, tie_contrast at :624–693, learn_target at :694–770, constants at :56.
binder-G2 generalises the binder of the kit-R2 results to gp2's task format. Which code each §2.3 number comes from, as named by its
pre-registration (sr-binder; file sha256 prefix, last commit):

| §2.3 result | engine | code (sha256, commit) | named in |
|---|---|---|---|
| H-BR1–H-BR3 (450/450, 150/150, 374/375; externally unverified, aggregates only) | binder | binder/binder_rank.py (d5b75884…, 457d7f39) + binder/binder_cover.py (d0bd097d…, dae9bbed) | docs/PREREG_binder.md:18, :40, :46 |
| G8d-1 (22/12/6) | binder-G | binder_g/binder_g.py (1010efbb…, 0f0329f1) | docs/PREREG_binder_g8d.md:12, :94 |
| g8e (14/18/8) | binder-G2 | binder_g/binder_g2.py (de646b44…, 94816bc3) | docs/PREREG_binder_g8e.md:11, :152 |
| g8f portfolio (P1, P2) | binder-G2 | the same binder_g2.py | docs/PREREG_portfolio_g8f.md:35, :38 |

The algorithm described here is binder-G2's. The binder of H-BR1–3 shares its ranking and covering idea (PREREG_binder.md:18, :46)
but not its grammar extensions. Mapping added by the CT session from the files; the strand that wrote §2.3 has ended.
- **Ranking.** A candidate clause gets a score from its body literals.
  - For each literal, the score uses the share of still-uncovered positive answer tuples whose head-variable values (and constants)
    occur at that literal's argument positions. A negated literal uses the share where they do NOT occur.
  - These shares come from facts and positives only, before any candidate is evaluated.
  - A clause's score is the geometric mean of its informative literals' shares.
- **Order.** Candidates are checked smallest first. Size = literals + constants; a negated sub-conjunction counts its core, and
  a derived helper costs its rules. Within one size the candidates are sorted by four keys in turn (binder_g2.py:726–727):
  1. the score, rounded to 9 decimals, higher first;
  2. the tie contrast (`tie_contrast`, :624), higher first. It is 1 minus the product of the informative literals' shares on
     the non-answer head tuples of the right types (`negatives`, :584). Read under independence, it measures how many
     non-answers the literals jointly exclude. It is computed from the data and orders only candidates whose rounded scores
     are equal;
  3. fewer new variables;
  4. generation order.

  The score itself uses positive shares only (`RANK = "pos"`, :581, the default all registered runs used).
- **Covering, acceptance and look-ahead** (`learn_target`, :694–770). This is FOIL-style sequential covering, with at most 4
  clauses per answer predicate.
  - A candidate is **consistent** if, together with the clauses already accepted for that answer predicate, it derives no atom
    outside the gold answers on any training world (closed world).
  - A consistent candidate **covers** if it also derives at least one still-uncovered positive.
  - The first covering candidate is accepted at once only if it covers every uncovered positive.
  - Otherwise the search goes on (look-ahead; `LOOK_SIZES = 2`, `LOOK_EVALS = 100`, `LOOK_HALF = False`, :57). It goes through
    at most 2 further size levels and at most 100 further evaluations. Within each level it considers only candidates ranked at
    least as well as the first covering one on score and contrast.
  - The covering candidate with the most uncovered positives is then accepted. On a tie, the earlier one wins.
  - If the evaluation budget runs out after a covering candidate was found, the best one so far is accepted. If none was found,
    the answer predicate fails.
  - The code comment at :707–709 says a first clause covering at least half of the uncovered positives is accepted at once. With
    `LOOK_HALF = False` that branch is off, and this description follows the code.
- **Several answer predicates** (`solve`, :771 ff.). They are learned in two passes.
  - In pass 1, each answer predicate still to be learned gets an equal share of the remaining budget: its cap is the evaluations
    so far plus (budget − evaluations so far) / (number still to learn in this pass).
  - An answer predicate that fails in pass 1 is retried in pass 2 with the whole remaining budget.
  - A learned answer predicate becomes a body predicate for the answer predicates learned after it (`Vocab.add_answer`, :225), so a
    later answer can use an earlier one.
  - The attempt-1 docstring at :20 still says "learned one after another, independently". The binder-G2 header at :1–5 and the
    code supersede it.
- **Grammar.** Every literal is connected to the variables before it, and the clause is safe.

  | element | limit (:56) |
  |---|---|
  | positive literals | 1–3 |
  | negated literals | 0–2, without new variables |
  | inequality | 0–1 |
  | new variables beyond the head's | ≤ 3 |
  | clauses per answer predicate | ≤ 4 |
  | clause size | ≤ 8 |

- **Recursion.** The answer predicate may appear once in a body; its extension for ranking is the gold positives.
- **Helper templates.** They are built from the task's own input predicates, never from the target:
  - TC: transitive closure;
  - REACH: reachable from U along P, forward or backward;
  - GREACH: reachability stepping only from G nodes;
  - NEGSUB: a negated helper literal `~inv_ns_k(args)` (built at :335–365; cores from `_negsub_cores`, :366–400). The helper's
    body is a core plus those positive literals of the clause that bind the core's remaining variables (safety). The core is
    one of:
    1. one positive literal that introduces exactly one new variable M;
    2. that literal plus one more positive literal over M, or one negated literal over M, without a further new variable;
    3. (binder-G2) that literal plus a second positive literal that introduces a second new variable M2. M and M2 are tied
       either by `M != M2` (only when M and M2 have the same type) or by a third positive literal over both M and M2.

    A clause has at most one NEGSUB literal (:456, :499). It costs the core's literals and constants in the clause size (:420).
  - attempt 2 adds undirected reach, reach with a negated guard, and closure over the union of two same-typed predicates.
  - A derived helper costs its rules in the clause size.
- **Counting and verification.** One evaluation is one candidate program (accepted clauses + candidate + its helpers) evaluated
  on all current training worlds, as gp2 counts. It is cached by program text.
  - A found program must be exact on every training world, then on the exhaustive verification domain and on 200 stress worlds,
    as in gp2.
  - A failing world joins the training worlds, and the search restarts with the evaluation count kept (counterexample-guided).

### 2.4 Derivation in a tiny model (R2-small, all pre-registered; Parts B–F)
**Parts B–H are externally unverified (aggregates only; U):** their per-item outputs are not in the examiner artifact.
A 0.83 M-parameter GPT on synthetic worlds: rules in the prompt (ctx) 16.6 % faithful in distribution, memorised library (mem)
82.6 %; depth 4–5: 0 % in every arm (Part B). Recitation and frozen name embeddings fail (Part D: p 0.52, 0.79). One step per call,
harness- or model-kept chain: depth 4–5 0.03 % / 0.0 % (Part F: p 0.24, 1.0). Counterfactual library names (Part H, after
CREAM, arXiv 2207.11104; pre-registered): training half the items with library names bound to OTHER rules in the prompt makes the
model follow the prompt's rule under a misleading name in 45.1 % of items vs 0.5 % for the pure recall model (p 5.4e-6), at a cost
in recall (94.9 → 74.75 %). Names as per-sequence random vectors (Part G, after Isik et
al., arXiv 2410.17161; pre-registered) do not help: unseen names 3.9 % vs 0 % (p 0.24), in distribution 4.0 vs 19.9 %. Mirror worlds
(Part E, after SLR; pre-registered) do not teach predicate choice either: exact 3.9 vs 4.2 % (p 0.58), shape right in ~44 % of items
in both arms.

**Recall and reading in one tiny model (Z3-1, pre-registered; docs/SR_Z3_1.md on sr-binder, RESULT_Z3_1.json sha256 bd7d6083…; A,
package z3_1/).** Coverage: 24 of the 40 runs were re-scored from their raw generations; the 16 pod runs (s0–s3) survive only as
their per-run scores. Combining the scores of different hosts was a processing rule (amendment 6) frozen after all 40 raw runs
existed but before any scoring, with a passed equivalence check on the 24 local runs. H-Z1 to H-Z4 all fail. On rules the model never saw, under trained names (testCFN), every arm stays at 0.0002–0.017 faithful; the
best seed reaches 0.037. Unseen rules under unseen names and depth 4–5 give 0 in all 40 runs. The tiny model maps a known body to a
new name (testCF 70–81 %); it does not read. **Z3-2** asks whether pretrained Qwen3-0.6B reads where the tiny model does not
(PREREG_Z3_2, sha256 5761b0d9…; result docs/SR_Z3_2.md on sr-binder, commit 3c63ede, RESULT_Z3_2.json sha256 643bfbfc…).

**Z3-2 result (U, externally unverified (aggregates only); scored 24.11.2026 01:31 UTC with the frozen script; recounted independently within the project, identical).** Arms: Qwen3-0.6B LoRA
trained on recall + counterfactual rows (Qmix, 5 seeds), on recall only (Qmem, 5 seeds), and the base model with 3 worked examples
(Q0).
- H-Q1 holds: testCFN faithful Qmix 0.557 (seeds 0.482–0.620) vs the tiny mixeq 0.011 (exact MWU U 50, p 0.00033).
- H-Q2 holds: testI Qmix 0.949 vs Qmem 0.881 (CI of the difference [0.041, 0.096]).
- Goal Z3 (testI and testCFN ≥ 0.85) is missed on testCFN. Per the prereg, one last registration of this approach is allowed.

Descriptive:
- Reading falls with depth: testCFN 0.74 / 0.52 / 0.41 at depth 1 / 2 / 3; unseen names (testCFU) 0.51; depth 4–5 (testD) 0.84.
- Step-level count (added 24.11.2026, sr-binder SR_Z3_2.md "Step-level analysis"): each testCFN step succeeds with about 0.73
  whatever its position, so the depth curve is compounding of single-step errors (0.74, 0.74², 0.74³), not a chaining problem.
  84 % of the wrong grounded steps apply another trained library body. Hypothese: the model learned the 12 trained bodies as
  templates. The goal needs about 0.94 per step.
- Qmem follows memory instead of the prompt (memory-following 0.22 on testCFN).
- Q0 does not read (0.010), so the reading comes from the counterfactual training, not from pretraining alone.
- Against the tiny model: testCFU 0 → 0.51 and testD 0 → 0.84.

**Z3-3 (U, externally unverified (aggregates only); PREREG_Z3_3, scored 25.11.2026; sr-binder docs/SR_Z3_3.md, RESULT_Z3_3.json bfb75aa1…), the last registration of this
approach.** Same recipe as Z3-2 qmix; only the reading rows' bodies change, from 12 to 60 (qb60) or to 216 with every argument
orientation (qbwide).
- **H-B1 holds for both arms** (Holm), against Z3-2 qmix on testCFN 0.557:
  - qb60 0.726, U 24, p 0.0079;
  - qbwide 0.629, U 22, p 0.028.
- **Goal Z3 is missed** in both arms (testCFN < 0.85). H-B2 (no recall cost) is not shown: testI 0.916 / 0.888 vs 0.949.
- **By the prereg, the approach ends here.**
- **Descriptive:**
  - The template failure disappears: steps applying another trained body fall from 959 to 43 / 34, and per-step accuracy rises
    from about 0.73 to about 0.85 (qb60).
  - The dominant failure becomes grounding (body facts not in the world: 384 → 757 / 1,072).
  - More orientation diversity was worse (qbwide < qb60 on every set).

**Z3-G stage a, a new approach to Z3 (U, externally unverified (aggregates only); PREREG_Z3G_a, scored 25.11.2026; sr-binder docs/SR_Z3G_a.md, RESULT_Z3G_a.json
a9cf956a…).**
- Z3-3's dominant error was citing facts that are not in the world. 670 of 673 were near misses, and in 433 of 650 steps the model
  had picked a wrong target entity first.
- **Stage a:** the 10 Z3-3 models were re-decoded with the body of every step constrained to the given facts (a token mask, after
  Selection-Inference and grammar-constrained decoding).
- **The constraint works mechanically:** "fact not given" falls from 757 to 0.
- **It does not make steps faithful:** the errors become existing but wrong facts (64 → 818). qb60 testCFN is 0.7273 vs 0.7270
  (sign-flip p 0.125), so H-G1 fails and the goal is missed.
- **Reading (H):** the error is in choosing the next step, not in copying a fact. A fix has to act on the choice.
- The step-choice error is the argument for delegating rule application to clingo. §2.11 tests this with arm G (the model writes
  rules, clingo derives), and Z3-F below tests it on Z3's own items. Why Z3 paused after Z3-G, and why it resumed, is recorded in
  Appendix P.4.

**Z3-F: the same model writes a clingo program instead of the derivation (pre-registered; recounted within the project, not yet in
the examiner artifact; state 02.12.2026).** PREREG_Z3F (sha256 4d419a34…) was frozen on sr-binder at commit 2fa313a7
(2026-12-01T11:49:09Z), before any Z3-F job. The result is docs/RESULT_Z3F.md, commit 19ca72b5, with scores_z3f/RESULT_Z3F.json
72fc18fc… (scored twice with an identical sha, then recounted by the coordinating session).
- **The one change against Z3-3 arm qb60 is the output.** Items, worlds, rows (R + C_b60, 30,000), recipe (LoRA r 16, 1 epoch)
  and seeds 0–4 are the same. The target is the gold clingo program (the clauses of every rule in the goal, then the answer clause),
  and the prompt's instruction line changes with it. clingo derives the answer from the program and the item's facts.
- **Results** (RESULT_Z3F.md §2). Faithful means two things: clingo gives exactly the gold answer, and the clauses of every goal
  rule and of the answer clause equal the source's (PREREG_Z3F §5).

  | test | Z3-F per seed | Z3-F mean | qb60 mean | registered decision |
  |---|---|---|---|---|
  | H-F1, testCFN (rules given in the prompt, unseen bodies, trained names), one-sided exact MWU | 1.0 × 5 | **1.000** | 0.726 | U 25, p 0.0040: holds |
  | H-F2, testI (library rules recalled by name), 95 % bootstrap CI of Z3-F − qb60, non-inferiority margin −0.05 | 1.0, 0.9983, 1.0, 1.0, 1.0 | **0.9997** | 0.916 | [0.045, 0.148]: holds |
  | Goal Z3 (both means ≥ 0.85) | per-seed minima testI 0.9983, testCFN 1.0 | | | **met** |

- **Descriptive (registered).**
  - testCF 1.0 in every seed; testCFU (unseen names) 1.0 or 0.998.
  - testD (depth 4–5, recall; Z3 does not count it): 0.985, 0.948, 0.920, 0.997, 0.945. Over the 3,000 scored items, 103 have a
    wrong answer, 15 a clingo error (all unsafe variables), and 5 the right answer from an unfaithful program.
  - No output reached the 228-token budget.
- **Overlap check** (z3f_overlap.py, run twice, OVERLAP_Z3F.json 60cd000e…).
  - No test prompt occurs among the 30,000 training rows.
  - testCFN, testCFU and testD share no target with training.
  - testI shares 461 of 600 targets with some training row, and testCF 115 of 600. A recall target is the library rule's clauses
    plus the goal over a small entity space, so repeats are expected. Every test prompt has new facts, and qb60 had the same items.
- **What Z3-F shows, and what it does not.**
  - It meets Z3 for recall and transcription, with the solver deriving. It does not show that the model derives.
  - The model's job shrinks: for a recall item it writes the named rule's library clauses; for a reading item it copies the named
    rule's clauses from the prompt; for both it restates the goal.
  - The comparator ran at another time, with another instruction line, and partly on another GPU (qb60 seeds 0, 2 and 4).
  - Initialisation and data order share one seed.
  - Rules stated in prose were not tested.

**Z3-F A: abstention on the solver's own signal (pre-registered; recounted within the project, not yet in the examiner
artifact).** PREREG_Z3F_A was frozen at commit 6151ec03 (2026-12-02T08:24:42Z). The result is docs/RESULT_Z3F_A.md, commit
1035f784, with SELECTIVE_Z3F_A.json 1ef1b680… (run twice with an identical sha, then recounted). It uses the five Z3-F outputs; no
new generation was made.
- **Rule:** the system answers only when clingo derives exactly one answer atom from the program. It abstains on a budget hit, a
  clingo error, a timeout, no answer atom, or several answer atoms. This is SatLM's ERROR/UNSAT/AMBIG abstention (Ye et al.,
  2305.09656).
- **Result:** 0 wrong among 14,879 answered items, over 5 files × 5 seeds. The one-sided 95 % Clopper–Pearson upper bound of the
  risk is 0.00100–0.00104 per file, so the registered criterion (≤ 0.01 on every file) holds.
- **Coverage:** testCF and testCFN 1.0; testI 0.9997; testCFU 0.9993; testD 0.9607 (per seed 0.9883, 0.950, 0.9233, 0.9967, 0.945).
- **Limits.**
  - testD is not blind for this rule: an exploratory anatomy had already counted its answer atoms (below).
  - Coverage equals the answer share without abstention in every cell, because no answered item is wrong. Abstention does not
    raise the number of right answers; it turns every wrong answer into a flagged non-answer.
  - The 5 right answers from unfaithful programs on testD remain invisible to it.

**After the Z3-F result (exploratory, post hoc; docs/RESEARCH_Z3F_after.md, sr-binder commit 374e3caa).** Two read-only analyses
of the existing outputs, each run twice with an identical sha.
- **The program does not depend on the facts.** In testI, 74 goals occur in more than one item with different facts. In all 74 groups
  and all 5 seeds, the generated programs are byte-identical. On recall items the output carries no derivation; all deduction over
  the facts is clingo's. This is the split of PAL, Logic-LM, LINC and SatLM: the model represents, the solver reasons.
- **testD failures are under-production on goals longer than any trained one** (TESTD_ANATOMY_Z3F.json 940ea091…).
  - Training goals have at most 3 distinct rules; testD needs 2–5 (4–5 answer literals).
  - Depth 4 fails 20 of 1,500 items and depth 5 103 of 1,500.
  - In 92 of the 123 failures a needed rule has no clause at all. Most often the model writes 3 of 4 needed rules.
  - **Hypothese:** the model stops near the longest trained output, a length-generalisation failure (Anil et al., 2207.04901),
    not a failure to recall single rules.
  - 70 of the 90 distinct failed items fail in only one seed.
- **Every wrong testD answer is visible to the solver.** 96 of 103 derive no answer, 7 derive several, and none derives exactly one
  wrong answer. Z3-F A then registered this as a rule.

**Z3-F B: does the model also derive? (pre-registered; TRANSCRIBES; recounted within the project, not yet in the examiner
artifact.)** PREREG_Z3F_B was frozen at commit 31f9b1a4 (2026-12-02T08:31:28Z), before any job. It transfers PAL's "LLM simulating
runtime" ablation (Gao et al., 2211.10435, Table 6: 23.2 vs 72.0).
- The one change against Z3-F: the target ends with a line `Answer: <entity>` after the program, and the instruction asks for it.
- On testI and testCFN it compares the model's own answer line (M) with clingo's answer on the model's own program (P), item by
  item.
- Registered verdicts: DERIVES, TRANSCRIBES or UNDECIDED, from the 95 % item-cluster bootstrap CI of mean(P − M) with a 0.05
  margin and M ≥ 0.85.
- **Result** (docs/RESULT_Z3F_B.md, sr-binder commits 32ea69cb and bb5d12b6, numbers as recounted at file sha 7e24d93c…; d7b788ef
  then corrected the unit of one descriptive count from items to item-seed pairs, file sha c7012bc8…; scores_z3f/RESULT_Z3F_B.json
  5e30d111…, scored twice with an identical sha, then recounted with an independent scorer). Five seeds, all 600 items per file:

  | decision file | M (mean over seeds) | P | d = mean(P − M) | 95 % CI of d | verdict on this file |
  |---|---|---|---|---|---|
  | testI | 0.533 | 0.9993 | 0.466 | [0.433, 0.500] | transcribes |
  | testCFN | 0.526 | 1.000 | 0.474 | [0.441, 0.508] | transcribes |

  - **Verdict: TRANSCRIBES.** Both lower bounds lie far above the 0.05 margin.
  - Every one of the 15,000 outputs ends with an answer line, and none reaches the token guard. So M is low because the named
    constant is wrong, not because the line is missing.
  - M is far above the chance baseline of 0.125, and it falls with depth: about 0.65 at depth 1 and 0.45 at depth 3 on the decision
    files, 0.531 and 0.404 at depths 4 and 5 on testD. P stays at or near 1 through depth 3.
  - The answer line did not cost program quality. FS's P and faithful are within 0.007 of Z3-F's on every file (descriptive; a
    different run on the same host).
- **What Z3-F B shows.** The model writes the program, and clingo's answer on it is right. The model's own statement of the answer,
  without written steps, is right in about half the items. In this set-up the solver is needed for the answer. This is the direction
  of PAL's simulated-runtime ablation, now at 0.6B on clingo programs.
- **What it does not test.** An answer line with written steps; that version is the derivation measured by qb60. B also does not
  separate whether the line comes from the model's own program or from the facts and recalled rules. The only hint is 16 testD
  item-seed pairs with a wrong program, too few to read.

**Z3F-Z13: can the Z3-F model write Z13-2's goal atom instead of the large model? (pre-registered; CANNOT REPLACE; recounted
within the project, not yet in the examiner artifact.)**
- **Freeze.** Stage 1 PREREG_Z3F_Z13 was frozen at commit 09077c34. The stage-2 addendum PREREG_Z3F_Z13_stage2.md (6175dc39) fixed
  the bridge before any test generation; it holds the bridge texts (committed before the first development call), the token guard
  and the development lines.
- **The step.** Z13-2's goal step turns a template question into `goal(TYPE,"ARG1",ARG2).` or `goal(none).` Its large model (the "27B"-alias model; 176.9 B parameters in total by n_params, corrected 04.12.2026, see §2.10)
  wrote the goal right in 193 of 193 development items, all in the first round (Z13 repository, docs/PREREG_Z13_2.md item 15,
  line 573 at its freeze commit 94b9d3c2; run dev_s3.jsonl 885c751c…, scored with dev_score_final.json 89676215…).
- **Arms.**
  - FZ (primary): the five Z3-F adapters, decoded under a token trie of the item's allowed atoms.
  - FU: the same adapters, free.
  - BZ and BU: the base model, with and without the trie.
  - M: a parser built from the generator's own templates. It is a ceiling of template knowledge, not a fair competitor.
- **Bridge, chosen on development** with FZ s0: P3 (the Z3-F prompt skeleton plus three development examples) with 189 / 190
  against 111 and 109 for the two bridges without examples. P3 costs about 3.2 × the prompt tokens of Z13-2's own prompt.
- **Result on the 490 test items** (docs/RESULT_Z3F_Z13.md, sr-binder commits d981e812 to e2b1c989, file sha 6c4213ff…;
  z3f_z13/test_score.json 59239ab7…, scored twice with an identical sha, recounted on aggregates with an independent parser):

  | criterion | value | registered limit | holds |
  |---|---|---|---|
  | H-ZF1: FZ goal_exact, pooled over 5 seeds, anchor-clustered 95 % CI | 0.985, [0.978, 0.991] | lower bound ≥ 0.97 | yes |
  | every seed | 0.998, 0.980, 0.986, 0.982, 0.982 | ≥ 0.95 | yes |
  | H-ZF2: wrong goals / item-seed pairs | 32 / 2,450 = 1.31 % | ≤ 1 % | **no** |
  | one-sided 95 % Clopper–Pearson upper bound | 1.75 % | ≤ 2 % | yes |

  - **Verdict: CANNOT REPLACE**, because the share of wrong goals is above 1 %.
  - **Parser M is exact on all 490 items**, with 0 wrong goals. That is reading **M2**: the 0.6B model does worse than a parser on
    template questions, and the step is solved, by the parser.
  - Descriptive:
    - Without the trie the arms fall to 0.794 (FU) and 0.806 (BU), mostly through atoms outside the item's lists and unparsable
      outputs.
    - With the trie the base model reaches 0.967 (BZ), and the trained adapters are better: on the 490 test items, comparing
      FZ's majority over its 5 seeds with the single base run, 15 items only FZ gets right and 0 only BZ (exact McNemar
      p = 6.1 × 10⁻⁵).
- **Post hoc, not registered.**
  - The 32 wrong pairs fall on 23 items, 16 of them wrong in a single seed. Most are type confusions: absent_unit or with_image
    read as agree.
  - A vote over the five adapters (the atom at least 3 seeds wrote, else abstain) gives 489 exact, 1 wrong (0.20 %) and 0
    abstentions, at 5 × the inference of one adapter.
  - The vote rule was chosen after the errors were seen. **Hypothese** only; it needs its own prereg.
- **Reading for the system.** For template questions, the default translator of the goal step is the parser, not the small model.
- **Not tested.** Free or paraphrased questions, where a parser built from the templates has no claim. Also not tested: the
  answers via clingo (a wrong goal is an upper bound for a wrong answer).

### 2.5 Names as retrieval keys (H13s g3, peer session; vi-mcp-scratchlm baa8d4f; A, exploratory, package h13_g3/)
**Exploratory.** The base registration PREREG_H13s.md was never committed (two working copies exist). Amendment 3 was committed
before the runs; Amendment 3a followed the raw runs and a look at selected scorer-progress values. Planned dose arms: T3 trap recall at 20k steps p100 99.83 %, p90 99.35 %, p50 92.70 %, chance floor p0 4.62 %; H13a′ is
uninformative because p90 fails the pre-registered floor rule (reading accuracy with random names 2.95 %); no arm reads the data
well (T2 ≤ 1.2 %). Fixed names act as keys at every dose at which they occur (A, descriptive).

### 2.6 Retrieval (sym-rag RAG-0 exploratory; RAG-1 pre-registered; sym-rag repository: RAG-0 and RAG-1 at commit e0300c7, RAG-1c first committed in 5b6f5a3)
All gold paragraphs in the top 4 on the 400 fresh questions' pool (2,783 titles): BM25 35.0 %, bge-m3 43.8 %, title lookup + one
mention hop 90.5 % (bridge_comparison 74 / 100 vs 0 and 1). On the whole dev pool (54,957 titles) 65.0 % at k = 4 and 91.3 % at
k = 10 (BM25 29.5 / 39.8 %). Symbolic retrieval works because names are keys — the property that hurts induction helps lookup.
End to end (RAG-1, 400 fresh questions, the same reader and solver): symbolic retrieval at k = 4 answers 65.75 % vs BM25 at k = 4
33.0 % (132 vs 1 questions; H-R1 holds) and 5.0 points below the gold paragraphs (70.75 %, 95 % CI −7.25 to −3.0). H-R2 asked for
non-inferiority within a 5-point margin (bootstrap lower bound above −0.05; PREREG_RAG1, rag1_test.py) and fails. A reader-guided
second hop reached 68.25 % (exploratory) and, pre-registered on new questions (RAG-1c), 61.5 % vs 56.75 % for symbolic retrieval
alone (19 vs 0, p 2e-6). It is still 4.5 points below the gold paragraphs (66.0 %, CI −7.0 to −2.25), so the same 5-point H-R2 fails
again. Provenance (A, package symrag/): RAG-0 and RAG-1c are recomputed; RAG-1's test file reproduces from per-arm files regenerated
from the stored pool reads, because the November per-arm files were not found; the bge-m3 rankings are stored, its embeddings are not.

### 2.7 Meaning from use in a tiny GPT (W lab, peer session, pre-registered; vi-mcp-scratchlm branch llm-from-scratch, commits b77a8ca … 9203788)
**Externally unverified (aggregates only; U).** The per-item outputs are not in the examiner artifact, so an examiner cannot check
these numbers; they are reported as the other session's result and no conclusion of this chapter rests on them. A tiny GPT that sees
k example sentences with the word replaced by a fresh symbol picks the right Wiktionary gloss for held-out lemmas in 43.8 % at k = 3
(chance 25 %; H-W1a holds, exact Wilcoxon over 10 seeds), more with more evidence (k = 3 vs k = 1 +3.2 points, H-W1b), German in the same
direction (3 / 3 seeds); on natural Wikipedia sentences 37.9 % (H-W1x); pretraining on 130 M Wikipedia tokens adds +1.43 points in 10 of
10 paired seeds (H-W2, called WP in the W-lab paper). If confirmed, this would fit the division of labour of section 3 (H).
Full write-up: vi-mcp-scratchlm branch llm-from-scratch, docs/W_LAB_PAPER.md (commit 71724b5; the Wikipedia study is named "WP"
there — the name W2 is reserved for the symbol model, not built yet).

### 2.8 Can a model learn to find rules by itself? Our evidence, established ILP, and four systems read in full
**Our evidence (§2.3–2.4; the level is given per bullet):**
- As a rule writer, a 0.6B model learns shapes, not predicate choice (17 / 300), and composes no new shape (0 / 200). Self-training
  does not lift it (17 → 15). **Externally unverified (aggregates only)**, §2.3.
- As a guide for the search, the information exists (within-parent AUC 0.77), but a learned guide does not beat its permuted
  control, and on blind tasks even an oracle saves only 1.41×. **Externally unverified (aggregates only)**: only the uniform-proposal
  comparator runs of that study are in the binder package, §2.3.
- On the g8e blind set (A, classification after scoring, SR_BINDER_G8E.md:88–116), the 25 qualifying tasks split as follows:
  - 10 have a **reference program outside binder-G2's grammar**: 8 use helper mechanisms outside the templates (iii), 2 use more
    positive literals than the grammar allows (i). This classifies the form of the author's reference, not the task. One of the
    10, mosaic_repeated_colour, is solved inside the grammar in 10 / 10 seeds by an equivalent form. So the count is no proof that
    10 tasks are inexpressible.
  - 9 are inside the grammar and solved, only slower than gp2's start phase (viii).
  - 6 are ordering problems inside the grammar: 5 solved later than gp2's search (ix), and webshop_coupon_scope not reached within
    the budget (vi).

  On G8d-1 the same split is 8 / 7 / 3 of 18 ((iii) 7 + (ii) 1 / (viii) 7 / (vi) 3). Among the 8, misshelved is solved through a
  constant workaround in 10 / 10 seeds.

**Position against established ILP (B for the literature; H where marked).** What binder-G and binder-G2 are, in ILP terms, and
what was and was not compared:
- **Language bias.** The binder searches a fixed grammar of clause templates whose predicate slots it fills from the task's
  signature: chains, closures, reach from a unary start, negated guards, negated sub-conjunctions (§2.3, algorithm). This is the
  same kind of bias as the metarules of meta-interpretive learning. There, "the chain metarule (P(A,B)←Q(A,C),R(C,B)) allows
  Metagol to induce programs such as …", and a hypothesis must be an instance of the metarules: "It is this condition that enforces
  the strong inductive bias in Metagol" (Cropper & Dumančić 2022, quoted from arXiv 2008.07912v2 §4.4.4 and §5.4.1; Muggleton, Lin & Tamaddoni-Nezhad 2015). It is
  also the role of Aleph's mode declarations, which "restrict the construction of the bottom clause (and in turn the hypothesis
  space)" (Cropper & Dumančić 2022, arXiv v2 §5.1.2). Popper bounds its space by a bias file, in our use max_clauses 4, max-body 5 and
  max-vars 6 with no body negation (PREREG_L1S3.md:78–80; Cropper & Morel 2021).
- **Acceptance.** Clauses are accepted by FOIL-style sequential covering (Quinlan 1990). The minimum of one covered visible
  positive follows Aleph's minpos convention (Aleph manual, https://www.cs.ox.ac.uk/activities/programinduction/Aleph/aleph.html).
- **Order.** Within a size level, candidates are tested in an order ranked by marginal data statistics (score, then tie contrast;
  binder_g2.py:726–727). That ordering is the binder's own element. FOIL uses a gain heuristic for greedy specialisation (Quinlan
  1990). Popper turns each failed hypothesis into constraints that prune generalisations or specialisations (§2.9).
  binder-G2 learns no constraints; its counterexample loop only adds a failing world to the training worlds (§2.3).
- **What was compared.**
  - The binder variants were compared only with gp2, our own genetic program search, on three blind sets: G8d-1 p 0.074, g8e
    p 0.589, and the g8f portfolio, exploratory (§2.3).
  - No established ILP system was run on G8d-1, g8e or g8f with the binder's grammar or budget. So there is no matched comparison
    with Aleph, Metagol or Popper, and the chapter claims **no advantage** of the binder over established ILP.
- **Two own data points that bound the comparison.**
  - **A2, 20.11.2026** (research/symbolic_regression/a2, protocol frozen; results_a2.json is in the repository but no per-run
    output, so **externally unverified, aggregates only**). On the 32 usable example tasks shipped with Popper 5.0.1, each with
    Popper's own bias file, Popper solved 28 and gp2 11. This is Popper's home turf (bias files written for Popper), it fits the
    listed examples with no held-out test, and the comparison is with gp2, not with the binder.
  - **L1S3** (frozen 28.11.2026, running, no result). It runs Popper 5.0.1 with full bias (arm P) next to binder-G2 (arm B) on the
    same tasks and worlds, and the prereg makes P vs B descriptive only. It is not matched either: Popper has no body negation
    there, while 42 of the 80 references use it, and Popper's program count and binder-G2's evaluation count are not the same cost
    (PREREG_L1S3.md:80, :193–197).
- **Translation–solver systems** (Logic-LM, LINC, SatLM; §2.9) translate text into a solver language and let the solver derive. They
  do not induce rules, so they position this chapter's translation results (§2.11), not the binder.
- **What the binder adds, as far as shown (H).** On our generated task formats, a data-ranked order over a fixed template grammar
  makes a simple, training-free baseline. Whether that order beats an established ILP system at the same bias and budget is
  untested.

**Four systems that "find" programs or formulas (B: read in full on 23.11.2026, quotes checked against the text at the cited
lines of our copies; supplements not read):**

| system | what proposes new structure | what the full text shows |
|---|---|---|
| DreamCoder (Ellis et al. 2021) | **symbolic** compression, not the network | New library routines come from "finding common program fragments from task solutions" found during waking, by an MDL/Bayesian refactoring objective over version spaces. The neural recognition model only "ranks candidate programs" over the existing library. It is trained on replays and on "dreams" drawn from that library. A routine therefore has to occur in some solution a bounded search already found. Scale: 100–200 tasks per domain, "around a day" on 20–100 CPUs, "approximately a year of total CPU time" to rebuild functional programming from its basis. No logic programs or predicate invention. |
| AlphaGeometry (Trinh et al. 2024) | a **learned** proposer of auxiliary constructions, called only when the symbolic engine stalls | IMO-AG-30 solved, out of 30: DD 7; DD + AR 14; DD + AR + human heuristics 18; DD + AR + GPT-4 constructions 15; AlphaGeometry 25. Ablations: without pretraining 21, without fine-tuning 23. With 20 % of the data 21; with beam 8 instead of 512, 21. Data: about 1 billion random premise sets on 100,000 CPU workers for 72 h gave 500 M proofs, 100 M unique, of which 9 M have at least one auxiliary construction. **Auxiliary constructions are not designed by a separate construction generator: the random premise generator produces all
points, and traceback identifies as auxiliary those premise objects the proof needs but the conclusion does not mention (the
"dependency difference")** between a proof's premises and the conclusion's objects. Pretraining on pure deduction proofs matters more than fine-tuning on constructions (21 vs 23). The model has 151 M parameters and a vocabulary of 757. Failures trace to rules the engine lacks; no test beyond the generator's vocabulary is reported. |
| FunSearch (Romera-Paredes et al. 2024) | a frozen pretrained code LLM (Codey), no fine-tuning, about 10^6 samples | The LLM writes only one function inside a fixed skeleton. It is "a source of diverse (syntactically correct) programs with occasionally interesting ideas". It works best with "(1) … an efficient evaluator; (2) a 'rich' scoring feedback … (as opposed to a binary signal) and (3) … a skeleton with an isolated part". Proofs fall outside its scope; MAX-SAT's count of satisfied clauses is named as a graded score. Ablation numbers are only in the supplement, which we did not read. |
| LLM-SR (Shojaee et al. 2025) | a pretrained LLM (GPT-3.5, Mixtral, GPT-4o) proposes equation skeletons; BFGS/Adam fits the constants | Ablation on Oscillation 2 (NMSE in-domain / OOD): full 2.12e-7 / 3.81e-5; without iterative refinement 1.01e-1 / 1.81e-1; without the skeleton/optimizer split 0.378 / 0.375; without the problem description 4.65e-5 / 0.0071. The search loop and the split carry most of the gain; the prior helps but is not the core. Pretrained SR Transformers (NeSymReS, E2E) "perform poorly, likely due to limited generalization from their pretraining on common benchmark distributions" to new data. Budgets are counted in iterations (2.5K vs 2M+), not in equal evaluations. |

Systems read at abstract level only (C): NeSymReS (arXiv 2106.06427), E2E (arXiv 2204.10532), TPSR (arXiv 2303.06833), DSR (arXiv
1912.04871), Hypothesis Search (arXiv 2309.05660). All of them keep a search or a verifier in the loop.

The answers to the two questions raised during the work (DreamCoder, AlphaGeometry) are kept verbatim in Appendix P.4.

**Phase 0, an oracle ceiling (descriptive, development data, 3 seeds, nothing frozen; research/symbolic_regression/hp/PHASE0.md on
sr-binder; the run outputs are local and not in an examiner package, so externally unverified, aggregates only).**
- **Two denominators, kept apart.**
  - *Registered (A, binder package, paired_tasks_g8e.csv):* in the g8e run binder-G2 solved 10 of the 40 tasks in none of its 10
    seeds, so 100 registered task–seed attempts were unsolved. The 10 tasks are carpentry_sole_source, contract_signature_deadlock,
    newsroom_publishable, phone_part_substitutes, photo_archive_levels, plumbing_dry_taps, pottery_kiln_plan, scaffold_stability,
    translation_pivot and webshop_coupon_scope.
  - *Phase 0 (exploratory, U):* 9 of those 10 tasks × seeds 0–2 = 27 trials, run after scoring on 23.11.2026 (14:21–16:27 UTC).
    The nine-task subset is the 10 minus **pottery_kiln_plan**, which was excluded before the run because its reference has no non-answer
    predicate to inject: both of its predicates, kiln_conflict and fire_today, are answers. The exclusion is recorded in this
    strand's VI status entry of 23.11.2026, about 12:20 UTC, before the run, and in the launch command, which lists the nine tasks.
    PHASE0.md itself did not record it. It has a dated correction now.
- **Result (U).** With the reference's helper predicates injected (budget 15,000), binder-G2 solves 5 of the 9 tasks and 14 of the
  27 trials: contract_signature_deadlock, newsroom_publishable, photo_archive_levels, carpentry_sole_source and
  webshop_coupon_scope. phone_part_substitutes and scaffold_stability stay unsolved. plumbing_dry_taps and translation_pivot hit the
  memory guard in every trial.
  - Two of the five, photo_archive_levels and carpentry_sole_source, are solved by neither engine in any registered seed.
  - newsroom_publishable is solved by gp2 U in 3 of 10 seeds (task median censored), by binder-G2 in none.
  - Correction: §2.8 of the round-4 text, and PHASE0.md, said "the 9 g8e tasks binder-G2 never solved (0 of 27 registered seeds)"
    and "three … solved by neither engine". Both were wrong in the ways shown above.
- So a perfect helper proposer would extend what the symbolic engine reaches. Whether a learned one gets there is open.
- In generated tasks the helper decides in only 1–2 of 20, because binder-G2 materialises each clause size level (about ×14 per
  level) and runs out of memory first. The engine after the proposal is the binding constraint, as DD+AR is AlphaGeometry's.

The helper-proposer design that followed from these readings (user decision 23.11.2026, not started) is a proposal, not a result.
It is in Appendix P.1.

### 2.9 How symbolic regression finds formulas, and how a small model could search in its thinking (literature, 24.11.2026)
This section reviews how symbolic regression (SR) finds new formulas and how a small model could search inside its thinking. The
primary sources were read in full text, or in part where marked, and their arXiv IDs checked; how the review came about is in
Appendix P.4. Everything below is level B unless marked; "(H)" marks our own inference.

**What every successful SR system shares** (Schmidt & Lipson 2009; PySR 2305.01582; AI Feynman 1905.11481 and 2006.10782; DSR
1912.04871; NeSymReS 2106.06427; E2E 2204.10532; TPSR 2303.06833; SRBench 2107.14351; Popper 2005.02259; Poppi 2104.14426):
1. **A cheap, exact evaluator that defines what counts as a law.** Hillar & Sommer (1210.7273) show that the evaluator can smuggle
   in the law: Schmidt's fitness, as published, is flat, and the working variant builds in Hamilton's or Newton's equations.
2. **A complexity prior to choose among near-equal fits.** Examples: Pareto fronts, description length in bits, TPSR's
   λ·exp(−l/L), Popper's fewest literals. Without it, fit is not discovery. Operon fits SRBench's black-box sets best yet "struggles
   to recover solutions"; PySR has Acc0.1 56.8 % but symbolic accuracy 8.1 % on LLM-SRBench's LSR-Transform.
3. **Structure separated from constants.** BFGS inside the loop (PySR, DSR), rational snapping (AI Feynman 2.0), model-initialised
   constants (E2E: skeleton + BFGS 0.40 vs model init + BFGS 0.61 Acc0.1). Popper keeps constants out of the clauses.
4. **Decomposition or a reusable library.** Dimensional analysis and separability (AI Feynman); seeded terms cut Schmidt's search
   from 30–40 h to 7–8 h; PySR's hall of fame; invented predicates (Poppi: invention shrinks the smallest solution, which is what
   ILP search cost depends on).
5. **Feedback from failure.** Popper turns each failed hypothesis into constraints (too general → prune generalisations; too
   specific → prune specialisations). NeSymReS, a one-shot decoder, "cannot adjust its posterior … but simply sample again".
- **Shared limit:** the alphabet and bias bound what can be found (missing tanh, length caps, no negation in Popper). None of
  these papers validates a new law within the paper; the evidence is rediscovery. LLM-SRBench (2504.10415) shows LLMs memorise
  known equations, and the best method reaches 31.5 % symbolic accuracy on non-memorised transforms.

**LLMs inside SR** (LaSR 2409.09359; ICSR 2404.19094; LLM-SRBench; SR-Scientist 2510.11661; PiT-PO 2602.10576; EvoTune
2504.05108; Symbolic-R1 2508.09897; FunSearch; AlphaEvolve 2506.13131):
- **The gain comes from the loop.** An external evaluator, constant fitting and selection are in every system; removing evolution
  or feedback hurts:
  - FunSearch finds the full-size set in 2 of 5 runs with evolution and 0 of 5 without;
  - ICSR's seeds-only arm is worse than its loop;
  - LLM-SRBench's data-blind baseline reaches 0–7 % symbolic accuracy.
- **Diversity management matters** (islands, forward-KL DPO in EvoTune).
- **The model prior is a proposal distribution.** Variable names matter (LaSR), and a frozen 8B ≈ GPT-4o-mini inside LLM-SR
  (30.6 vs 31.5 % symbolic accuracy).
- **Small models gain from training inside the loop.**
  - PiT-PO: frozen Llama-3.2-1B in LLM-SR 3.28 → 99.95 (Oscillation 1, Acc 0.001), via GRPO + LoRA on the search's own candidates.
    This holds only in part: on Stress-Strain the 1B stays behind a frozen 8B.
  - EvoTune (1B–3.8B): DPO on pairs from the search beats FunSearch, and beats SFT on the best programs (ReST-EM).
  - Symbolic-R1 (7B): SFT + RL lifts single-shot R² 0.201 → 0.540, and inside the LLM-SR loop to 0.743.
- **Agentic tool use needs size.** SR-Scientist: at 8B and 14B the agent loses to the fixed LLM-SR pipeline even after RL (8B
  15.5 / 20.9 vs 22.5); only at 32B does RL make it win (39.5 vs 30.5).

**Searching inside the thinking** (Stream of Search 2404.03683; Searchformer 2402.14083; DeepSeek-R1 2501.12948; Logic-RL
2502.14768; Cognitive Behaviors 2503.01307; SimpleRL-Zoo 2503.18892; Small Models Struggle 2502.12143; Open-RS 2503.16219; s1;
LIMO; CodeIt 2402.04858; SOAR 2507.14172):
- **Traces with mistakes teach search.** Stream of Search (250M, from scratch) solves 51.3 % on held-out Countdown inputs, against
  25.7 % when trained on optimal paths only. Afterwards STaR/APA raise it to 0.556/0.565. Searchformer (45M) needs fewer data
  with A* traces and bootstraps traces 26.8 % shorter than A*.
- **Prime briefly, then use RL.** About 1,000 primed traces with backtracking unlock RL at 3B, and primed incorrect solutions work
  as well as correct ones (Cognitive Behaviors). Small models learn better from short than from long chains of thought: 0.5B
  19.5 vs 14.8 (Small Models Struggle). RL from a small base is the weakest option: DeepSeek's 7B RL failed, and Distill-32B 72.6
  vs RL-32B 47.0 on AIME. Open-RS (1.5B) degrades after 150–200 GRPO steps.
- **Failed attempts are data.** CodeIt and SOAR relabel every sampled program as the solution of the outputs it actually
  produces. Without relabelling CodeIt stagnates; SOAR's 7B goes from 14.25 with search to 36.25 with learning from its own
  search.

**Checking in the head versus with a tool** (ToRA 2309.17452; ToRL 2503.23383; ReTool 2504.11536; ZeroTIR 2505.07773; PAL
2211.10435; Logic-LM 2305.12295; LINC 2310.15164; SatLM 2305.09656; CRUXEval 2401.03065; T1 2504.04718):
- **Simulating execution in text is unreliable.**
  - PAL: GSM8K 72.0 with the interpreter vs 23.2 when the model "executes" its own code.
  - SatLM: the same specification solved by Z3 69.4 vs in text 54.5 (GSM-Sys).
  - CRUXEval: 1.3B models predict short-function outputs correctly 23–27 % of the time.
  - (H) Judging 30 worlds in the head at 5 % error per world is right only (0.95)^30 ≈ 0.21 of the time.
- **Tool calls inside the reasoning work from 1.5B:** ToRL and ZeroTIR, with tool output masked from the loss and outcome-only
  rewards. But ZeroTIR's 1.5B barely learned to call the tool with a budget of 2 calls; it needs about 4 or more. Nothing has been
  tested at 0.6B.
- **Propose, then an external solver verifies** is the best-supported pattern (Logic-LM, LINC, SatLM, T1). Its weakness: within one
  attempt nothing corrects the error, so sampling or repair rounds are needed.

**From this literature to our models.** The design that follows from it (the 0.6B model as a proposer inside an external clingo
loop, then search inside the thinking, with its named risks) is a proposal, not a result. It is in Appendix P.2.

### 2.10 Teacher measurement (T1) and proposer (L1) for Z2; state 29.11.2026 (revised by strand 72's answer to review P3, docs/DISPUTATION_P3.md Appendix A); Z2-HY and Z2-TR state 04.12.2026
*Evidence levels (revised 30.11.2026 for examiner round 4, ruling §4.3 and §5.2):*
- *T1: verified at the re-scoring level (A).* The examiner ran the frozen score_t1.py and got RESULT_T1.json byte for byte. The
  solver re-checked all 1,278 answered rows (g8e 640/640, G8d-1 638/638), and the four item tables were reproduced. Re-sampling
  the teacher is not possible (identity limit below).
- *L1 pilot: frozen documents only.* Its outcome is reported from the frozen pilot result, not from shipped run outputs.
- *L1S2 gate: table-verified.* The gate score reproduces from the shipped per-item table (l1s2_gate_items.csv →
  l1s2_gate_score.json). The raw loop outputs and checkpoints are not in the package, so the loop experiment itself was not
  replayed.
- *L1S3: no evidential weight.* It is running and not scored, and its plans and outputs are not in the package.

- **T1, qwen3.8 as a teacher for rule finding** (research/symbolic_regression/t1/PLAN_T1.md, frozen 24.11.2026 10:51:00 UTC at
  62ef0993, amendments 1–9 with a UTC registration timeline in Appendix A R3; sr-binder 62ef099 … 4b72c68; result docs/SR_T1.md).
  - **What was fixed before the outcomes, and what was not** (examiner artifact p3_division/l1, PLANS/CHRONOLOGY.md):
    - Before the run: the primary measure M1 and its threshold (24.11 10:51 UTC; the run started 18:00 UTC).
    - Not before the outcomes existed, so these are not prospective:
      - the retry rule (amendment 4), after requests had failed;
      - the old-engine-only sensitivity (amendments 6–7), during the run;
      - the truncation rule (amendment 9), after the finish reasons and lengths of 1,179 old-engine rows had been seen; it
        truncated 0 of them.
    - Amendment 8 discloses an accidental look at the stages of 5 written rows (task reachable_port: arm D samples 6–7, arm N
      samples 0–2; 25.11 17:54:11 UTC). They were not counted and not used.
    - The scorer score_t1.py was committed at 25.11 19:22:54 UTC (7ad8353f), after every response existed (the launcher wrote
      "all done" at 19:21:25). Scoring followed at 19:25:00 (4b72c683).
    - None of the three late rules changes M1 (2 of 9; m1_t1.csv: plumbing_dry_taps 6 of 8 and trapped_room 5 of 8 verified in
      arm N), each for its own reason:
      - the old-engine-only recount gives the same M1 (amendments 6–7);
      - amendment 9 truncated 0 of 1,179 rows;
      - none of the 50 arm-N rows retried under amendment 4 belongs to plumbing_dry_taps or trapped_room (exclusions_t1.csv,
        class retried_once).
      This shows the rules do not move M1. It does not show the scoring was blind (wording and checks by strand 72).
  - Design: on the 80 scored development tasks (g8e, G8d-1) the teacher writes k = 8 programs per task and arm. A program counts
    only if it is exact on the training, verify and stress worlds, the engines' "solved".
  - Arms: N, predicate names and data only; D, plus the task's plain-language description, which counts as an upper bound only and
    is never tested against N.
  - Primary measure M1: how many of the 9 tasks no engine solves in any seed arm N solves (PLAN_T1.md:36). Rule: M1 ≥ 2 → step 2 is
    pre-registered and put to the user (PLAN_T1.md:51). T1 has one primary measure with a threshold rule and **no hypothesis
    test**, so no multiplicity family arises. The units are tasks (9 for M1, 80 for coverage); the 8 samples per task are repeated
    draws, not units, so the 640 samples per arm are not 640 observations. No detectable effect was planned; with 9 tasks the
    design could only detect a large rate.
  - Run: thinking off, chosen by the pilot. The run lasted 24.11. 18:00 UTC to 25.11. 19:21 UTC on a shared production server,
    with 1 worker and a load guard. It held through a server maintenance.
    - All 1,280 rows were written: 1,179 by the first engine (Strata 0.1.47) and 101 by its replacement (llama.cpp b12726).
    - 96 failed requests were retried once, and 2 failed again.
    - 0 responses were truncated.
    - **Teacher identity (limit):** the teacher's exact weights and quantisation are recorded only in a local, unpublished file, so
      T1 is not reproducible at the teacher level for an outside reader. The old-engine-only sensitivity gives the same M1.
  - **Result:** M1 = **2 of 9** in arm N. The two tasks are plumbing_dry_taps (6/8 samples verified) and trapped_room (5/8). The
    first-engine rows alone give the same count. A separate script re-ran the check on all 11 programs and verified them again.
    - M1 = 2 of 9 crosses the registered threshold of 2 exactly. As an estimate, the teacher's rate on such tasks is 2/9, exact
      95 % CI [2.8 %, 60.0 %]. One teacher, one prompt, k = 8, thinking off.
    - A threshold rule fired; this is not evidence that distillation will help (the distillation stage L1S2 later failed its gate,
      see L1 below).
  - Further measures (descriptive; exact 95 % CIs; the sample-level shares are too narrow because the 8 samples of one task are not
    independent):

    | measure | value | exact 95 % CI |
    |---|---|---|
    | arm N tasks solved | 64/80 | [69.6 %, 88.1 %] |
    | arm D tasks solved | 74/80 | [84.4 %, 97.2 %] |
    | arm D M1 | 5/9 | [21.2 %, 86.3 %] |
    | train-exact but wrong on held-out, arm N | 40/418 = 9.6 % | [6.9 %, 12.8 %]; task-clustered bootstrap [3.0 %, 17.6 %] |
    | train-exact but wrong on held-out, arm D | 4/503 = 0.8 % | [0.2 %, 2.0 %] |

    - On these 80 development tasks, 2 tasks are solved only by the teacher (arm N) and 9 only by the engines (7 of kind c), under
      one quantised teacher, its engine change mid-run, and the engines' fixed search spaces.
    - Distillation rows must therefore pass the full check (STaR's false positive).
    - The item tables and the clustered intervals are in the examiner artifact p3_division/l1 (local).
  - **Hypothese:** both new solutions invent a recursive reachability predicate and negate it, and this is the shape the engines
    miss. It is not yet checked against the engines' search spaces.
- **L1, a small proposer inside a clingo loop** (chronology from strand 72, Appendix A R5):

  | commit (UTC) | event |
  |---|---|
  | f19c557a 2026-11-25T20:37:34Z | PREREG_L1 stage S frozen: a small from-scratch proposer (4.8 M parameters, 10 seeds), not Qwen3-0.6B |
  | ba3ec51b 2026-11-26T09:28:01Z (corrected 30.11.2026 from 09:28:08Z: author and committer time of the git object are both 10:28:01+01:00) | L1 pilot: setup failure by the frozen rule (best share 1/94); no main runs (frozen documents only) |
  | 94558431 2026-11-26T10:08Z | PREREG_L1S2 frozen: from-scratch student on qwen3.8-distilled programs (T1's teacher rows enter); Qwen3-0.6B is a named alternative only |
  | 0d7c1513 2026-11-28T12:12:26Z | **L1S2 gate FAIL**: 23/236 = 9.75 % < 10 % (exact 95 % [6.3 %, 14.3 %]); table-verified, the raw loops are not shipped |

  - Before the freeze, a smoke test of the loop with base Qwen3-0.6B on CPU gave 0 of 3 dev tasks, with 13 of 18 replies hitting the
    256-token budget (docs/PREREG_L1.md:217). That was a smoke test, not a measurement.
  - The task generator is not reproducible across processes (hash seed; PREREG_L1 amendment 2, 4f20b650); the rows built from it are
    deterministic and stored.
  - The blind set g8g's references are unread. That does not make g8g untouched: PREREG_L1 amendment 3 (1e58da59) had already run
    the engine gp2 U on g8g, so engine evaluations of its tasks existed. What that run exposed beyond counts is not stated here.
  - Running, not yet scored, no evidential weight here: L1S3 (frozen 308e4ed7, 2026-11-28T14:51:07Z; HB / HP vs the B / P engine arms, task medians as the unit),
    with amendment 1 (a Popper watchdog) and amendment 2 (P_nopi / HP_nopi as their own family).
- **Z2-HY, a teacher in front of the binder** (PREREG_Z2_HY, frozen on sr-binder at commit 4b82cb1e, 2026-12-01T12:22:36Z, before
  any teacher call, gp2 run or binder run on g8h; CPU arms state 02.12.2026, result state 04.12.2026).
  - **Task set:** g8h, a fourth blind set of 40 tasks by an independent author: kinds a/b/c = 10/15/15, 685 of 685 author checks
    passed.
  - **Arms:**
    - T: the teacher alone, up to 8 samples, stopping at the first verified one;
    - TB: T, then binder-G2;
    - TH: T, then the binder ordered by the teacher's samples;
    - TF: T, then the binder filtered by those samples;
    - G: gp2 U.
  - **Z2 (counted):** TH beats G on at least 35 of 40 task medians. The stated prediction, before data, is about 30, so Z2 is
    probably missed (Hypothese).
  - **CPU arms (recounted within the project; RESULT_Z2_cpu.md, symbolic-regression commit 34cb0371).** The two arms that need no
    teacher ran on 2026-12-01 under 4 GB memory scopes.
    - **gp2 U:** 398 of 400 (task, seed) result files, 312 solved, 14.85 h summed run time. bookbinding_leather seeds 2 and 8 were
      killed by memory twice each, so they are censored by the prereg's rule.
    - **TB, binder part:** 399 of 400 result files, 328 solved, 6.59 h. standards_citations seed 2 hit the 3,600 s wall limit on
      both tries, so it is censored.
    - The runner logs (exits.txt, sha256 f9ad619e… and c8c67793…) and a hash list of the 797 raw result files are committed. The
      counts equal the coordinating session's first count.
  - The CPU counts above are inputs of the registered result below; on their own they decide nothing.
- **Z2-HY result** (pre-registered; recounted within the project, not yet in the examiner artifact; docs/RESULT_Z2_HY.md, sr-binder
  commit 32b8ce4f, corrected in 6e027751; state 04.12.2026).
  - **Correction (04.12.2026, after 09:05Z):** the first teacher was called "the 27B" in this section's first version (7cbfdc17) and
    in the Z2 documents. It is the 177B model Qwen3.8-Flash-Next (UD-IQ4_XS, 176.9 B parameters; endpoint alias qwen27b), the same
    model as T1 and L1S2. The 35B is correct. No number changes (sr-binder docs/CORRECTION_Z2_TEACHER_SIZE.md, 3d07773c).
  - **Teacher:** by amendment 3 (24634e63, the user's decision), the 35B (Qwen3.6-35B-A3B, Q4) replaced the 177B. It ran as a
    complete new run: 2,003 rows over 400 pairs (T35.jsonl, sha256 4aa814f7…). The prediction of about 30 was kept as written for
    the 177B.
  - **Recount:** the coordinating session reran the frozen scorer into its own directory and got byte-identical output
    (z2hy_result.json 93c75a6b…). It also recounted every number below with its own code from the raw files (2026-12-04 06:06Z).

  | measure | value |
  |---|---|
  | **Z2: tasks with TH median < gp2 U median** | **26 of 40** (needed ≥ 35): **not met** |
  | H-HY: TH < TF (one-sided Wilcoxon over 40 task medians) | fewer 0, more 4, tie 36; p = 0.966: does not hold |
  | Z2 count of T / TB / TF (descriptive) | 20 / 28 / 28 |
  | teacher-verified pairs | 204 of 400 |
  | solved seeds of 400: G / T / TB / TH / TF | 312 / 204 / 350 / 350 / 347 |

  - Z2 was missed as predicted, but 4 tasks below the predicted 30. TH ≤ TF held on every task: the opposite of the direction H-HY
    tests.
  - **W1** (a descriptive line, never the verdict): with the 4 tasks no arm solves outside the denominator, TH counts 26 of 36.
- **Z2-TR, a model-free repair before the binder** (PREREG_Z2_TR frozen at 9cca99e7; docs/RESULT_Z2_TR.md, sr-binder 32b8ce4f;
  recounted by the coordinating session, byte-identical scorer output f0c13ef6…).
  - Design: up to 600 one-edit and best-first repairs of the teacher's 8 failed programs, then TB's binder run.
  - Result: TR beats gp2 U on **27 of 40** tasks, so Z2 is not met. H-TR (TR < TH) does not hold: fewer 9, more 5, tie 26, p = 0.136.
  - Of 196 repair pairs, 67 were repaired; TR solves 352 of 400 seeds.
- **Deviations, all named in the result documents.**
  - Night 2's plumbing-gate stop and amendment 2 (6b3c2776).
  - The external stop of the 177B at 2026-12-03 17:44:28Z (991 rows, 256 complete pairs), then amendment 3.
  - 8 samples cut by the endpoint's proxy after 900 s (HTTP 504, 5 pairs), scored as unverified samples, as the script states.
  - 2 gp2 jobs killed by memory (bookbinding_leather seeds 2, 8) and 3 wall-limit runs (standards_citations seed 2 in TB, TH, TF),
    all CENSOR as pre-stated.
  - A stale "DRAFT … NOT frozen" line in the docstring of the frozen score_z2tr.py (sha256 3c9d32db…). The file was not changed.
- **Descriptive findings (A, post hoc; RESULT_Z2_HY.md §3, RESEARCH_Z2_2026-12-04.md, sr-binder 74496c05).**
  - **The filter TF equals TB** on 192 of 195 fallback pairs. The failed samples mention nearly every input predicate, so the
    filter keeps the whole vocabulary.
  - **TH's only cost is one stage budget.**
    - On 4 tasks with 4 inputs, TH's first stage (the top 3 inputs by prior share) fails on all 39 fallback pairs: on 34 at its cap of
      7,500 evaluations, on 5 earlier.
    - **Correction:** the first version of RESULT_Z2_HY (32b8ce4f) said 33 and 6. The coordinating session's recount gave 34 and 5.
      The correction is a separate commit with a visible note (6e027751); the 5 listed pairs were already the right ones.
  - **Every solved binder fallback program uses all its task's inputs:** 146 of 146 pairs (2 of 2 inputs on 68, 3 of 3 on 39, 4 of 4
    on 39). So TH equals TB on tasks with up to 3 inputs. On 4-input tasks it can only lose its first stage.
  - **Ceiling of the existing components:** the best task median over T, TB, TH, TF and TR (an oracle, no registered arm) beats gp2
    U on 29 of 40.
    - 4 tasks are solved by no method: dye_workshop_orders, grant_fundable, space_station_escape, standards_citations, all kind c.
    - 2 are solved only by gp2.
    - On 5, gp2 is cheaper.
  - **The stopped 177B run (descriptive only, never scored):** on the 256 pairs complete in both runs, the 177B verified 169 pairs and
    the 35B 128.
- **Why the prior gives nothing here (literature B, read 04.12.2026; the reasoning is H).**
  - Sort-and-add (DeepCoder, Balog et al., ICLR 2017, §4.4) saves work when a target uses few of many functions: C = 34 DSL
    functions (§4.3), programs of length 3 and 5 (§5.1).
  - HySynth's binary surrogate (Barke et al., NeurIPS 2024, §4.1–4.2) "excludes essential components" when a needed component is
    absent from the samples.
  - On g8h, targets use every one of 2–4 inputs (above), so no input can be dropped or postponed. Hypothese: the result is
    structural, not a tuning miss; k0 = 4 or a soft weighting would make TH equal TB, not better.
- **After the result: development only.** By the user's decision of 2026-12-04, g8h is development material from then on
  (docs/G8H_SPENT.md). Nothing below is a Z2 count.
  - **A combination chosen post hoc** (z2/explore_z2_union.py, sr-binder 56f39a90).
    - The arm: interleave the 177B's and the 35B's samples (177B first, 16 calls), then binder-G2.
    - It counts 35 of 40 against gp2 U on the seeds both teacher runs completed (6–7 per task). The coordinating session recounted
      35, and also the 4 + 4 variant 35 and the 35B alone 27.
    - The 177B alone counts 34.
    - A paired seed bootstrap gives P(count ≥ 35) ≈ 0.37. This is H and was not recounted.
    - It was chosen after the g8h results were read, so it is not a test. A test would need a new blind set; a draft prereg exists
      (PREREG_Z2_U_draft.md, not frozen), and the user decided to develop first.
  - **Why the 4 unsolved tasks fail** (their reference programs read as development material):
    - standards_citations is expressible in binder-G2, as a closure plus a negated one-literal sub-conjunction, but the search
      exhausts its budget on 143,795 size-4 candidates;
    - grant_fundable needs a negated sub-conjunction with two negated literals (binder-G2 allows one);
    - dye_workshop_orders needs 5 clauses and a clause with 4 positive literals (bounds 4 and 3), or an invented colour-mixing
      helper;
    - space_station_escape needs a negated reach whose guard is itself a derived recursive predicate. That is predicate invention
      beyond binder-G2's templates.
  - **Two development runs were running at this section's cutoff** (no numbers here):
    - the teacher's failed samples' helper predicates as background predicates of binder-G2;
    - matched-budget failure feedback on the 35B, with one repair after each fresh sample. Olausson et al. (§1) find repair "higher
      or equally high with i.i.d. sampling … especially when the budget is small", so this is not expected to win by default.
- **Answer for Z2 at this cutoff:** missed in both registered tests (TH 26, TR 27). No reordering of the existing components
  reaches 35 (oracle 29). Hypothese: a method with a real chance must win almost every task that some method solves, in one
  registered arm, on a new blind set.
- **BabyLM suitability of these teachers (B, read 04.12.2026 by strand 72; it agrees with the reading in §2.12).**
  - BabyLM 2026 takes external models only from a list on its website (CFP arXiv 2602.20092 §4.1). The website FAQ approves Llama
    3.1 8B, 3.2 3B and 3.2 1B Instruct, any language model below 1B parameters, and the Qwen 2.5, 3 and 3.5 families up to 9B
    (https://babylm.github.io/faqs.html).
  - The CFP (§4.1) forbids revealing the external model's "tokenizer, weights, hidden states, or output distribution" to the
    submission model. Text the external models generate counts against the 100M-word budget (10M for Strict-small). The website
    FAQ also says "yes, distilling" for generating the budget's text, so the two texts are not fully consistent.
  - So T1's and L1S2's teacher (qwen3.8-flash-next, 177B per §2.12) and Z2's teachers (the same 177B model, endpoint alias qwen27b, and the 35B; corrected 04.12.2026 from "27B, 35B" in
    06fcf830) are not approved teachers for a
    competition entry. L1S2's distilled rows would also count as generated text.
  - These results stay as measured; only their use in a competition entry is excluded.
  - For non-competition workshop papers, the CFP names an exemption only for the epoch limit (§4.2). Whether the teacher list and
    the budget apply to them is not stated. Hypothese: the paper track does not require them, and this needs the organisers'
    answer.

### 2.11 Thinking in clingo: does an untrained 0.6B model reason better by writing a program? (CT S0, goal Z12)
*Pre-registered (PREREG_CT_S0, vi-mcp-sr-binder branch clingo-think, commit 3234659); result commit b278cf7
(research/clingo_think/RESULT_CT_S0.txt); recounted by the coordinating session (A).*
- **Question.** Instead of deriving in its own text (§2.4), can the model *formalise* — write facts, rules and the goal as a clingo
  program, let clingo derive, read the result and repair the program after the solver's report? S0 measures the headroom of the
  untrained model before any training.
- **Items.** 100 family-D items: 50 multi-step deductions from the frozen R2-small/Z3 generator (CT-own library and item seeds;
  depths 1, 2, 3, 5, 7; 0 overlap with the 3,000 Z3 test prompts; each checked with clingo to have exactly one answer), each in
  the generator's notation (sym) and as English sentences (nl).
- **Arms** (Qwen3-0.6B, greedy, fp32 CPU, 1,536 generated tokens per item and arm; a reply that reaches the budget fails):
  Pcot — step-by-step prose, thinking off (primary comparison); P — Qwen3 thinking mode; C1 — a clingo program with up to three
  calls and a label-free solver report (syntax error, unsatisfiable, no answer, several answers, several models; never the gold);
  C0 — the first call of C1; C1sim — the program plus the answer the model states for it, scored on the statement (PAL §6 analogue).
- **Result (A).** Solved of 100: Pcot 16, P 5, C1 5, C0 5, C1sim 1 (its programs, run by clingo, 4). The pre-registered hypothesis
  C1 > Pcot is **not shown and points the other way**: 3 items only C1 solves, 14 only Pcot (exact McNemar p 0.0127, Holm-adjusted
  0.0509). Exploratory, at the deduction level (each deduction appears in two surfaces): C1 wins more surfaces on 2 deductions,
  Pcot on 12, 36 ties (exact two-sided sign test p 0.0129); the mean difference in surfaces solved per deduction is −0.22
  (95 % percentile bootstrap over deductions [−0.38, −0.08], 10,000 resamples, random.Random(1); research/clingo_think/bootstrap_p3.py; the sign test is from reanalyse_p3.py). This is exploratory and unadjusted; it does not replace the registered four-test family, in which S0's H1 is not shown. C1 > C0 (0 vs 0), C1sim-run >
  C1sim-stated (4 vs 1, p 0.375) and C1 > P (5 vs 5) are not shown either. No cell of depth ×
  surface has C1 above 2/10; on English items C1 solves 0/50.
- **Why (A, descriptive).** Of C1's calls, 77 end in a syntax or grounding error, 37 in several answer sets, 21 without an answer
  atom, 6 run cleanly; 59 of 100 items exhaust the budget (mean 1,343 tokens), and the solver report never led to a repair (C1 = C0
  on every item). The thinking mode fails differently: 76 of 100 replies reach the budget while re-reading facts. A three-item smoke
  run before freezing (C1 2 of 3) was not representative; it is reported in the diary and was not scored.
- **Reading.** The pre-registered reading rule (PREREG_CT_S0.md:67–68) chose supervised training before any reinforcement
  learning. That is a design decision, not a finding about trainability. Greedy 5 / 100 does not measure how often sampling finds a
  right program (pass@k), so it does not show that there is no edge of competence. A group of samples that are all wrong gives no
  gradient. Yue et al. find that current RLVR "rarely elicits fundamentally new reasoning patterns" (arXiv 2504.13837 v5, §7). That
  is an empirical finding under pass@k with large k, which they say emerging techniques may change; it is not an impossibility
  result. S1 (§2.11.1) therefore teaches the notation by supervised fine-tuning before any reinforcement learning; the plan for S1
  as it was written before S1 is in Appendix P.4.

#### 2.11.1 After training: writing the program versus writing the derivation (CT S1, parts A and B)
*Pre-registered: PREREG_CT_S1 (part A) and PREREG_CT_S1B (part B) with Amendments 1–3, branch clingo-think, research/clingo_think/.
Results: RESULT_CT_S1A.txt and RESULT_CT_S1B.txt (frozen analysis fc15c6c, exploratory addendum 9ead37d). Recounted from hash-verified
eval.json files (A); the addendum is exploratory (A, exploratory).*
- **Design.** Family-D deductions as in S0, in two surfaces (sym, nl). The training depth is 1–3; the tests are testI (in
  distribution), testD5 and testD7 (depths 5 and 7). Four arms:
  - D writes the derivation and ends with "answer: eN".
  - G writes the clingo program, and clingo derives.
  - GR is G plus repair rows. It is evaluated without a report ("none"), with the item's solver report ("rep") and with another
    item's report ("perm").
  - Primary measure: solved. Primary test H1: testD7, G "none" > D.
- **Part A, a from-scratch model** (4.84 M parameters, 5,000 steps, 10 seeds; exact Wilcoxon over seeds, Holm):
  - **Chronology** (CT artifact PLANS/CHRONOLOGY.md, 25.11.2026 UTC).
    - Plan 08:55:58. Amendment 1 at 09:10:19 sets the generation budget from the longest gold target. Amendment 2 at 09:14:40
      sets 5,000 steps, after the step time of an unscored smoke of a superseded kit (09:07–09:08). The corrected runner started
      at 09:20:49 (RESULTS/s1a/run_ct_s1a.log:5).
    - The analysis and the test family precede every scored run. The training budget follows a timing observation, so
      "before any data" would be too strong.
    - Arm F was never run. Amendment 2 made it optional and last, and a STOP file ended the runner before it; "F vs G" is
      not measured (RESULT_CT_S1A.txt:3).
  - **The opposite of H1.** D beats G at depth 7 in every seed: 36.4 vs 0.7 solved of 300 per seed (Holm p 0.0078). At depth 5 it
    is 45.6 vs 2.4.
  - **Repair helps.** GR "rep" > "none" holds: 10.2 vs 3.4 of 600 per seed. But real reports help no more than permuted ones
    (rep vs perm, Holm p 0.81; no difference shown, which is not evidence of equivalence).
  - **Not learned.** The undertraining guard marks D (19.4 % on testI) and GR (48.1 %) as not learned in 5,000 steps.
- **Part B, Qwen3-0.6B + LoRA** (one epoch, three seeds; exact McNemar by item on seed 0, Holm, replication in seeds 1 and 2):
  - **H1B holds.** testD7: G "none" 524 vs D 300 of 600 (discordant 266 vs 42, Holm p 1.7e-40). Seeds 1 and 2 go the same way:
    595 vs 128 and 599 vs 225.
  - **H2B holds.** testD5: 595 vs 390 (Holm p 2.1e-58).
  - **H3B is not shown.** GR "rep" > "none" on D5+D7: 1,164 vs 1,159, discordant 5 vs 0, Holm p 0.125.
  - **H4B is not shown.** GR "rep" and "perm" solve exactly the same items in every seed.
  - **Ceiling.** GR "none" already solves 96.6–99.1 % of D5+D7, which leaves the repair tests almost nothing to discriminate.
  - **Guard.** D reaches 0.763 on testI, G and GR 1.000. No arm counts as not learned.
  - **Seeds.** The direction replicates, but the size varies. testD7 solved share, seeds 0 / 1 / 2: G 87.3 / 99.2 / 99.8 %,
    D 50.0 / 21.3 / 37.5 %.
  - **Deduction level (A, exploratory re-analysis, research/clingo_think/reanalyse_p3.py; docs/DISPUTATION_P3.md).** Every test
    deduction appears in two surfaces (300 deductions × sym/nl), so the item-level McNemar counts paired surfaces as independent.
    The same comparison as a sign test over deductions (score = surfaces solved, 0–2) gives the same answer.
    - H1B, seed 0: G more on 178 deductions, D more on 22, p 1.6e-31 (item level 266 vs 42).
    - H2B, seed 0: 146 vs 2, p 6.2e-41.
    - Seeds 1 and 2: 271 vs 0 and 235 vs 0 on testD7.
    - Effect size, H1B's comparison: mean G − D surfaces solved per deduction (−2…2), 95 % percentile bootstrap over the 300
      deductions (10,000 resamples, random.Random(1); research/clingo_think/bootstrap_p3.py, unregistered):

      | seed | testD7 | testD5 |
      |---|---|---|
      | 0 | 0.747 [0.647, 0.847] | 0.683 [0.593, 0.773] |
      | 1 | 1.557 [1.480, 1.630] | 1.013 [0.917, 1.110] |
      | 2 | 1.247 [1.160, 1.333] | 0.980 [0.887, 1.073] |
  - **Validity next to the final answer, both arms (A, exploratory, same script).**
    - D trace-valid on testD7, seeds 0 / 1 / 2: 97 / 12 / 74 of 600.
    - G program equal to the gold program: 518 / 594 / 599 of 600. That is a strict proxy, since a correct program that differs
      from the gold one counts as invalid.
    - Valid D vs exact G by deduction, seed 0: 5 vs 262.
  - **Output length and budget.** D's gold targets are shorter than G's (testD7 mean 287 vs 357 characters), and both arms'
    outputs match their targets' length (D 278, G 355). Budget hits are 0 for every arm, set and seed (budget D 412, G 478 tokens).
    So truncation was absent and D's targets were not longer than G's. That rules out these two explanations only; differences in
    representation, optimisation and the kind of computation (transliteration against derivation, see below) remain.
- **Part A against part B.** The reading rule fixed in PREREG_CT_S1B says a G advantage that appears only in part B means the
  pretrained model is needed to write the notation. That rule is a pre-registered interpretation, not a causal identification.
  The two parts differ in pretraining, size (4.84 M vs 0.6 B), architecture, tokenizer, optimiser settings and training exposure,
  and part A's D and GR fail the learning guard. The contrast is therefore read only as "under these two set-ups, only the
  pretrained one wrote the notation". On sym items, solved of 300 per seed:

  | arm and condition | testD5 A | testD5 B | testD7 A | testD7 B |
  |---|---|---|---|---|
  | D | 45.6 | 164.7 | 36.4 | 100.0 |
  | G | 2.4 | 299.7 | 0.7 | 300.0 |
  | GR "rep" | 5.2 | 300.0 | 5.0 | 300.0 |

- **What G actually learned: transliteration (A, exploratory).**
  - The problem text states every rule and the goal chain. In sym it is nearly clingo syntax; in nl each rule has one fixed
    template. G's target is therefore a deterministic transliteration of its input.
  - G's training loss rounds to 0.0000 after about 40–60 of 625 steps.
  - In ≥ 98.9 % of the solved items the program equals the gold program exactly (G seed 0, testD7: 518 of 524).
  - The remaining errors sit at goal-chain positions longer than any training chain, in nl. One example drops an argument from
    the last link; another swaps the last link's arguments.
  - So part B shows reliable transliteration by the pretrained model, not formalisation or reasoning. Translating varied language
    into rules the text does not spell out is the hard part in the literature, and part B did not measure it. LINC names
    information lost in formalisation next to syntax errors (§5.1).
- **D's right answers mostly come with invalid derivations (A, exploratory).**
  - D was scored by its final answer line only, a flaw named before part B. Afterwards check_d_traces.py checked every step
    against the gold rules and the facts. It passes all 1,800 gold traces and no corrupted trace.
  - testD7, solved vs trace-valid, seeds 0/1/2: 300/97, 128/12, 225/74. So 67–91 % of D's right depth-7 answers rest on an invalid
    derivation.
  - testI: 458/416, 461/411, 408/353.
  - With 8 entities a uniform guess is right with probability 0.125. A valid trace by chance is essentially impossible.
  - H1B's direction therefore stands and grows: 518 of G's 524 solved items (seed 0, testD7) are exact gold programs; the other 6
    reach the gold answer with a non-identical program (not checked for semantic equivalence). D's solved items mostly rest on
    invalid derivations.
  - This matches the literature:
    - Faith and Fate (§3.2): fully correct intermediate steps "sharply decrease" with depth, and right answers with wrong
      computation are common.
    - ProofWriter: all-at-once proof generation generalises poorly to longer proofs, while the iterative model, one inference per
      call, is robust.
- **Why repair added nothing (A for our observations, B for the literature).**
  - Our observation (A): our reports are high level ("no answer/1 atom"), and they arrived at the ceiling.
  - Olausson et al. (§3.1) find execution error messages "usually very high-level, providing little signal for repair", with
    gains limited near the ceiling (§4.1).
  - Chen et al. (§5.1) find that simple feedback alone does not notably improve performance on Spider, where no unit tests are
    available. On TransCoder and MBPP, where at least one unit test runs, simple feedback does improve the predictions.
  - Neither repair paper reports a permuted-feedback control like our "perm" condition. A full-text search of both (arXiv
    2306.09896 v5 and 2304.05128 v2, appendices included, 29.11.2026) found none. Their feedback variants are stronger-model and
    human feedback (Olausson), and simple / unit-test / explanation / trace feedback (Chen).
- **A correction to our own literature reading** (research diary, commit bc1f691; first stated wrongly in the CT diary and in a
  message between sessions):
  - *Wrong:* "Logic-LM's self-refinement raises executability, not accuracy."
    *Correct:* it raises the executable rate (Exe_Rate; Table 3, GPT-3.5: FOLIO 66.7 → 84.3, AR-LSAT 11.3 → 21.8, ProofWriter
    87.3 → 95.6). Exe_Acc, the accuracy on the executable subset only, moves little (GPT-3.5 FOLIO +2.5, AR-LSAT +2.6; GPT-4
    −0.5, −1.2). §4.4 says accuracy "tends to stagnate". End-to-end accuracy is not what Exe_Acc measures.
  - *Wrong:* "the largest error class of solver-backed systems is wrong but satisfiable formulas", attributed to Logic-LM, LINC
    and SatLM together.
    *Correct:* only SatLM ranks error classes (Table 5 of v3). "Incorrect" (satisfiable but wrong) is the largest class on GSM-Sys
    (20.6 %) and GSM (21.2 %). On Clutrr, UNSAT (15.5 %) exceeds Incorrect (7.7 %). Logic-LM gives no error counts, only
    qualitative examples (§4.5). LINC counts syntax errors and names semantic classes without such a ranking.
    *Correction of 04.12.2026:* this item cited the SatLM table as "Table 4" until commit 7c424f81. In v3, the version referenced,
    Table 4 is the log-likelihood table and the error classes are Table 5; the numbers were right (re-checked against the v3 PDF).
  - The consequence stands: a solver cannot flag a satisfiable but wrong formalisation. Scoring a program needs differential
    testing against the gold program, not execution alone.
- **Limits.**
  - Seeds 0–1 ran on an RTX 3070 and seed 2 on an RTX 3060, the same split for every arm. Numerical differences between GPUs are
    not separated from seed variance. On the same GPU, seed and code, a rerun reproduced every item.
  - **Two technical incidents** (a GPU memory fallback that stalled GR seed 2, attempt 1, and an out-of-memory recovery that did not
    free memory and stopped G seed 0) led to repeats from scratch on the same code and data; their operational account is in
    Appendix P.3. Amendment 3 (frozen before the G seed 0 rerun) changed only the recovery.
    - G seed 2 finished on the old code without any split, 51 s before Amendment 3 was frozen. It was kept by a decision taken
      after its counts were known, **against Amendment 3's own frozen instruction** to drop it "whatever state it has reached …
      never scored" (PREREG_CT_S1B_AMEND3.md:86–88). This inclusion is therefore not prospective.
      - With zero splits a rerun would have taken the same code path, since Amendment 3 changes only the OOM recovery.
      - Seed 2 enters only the replication condition of H1B/H2B, not the primary seed-0 tests. Without it the replication rests
        on seed 1 alone (testD7: 595 vs 128).
  - The repair tests had no room because of the ceiling, and D was scored on its answer only (see above).
- **CT S2** (PREREG_CT_S2.md, frozen 28.11.2026 13:32 UTC, commit 1764216c) addresses the limits above (Appendix P.4). Its Qwen
  part is scored in §2.11.3 (added 01.12.2026), its from-scratch part A2 in §2.11.2.

#### 2.11.2 Prose rules in a 4.84 M from-scratch GPT (CT part A2, scored calibration (gating) runs, no confirmatory A2 runs; research/clingo_think/DIARY.md 28.11.2026)
*Gate frozen before this run's data, after A2-cal and its diagnosis had been seen: PREREG_CT_S2_A2CAL2.md, sha e055f193…, commit
d85f7960 (28.11.2026 16:47:41 UTC; the run started 17:34:19). The threshold is prospective to this run, not to every A2 observation. It is a scored calibration
(gating) run, excluded from confirmatory hypothesis tests; the gate decides only whether confirmatory A2 runs follow. Part A2 is the from-scratch half of CT S2 (PREREG_CT_S2.md, sha fb91be81…).
Every research/clingo_think/… path in §2.11–2.11.2 is on branch clingo-think, as in §2.11.1; this branch does not carry them.*
The model is a from-scratch GPT with 4.84 M parameters, arm D: it writes the whole derivation, and every step is checked against the
gold clauses (s2_score.check_trace). The rules are given as English sentences.
- With 10,000 training items (A2-cal, setting "hard") the model overfits; this run is the overfit control. 100 / 100 training
  derivations are valid, against 1–12 / 100 held-out ones. Held-out loss rises from 5k to 20k steps.
- With 100,000 items (one seed, setting c2) the in-sample/held-out gap collapses ("gap collapse"), but the step is not learned.
  - Budget: 20,000 steps × batch 32 = 640,000 row presentations. The mean row is 503 tokens under the model's tokenizer
    (397 prompt + 105 target; research/clingo_think/DIARY.md 29.11.2026, from train_D.jsonl). That is about 322 M token positions,
    67 M of them target tokens.
  - calI (depths 1–3): 13 / 300 valid, 4.33 % (Wilson 95 % [2.55 %, 7.27 %]).
  - calT7 (depth 7): 0 / 300 valid. Zero observed is not zero: the two-sided Clopper–Pearson 95 % upper bound is 1.22 %.
  - First steps: 17 / 100 held out vs 22 / 100 in sample.
- The gate (≥ 150 / 300 on calI and ≥ 1 / 300 on calT7) failed, so there are no confirmatory A2 runs.
- The trace checker rejects invalid steps, not only accepts gold ones (A, exploratory; research/clingo_think/mutate_check_trace.py,
  results_checker/). A mutation test of the same 600 gold traces rejected all 1,986 targeted invalid steps, in four classes:
  another rule's body, a wrong binding, an underived premise, a negated fact. This validates the checker against these four
  classes, not in general.
  - It rejected each at the mutated step, with the class's reason.
  - Three deliberately broken checkers are each caught in their own class.
  - Whole-trace rejection alone does not detect a broken step check: with negation checking switched off, every mutated trace was
    still rejected, because later gold steps lack the replaced conclusion.
- **Exploratory** (a post-outcome diagnostic: the classifier research/clingo_think/classify_a2cal2_errors.py was written after the
  gate result and is not registered). The most common first error (145 of 287, 50.5 %) uses the body of another rule of the same
  prompt: the form is right, the rule is the wrong one.
  - PrOntoQA reports the opposite profile for its best model, text-davinci-002 (InstructGPT): valid single steps, weak proof
    planning (arXiv 2210.01240, §1, §5.3–5.4).
  - Its smaller GPT-3 models make more invalid steps, and only text-davinci-002 beats chance (§5.3).
  - The tasks differ, so this is a contrast, not a causal comparison.
- Whether the model is too small, too shallow or trained too briefly is open (H). No capacity, depth or duration test was made.
  - Ye et al. (arXiv 2407.20311 v1, §6, App. F) train GPT2-small-scale models (about 100 M parameters, about 20× ours) for
    100,000 steps × 512 × 768 or 200,000 × 256 × 1,024 context positions. That is about 39.3 B or 52.4 B positions, about 120–160×
    our 322 M (our arithmetic from their stated settings). They name depth as crucial.
  - Wang et al. (arXiv 2405.15071 v3) need training far beyond overfitting. They name the training distribution (the
    inferred-to-atomic ratio) as deciding, and report in App. B that scaling does not change the qualitative behaviour.
  - Neither result diagnoses our failure; they keep size, depth, duration and distribution open as explanations.

#### 2.11.3 Formalising varied English: program against derivation, seeds 0–2 (CT S2, Qwen part; pre-registered; updated 04.12.2026)
*Pre-registrations: PREREG_CT_S2.md (sha fb91be81…, frozen 28.11.2026 13:32 UTC, commit 1764216c); Amendment 1 (seeds 1–2 only for
D, G and GR; H2 and H3 not tested; sha 8b817188…, commit 706d30e7, written after the seed-0 results); Amendment 2 (scorer fix for
non-ASCII programs; sha 84e20f03…, commit a7088426, frozen before the code change e49da17b). Analysis: research/clingo_think/
analyze_s2.py, written after the seed-0 counts had been seen and frozen before it read any seed-1 or seed-2 file (ANALYZE_S2.sha256
de3a4e51…, commit ce7d8129; mapping of every output field to a prereg line in research/clingo_think/DIARY.md, 01.12.2026 11:05 UTC).
Result: results_s2/analysis_seeds012.json (sha 3bbf8ba8…), recomputed byte-identically by the coordinating session from the
20 hash-checked eval and training files (results_s2/inputs_seeds012.sha256), commit 7c6d417d. All paths are on branch clingo-think.*

S2 removes S1B's transliteration (§2.11.1): the rules are variable-free English in four phrasing families, one of them (template 3)
held out of training; depth lives only in the facts; decoy entities are added. Qwen3-0.6B + LoRA (S1B recipe, one epoch) writes
either the derivation (arm D, scored trace-valid step by step against the gold clauses) or a clingo program (arm G, scored semantic:
the gold answer on the item's facts and agreement with the gold program on 20 random fact sets). GR adds 2,000 repair rows to G's
training. D-iter derives one step per call with a step checker (seed 0 only). 600 items per test file; testD7 (depth 7, held-out
template) is the primary file.

**Registered verdicts** (primary analysis on seed 0; a hypothesis holds only if its seed-0 test holds AND seeds 1 and 2 point the
same way, PREREG_CT_S2.md:94, 105):
- **H1** (testD7, G semantic > D trace-valid): **not held.** Seed 0 goes the opposite way: G alone right on 22 items, D alone on
  106 (exact two-sided McNemar p 2.2e-14; Holm over H1–H3 4.4e-14, kept as reported, conservative against the family {H1} that
  Amendment 1 leaves). (A)
- **H4** (G's semantic share on testT7 at least its testI share minus 0.05): **held.** Seed 0: 600/600 vs 600/600, Newcombe 95 %
  interval of the difference [−0.0064, 0.0064], lower bound above −0.05. Seeds 1 and 2: differences +0.0017 (600 vs 599) and 0.0.
  When G formalises a template it was trained on, depth 7 costs nothing: the solver carries the depth. (A)
- **H2** (D-iter > D) and **H3** (GR repair with the item's own report > with another item's report): **not tested** (Amendment 1,
  with the diagnoses written before any seed-1 run). Descriptive only: D-iter is valid on 0 of 600 testD7 items in seed 0 and below
  the learning guard (testI 0.28 < 0.5); the gold-free report flags 141–304 of 600 GOLD programs per file, so its flag says little
  about correctness. Items repaired only with the item's own report vs only with another item's report: 5 vs 34, 16 vs 18, 26 vs 18
  (seeds 0–2). (A, descriptive)

**Descriptive, not a verdict.** Seeds 1 and 2 go the direction H1 predicted: G alone right on 174 vs D alone on 51 (seed 1) and 229
vs 29 (seed 2). Because the registered rule fixes seed 0 as the primary test, this replication cannot turn H1 into a held
hypothesis. (A)

| testD7, primary score of 600 | seed 0 | seed 1 | seed 2 |
|---|---|---|---|
| D trace-valid | 111 | 146 | 135 |
| G semantic (first try) | 27 | 269 | 335 |
| GR semantic (first try) | 388 | 315 | 296 |
| G semantic on testT7 (depth 7, trained templates) | 600 | 600 | 600 |

**Named observation: G seed 0 on the held-out template (A, exploratory; the reading is H).** G's seed-0 collapse is confined to the two
held-out-template files (testD5 20, testD7 27 of 600); on testI, testT7 and testA5 it is 600/600, as in seeds 1 and 2. A
descriptive check without rescoring or rerun (research/clingo_think/g0_anomaly_check.py; results_s2/g0_anomaly.json, sha c64b555f…):
- **Same pipeline.** G:0, G:1 and G:2 ran on the same frozen code and data hashes (checked by the runner at every queue start; no
  mismatch logged), with the same library versions, base model revision, steps (625), rows and tokens; their adapter configurations
  are equal. Their training losses are near 0 from step 41–61 on and do not separate the seeds (training uses templates 0–2 only).
- **One line fails.** Counted on the first-try programs of testD7 (testD5 is alike):

  | testD7 (of 600) | G seed 0 | G seed 1 | G seed 2 | GR seed 0 |
  |---|---|---|---|---|
  | answer line equals gold | 4 | 594 | 559 | 597 |
  | answer line drops the asked property ("answer(Y) :- T(src,Y).") | 503 | 6 | 19 | 1 |
  | all other lines equal gold | 223 | 136 | 192 | 239 |

  In 10 items drawn with a fixed seed, G:0 drops the property in 9 and writes "answer(Y) :- q2(Y)." in the 10th; G:1 writes the gold
  answer line in all 10.
- **Reading (H).** The held-out question template puts the asked property first ("which {C} thing does an {T} arrow from {A} point
  at?", s2_data.py:134); the trained ones put it after the relation. G:0 did not carry the property into the answer clause under that
  phrasing, while its rule formalisation was not worse than seeds 1 and 2. GR's seed-0 model does not show it. Why seed 0 transfers
  the phrasing worse is not shown; initialisation and training order are not separated by these files. The verdict on H1 stands as
  registered; this observation explains much of seed 0's reversal but does not rescore it.

**Named observation: where the program arms lose on the held-out phrasing (A, exploratory, added 04.12.2026; the general reading is
H).** A failure anatomy of the stored first-try programs, without rescoring or rerun (research/clingo_think/z12_failure_anatomy.py,
sha 40e7d711…; results_s2/z12_anatomy.json, sha b44b6884…, recomputed byte-identically by the coordinating session, which also
counted the 188 inverse-link items independently from the test file; research/clingo_think/RESEARCH_Z12_2026-12-04.md, commit
78ed1325). It was written after the registered verdicts were known and tests nothing.
- **One rule form under one held-out wording.** 188 of the 600 testD7 items have a link relation L1 or L2 of form inv (207 inv
  clauses). Its held-out wording is "Turning an {A} arrow around gives an {R} arrow." (s2_data.py, T_FORM_P["inv"][3]); the three
  trained wordings name the reversal explicitly ("goes from the end of the {A} link to its start" and two more). GR writes
  R(X,Y) :- A(X,Y) instead of R(X,Y) :- A(Y,X) in 204 of 207 clauses in each seed (2, 0 and 2 correct); G seeds 1 and 2 copy 200 and
  204. Every testD7 cell of link forms that contains inv scores 0–1 items per cell for G and GR in every seed
  (testD7_primary_by_link_forms); D is near 0 there too.
- **The rest of the held-out phrasings.** On the 412 testD7 items without an inverse link, GR's first try is right on 387, 315 and
  295 (0.939 / 0.765 / 0.716). In seeds 1 and 2 other forms under the held-out wording also lose items, mostly join and filter.
- **Not the names.** In 202 of 212, 273 of 285 and 238 of 304 GR failures the set of predicate names equals the gold program's. A
  fixed predicate vocabulary or grammar-constrained decoding over names could change at most the remaining 10, 12 and 66 items
  (+0.017 / +0.020 / +0.110). Our own fact-constrained decoding run of goal Z3 showed no gain either (0.7273 vs 0.7270, GOALS.md row
  Z3).
- **The loop.** The gold-free report flags most failing first tries: all but 23 / 15 / 38 of them. It also flags 141–304 of 600
  gold programs per file (above), so the flag is not a reliable detector of wrong programs. GR repair with the item's own report
  does not beat repair with another item's report on testD7 (358 vs 370, 354 vs 354, 318 vs 314; H3 was not tested).
- **Reading (H).** In S2 the program route loses where the model must read a wording it has not seen, here one wording of argument
  order, and not where it must derive. This agrees with the literature that localises the residual errors of solver-backed
  reasoning in the translation step (LINC, App. A: "in the case of LINC, all errors have been localized to the semantic parsing
  procedure"; Logic-LM, §4.4: "a valid symbolic representation does not necessarily equate to a 'correct' problem formulation").
  That the extra calls do not use the report's content agrees with Huang et al. (Table 7), where multi-agent debate at 6 and 9
  responses (83.2, 83.0 % on GSM8K) stays below self-consistency with the same number of responses (85.3, 88.2 %). Those sources use
  models of 15.5 B parameters and more; none formalises with a 0.6 B model, so they give a direction, not a size claim.
- Whether more varied training wordings, a vote over samples or a larger model would read the held-out wording is untested; the
  proposals are in the research note and in Appendix P.4 (none started).

**Scorer incident (Amendment 2).** The evaluation of G seed 1 aborted: a generated program contained a non-ASCII character where
clingo's lexer rejects it, clingo's syntax-error message quoted a single byte of that character, and the Python logger callback then
ended the process (clingo 5.8.3). The amended scorer passes non-ASCII programs to clingo without the logger, so such a program is
classed as an error by clingo itself (unit test research/clingo_think/test_s2_amend2.py). G seed 1 was evaluated again from its stored
adapter, without retraining. Finished evaluations never met such a program (it would have ended them) and were not re-scored.
GR seed 2 and the re-evaluation of G seed 1 ran on the amended scorer; the other runs on the original one.

**Limits.** The analysis script was written after the seed-0 counts were known (frozen before seeds 1 and 2). Amendment 1 was decided
with seed-0 data in view. One GPU (RTX 3070) for all S2 runs. D-iter has one seed. The table by link-rule form covers testD7 only, and
the pre-registered "surface-matched" distribution comparison (testA5 vs testD5) was not implemented. The failure anatomy is post hoc
and descriptive (see §4). The S2 files are in
research/clingo_think/results_s2/ and not yet in the examiner artifact (§0.1).

### 2.12 Where reading still loses: an oracle intervention, a sampling probe, two teacher probes and a blind audit of the measure (goal Z1)
*Development evidence on the spent sets fresh3 and fresh4. Both probes were planned and frozen before their reads
(PLAN_Z1_step0.md, PLAN_Z1_step0b.md, sha files next to them). Branch z1-reader, research/symbolic_regression/q1/z1/ (A). Step 0 was frozen
in commit 8b9158f (09:01:28 UTC, before the 12:00 UTC reads), which RESULT_Z1_step0.md cites. A later rebase left the reachable copy
b285f6f9 with the same author time and identical content (PLAN_Z1_step0.md sha256 afb0165f…); 8b9158f is still a repository object.*

**Where the loss is.** The deployed reader (R3r + base, primary-first; §2.2) answers 75.5 % of fresh4. Gold triples as the only read
answer 94.5 %; both scores were reproduced per question with the frozen scorer. The 83 questions that reads lose and gold facts win
fall into four classes. The classes are **proxies** from the diagnosis script's string-presence and token-overlap tests
(z1_diag.py `classify`), not annotations of entailment. Neither the presence nor the absence of a string proves that the paragraph
does or does not entail a fact. Each question takes the first class that any of its gold facts falls into, in this order:
- "not stated" (a gold object's string does not occur in its subject's paragraph): 19. 2Wiki's evidence triples come from Wikidata,
  and the generator only requires that a value or entity string appear in the article's summary paragraph (Ho et al. 2020, §1 and
  §3.2 step (2), read in the full text 04.12.2026).
- "missed" (the object string occurs, and no read triple with that relation and a token-sharing subject has a token-matching
  object): 38;
- "conflict" (a matching value is read, and also another value for the same subject and relation): 7;
- "read_ok" (every gold fact whose string occurs is read without conflict; the loss is downstream): 19.

**The measured interventions over today's two reads gain little.** The 38 "missed" questions hold 44 missed gold facts; 31 of
these 44 are in neither read. (Counting also the missed facts inside the 19 "not stated" questions gives 50, of which 35 are in
neither read; the examiner's independent count, round 5.)
- A relation **type guard** (dates need a digit; places and agents must not be dates or numbers; placeholders dropped) changes
  **no scored answer** on both sets (five already wrong predictions become empty). R3r breaks a type in 4 of 4,544 triples, and where the base reader does, the right value is missing too.
  The type-binding loss class of our documentation-QA study (a city bound as a path) therefore does not carry over to 2Wiki.
- A **gold-filtered oracle arbiter** keeps only the gold-matching candidate of R3r ∪ base, per single-valued relation, with
  token-overlap matching (arbiter_bound.py). It gives +0.25 points (fresh4) and +2.0 (fresh3). This is one measured oracle
  intervention under these assumptions, not a bound over every possible judge, merge or goal correction. The missing-fact count above
  (31 of 44 facts in neither read) is the stronger evidence that selection between the two reads cannot recover much.

**Sampling plus an answer vote (step 0; MBR-READ, after MBR-EXEC [Shi et al. 2022]).**
- Setup: R3r reads every paragraph K = 8 times (T 0.7, top_p 0.8, top_k 20) in one batched call. clingo answers each sampled read
  set, and the majority answer over greedy plus the 8 samples is kept.
- Questions: 198 of fresh4, namely the 98 that PREF gets wrong plus 100 random right ones.
- Result: **10 gains against 1 harm**, about +7 questions per 400 when extrapolated. The frozen threshold was +12, so the probe ends
  as no-go.
- Votes that are unanimous are right in 87 of 123 cases.
- The batched K = 8 call costs about one greedy read (3.47 s per paragraph).
- **Coverage is the finding.** Only 9 of the 42 gold facts whose object string occurs in the paragraph ("stated" by the same proxy) and that neither greedy
  read contains appear in any sample (21 %).
  Sampling re-orders values the 0.6B reader already writes; it rarely produces the facts it misses.

**A teacher probe (step 0b).**
- Setup: Qwen3-8B (Q4_K_M; within the BabyLM 2026 list of approved external models, see the correction below) reads the same 198 questions' 462 paragraphs. It reads greedy, with
  thinking off and the 0.6B reader's prompt and shots.
- Frozen rule: propose distilling the teacher into the reader only if it covers at least half of the 42 unread facts, gains at least
  +12 per 400 with the teacher in R3r's place (T-FIRST: teacher first, then R3r, then base), and harms at most 3 per 100 right
  answers.
- Result: the teacher covers **16 of 42 (38 %)**, so the probe is a **no-go for this teacher** (Qwen3-8B Q4_K_M with the 0.6B reader's prompt and shots). A prompt written for
  the teacher, and other teachers, were not tested, so the teacher route as such is not closed.
  - In R3r's place, it gains **29 of 98** and harms **5 of 100**: about +14 per 400, but the harm condition fails as well.
  - The teacher's reads alone gain 31 and harm 15 (about −14 per 400). The 0.6B reads still carry answers the teacher loses.
  - The teacher filling only what R3r leaves empty gives about +2 per 400.

**Teacher size × teacher prompt (step 1, fresh5, pre-registered).** *Plan PLAN_Z1_step1.md frozen with addendum 1 in commit
605d9940 (11:47:36 UTC, 01.12.2026; PLAN_Z1_step1.sha256) before any fresh5 data; result RESULT_Z1_step1.md, commit d7f660cd. The
coordinating session recounted the cell results, the decision and the file hashes independently.*
- Set-up: a new set fresh5 (400 questions); PREF answers 287 (71.75 %). S = the 113 PREF-wrong questions plus 100 seeded PREF-right.
  2 × 2 cells on S:
  - teacher Qwen3-8B (Q4_K_M) or a 177 B model (Qwen3.8-Flash-Next, IQ4_XS; not on the BabyLM approved list, a diagnostic only);
  - prompt P0 (the 0.6B reader's) or P1 (relation guidelines).
- Merges: T-FIRST, and T-FIRST-F (teacher triples kept only if the object string occurs in the paragraph).
- Frozen rule per cell: coverage ≥ 50 %, AND estimated EM on 400 ≥ 80 %, AND harm ≤ 3 per 100. Coverage uses step 0's definition.

| cell | coverage (step 0's definition) | best merge | gain / 113 | harm / 100 | estimated EM / 400 |
|---|---|---|---|---|---|
| 8B, P0 | 19 / 58 = 32.8 % | T-FIRST | 33 | 1 | 79.28 % |
| 8B, P1 | 18 / 58 = 31.0 % | T-FIRST-F | 27 | 2 | 77.06 % |
| 177B, P0 | 19 / 58 = 32.8 % | T-FIRST | 34 | 2 | 78.82 % |
| 177B, P1 | 19 / 58 = 32.8 % | T-FIRST-F | 30 | 3 | 77.10 % |

- **Outcome by the frozen rule: 4, NO-GO, "reading gap not closed by size or prompt"**, because every cell's coverage is below 50 %.
  No cell would pass the other two conditions either. The estimated EM extrapolates from S and is not a measured EM on 400.
- Predictions written in the plan:
  - "the prompt moves coverage at least as much as size": not supported, since neither moved it by more than one fact of 58;
  - "T-FIRST-F has less harm than T-FIRST": wrong, harm is equal in every cell.
- The large model writes far fewer facts whose object is not in the paragraph (131 vs 570 at P0) at the same number of gold facts.
  Size made the teacher more precise, not more complete.

**The coverage measure, audited (post hoc, then blind).** Step 0's definition calls a gold fact "stated" when its object string
occurs in the subject's paragraph and neither 0.6B reader wrote it. All teacher cells left the same facts uncovered, so we audited the
base set. Examples of facts it counts as stated:
- (Willi Forst, place of death, Viennese) from "Viennese period musical melodramas";
- (Pilar del Río, spouse, José Saramago) from "president of José Saramago Foundation".

The steps:
- **Post hoc audit:** labels Y (stated) / I (light inference) / N (not stated). One annotator who knew the outcome labelled the 58
  facts 21 / 9 / 28 (coverage_labels_step1.json, in d7f660cd; recounted by the coordinating session).
- **Blind second annotation, pre-registered:** PROTOCOL_Z1_blind.md frozen in 7557abd6 (hashes c6b5214f), before the annotator saw
  any item; result RESULT_Z1_blind.md, commit 7a19caca.
  - Items: the 58 step-1 facts plus step 0b's 42, shuffled.
  - Annotator: a fresh model instance that saw only subject, relation, object and paragraph. It was blind to cells, outcomes and
    the first labels. It is the same model family, and no human annotated.
  - Agreement, Cohen's κ on stated-or-inferable vs not stated: 0.897 (step 1), 0.951 (step 0b), **0.920 pooled**; on Y / I / N,
    0.805 pooled. The blind annotator calls 29 of the 58 step-1 facts N.
  - **Audit confirmed** by the protocol's fixed rule (κ ≥ 0.61 and ≥ 15 of 58 N). All values were recounted by the coordinating
    session from the label files and the key (sha256 b86ca6fe… labels, 214e4ee9… agreement).
- **Coverage v2** (COVERAGE_Z1_v2.md, 5ad33270): the base set takes only facts both annotators call Y or I. For later steps,
  labelling comes before any teacher reads.
  - On facts both call Y or I: step 1 covers 17–18 of 28 (60.7–64.3 %); step 0b's 8B teacher covers 15 of 24 (62.5 %).
  - Recounted by the coordinating session from both label files and the key.
  - Every teacher, 8B or 177B, would clear the 50 % line.
- **Correction of step 0b's reading.** "No-go for this teacher … 16 of 42 (38 %)" stands as the frozen outcome. Its reading, that the
  8B teacher reads too little, does not hold on coverage v2 (62.5 %). By step 0b's own rule the probe falls in the branch "the
  teacher reads the facts, the pipeline does not convert them": harm is 5 per 100, above 3. The same holds for step 1, whose
  estimated EM stays below 80 % in every cell.

**Conversion diagnosis (exploratory; PLAN_Z1_diag.md frozen in 1bbf0881 before the run; RESULT_Z1_diag.md, 4e2c41e7; spent fresh5,
no gate).** *The class counts and the gold ceiling were recounted by the coordinating session: its rerun of diag_step1.py gives
the same output (sha256 a9f86195…). The name-binding split below is a post hoc reading by the author and was not recounted.*
- Gold triples as the only read answer 101 of the 113 PREF-wrong questions, so the pipeline after reading is not the main limit on S.
- With the 177B T-FIRST merge, 3 of the 113 remain lost because no reader wrote a fact both annotators call stated (PREF: 17).
- With the 177B T-FIRST merge, the 79 questions still wrong are: not stated 22, both annotators N 18, conflict 8, complete facts
  but a wrong answer 13, lost in the merge 5, gold facts also wrong 9, reader miss 3, split label 1.
- **Post hoc, a hypothesis, not recounted:** a look at the class "not stated" found mostly name mismatches. The gold subject is a variant of a paragraph title
  ("Wilhelmina" vs "Wilhelmina of the Netherlands"), and the object occurs elsewhere in the context (16 of 16 facts checked by
  string): 15 of the 22.
- Under that hypothesis (post hoc, not recounted), about 41 of the 79 questions still wrong are conversion losses:
  - name binding 15;
  - a second value kept by the merge 8;
  - complete facts but a wrong answer 13;
  - facts lost in the merge 5.
- About 25 then rest on facts the text does not state (object absent 7 + both annotators N 18).

**Reading (H), corrected 02.12.2026.** The earlier reading of this section said that the remaining gap is a recall gap of the 0.6B
reader. It said that an 8B teacher with the same prompt recovers 38 %, too little for distillation. **That reading is withdrawn**:
the 38 % was measured against a base set in which 17–18 of the 42 facts are not stated as the relation (two annotators, κ 0.951 on
step 0b's facts).
- On the corrected measure, 8B and 177B teachers read about 60–64 % of the stated facts both small readers miss, whatever the prompt.
- What blocks the gain is conversion: harm in the merge, conflicting values, name binding between question and paragraph, and
  answers wrong despite complete facts.
- Both probes stay NO-GO by their frozen rules. Training the reader on a ≤ 9B teacher's reads is not proposed until the conversion
  losses are measured offline (proposals in RESULT_Z1_diag.md, waiting for the owner's decision).
- Not tested: why 25 facts are not stated; whether the name-binding hypothesis holds by hand reading.

*Correction (04.12.2026): the "BabyLM teacher limit".* This section called 9B "the BabyLM teacher limit" and proposed "distillation"
from such a teacher. The 2026 call names no parameter limit of its own. It requires external models to come from a list on the
BabyLM website, and that list caps the Qwen 2.5/3/3.5 families at 9B (Llama 3.x at 8B, any other language model below 1B). The call
also says "distillation is not allowed": the external model's tokenizer, weights, hidden states or output distribution may not be
revealed to the submission model, unless the external model's training words count against the data budget. Text the external
model generates counts against a cap of 100M words (10M for Strict-small) (CFP arXiv 2602.20092 §4.1; babylm.github.io FAQ; both
read 04.12.2026). The 8B teacher used here is on that list. Training the 0.6B reader on the teacher's written triples would pass
generated text, not the output distribution. That this falls under the 100M cap and not under the ban is our reading of the rule
(a hypothesis), to be confirmed with the organisers before any submission relies on it.

We did not test constrained decoding for the reader. One preprint reports that, across three sub-3B checkpoints (Qwen2.5-0.5B and
1.5B, SmolLM2-1.7B) on five synthetic task families, a hard answer-only JSON schema raised schema validity from 61.5 % to 100 % and
lowered answer accuracy from 19.7 % to 11.0 %, against prompt-only JSON (arXiv 2605.26128, Table 3; one checkpoint, SmolLM2-1.7B,
lost nothing). This is a reason for caution, not a result for this reader.

### 2.13 Translating passages into typed facts with a 5 M parser from scratch (logic core step 2; pre-registered; added 01.12.2026)
*Pre-registration: research/logic_core/PREREG_LC_STEP2.md, frozen 29.11.2026 with the code in CODE_LC2.sha256 (commit 0c1e2daa),
before any card, data file or run of step 2 existed. Data: DATA_LC2.sha256 (a29a40c5…). Runs: 12 on the RTX 3060 (peer session),
results in the exchange repository at commit b5f897d (results/lc2-3060, SHA256SUMS faa27813…, all files OK). Analysis: the frozen
lc_analyze.py; output research/logic_core/results_step2/analysis_lc2.json (sha c821e733…), recomputed byte-identically by the
coordinating session at 01.12.2026 11:32:38 UTC. All paths are on branch clingo-think.*

A randomly initialised GPT (d 256, 6 layers, 4.82–4.88 M parameters, 100 M processed positions per run) translates a short passage
plus a yes/no question into typed facts (support / opposition) and a typed query; a fixed clingo core answers four-valued (true,
false, both, unknown). Decoding is greedy and grammar-constrained. Two factors are crossed, three seeds each:
- training language: S = synthetic templates only; N = 20 % of the training rows replaced by natural paraphrases written by isolated
  model sessions from intent cards;
- predicate symbols: M = meaningful, stable names; F = opaque names under a new bijection per episode, with a local codebook line in
  every input.
Test sets: test_id (1,000), test_ood (1,000; held-out compositions of trained constructions and words), test_nat (500 natural
paraphrases).

**Registered decisions (§6 of the prereg; A):**
- **Feasibility gate** (each seed ≥ 95 % exact on test_id, ≥ 90 % exact on test_ood and test_nat, ≥ 95 % answer accuracy on all
  three): **all four arms fail.**
- **Natural-paraphrase benefit** (prefer N if its test_nat exact exceeds S by ≥ 5 points with an interval above 0, and test_ood
  drops by at most 2 points): **not shown.** With meaningful names, N − S on test_nat exact is +4.3 points (95 % world-cluster
  bootstrap [3.1, 5.6]), below the 5-point threshold, and test_ood exact drops by 3.6 points [2.7, 4.6]. With opaque names the
  difference is 0.
- **Symbols:** **not evaluable (reference arm below the gate)** for both language arms, because the M arms fail the gate.
- **Next step pattern:** **none of the two patterns** ("only natural transfer fails" and "local binding fails" both need passing arms).
- The registered reading, verbatim (PREREG_LC_STEP2.md §6): "a failure is a failure of *this 5 M parser with these data at 100 M
  positions*. It establishes neither that architecture A fails nor that pretraining is necessary (codex_r2). It cannot be compared
  with a 200 M-position pass (codex_r3)."

**Descriptive (A; exact match per seed 0 / 1 / 2):**

| arm | test_id | test_ood | test_nat |
|---|---|---|---|
| T-SM (templates, meaningful names) | 0.929 / 0.874 / 0.921 | 0.031 / 0.140 / 0.121 | 0.002 / 0.002 / 0.002 |
| T-NM (with natural rows, meaningful names) | 0.216 / 0.256 / 0.869 | 0.022 / 0.037 / 0.124 | 0.014 / 0.042 / 0.078 |
| T-SF (templates, opaque names) | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 |
| T-NF (with natural rows, opaque names) | 0.000 / 0.000 / 0.001 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 |

- The template parser with meaningful names comes closest: 0.87–0.93 exact in distribution, but 0.03–0.14 on the held-out
  compositions, the weak structural generalisation the prereg predicted from COGS (§7, H, direction only).
- With opaque names no arm writes an exact parse in any set; answer accuracy stays at 0.27–0.53 (statuses are balanced, a quarter
  each, prereg §3).
- T-NM varies strongly between seeds on test_id (0.22, 0.26, 0.87).
- **Not claimed:** that a parser of this kind cannot learn the task, that the architecture fails, or that pretraining is necessary
  (registered reading above). No capacity sweep was made.

## 3 Interpretation (H)
On the verified evidence (§0.1, rows A), the models tested here did not learn derivation reliably at the tested goals and budgets: the tiny GPT of Z3-1 does not apply
unseen rules from its prompt (§2.4), the trained 0.6B model writes the depth-7 derivation far less reliably than the clingo program
for it (§2.11.1), and the 4.84 M from-scratch model fails its prose-rule gate (§2.11.2). Whether a model of this size learns to
choose predicates from data is **not answered** by the A evidence: the comparisons with a trained proposer are externally
unverified (U, §2.3, §2.8), and the verified binder results compare two search engines, not a search engine with a trained model.
What is exact symbolically is deduction from correctly formalised rules: given right rules and facts, clingo derives every
consequence. Finding the rules is a search whose success and cost vary by task and engine (§2.3). For the tasks, models
(Qwen3-0.6B + LoRA, 4.84 M from-scratch GPT), distributions and budgets tested here, translation was the job these models learned
from verified examples. The delegation criterion is reliability at cost. The later Z3 studies, in which a pretrained 0.6B model reaches 72.6 % against an 85 % goal,
point the same way but are externally unverified (U, §2.4) and are not part of this argument. Z3-F (§2.4, recounted within the
project but not yet in the examiner artifact, so also not part of this argument) is consistent with it. With the solver deriving,
the same 0.6B recipe meets the 85 % goal, and its programs do not depend on the facts. Asked to state the answer itself after its
program (Z3-F B, same status), the model is right in about half the items while clingo on the program is right in nearly all.
For the goal step of the Z13-2 pipeline (Z3F-Z13, same status), the trained model reaches the level but not the safety bound on
template questions, where a parser built from the templates is exact. So on templates the parser, not the model, is the translator. Between the two search engines, the
verified evidence does not show the binder better than the genetic program search (§2.3). So delegation is a decision for these set-ups, not a claim
that a model cannot learn rule application or rule finding; whether larger models or longer training change it is untested. For handing derivation to the solver from inside the model's reasoning, the CT
evidence is bounded to its set-ups. An untrained 0.6B model does not write the formal language well enough for the solver to help
(§2.11, greedy, one prompt). Trained for one epoch, it transliterates rules the text spells out (§2.11.1). A 4.84 M from-scratch
model learned neither the notation (§2.11.1 part A) nor prose-rule derivation at 100,000 items (§2.11.2). When the rules are only
varied English (§2.11.3), the registered comparison of program and derivation does not hold on its primary seed, and the program
arm's held-out-phrasing result swings between seeds (27 to 335 of 600) through one line of the program; translation into a formal
language is therefore not yet robust to new phrasing at this size and budget. A 5 M parser trained from scratch did not reach its
translation gate (§2.13). No capacity, depth or duration test was made. Hence translation into clingo is the skill we train first,
not a skill shown to be the only learnable one, and not yet a reliable one under new phrasing.

## 4 Threats to validity
Synthetic worlds for induction (random facts; 2Wiki kinship is the only real relation set); one model family (Qwen3); several
analyses on development sets are exploratory and are marked; the pipeline's goal templates and the kinship teacher come from 2Wiki
train; 2Wiki gold is incomplete for precision; our own errors corrected during the week are listed in the research log
(SYMBOLIC_REGRESSION.md: corrections of 21.11.2026, e.g. the object-form claim, the father-density count, five time stamps).
CT (§2.11–2.11.2): every CT test deduction appears in two surfaces, and the deduction-level re-analysis
(research/clingo_think/reanalyse_p3.py) is exploratory. §2.11.2 rests on one seed per gate run. Its two runs differ in both setting
and data size, and no larger or deeper model was trained, so it shows no capacity limit. Non-significant CT comparisons (S0 H2–H4,
S1A rep vs perm, S1B H3B/H4B) are failures to reject, not evidence of equivalence. CT S2 (§2.11.3): the analysis script was
written after the seed-0 counts and frozen before seeds 1–2; Amendment 1 was decided with seed-0 data in view; the seed-0 anomaly
reading is a hypothesis; H2 and H3 were not tested; the failure anatomy (inverse link, names, report flags) was written after the
verdicts, classes clauses by string match on the normalised program, and compares the set of predicate names, so argument errors
lie inside "names right" by design. Logic core step 2 (§2.13): one architecture and one budget (100 M positions);
paraphrase writers and back-mappers are one model family. A
descriptive lead on one fresh set (R3r alone 73.0 %) did not replicate on the next (70.25 %, PREREG_R3r2). That one 2–3 point lead
fell within noise; this does not make every difference of that size noise, and each is judged by its own registered test. For that
reason the reader claims were confirmed on unseen questions: the Q1 levers (fresh400, §2.1), R3r2 (fresh3) and R3m (fresh4) (§2.2),
and RAG-1 / RAG-1c (§2.6). The other strands were not: H13s g3 is exploratory (§2.5), the Z1 probes use the spent sets fresh3 and
fresh4 and the diagnosis the spent fresh5 (§2.12), T1 and L1 use development tasks (§2.10), the fresh2 development merge was tuned on its own data (§2.2), and the
U rows (§0.1) are historical. Blind rule-induction sets come
from one author each, in everyday domains; censoring at 15,100 evaluations hides how far unsolved runs were; binder-G2 runs under a
3,600 s wall limit and a 6 GB memory scope that bind on a few tasks (all runs of one arm stay on one host for that reason).
Z3-F (§2.4) has further limits:
- its comparator qb60 ran at another time, with another instruction line and partly on another GPU;
- one seed drives both initialisation and data order;
- testI shares 461 of 600 targets with training rows (with new facts in every test prompt);
- Z3-F A's rule was registered after the testD anatomy had been seen, so it is not blind for testD;
- rules stated in prose were not tested;
- Z3-F B tests a direct answer line only, not an answer with written steps, and it cannot tell whether the line comes from the
  program or from recalled rules;
- Z3F-Z13 uses template questions only; free or paraphrased questions were not tested, and neither was the answer via clingo (a
  wrong goal is an upper bound for a wrong answer). Its bridge was chosen on development with one seed. The 5-adapter vote is post hoc.

**Reproduction limits (examiner artifact, §0.1).**
- Several results are externally unverified and carry U.
- L1S2 is table-verified only.
- Z3-1 has raw generations for 24 of its 40 runs.
- Z3-F, Z3-F A, Z3-F B, Z3F-Z13, the Z2-HY CPU counts and the Z2-HY and Z2-TR results are not yet in the examiner artifact.
  - They are recounted within the project from stored per-item files.
  - The raw hashes are committed: scores_z3f/RAW_RESULTS.sha256 and RAW_RESULTS_FS.sha256 and z3f_z13/test_runs.sha256 on
    sr-binder, and z2_cpu/RAW_RESULTS.sha256 on symbolic-regression.
  - Z3F-Z13's per-item test outputs contain internal names and are kept off the repository under the data owner's conditions; only
    their hashes and the aggregate score are committed.
- The §2.1 gold ceiling of 21.11.2026 (94.0 %) is a historical aggregate, not reproduced; the regenerated ceiling (93.75 %) is
  reproduced.
- The fresh2 development merge (§2.2) is recomputed from stored per-question flags, not re-scored.
- RAG-1's per-arm files are regenerations from the stored pool reads.
- No model was retrained or re-sampled for the artifact.
- Commit times are cited from git but cannot be authenticated from the exported packages.

## 5 For a BabyLM submission (H)
The non-competition track fits sections 2.3–2.5 (what a small LM should and should not be trained for; names as retrieval keys).
A competition entry would need an English LM within 100 M words. The BabyLM rules allow external tools only under conditions (their
FAQ); whether a solver and binder that are not learned on language qualify, and how they would be accounted for, has not been
checked, so a competition entry would first need that check.
The teacher models of §2.10 (177B and 35B; "27B" in 06fcf830 was the 177B model's endpoint alias, corrected 04.12.2026) are not on BabyLM 2026's approved list (Qwen 2.5/3/3.5 up to 9B, Llama 3.x up to 8B,
others below 1B; website FAQ), and text they generate would count against the word budget (CFP §4.1). A competition entry could not
use them; a workshop paper would report them as outside the competition rules (§2.10).

## Appendix P — Proposals and operational history (P.1–P.2 moved from §2.8 and §2.9 for examiner round 4, ruling §2 item 4e; P.3 for round 4; P.4 for round 5, ruling §9 item 4)
- **P.1 and P.2 are proposals.** Nothing in them is a result; each item is a design that would need its own pre-registration.
- **P.3 and P.4 are operational and research history.** P.3 accounts for completed incidents and repeats of CT S1B. P.4 holds
  the session narrative, the decisions that ended or paused strands, and plans written before later stages. Their methodological
  consequences, and every substantive deviation, stay in the main text.

### P.1 A helper proposer for the binder (from §2.8)
**Direction (H, accepted by the user for a pre-registered test on 23.11.2026; not started).** A small model proposes ONE helper
definition when the binder stalls; clingo verifies. The full texts change the design in four places:
1. **Data by traceback, not by a shape generator** (AlphaGeometry):
   - sample random layered programs with invented intermediate predicates, and random worlds;
   - let clingo derive, pick a target, and trace back its dependencies;
   - the intermediate predicates the target depends on are the helper labels.

   This avoids writing our own blind spots into a hand-made shape generator.
2. **Pretrain on derivations first, then train on helper proposal** (AlphaGeometry: 21 vs 23 vs 25).
3. **A graded score for proposals** (FunSearch): e.g. the share of labelled atoms a helper lets the binder explain, not pass/fail.
4. **Baselines at equal evaluations** (LLM-SR counts iterations, not evaluations):
   - random helpers from the same sampler;
   - a DreamCoder-style library compressed from development-set solutions;
   - gp2.

   Primary measure: tasks of a NEW author's blind set that neither gp2 nor binder-G2 solves.

**Named risk:** NeSymReS/E2E failed out of their pretraining distribution (LLM-SR, B), and AlphaGeometry reports no test beyond its
generator's vocabulary. A from-scratch proposer may share the coverage limit that ended binder-G.

### P.2 How a small model could search in its thinking (from §2.9)
**What this means for the 0.6B model (H; the order of steps is a proposal, each step needs its own pre-registration):**
1. **The verdict always comes from clingo, never from the model's own simulation.** Held-out worlds are only checked outside the
   trace.
2. **Base: the 0.6B as a proposer inside an external loop.** The loop is propose rules → clingo on the training worlds → a
   counterexample world goes back into the prompt (Popper/gp2-style) → revise, with a complexity prior (fewest literals) and
   held-out verification.
   - Training data: verified teacher programs (T1 step 2, if M1 ≥ 2), our engines' solutions, and relabelled failed programs
     (CodeIt).
   - Then RL or DPO on the loop's own candidates, with a graded clingo reward and a size penalty (PiT-PO, EvoTune).
3. **Then "SR in thinking", measured against step 2 at equal samples and tokens.**
   - The trace is a compact, Stream-of-Search-style protocol: hypothesis → `clingo(train worlds)` call → compact verdict (pass per
     world, missing and extra atoms) → revision or backtracking.
   - Cold start: SFT on about 1,000 short traces from our engines' real searches, with failures, and from the teacher. Tool
     outputs are masked from the loss.
   - Then GRPO with an outcome reward on held-out worlds and a size penalty, a budget of ≥ 4 calls and a short length budget
     (1–2k tokens).
   - Controls: rule-only SFT, empty-think priming, and a data-blind proposer.
4. **Evaluation:** blind tasks of a new author, symbolic equivalence on the exhaustive verify domain plus stress worlds (as now),
   several seeds, and the share of tasks no engine solves as the primary measure.

**Named risks:**
- Of these sources, only Stream of Search (250M) and Searchformer (45M) are below 1B, and neither is a tool-calling agent;
  SR-Scientist shows agentic use failing at 8–14B.
- Wrong self-checks and reward hacking (Logic-RL lists seven format exploits).
- Collapse after 150–200 RL steps, repetition, and language mixing.
- Trace length grows with problem size (Searchformer: Sokoban traces near 100,000 tokens).
- "Discovery" in the literature is mostly rediscovery.

### P.3 Operational incidents of CT S1B (moved from §2.11.1 for examiner round 4; the methodological consequences stay there)
- **Technical incident 1, memory fallback under Windows.** On the RTX 3060 the WDDM driver's sysmem fallback moved CUDA memory
  into system RAM instead of raising an out-of-memory error. The evaluation of GR seed 2, attempt 1, ran about 17 h without
  finishing testD7, because the halving rule of Amendment 1 never fired.
  - The attempt is not scored and serves only as a repeat check.
  - With the driver set to "Prefer No Sysmem Fallback", the run was repeated from scratch on the same code and data.
- **Technical incident 2, an OOM recovery that did not free memory.** The Amendment 1 halving retried inside the `except`
  clause. There the exception still holds the failed batch's tensors, so G seed 0 died of OOM.
  - Amendment 3 (frozen before the rerun) recovers after the clause, frees memory and splits the batch. A unit test against a
    fake model and a GPU check confirmed the fix.
  - G seed 0 was rerun from scratch; it needed 7 halvings.

### P.4 Research history (moved from §§2.4, 2.8, 2.9, 2.11, 2.11.1, 2.12 and 4 for examiner round 5, ruling §9 item 4)
Text moved verbatim unless a note says otherwise. Each place it came from keeps its methodological content and a pointer here.

**How §2.8 came about (from §4).**
*23.11.2026.* A first version was written from abstracts only (level C), as a separate file. That
duplicated this paper, so it was reverted (commit 936a17d, reverted by f25168f on sr-binder). Before the test was decided, the four
key systems were then read in full. This changed the plan in two places:
- DreamCoder's network does not propose helper definitions; its library comes from symbolic compression of found solutions. This
  is now a baseline, not the precedent.
- AlphaGeometry's auxiliary constructions are generated together with the random premises and identified by traceback; there is
  no separate hand-written generator of constructions (the generator's representational bias remains). This replaces our first
  idea, a generator that composes helper shapes.

The abstract-level version had also cited AlphaGeometry's 100 M examples from the DeepMind blog. The paper gives 100 M unique
examples, of which 9 M have auxiliary constructions.

*From §2.8 (strand 72's text, moved verbatim with its agreement, 30.11.2026):*

**Answers to the two questions raised before the decision:**
- Does DreamCoder's abstraction already "propose helper definitions"? **Partly, and not in the way we need.**
  - It invents helpers symbolically, by compressing solutions it has already found.
  - It cannot invent a helper for a task no search has solved, and its network never proposes one.
  - Its non-learned route is a baseline any helper proposer would have to beat: compress the solutions gp2 and binder found on
    development tasks into new templates.
- What did AlphaGeometry's ablation show? A learned auxiliary-construction proposer adds 11 problems over the engine alone (14 → 25).
  Human-designed heuristics (250 parallel workers for 1.5 h) add 4 (→ 18). The gain survives a fivefold cut in data and a 64-fold cut in beam
  (21 each). Pretraining on the engine's own derivations matters more than fine-tuning on constructions.

**How §2.9 came about (from §2.9).** The user asked on 24.11.2026 two things: how symbolic regression (SR) finds new formulas, and
how the 0.6B model could apply SR in its thinking mode. Four readers read the primary sources in full text, or in part where marked,
and checked the arXiv IDs. The extracted texts are in the session scratchpad; condensed notes are in the VI (insight:4b83cdd6,
insight:bbe6a17b, insight:c65fa7c8, insight:e216ac80).

**Why Z3 stopped (from §2.4).** Z3 paused (user, 25.11.2026): "rules to clingo". Reading a given rule goes to the solver, per the
division of labour. §2.11 (Z12 arm G: the model writes rules, clingo derives) tests exactly that; Z3 rests until Z12 S1 has results.
*Resumed 01.12.2026 by the user's decision ("Z3 continues"), as Z3-F: programs as the output, using CT-S2 (§2.4). After the Z3-F
result, the user chose on 02.12.2026 "A first, then B with a prereg"; three further candidates (more length in training, one rule
per call, retry on the solver signal) were not approved.*

**Why Z1 stopped (from §2.12).** Z1 is parked until the typed-fact study (S1) is scored (owner's decision, 25.11.2026). *Resumed
01.12.2026 by the owner's decision ("Z1 mache weiter"); step 1, the blind audit and the diagnosis are in §2.12.*

**The S1 plan as written after S0, before S1 (from §2.11).** The next stage (S1, to be pre-registered) teaches the notation first
by supervised fine-tuning on gold programs and repair traces, with the 2×2 design training × test condition (with/without solver
report) and a permutation arm. That copying every fact into the program consumes most of C1's budget is a hypothesis (H); S1 tests
an arm in which clingo receives the facts and the model writes only rules and goal, the protocol LLASP uses for ASP (Coppolillo et
al. 2024). What S1 then did is §2.11.1.

**The S2 design as written before its freeze (from §2.11.1).** PREREG_CT_S2.md was frozen 28.11.2026 13:32 UTC, commit 1764216c;
its Qwen part ran seed 0 on 29.11.2026 and seeds 1–2 on 30.11.–01.12.2026 (scored in §2.11.3); its from-scratch part A2 stopped at
the gate (§2.11.2). It addresses
the limits of S1B (§2.11.1):
- rules only in varied English, with one held-out template;
- depth only in the facts;
- decoy entities;
- scoring by trace validity for derivations and by differential testing for programs;
- a step-by-step derivation checked after every step (solver in the loop);
- a difficulty calibrated by a trained pilot, so that G's first try lands at 40–70 % and repair can be measured.

**Proposals after S2 (04.12.2026; none started; research/clingo_think/RESEARCH_Z12_2026-12-04.md §4).** Three levers toward goal
Z12 (C1 ≥ 0.80 on fresh items, which include phrasings unseen in training by the user's decision of 04.12.2026), each with a pre-stated test and falsifier, all needing the user's decision and their own
pre-registration:
1. Train the program arm on many more wordings of each rule form, keeping a wording only if an independent formalisation of it
   is equivalent to the gold clause under differential testing; test on a new phrasing family frozen before any wording is
   generated.
2. Spend the three calls on three sampled programs and a vote instead of two repairs (a matched-budget comparison; it needs
   sampling, while goal Z12 names greedy decoding).
3. The same recipe on a larger model (Qwen3-1.7B).

## References (level B unless stated)
- Ho, Nguyen, Sugawara, Aizawa 2020: Constructing A Multi-hop QA Dataset for Comprehensive Evaluation of Reasoning Steps, COLING
  2020, 6609–6625; arXiv 2011.01060 (verified 21.11.2026 via arxiv.org/abs/2011.01060).
- Zelikman, Wu, Mu, Goodman 2022: STaR: Bootstrapping Reasoning With Reasoning, arXiv 2203.14465 (metadata checked on arxiv.org/abs, 30.11.2026).
- Yang, Xu, Hu, Yue 2025: RLIE: Rule Generation with Logistic Regression, Iterative Refinement, and Evaluation for Large Language
  Models, arXiv 2510.19698. — Yang, Wu, Yue 2025: Hypothesis Generation via LLM-Automated Language Bias for ILP, arXiv 2505.21486
  (accepted at the AAAI 2026 Bridge on LM reasoning, per its arXiv comment). Both: metadata checked on arxiv.org/abs, 30.11.2026.
- Işık, Cinbis, Aydin Gol 2025: Interchangeable Token Embeddings for Extendable Vocabulary and Alpha-Equivalence, ICML 2025 (per its
  arXiv comment), arXiv 2410.17161. — Gao, Gao, Wang, Sun, Lo, Yu 2023: Two Sides of the Same Coin: Exploiting the Impact of
  Identifiers in Neural Code Comprehension (the CREAM method), ICSE 2023 (per its arXiv comment), arXiv 2207.11104. Both: metadata
  checked on arxiv.org/abs, 30.11.2026.
- Cropper & Morel 2021: Learning programs by learning from failures (Popper), Machine Learning 110:801–856; arXiv 2005.02259
  (verified via arxiv.org/abs/2005.02259).
- Muggleton, Lin, Tamaddoni-Nezhad 2015: Meta-interpretive learning of higher-order dyadic datalog: predicate invention revisited,
  Machine Learning 100:49–73, doi 10.1007/s10994-014-5471-y (Metagol; cited for §2.8 by strand 72).
- Cropper, Dumančić 2022: Inductive logic programming at 30: a new introduction, JAIR 74:765–850, doi 10.1613/jair.1.13507; quotes
  from arXiv 2008.07912v2, sections as cited in §2.8 (strand 72).
- Srinivasan: The Aleph Manual, https://www.cs.ox.ac.uk/activities/programinduction/Aleph/aleph.html (mode declarations, minpos;
  cited in §2.8 by strand 72).
- Quinlan 1990: Learning logical definitions from relations (FOIL), Machine Learning 5:239–266, doi 10.1007/BF00117105 (verified via
  mlanthology.org/mlj/1990/quinlan1990mlj-learning).
- Tafjord, Dalvi, Clark 2021: ProofWriter: Generating Implications, Proofs, and Abductive Statements over Natural Language, Findings of
  ACL-IJCNLP 2021, 3621–3634; arXiv 2012.13048 (verified via aclanthology.org/2021.findings-acl.317).
- BabyLM 2026 guidelines: https://babylm.github.io/guidelines.html (read 20.11.2026).
- Saparov, He 2023: Language Models Are Greedy Reasoners: A Systematic Formal Analysis of Chain-of-Thought (PrOntoQA), ICLR 2023 (per its arXiv comment), arXiv 2210.01240v4 (abstract read 28.11.2026; §1, §5.1, §5.3–5.4 and §6 read from v4 on 29.11.2026).
- Ye, Xu, Li, Allen-Zhu 2024: Physics of Language Models: Part 2.1, arXiv 2407.20311 v1 (§6 and App. F read 28./29.11.2026 via arxiv.org/html/2407.20311v1).
- Wang, Yue, Su, Sun 2024: Grokked Transformers are Implicit Reasoners, arXiv 2405.15071 v3 (§3–4, App. A–B read 28.11.2026 via
  arxiv.org/html/2405.15071v3).
- Data selection baselines, named in the scope note, not used: Xie et al. 2023, DoReMi, arXiv 2305.10429; Xia et al. 2024, LESS,
  arXiv 2402.04333; Xie et al. 2023, Data Selection via Importance Resampling, arXiv 2302.03169 (named by the external review P3;
  not read by us).
- Ellis, Wong, Nye, Sablé-Meyer, Morales, Hewitt, Cary, Solar-Lezama, Tenenbaum 2021: DreamCoder: Bootstrapping Inductive Program
  Synthesis with Wake-Sleep Library Learning, PLDI 2021, 835–850, doi 10.1145/3453483.3454080; full text read from arXiv 2006.08381v1
  (main paper; the supplement was not read).
- Trinh, Wu, Le, He, Luong 2024: Solving olympiad geometry without human demonstrations, Nature 625:476–482, doi
  10.1038/s41586-023-06747-5 (full text incl. Methods; Extended Data figures only as captions).
- Romera-Paredes et al. 2024: Mathematical discoveries from program search with large language models, Nature 625, doi
  10.1038/s41586-023-06924-6 (main text and Methods; Supplementary Information, with the ablations, not read).
- Shojaee, Meidani, Gupta, Barati Farimani, Reddy 2025: LLM-SR: Scientific Equation Discovery via Programming with Large Language
  Models, ICLR 2025, arXiv 2404.18400 (full text incl. appendices; figure values not in the text).
- Gomes, Selman 2001: Algorithm portfolios, Artificial Intelligence 126:43–62. — Xu, Hutter, Hoos, Leyton-Brown 2008: SATzilla, JAIR
  32:565–606 (both read for PREREG_portfolio_g8f).
- Luyu Gao, Aman Madaan, Shuyan Zhou, Uri Alon, Pengfei Liu, Yiming Yang, Jamie Callan, Graham Neubig 2023: PAL: Program-aided Language Models, ICML 2023, arXiv 2211.10435v2 (§6 read: model "executes" its own program).
- Yang Yue, Zhiqi Chen, Rui Lu, Andrew Zhao, Zhaokai Wang, Yang Yue, Shiji Song, Gao Huang 2025 (NeurIPS 2025, per its arXiv comment): Does Reinforcement Learning Really Incentivize Reasoning Capacity in LLMs Beyond the Base Model?, arXiv 2504.13837
  (full text read 24.11.2026; quoted from v5, §7, re-read 29.11.2026. v1's §7 is stronger: "does not elicit").
- Zhang, Neubig, Yue 2025: On the Interplay of Pre-Training, Mid-Training, and RL on Reasoning Language Models, preprint, arXiv 2512.07783v1
  (abstract and §1 read 24.11.2026).
- Coppolillo, Calimeri, Manco, Perri, Ricca 2024: LLASP: Fine-tuning Large Language Models for Answer Set Programming, KR 2024,
  arXiv 2407.18723v1 (full text read 25.11.2026: Gemma 2B, QLoRA SFT; 3.7 M template tuples in total (Table 2), split 80:20
  into training and validation, so about 2.96 M train; a semantic hit compares answer sets on ONE fact set built from the gold
  instance, which is not equivalence on arbitrary instances (§5.2, Evaluation Protocol); programs checked with clingo
  against gold on the gold instance's facts).
- §2.11.1, read 27.11.2026 (reading level per source in research/clingo_think/DIARY.md, "Research after part B"):
  - Liangming Pan, Alon Albalak, Xinyi Wang, William Yang Wang 2023: Logic-LM: Empowering Large Language Models with Symbolic
    Solvers for Faithful Logical Reasoning, Findings of EMNLP 2023 (per its arXiv comment); arXiv 2305.12295v2 (through §5 and
    App. A–B; Table 3 and §4.2–4.5 re-checked for the correction).
  - Theo X. Olausson, Alex Gu, Benjamin Lipkin, Cedegao E. Zhang, Armando Solar-Lezama, Joshua B. Tenenbaum, Roger Levy 2023: LINC:
    A Neurosymbolic Approach for Logical Reasoning by Combining Language Models with First-Order Logic Provers, EMNLP 2023,
    5153–5176; arXiv 2310.15164v2 (through §8 and App. A–E.2).
  - Xi Ye, Qiaochu Chen, Isil Dillig, Greg Durrett 2023: SatLM: Satisfiability-Aided Language Models Using Declarative Prompting,
    NeurIPS 2023 (per its arXiv comment); arXiv 2305.09656v3 (full text including appendices).
  - Theo X. Olausson, Jeevana Priya Inala, Chenglong Wang, Jianfeng Gao, Armando Solar-Lezama 2023: Is Self-Repair a Silver Bullet
    for Code Generation?, ICLR 2024 (per its arXiv comment); arXiv 2306.09896v5 (through §6 and App. A–C).
  - Xinyun Chen, Maxwell Lin, Nathanael Schärli, Denny Zhou 2023: Teaching Large Language Models to Self-Debug, preprint; arXiv
    2304.05128v2 (§5.1–7, Tables 1–4).
  - Nouha Dziri, Ximing Lu, Melanie Sclar, Xiang Lorraine Li, Liwei Jiang, Bill Yuchen Lin, et al. (16 authors) 2023: Faith and
    Fate: Limits of Transformers on Compositionality, preprint; arXiv 2305.18654v3 (main text).
  - Honghua Zhang, Liunian Harold Li, Tao Meng, Kai-Wei Chang, Guy Van den Broeck 2022: On the Paradox of Learning to Reason from
    Data, preprint; arXiv 2205.11502v2 (full text).
  - Hunter Lightman, Vineet Kosaraju, Yura Burda, Harri Edwards, Bowen Baker, Teddy Lee, et al. (10 authors) 2023: Let's Verify Step
    by Step, preprint; arXiv 2305.20050v1 (main text).
- §2.11.3, read 04.12.2026 (PDF text; quotes and numbers checked against it; LINC App. A and Logic-LM §4.4 from the versions above):
  - Jie Huang, Xinyun Chen, Swaroop Mishra, Huaixiu Steven Zheng, Adams Wei Yu, Xinying Song, Denny Zhou 2024: Large Language Models
    Cannot Self-Correct Reasoning Yet, ICLR 2024 (per its PDF header); arXiv 2310.01798v2 (§3–5, Tables 3, 7).
  - ProofWriter (above; full text, its Table 5 is an image and was not read).
- Level C (abstract only):
  - Luca Biggio, Tommaso Bendinelli, Alexander Neitz, Aurelien Lucchi, Giambattista Parascandolo 2021: Neural Symbolic Regression
    that Scales (NeSymReS), ICML 2021 (per its arXiv comment); arXiv 2106.06427v1.
  - Pierre-Alexandre Kamienny, Stéphane d'Ascoli, Guillaume Lample, François Charton 2022: End-to-end symbolic regression with
    transformers (E2E), NeurIPS 2022 (as cited before; the arXiv record names no venue); arXiv 2204.10532v1.
  - Parshin Shojaee, Kazem Meidani, Amir Barati Farimani, Chandan K. Reddy 2023: Transformer-based Planning for Symbolic Regression
    (TPSR), NeurIPS 2023 (per its arXiv comment); arXiv 2303.06833v5.
  - Brenden K. Petersen, Mikel Landajuela, T. Nathan Mundhenk, Claudio P. Santiago, Soo K. Kim, Joanne T. Kim 2021: Deep symbolic
    regression: Recovering mathematical expressions from data via risk-seeking policy gradients (DSR), ICLR 2021; arXiv
    1912.04871v4.
  - Ruocheng Wang, Eric Zelikman, Gabriel Poesia, Yewen Pu, Nick Haber, Noah D. Goodman 2024: Hypothesis Search: Inductive
    Reasoning with Language Models, ICLR 2024 (per its arXiv comment); arXiv 2309.05660v2.
- §2.9 sources (level B: read in full text or in part by four readers on 24.11.2026, P.4; the reading extent per source is in the
  VI notes named there). Author lists, titles, latest versions and venues as given by the arXiv records (export.arxiv.org API,
  fetched 30.11.2026 05:21 UTC); "per its arXiv comment" marks a venue the authors state there, "preprint" a record without one.
  - *Symbolic regression and ILP:*
    - Michael Schmidt, Hod Lipson 2009: Distilling Free-Form Natural Laws from Experimental Data, Science 324(5923):81–85, doi
      10.1126/science.1165893 (metadata via Crossref, 30.11.2026).
    - Christopher Hillar, Friedrich Sommer 2012: Comment on the article "Distilling free-form natural laws from experimental data",
      preprint; arXiv 1210.7273v1.
    - Miles Cranmer 2023: Interpretable Machine Learning for Science with PySR and SymbolicRegression.jl, preprint; arXiv
      2305.01582v3.
    - Silviu-Marian Udrescu, Max Tegmark 2020: AI Feynman: a Physics-Inspired Method for Symbolic Regression, Science Advances
      6:eaay2631 (journal reference on the arXiv record); arXiv 1905.11481v2.
    - Silviu-Marian Udrescu, Andrew Tan, Jiahai Feng, Orisvaldo Neto, Tailin Wu, Max Tegmark 2020: AI Feynman 2.0: Pareto-optimal
      symbolic regression exploiting graph modularity, NeurIPS 2020; arXiv 2006.10782v2.
    - William La Cava, Patryk Orzechowski, Bogdan Burlacu, Fabrício Olivetti de França, Marco Virgolin, Ying Jin, Michael Kommenda,
      Jason H. Moore 2021: Contemporary Symbolic Regression Methods and their Relative Performance (SRBench), NeurIPS 2021 Datasets
      and Benchmarks (per its arXiv comment); arXiv 2107.14351v1.
    - Bogdan Burlacu, Gabriel Kronberger, Michael Kommenda 2020: Operon C++, GECCO 2020 Companion, 1562–1570, doi
      10.1145/3377929.3398099 (metadata via Crossref, 30.11.2026; Operon's SRBench result is read in La Cava et al.).
    - Andrew Cropper, Rolf Morel 2021: Predicate Invention by Learning From Failures (Poppi), preprint; arXiv 2104.14426v1.
    - Parshin Shojaee, Ngoc-Hieu Nguyen, Kazem Meidani, Amir Barati Farimani, Khoa D Doan, Chandan K Reddy 2025: LLM-SRBench: A New
      Benchmark for Scientific Equation Discovery with Large Language Models, ICML 2025 (per its arXiv comment); arXiv 2504.10415v2.
  - *LLMs inside SR:*
    - Arya Grayeli, Atharva Sehgal, Omar Costilla-Reyes, Miles Cranmer, Swarat Chaudhuri 2024: Symbolic Regression with a Learned
      Concept Library (LaSR), NeurIPS 2024 (per its arXiv comment); arXiv 2409.09359v3.
    - Matteo Merler, Katsiaryna Haitsiukevich, Nicola Dainese, Pekka Marttinen 2024: In-Context Symbolic Regression: Leveraging
      Large Language Models for Function Discovery (ICSR), ACL 2024 Student Research Workshop; arXiv 2404.19094v2.
    - Shijie Xia, Yuhan Sun, Pengfei Liu 2025: SR-Scientist: Scientific Equation Discovery With Agentic AI, ICLR 2026 (per its arXiv
      comment); arXiv 2510.11661v2.
    - Boxiao Wang, Kai Li, Tianyi Liu, Chen Li, Junzhe Wang, Yifan Zhang, Jian Cheng 2026: LLM-Based Scientific Equation Discovery
      via Physics-Informed Token-Regularized Policy Optimization (PiT-PO), KDD 2026, Vol. 2, 12195–12206; arXiv 2602.10576v3.
    - Anja Surina, Amin Mansouri, Lars Quaedvlieg, Amal Seddas, Maryna Viazovska, Emmanuel Abbe, Caglar Gulcehre 2025: Algorithm
      Discovery With LLMs: Evolutionary Search Meets Reinforcement Learning (EvoTune), preprint; arXiv 2504.05108v4.
    - Yingfan Hua, Ruikun Li, Jun Yao, Guohang Zhuang, Shixiang Tang, Bin Liu, Wanli Ouyang, Yan Lu 2025: Finetuning Large Language
      Model as an Effective Symbolic Regressor (Symbolic-R1), preprint; arXiv 2508.09897v2.
    - Alexander Novikov, Ngân Vũ, Marvin Eisenberger, Emilien Dupont, Po-Sen Huang, Adam Zsolt Wagner, et al. (18 authors) 2025:
      AlphaEvolve: A coding agent for scientific and algorithmic discovery, preprint; arXiv 2506.13131v1.
    - Avi Singh, John D. Co-Reyes, Rishabh Agarwal, et al. (41 authors) 2024: Beyond Human Data: Scaling Self-Training for
      Problem-Solving with Language Models (ReST-EM), TMLR (per its arXiv comment); arXiv 2312.06585v4 (named in §2.9 as EvoTune's
      SFT baseline; the paper itself was not read by us).
  - *Searching inside the thinking:*
    - Kanishk Gandhi, Denise Lee, Gabriel Grand, Muxin Liu, Winson Cheng, Archit Sharma, Noah D. Goodman 2024: Stream of Search (SoS):
      Learning to Search in Language, preprint; arXiv 2404.03683v1.
    - Lucas Lehnert, Sainbayar Sukhbaatar, DiJia Su, Qinqing Zheng, Paul Mcvay, Michael Rabbat, Yuandong Tian 2024: Beyond A*: Better
      Planning with Transformers via Search Dynamics Bootstrapping (Searchformer), preprint; arXiv 2402.14083v2.
    - DeepSeek-AI, Daya Guo, Dejian Yang, Haowei Zhang, Junxiao Song, Peiyi Wang, et al. (200 authors) 2025: DeepSeek-R1:
      Incentivizing Reasoning Capability in LLMs via Reinforcement Learning, Nature 645:633–638 (journal reference on the arXiv
      record); arXiv 2501.12948v2.
    - Tian Xie, Zitian Gao, Qingnan Ren, Haoming Luo, Yuqian Hong, Bryan Dai, et al. (10 authors) 2025: Logic-RL: Unleashing LLM
      Reasoning with Rule-Based Reinforcement Learning, preprint; arXiv 2502.14768v1.
    - Kanishk Gandhi, Ayush Chakravarthy, Anikait Singh, Nathan Lile, Noah D. Goodman 2025: Cognitive Behaviors that Enable
      Self-Improving Reasoners, or, Four Habits of Highly Effective STaRs, preprint; arXiv 2503.01307v2.
    - Weihao Zeng, Yuzhen Huang, Qian Liu, Wei Liu, Keqing He, Zejun Ma, Junxian He 2025: SimpleRL-Zoo: Investigating and Taming Zero
      Reinforcement Learning for Open Base Models in the Wild, COLM 2025 (per its arXiv comment); arXiv 2503.18892v3.
    - Yuetai Li, Xiang Yue, Zhangchen Xu, Fengqing Jiang, Luyao Niu, Bill Yuchen Lin, Bhaskar Ramasubramanian, Radha Poovendran
      2025: Small Models Struggle to Learn from Strong Reasoners, preprint; arXiv 2502.12143v3.
    - Quy-Anh Dang, Chris Ngo 2025: Reinforcement Learning for Reasoning in Small LLMs: What Works and What Doesn't (Open-RS),
      preprint; arXiv 2503.16219v2.
    - Niklas Muennighoff, Zitong Yang, Weijia Shi, Xiang Lisa Li, Li Fei-Fei, Hannaneh Hajishirzi, Luke Zettlemoyer, Percy Liang,
      Emmanuel Candès, Tatsunori Hashimoto 2025: s1: Simple test-time scaling, preprint; arXiv 2501.19393v3.
    - Yixin Ye, Zhen Huang, Yang Xiao, Ethan Chern, Shijie Xia, Pengfei Liu 2025: LIMO: Less is More for Reasoning, COLM 2025 (per
      its arXiv comment); arXiv 2502.03387v3.
    - Natasha Butt, Blazej Manczak, Auke Wiggers, Corrado Rainone, David W. Zhang, Michaël Defferrard, Taco Cohen 2024: CodeIt:
      Self-Improving Language Models with Prioritized Hindsight Replay, ICML 2024 (per its arXiv comment); arXiv 2402.04858v2.
    - Julien Pourcel, Cédric Colas, Pierre-Yves Oudeyer 2025: Self-Improving Language Models for Evolutionary Program Synthesis: A
      Case Study on ARC-AGI (SOAR), ICML 2025, PMLR 267; arXiv 2507.14172v2.
  - *Checking in the head versus with a tool* (PAL, Logic-LM, LINC and SatLM are listed above):
    - Zhibin Gou, Zhihong Shao, Yeyun Gong, Yelong Shen, Yujiu Yang, Minlie Huang, Nan Duan, Weizhu Chen 2024: ToRA: A
      Tool-Integrated Reasoning Agent for Mathematical Problem Solving, ICLR 2024 (per its arXiv comment); arXiv 2309.17452v4.
    - Xuefeng Li, Haoyang Zou, Pengfei Liu 2025: ToRL: Scaling Tool-Integrated RL, preprint; arXiv 2503.23383v1.
    - Jiazhan Feng, Shijue Huang, Xingwei Qu, Ge Zhang, Yujia Qin, Baoquan Zhong, et al. (9 authors) 2025: ReTool: Reinforcement
      Learning for Strategic Tool Use in LLMs, preprint; arXiv 2504.11536v2.
    - Xinji Mai, Haotian Xu, Zhong-Zhi Li, Xing W, Weinong Wang, Jian Hu, Yingying Zhang, Wenqiang Zhang 2025: Agent RL Scaling Law:
      Agent RL with Spontaneous Code Execution for Mathematical Problem Solving (ZeroTIR), preprint; arXiv 2505.07773v4.
    - Alex Gu, Baptiste Rozière, Hugh Leather, Armando Solar-Lezama, Gabriel Synnaeve, Sida I. Wang 2024: CRUXEval: A Benchmark for
      Code Reasoning, Understanding and Execution, preprint; arXiv 2401.03065v1.
    - Minki Kang, Jongwon Jeong, Jaewoong Cho 2025: T1: Tool-integrated Verification for Test-time Compute Scaling in Small Language
      Models, ICLR 2026 (per its arXiv comment); arXiv 2504.04718v2.
- Z1 (§2.12), full text read 25.11.2026: Shi, Fried, Ghazvininejad, Zettlemoyer, Wang 2022, Natural Language to Code Translation with
  Execution (MBR-EXEC), EMNLP, arXiv 2204.11454 (Table 2 and §4.4.3 checked in the PDF); Ray 2026, The Constraint Tax: Measuring
  Validity-Correctness Tradeoffs in Structured Outputs for Small Language Models, preprint, arXiv 2605.26128 (main sections). Further sources for Z1 and their reading level: research/symbolic_regression/q1/z1/LITERATURE_Z1.md.
- **Z3-F (§2.4), read 02.12.2026** (arXiv IDs checked against the downloaded title pages; what each says is in sr-binder
  docs/RESEARCH_Z3F_after.md §1):
  - PAL (Gao et al., above): Table 6 and §6, "LLM Simulating Runtime".
  - SatLM (Ye et al., above): §3.2 and §4.4, abstention on ERROR, UNSAT or AMBIG.
  - Anil et al. 2022: Exploring Length Generalization in Large Language Models, arXiv 2207.04901 (abstract and main results).
- **Z3-F B and Z3F-Z13 (§2.4), search result pages only, 02.12.2026** (tables not re-read; listed in sr-binder docs/RESULT_Z3F_B.md
  §5 and docs/RESULT_Z3F_Z13.md §7). Titles and arXiv IDs are as the search results show them. First authors, years and venues are
  also from the search results and **not checked** against the arXiv abstract pages:
  - Chain of Code: Reasoning with a Language Model-Augmented Code Emulator, arXiv 2312.04474 (search result: Li et al., ICML 2024;
    not checked).
  - The Counterfeit Conundrum: Can Code Language Models Grasp the Nuances of Their Incorrect Generations?, arXiv 2402.19475
    (authors and venue not checked).
  - Self-Consistency Improves Chain of Thought Reasoning in Language Models, arXiv 2203.11171 (search result: Wang et al.,
    ICLR 2023; not checked).
  - Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles, arXiv 1612.01474 (search result: Lakshminarayanan
    et al.; not checked).
  - Selective Ensembles for Consistent Predictions, arXiv 2111.08230 (search result: Black et al., ICLR 2022; not checked).
  - Grammar-Constrained Decoding for Structured NLP Tasks without Finetuning, arXiv 2305.13971 (search result: Geng et al.,
    EMNLP 2023; not checked).
