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
(§2.12), the Z1 lever test, the end of its teacher route, the second-reader test, a stopped pre-check and the question-aware reader (§2.12, state 09.12.2026), the bridge check and the rival-paragraph training (§2.12, state 10.12.2026), the PDR lever, the span chooser and Z1-F, which reaches goal Z1 (§2.12, state 11.12.2026), Z3-F, Z3-F A, the exploratory Z3-F research note, Z3-F B and Z3F-Z13 (§2.4, state 02.12.2026), the Z2-HY CPU arms
(§2.10, state 02.12.2026), the Z2-HY and Z2-TR results with the research and development after them (§2.10, state
04.12.2026), CT S2's Qwen part, seeds 0–2 (§2.11.3, recounted 01.12.2026; an exploratory failure anatomy added and recounted
04.12.2026), the levers toward goal Z12 (§2.11.4, state 09.12.2026), expert iteration on the from-scratch model, stage A and its valid rerun EI-A1 (§2.11.5, state 13.12.2026), and expert iteration stage B on Qwen3-0.6B (§2.11.5, state 25.12.2026), logic core step 2 (§2.13, recounted 01.12.2026), L1S3 (§2.10) and logic core
step 3 (§2.14; both state 01.12.2026), the end of goal Z2 (§2.15, state 08.12.2026), which the user corrected on 10.12.2026, and the sound prunes for binder-G2 with their window test (§2.16, state 12.12.2026), and the state of goal Z2 on 31.12.2026: the old goal not met, and the goal changed by the user to coverage (§2.16), goal Z2 met under the changed goal on the fresh set blind_z2f, exactly at the bar (§2.16, state 02.01.2027), and goal Z8 met on fresh questions (§2.6, state 31.12.2026). §2.11.1 carries a corrected table number (04.12.2026).*

*Research questions (the sections answer them; the chronology of the work is kept in the research diaries):*
- *RQ1 — Translation: can a small model learn to translate text into facts and goals for a solver, and where does it fail?
  (§2.1, §2.2, §2.6, §2.11, §2.11.1, §2.11.3, §2.11.4, §2.12)*
- *RQ2 — Induction: does a learned proposer or a symbolic binder find rules more reliably, at what cost? (§2.3, §2.8–2.10, §2.14, §2.15)*
- *RQ3 — Derivation: can a small model apply rules itself, and how does that compare with handing derivation to a solver?
  (§2.4, §2.11.1–2.11.4)*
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
   the registered test of the same comparison did not hold on its primary seed (item 5, §2.11.3) (A); trained on many wordings, the
   program wins in every seed (566 vs 176 of 600 in seed 0; recounted within the project; item 5, §2.11.4). A from-scratch 4.84 M GPT fails its prose-rule gate at 100,000 items (item 5) (A). Earlier and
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
   - Giving the binder a library of rules learned from other tasks made its search worse (pre-registered; recounted within the project,
     not yet in the examiner artifact; §2.15, state 08.12.2026).
     - On g8h the count of tasks below gp2 U falls from 18 to 15 of 40, and the median gets worse on 25 tasks. A learned library still
       beats a random one of equal size (311 against 299 solved runs of 400).
     - On a fresh set, two changes meant to stop the harm both fail: 23 without a library, 14 and 20 with the changed ones.
     - One added clause shape does little harm, but solves 9 of the 40 runs it was made for, and 20 were required.
   - **Goal Z2 was not met, and work on it was stopped on 08.12.2026 by the user.**
     - *Added 12.12.2026:* on 10.12.2026 the user corrected this end: Z2 is not closed. Sound prunes for binder-G2 (W2N) pass stage 1
       and a window test, which finds that the prunes help through the budget, not through the window. Both are development on spent
       sets.
     - *Added 26.12.2026:* two confirmatory tests on new blind sets followed (§2.16).
       - On blind_z2b (stage 2), the efficiency claim failed narrowly (median P/B 0.916 > 0.9) and the coverage claim was not
         falsified.
       - On a hard stratum of blind_z2h fixed in advance, the efficiency claim was not falsified (14 of 15 tasks faster, p = 6.1·10⁻⁵,
         median 0.890 ≤ 0.9, no task lost), by a narrow margin.
     - *Added 31.12.2026:* **Z2's old goal is not met, and the user changed the goal; Z2 is open** (§2.16). The old goal, fewer
       evaluations than gp2 U on at least 35 of 40 tasks, gave 21 of 40 on blind_z2b and 23 of 60 on blind_z2h. The new goal, at least
       35 of 40 fresh blind tasks solved within the unchanged budget, was set after that result and before the new set exists. Coverage
       so far, on spent sets: 31 of 40 and 41 of 60.
     - *Added 02.01.2027:* **Z2 is met under the goal changed on 31.12.2026, exactly at the bar; "Z2 is open" above no longer
       holds** (§2.16). On the fresh blind set blind_z2f the new binder L3 solves 35 of 40 tasks (bar 35; 95 % interval 0.732 to
       0.958). The previous binder P solves the same 35, so the pass is not credited to L3. gp2 U solves 34 of 40 here against 21 on
       blind_z2b; no superiority over gp2 U is claimed. The old goal stays not met, 21 of 40.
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
   A pre-registered test of code levers against conversion losses, with the 8B teacher's reads merged in, fails on a fresh set: 290 of
   400 = 72.5 %, gate 80 % (§2.12, state 08.12.2026). A second small reader, asked only where the derivation stops at a missing fact, adds
   15 right answers and loses none on 800 fresh questions (604 against 589, 75.5 %; pre-registered), and misses the goal of 80 % (§2.12).
   A 0.6B reader that sees the question and writes the chain's two facts for the program passes its gate at the bar, 660 of 1,000 spent chain questions
   (S1 571), but a renaming control fails, so reading is not shown. A span reader that answers directly gets 730 on the same questions and shows reading
   even less (pre-registered for the 0.6B reader; the span reader is a comparison; §2.12, 09.12.2026). By the owner's decision there is no fresh test,
   and a reader without facts does not count, because clingo could not check its answers. Two later levers decide nothing (10.12.2026): a code check of the
   bridge person removes the kept old answers on its controls but is falsified next to a rival paragraph (43 of 65 right, bar 75 %), and training the reader
   with a rival paragraph makes it robust there (97.0 %) but is inconclusive on one control; together they move the system with the code check and the
   S1 fallback by 5 questions (653 → 658 of 1,000). On the spent gate, by one judge pass, most of the system's 342 misses are not reading:
   145 gold (132 of them answer form only, post hoc), 96 not stated in the text, 85 read, 16 derivation; even adding every miss a blind strong answerer
   got right gives at most 775 of 1,000 (exploratory, §2.12); a gold-free lever that rewrote answers as their Wikidata label was falsified
   (658 → 648), since 678 of the 1,000 answers already were such a label, and re-asking each second hop on its own paragraph was falsified too (658 → 654: 20 gained, 24 lost; §2.12). Two further levers were falsified on the spent gate (11.12.2026): one directed re-read for a missing atom (656 against 658) and a trained span head choosing among clingo's candidate answers (median seed +3). **Z1 is reached (11.12.2026, pre-registered):** clingo with a span reader as fallback, used only where the program gives no answer or the check dropped a fact, answers 670 of 800 fresh questions (83.75 %, Wilson 81.0–86.1 %) against 639 for clingo alone (+31: 34 gained, 3 lost, one-sided McNemar p 6.2e-8); the same number of random replacements gives 639. The span reader alone would reach 681 but does not count, and the 79 fallback answers are not checked by clingo (§2.12). Until 10.12.2026 the best confirmed result was 604 of 800 (75.5 %).
4. **Names are retrieval keys.** Fixed names make tiny models recall instead of read (H13s g3, exploratory: its base registration was
   never committed and an amendment followed a look at scoring output; trap recall 99.8 / 99.4 / 92.7 % at name doses 100 / 90 / 50 %,
   chance floor 4.6 %); for symbolic retrieval the same property is an asset: looking up the titles
   named in a question and one mention hop finds all gold paragraphs for 90.5 % of questions at k = 4 vs 35.0 % (BM25) and 43.8 %
   (bge-m3; the dense rankings are stored, the embeddings are not) (A). End to end, a reader-guided second hop answers 61.5 % vs 56.75 %
   without it (19 vs 0 questions, p 2e-6), 4.5 points below the gold paragraphs, which fails the registered 5-point non-inferiority
   margin (pre-registered, RAG-1c) (A). **Goal Z8 is met (31.12.2026, pre-registered):** on 1,200 fresh questions in three corpora
   of 400, own retrieval (ten paragraphs from the hop, plus the rule R3) answers 802 (66.8 %) against 815 (67.9 %) with the gold
   paragraphs, a gap of 1.08 points (bar 2.0, decided on the point estimate; 95 % paired bootstrap 0.42 to 1.75). This is not a
   like-for-like comparison with RAG-1's 5.0 points (four paragraphs, no R3, another set); the level is not higher than before;
   on one corpus of all 1,200 questions the gap is 1.67 points, and larger corpora were not tested (§2.6; recounted within the
   project, not yet in the examiner artifact).
5. **Thinking in clingo needs teaching first.** Untrained, Qwen3-0.6B solves 5 of 100 multi-step deductions by writing a clingo
   program for the solver, against 16 of 100 in step-by-step prose (3 vs 14 discordant, p 0.0127, Holm 0.0509; pre-registered
   hypothesis not shown, opposite direction); 77 of its solver calls fail on syntax or grounding, and the solver's report repairs
   nothing (A, PREREG_CT_S0, §2.11). For this model, prompt and greedy decoding, an untrained solver loop did not pay off; S0
   alone cannot show that formalisation must be trained in general.
   - Trained for one epoch with LoRA, the same model writes the program far more reliably than the derivation: depth 7, 524 vs
     300 of 600, Holm p 1.7e-40, replicated in two more seeds (A, PREREG_CT_S1B, §2.11.1).
   - A 4.84 M model trained from scratch for 5,000 steps writes programs at its trained depths (78.8 % solved at depths 1–3) but not
     beyond them (0.7 of 300 at depth 7) (A). Its derivation arm scores higher there (36.4 of 300, the opposite of H1), but that is the
     level of guessing among eight answers (12.1 %, chance 12.5 %; A, exploratory), and the arm fails the learning guard. So this is no
     evidence that a derivation extends in depth. The two set-ups differ in pretraining, size (about 124×), architecture, tokenizer
     and training exposure at once, so it does not show that pretraining is necessary either. (Corrected 08.12.2026, §2.11.1.)
   - The task was transliteration, since the text spelled out rules and goal (A, exploratory).
   - 67–91 % of the derivation arm's right depth-7 answers rest on invalid steps (A, exploratory).
   - Prose rules in a 4.84 M from-scratch GPT (CT part A2): the gate, frozen before its own run but after A2-cal and its diagnosis, failed at 100,000 items (13 / 300 valid
     derivations at depths 1–3, 0 / 300 at depth 7). No capacity test was made, so this bounds only the tested size and budget
     (A, §2.11.2).
   - Verifier-filtered expert iteration on the same from-scratch model (10 seeds, depths 1–3, pre-registered; 10.12.2026,
     §2.11.5): the run is **invalid** by its own audit rule (471 of 23,070 kept programs fail a denser check; limit 115),
     because 86 % of the verifier's 20 random fact sets give the gold program no answer. As counted, expert iteration loses to
     equally costly SFT on the code's gold programs (−9.85 points, ahead in 1 of 10 seeds): seven seeds were already at the
     ceiling, and on two weak seeds the control, trained twice as many final steps, jumped (0.129 → 0.977 on one).
     - *Added 13.12.2026:* the valid rerun EI-A1 (a stronger verifier, 8 eligible of 20 seeds, pre-registered; recounted
       within the project, not yet in the examiner artifact; §2.11.5). Expert iteration beats SFT on gold at equal final steps:
       +2.263 points, ahead in 5 of 8 seeds, which is the registered minimum. The variants arm fails (4 of 8). Reported only:
       the same gold data with as many total steps is +24.488 points over the control, so steps matter more than the source of
       the programs.
     - *Added 25.12.2026:* stage B on Qwen3-0.6B (3 seeds, family 4 at depths 5 and 7, pre-registered; recounted within the
       project, not yet in the examiner artifact; §2.11.5). At equal total trained tokens, SFT on gold beats expert iteration:
       −7.373 points (1 against 218 of 2,943 items; p 5.2e-64), with b ahead in 0 of 3 seeds. That is reading R2. The control
       is at the ceiling (0.999–1.000). The hand check finds no false positive. But 37 of 60 accepted training programs carry
       wrong rules outside the answer cone, which the verifier cannot see.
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
   - **Trained on many solver-checked wordings, the same model reads two held-out phrasing families; the goal Z12 is met (§2.11.4,
     state 08.12.2026; recounted within the project, not yet in the examiner artifact).**
     - On a phrasing family written after S2, at most three calls per item solve 0.943 / 0.939 / 0.946 of 1,200 items (seeds 0–2; bar 0.80).
       At depth 7 the program arm solves 566 / 566 / 564 of 600, the derivation arm trained on the same items 176 / 244 / 220.
     - **The wider claim fails.** On 80 wordings by an author who saw no training sentence it solves 428 / 433 / 464 of 600. The registered
       rule for "generalises to independently written wordings" is met in no seed.
     - **More varied training wordings help much, and break one sentence (one seed).** On 100 wordings by a third author, first-try failures
       fall from 114 to 4 of 1,000 (registered rule passed). But a registered guard breaks (397 of 600 against 566): one union sentence is now read as a chain.
       On 80 further wordings of two rule forms without added wordings, no harm is shown. A registered repair (new sentences in all seven forms) kept the gain
       (22 of 1,000) and cleared the union failure, but broke the testD7 guard (579 of 600, bar 586). With the second failed try this line ends: varied wordings help where
       they are added; we found no version without harm.
     - The gain is in the first program. Repair with the item's own solver report is not shown to help, and neither is a vote over
       three sampled programs (tested on S2's adapters).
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
| Z12: lever 2 (vote), lever 1 (many wordings), Amendment 2 (80 new wordings), balance check, lever 1b stage 1 and repair (state 09.12.2026) | §2.11.4, §0 item 5 | — (branch clingo-think, research/clingo_think/results_z12/; not yet packaged) | **recounted by the coordinating session**: lever 1, Amendment 2, the balance check and lever 1b's stage 1 and repair with its own code before the authors read them, lever 2 by a byte-identical rerun plus an independent count of testD7. **Rescored** are only first-try programs: lever 1's on testD7F4, testD5F4 and testD7 (9 of 5,400 differ, each more lenient in the rerun) and the balance check's and lever 1b's (0 differ each). GR-P's C1 and D-P's trace-valid counts rest on the stored flags: the repaired programs were not stored, and D-P's traces were rescored only by the authors, with the frozen scorer (0 of 9,000 differ). Per-sentence counts and error classes are post hoc. EI stage A (RESULT_CT_EI_A.md, 875b0b24; §2.11.5): counted first by the coordinating session, the authors' recount byte-identical (82ba04ad…); the run is INVALID by its frozen audit rule; the audit-failure kinds, the empty-gold share of the fact sets and the loss comparison are post hoc |
| EI stage B: expert iteration on Qwen3-0.6B against SFT on gold at equal total trained tokens (state 25.12.2026) | §2.11.5, §0 | — (branch clingo-think, research/clingo_think/RESULT_CT_EI_B.md; not yet packaged) | **recounted**: the authors scored first with the frozen ei_b_score.py (output c5f9e962…); the coordinating session's independent recount (own code, frozen verifier as the instrument; 6f2a2604…) is identical on every decision field. The §6 hand check (ei_b_handcheck.json e4907e60…) and the hand reading of its 30 blind entries (d0e4cde1) were recounted by the coordinating session with its own code. pass@8 and entropy are not recounted. The off-cone breakdown by rule head is the authors' count only |
| EI-A1: verifier-filtered expert iteration on the from-scratch model, the valid rerun | §2.11.5, §0 | — (branch clingo-think, research/clingo_think/RESULT_CT_EI_A1.md; not yet packaged) | **recounted**: the coordinating session counted first with the frozen scorer; the authors' recount is byte-identical (ei_a1_94.json 33b10a41…; result 8d1c3c6c). The run outputs' SHA256SUMS (e7308bd6…) check 148 of 148 |
| Logic core step 2 (01.12.2026) | §2.13, §0 item 6 | — (branch clingo-think, research/logic_core/results_step2/; runs in the exchange repository b5f897d; not yet packaged) | A: analysis recomputed byte-identically by the coordinating session from the hash-checked run files |
| T1 teacher measurement | §2.10 | l1/ | A: all 1,278 answered rows re-scored with the solver; teacher re-sampling not possible |
| L1 pilot; L1S2 gate | §2.10 | l1/ | pilot: frozen documents only; L1S2: A, **table-verified** (the gate table aggregates exactly; the loops and checkpoints are absent) |
| L1S3 (H-1, H-2; amendment 2 H-2n) | §2.10 | — | **U** for an outside reader: the scorer output was computed twice with identical sha256 (result.json 4efe6206…, result_nopi.json 067821bc…) and recounted by the coordinator; the runs are not in the package |
| Step 3 (Q-N, Q-R) and its exploratory evaluations-at-kill test | §2.14 | — | **U** for an outside reader: score.json sha256 44311ae9… (main) and 8dc9c81a… (recursive diagnostic), each computed twice and recounted by the coordinator; the exploration's scores 1918e3f3… and 4bdd5437…, each computed twice; not in the package |
| Step 3 TIMECAP (Q-N with timer-enforced stages) | §2.14 | — | **U** for an outside reader: score sha256 d760bb8b… computed twice and recounted by the coordinator; descriptive outputs dba8f5cc… and 2fdcee9b…, each computed twice; not in the package |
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
| L-DEV: a learned rule library in binder-G2, on g8h | §2.15, §0 item 2 | — (not yet in the artifact) | **recounted by the coordinating session** with its own script: solved runs, Z2 counts, missing files, the harm count and the gains (score_ldev.json 6ebacc8d…; result 6c08a947). Not recounted: falsifier F5 and the Wilcoxon test, neither of which decides |
| W: two library changes on the fresh set blind_z2 | §2.15, §0 item 2 | — (not yet in the artifact) | **recounted by the coordinating session**: the frozen scorer rerun byte-identically, and Z2 counts, harm and solved runs with its own code (score_w.json 5825d6e1…; result 26b653d3) |
| CORE3: one added core shape, on two spent sets | §2.15, §0 item 2 | — (not yet in the artifact) | **development, recounted by the coordinating session**: the scorer rerun byte-identically, and Z2 counts, harm, solved runs and gained runs with its own script (score_core3.json 7e353047…; result 2558f54a) |
| W2N: sound prunes for binder-G2, stage 1 and the window test, on three spent sets | §2.16, §0 item 2 | — (not yet in the artifact) | **development, counted first by the coordinating session** with its own run of the frozen scorer (results 35d9e967 and 21f1053e). The first window run gave no reading because of a solver defect; it is superseded by the valid rerun, not erased |
| W2N: stage 2 on blind_z2b and the hard stratum on blind_z2h; the memory and time follow-ups | §2.16, §0 item 2 | — (not yet in the artifact) | **confirmatory (stage 2, hard stratum) and descriptive or exploratory (follow-ups), counted first by the coordinating session** (results c6a46f72 with correction 3a469373, 6d3bb915, b0ec7c46) |
| Z2 state 31.12.2026: rank diagnostic and the L3 kill test on spent sets; the old goal's count (wins over gp2 U) and coverage | §2.16, §0 item 2 | — (not yet in the artifact) | **development on spent sets (diagnostic, kill test) and the counts of record above; numbers checked by the coordinating session** (Z2_CLOSING 60dde9f7, RESULT_Z2_L3_ZERO ca9b0903 with correction notes 8dc3bf42 and 60dde9f7, RESULT_Z2_RANK_DIAG 98295b46) |
| Z2 on 02.01.2027: the L3 gate on spent sets and the closing measurement on the fresh set blind_z2f (coverage; L3, P and gp2 U) | §2.16, §0 item 2 | — (not yet in the artifact) | **gate: development on spent sets; closing measurement: one frozen run on a fresh blind set, scored once, recounted from the raw files by the coordinating session with its own code** (RESULT_Z2_L3_GATE 095a5a38, RESULT_Z2_L3_FRESH 6c8365eb; l3_fresh.json sha256 3105d970…) |
| H13s g3 | §2.5, §0 item 4 | h13_g3/ | A, **exploratory**: the analysis recomputed; a seeded 4 of 40 runs re-scored |
| W lab (meaning from use) | §2.7 | — | **U**; not used for any conclusion |
| Z8-F, own retrieval against gold paragraphs on 1,200 fresh questions (goal Z8) | §2.6, §0 item 4 | — (not yet in the artifact) | **recounted by the coordinating session** from predictions, answers and the alias list, 0 differences over five arms, three corpora and the one-corpus run (sym-rag RESULT_Z8F 46b3ca2; decision file results_z8f/decision.json, sha256 76efdc20…, commit c5239f6; PREREG_Z8F with amendment 1; per-question and read hashes committed in sym-rag) |
| RAG-0, RAG-1, RAG-1c, reader-guided hop | §2.6, §0 item 4 | symrag/ | A: retrieval recomputed; RAG-1c per-question files and RAG-1's test file reproduce. RAG-1's per-arm files are **regenerated** from the pool reads (the November files were not found); the dense embeddings are not stored |
| Q1 levers, dev400 readers, fresh3 R3r2, fresh4 R3m, Z1 probes and diagnosis | §2.1, §2.2, §2.12, §0 item 3 | z1/ | A, **re-scored** with the frozen scorer from the stored reads (the public 2Wiki dev files are supplied beside the packages) |
| fresh2 development merge (75.25 vs 70.75 %, 21 vs 3) | §2.2 | z1/ | A, **recomputed from stored per-question flags** only: the committed per-question files aggregate to these numbers; the fresh2 R3r reads are lost, so the merge cannot be re-scored |
| Z1 step 1 (fresh5 2×2), base-set audit, blind annotation, coverage v2, conversion diagnosis | §2.12, §0 item 3 | — (not yet in the artifact) | **recounted by the coordinating session** from the stored files: step-1 cells and decision, the audit labels, κ, coverage v2 shares, the diagnosis classes and gold ceiling (rerun, same sha); the name-binding split is post hoc and **not recounted**; the reads are on the authors' machine |
| Z1 lever test on fresh6 | §2.12, §0 item 3 | — (not yet in the artifact) | scorer **rerun by the coordinating session**, byte-identical (score6.json 69c562fb…); a rerun, not an independent scorer. The 29 / 28 split, the 79.5 % and the sorting of the 28 losses are post hoc |
| Z1 second reader on fresh7 | §2.12, §0 item 3 | — (not yet in the artifact) | **recounted by the coordinating session** with its own alias check, no difference on any question (score7.json 40698bb5…); the reads and the score are on the authors' machine. The error count of the 196 misses is exploratory: its classes and ceilings were recounted by the coordinating session from the labellers' files; the code rules were recounted from stored per-question lists, **not rerun**. Pre-check for training on corrected readings (09.12.2026): both counts are recounted. Question-aware reader (09.12.2026, RESULT_Z1_qread.md 9b6f3696): gate, controls and the span arm **recounted by the coordinating session** before the authors read them (z1_gate_coord.json, z1_gate_coord_T.json), its own strict check without aliases differs only by official alias matches and parser gaps; the breakdown of control (a) is post hoc and recounted. Bridge check (RESULT_Z1_bridge.md, c98cbb65) and rival-paragraph training (RESULT_Z1_distract.md, 293561d9): both **counted first by the coordinating session**, the authors' recount byte-identical (bridge 5048866d…, distractor 8c1942ff…); the d2 split (22 abstentions) and A1's e3 share are post hoc or beside the verdict. Miss classification on the gate (RESULT_Z1_miss_gate.md, db167fc2): counted first by the coordinating session, the authors' recount equal in content (canonical hash fe3d4fa2…; the files differ only in dict key order); exploratory, one judge pass; the form-only split is post hoc. Wikidata-label lever (RESULT_Z1_wdlabel.md, 9182e764): counted first by the coordinating session, the authors' recount byte-identical (7eaced8b…); the reason counts (678/154/124/40/4) are in the frozen output, while their split by right/missed before, the answer_id check of the losses and the gold-in-paragraph counts are post hoc. Re-asking lever (RESULT_Z1_reask.md, 4a212ed2): counted first by the coordinating session, the authors' recount byte-identical (1c5f6c20…); the hand-read value classes are post hoc |
| Z1 levers of 11.12.2026: PDR, span chooser, Z1-F on fresh8 | §2.12, §0 item 3 | — (not yet in the artifact) | PDR (RESULT_Z1_pdr.md, fa175c9f) and span chooser (RESULT_Z1_span.md, f81ecdb5): **counted first by the coordinating session**, the authors' recount byte-identical (OUT.json 026d5f85… and 4a314dad…). Z1-F (RESULT_Z1_F.md, b831ea75): the coordinating session reran both frozen commands from the git archive of the frozen commit, byte-identical (s8.json 4715161526b3…, fz1_fresh.json d6d378333e72…); the authors recounted with an independent script over the 800 per-question lines (alias match re-applied, 0 mismatches). PDR's post-hoc split and the span chooser's observations decide nothing; the reads and scores are on the authors' machine |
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
  LoRA training (S1B, §2.11.1), and with rules in varied English and a held-out phrasing (S2, §2.11.3; with many training wordings,
  §2.11.4). The logic core trains a 5 M parser from scratch to translate passages into typed facts (§2.13).
- *Results (A).*
  - Tie-break lever 71.0 vs 67.5 % (14 vs 0).
  - Primary-first merge 75.5 % vs union 70.0 % (27 vs 5) and vs R3r alone 73.5 % (12 vs 4); R3r alone vs union does not hold
    (70.25 vs 71.0 %).
  - Regenerated gold-fact ceiling 93.75 %. Of the 44 gold facts missed in the 38 "missed" fresh4 questions, 31 are in neither read.
    Sampling covers 9 of the 42 such facts in the probe sample. Teachers (8B, 177B) cover 31–33 % on step 0's measure, 60.7–64.3 %
    on the blind-audited measure (κ 0.920, §2.12); all teacher probes stay no-go by their frozen rules. The lever test with the 8B
    teacher merged in fails: 72.5 % on fresh6, gate 80 %.
  - Symbolic retrieval: 90.5 % top-4 recall vs 35.0 % (BM25) and 43.8 % (bge-m3). Reader-guided hop 61.5 vs 56.75 % (19 vs 0), 4.5
    points below gold paragraphs. Z8-F (recounted within the project, not yet in the examiner artifact): ten paragraphs plus R3,
    802 vs 815 of 1,200 fresh questions, 1.08 points below gold paragraphs (bar 2.0): goal Z8 met.
  - Untrained, 5 vs 16 of 100 deductions solved (program vs prose). Trained, 524 vs 300 of 600 at depth 7.
  - S2 (varied English, held-out phrasing, depth 7): the registered H1 does not hold, seed 0 reversed (22 vs 106); seeds 1–2
    descriptively 174 vs 51 and 229 vs 29. On trained phrasings the program arm is 600 / 600 at depth 7 in every seed.
  - Logic core step 2: all four arms fail the feasibility gate; natural paraphrases +4.3 points on test_nat, not shown.
- *Results, recounted within the project (not yet in the examiner artifact).* Z12, depth 7, program arm trained on many solver-checked
  wordings (§2.11.4): 566 / 566 / 564 of 600 on a new phrasing family, 598 / 589 / 582 on S2's held-out family (358 / 354 / 318 without
  the added wordings), and 428 / 433 / 464 on 80 wordings by another author. With more
  varied wordings (lever 1b, one seed) first-try failures on a third author's 100 wordings are 4 instead of 114 of 1,000, but the new phrasing family falls to 397 of 600; a repair keeps the gain (22) and fixes that family (555) but falls on S2's held-out family (579 of 600, bar 586), so the line ends. Z1: a second reader asked where the derivation stops, 604
  against 589 of 800 fresh questions (15 gained, 0 lost), goal 640 (§2.12); a question-aware 0.6B fact writer 660 of 1,000 spent chain questions (bar 660, S1 571),
  reading not shown, and a direct span answerer 730 (comparison only; it does not count for Z1, and no fresh test follows; later a bridge-person check falsified next to a rival paragraph (43 of 65) and rival-paragraph training inconclusive (D3 between its bars), 10.12.2026). On 11.12.2026 two further levers were falsified on the spent gate, and clingo with a span-reader fallback answered 670 of 800 fresh questions against 639 for clingo alone (pre-registered, +31, p 6.2e-8), so Z1 is reached (§2.12).
- *Answer.* Yes for the tested reading and transliteration tasks: the model learned to read paragraphs into facts, and after
  training to transliterate rules that the text spells out into clingo. With rules only in varied English, formalisation under a
  held-out phrasing fails in every seed on one wording of argument order (the inverse link; the repair-trained program arm copies
  204 of 207 clauses without the swap in each seed; A, exploratory) and is seed-dependent on the rest (§2.11.3). Training on many
  wordings closes most of that gap for two held-out families, not for wordings by another author; adding varied wordings to some rule forms only
  can break another form, and a registered repair that added them to all forms partly reopened the inverse-link gap (one seed each; §2.11.4, recounted within
  the project): we found no version without harm. It fails at recall
  (facts missing from every read) and, untrained, at writing the formal language at all; a 5 M parser from scratch did not reach
  the translation gate (§2.13).

**RQ2 — Induction.**
- *Methods.* binder-G and binder-G2 against a genetic program search (gp2), on blind task sets by independent authors (G8d-1,
  g8e). The registered test is a one-sided paired Wilcoxon on evaluations, censored at 15,100 (§2.3). The g8f portfolio is
  exploratory.
- *Results (A).* binder-G fewer on 22 tasks, more on 12 (p 0.074). binder-G2 fewer on 14, more on 18 (p 0.589). The portfolio holds
  under one reading of the censoring rule and not under the other. The goal Z2 is missed under both. Z2-HY on g8h (§2.10,
  recounted within the project) misses it too: TH 26 of 40, TR 27 of 40, and 29 for the best arm per task.
  A learned rule library lowers the count on g8h (18 to 15 of 40) and, in three variants, on a fresh set (23 to 16, 14 and 20); one
  added clause shape misses its own bar (§2.15, recounted within the project). Goal Z2 ended unmet on 08.12.2026. *Added 12.12.2026:*
  the user corrected that end on 10.12.2026; sound prunes (W2N) pass their development gates on spent sets. On blind sets, their
  efficiency claim fails narrowly over all tasks (blind_z2b) and is not falsified, narrowly, on a hard stratum fixed in advance
  (blind_z2h) (§2.16). *Added 31.12.2026:* Z2's old goal is not met: P beats gp2 U on 21 of 40 tasks of blind_z2b and 23 of 60 of
  blind_z2h. The user then changed the goal to coverage (at least 35 of 40 fresh blind tasks solved); Z2 is open (§2.16).
  *Added 02.01.2027:* Z2 is no longer open. It is met under the changed goal, exactly at the bar: L3 solves 35 of 40 tasks of the fresh
  set blind_z2f. P solves the same 35, and gp2 U 34 on this set, which is easier for it than blind_z2b (§2.16).
- *Answer.* On the verified evidence the binder is not shown to beat gp2.
  Whether a learned proposer finds rules more reliably than the binder is **not answered by the A evidence**. The project's own later
  tests of one 4.8 M from-scratch model do not favour it: used as a search prior it was neutral or harmful in three registered tests
  (§2.10, §2.14; U for an outside reader).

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
  - Z12 (§2.11.4): the derivation arm trained on many wordings is trace-valid on 176 / 244 / 220 of 600 depth-7 items in unseen wordings
    and on 189 / 292 / 201 in trained ones. So its loss comes mainly with depth, not with the wording.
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

### 2.6 Retrieval (sym-rag RAG-0 exploratory; RAG-1 pre-registered; sym-rag repository: RAG-0 and RAG-1 at commit e0300c7, RAG-1c first committed in 5b6f5a3; Z8-F pre-registered, added 31.12.2026)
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

**Goal Z8 met: Z8-F (added 31.12.2026; pre-registered).** Sources: sym-rag RESULT_Z8F 46b3ca2; decision file results_z8f/decision.json, sha256 76efdc20…, commit c5239f6; PREREG_Z8F with amendment 1. The coordinating session recomputed EM from
predictions, answers and the alias list with 0 differences.
- *Set.* 1,200 fresh 2WikiMultiHopQA dev questions, 300 per type, in three frozen corpora of 400 (each its own open pool of about
  2,800 paragraphs). Overlap 0 with the 4,401 ids of every earlier set and with the reader training data (by id, question text and
  title).
- *Rule.* Gap = EM with gold paragraphs (the better of plain and + R3, chosen once on the pooled totals) − EM with own retrieval
  (HOP@10 + R3), pooled over the 1,200 questions. Met iff the gap is at most 2.0 points (24 questions), decided on the point
  estimate. Readers (Qwen3-0.6B R1-full + base 2-shot) and the clingo scorer are the frozen RAG-1 ones, the same in every arm.
- *Result.* Gold paragraphs 815 (67.9 %; + R3 also 815), own retrieval 802 (66.8 %): **gap 13 questions = 1.08 points, met.**
  The 95 % paired bootstrap interval is 0.42 to 1.75 points; it is reported, not decisive. Right only with gold paragraphs 15
  questions, only with own retrieval 2.
- *Descriptive.* Without R3, HOP@10 answers 769 (gap 3.83 points); HOP@4 with R3 answers 763 (gap 4.33). Gap per type, of 300
  each: bridge-comparison 0, comparison 2, compositional 4, inference 7 questions. Per corpus 5, 2 and 6 questions.
- *What the result does not show.*
  - The old and the new gap are not a like-for-like comparison. RAG-1 used four paragraphs without R3 on another question set;
    Z8-F uses ten paragraphs plus R3. The two descriptive arms show that both changes were needed: each alone misses the bar.
  - Z8 is about the gap, not the level. 66.8 % is no better in absolute terms than the earlier sets' figures (RAG-1 65.75 %,
    RAG-1c 61.5 %); the level is set by the readers and the scorer.
  - The gap grew with corpus size: on one corpus of all 1,200 questions (descriptive) own retrieval answers 795 against 815,
    a gap of 1.67 points. Nothing above 1,200 questions was tested; there is no claim about large collections.
  - R3 was designed by looking at fresh2's remaining errors and frozen before this set was drawn. The RAG-1 and fresh2 numbers
    are development numbers, not evidence for Z8.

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
  - **L1S3** (frozen 28.11.2026, scored 30.11.2026; §2.10). It ran Popper 5.0.1 with full bias (arm P) next to binder-G2 (arm B) on
    the same 80 tasks and worlds, and the prereg makes P vs B descriptive only.
    - Popper solved 13 of 400 runs and binder-G2 618 of 800. With predicate invention off (amendment 2), Popper solved 141 of 400.
    - The comparison is still not matched:
      - Popper has no body negation there, while 42 of the 80 references use it;
      - Popper's program count and binder-G2's evaluation count are not the same cost (PREREG_L1S3.md:80, :193–197).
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
- *L1S3: scored (U).* The frozen scorer ran twice with identical output, and the coordinator recounted it. Its runs are not in the
  package, so an outside reader cannot re-score them.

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
- **L1S3, a learned prior as search order for binder-G2 and Popper** (PREREG_L1S3 frozen 308e4ed7, 2026-11-28T14:51:07Z;
  amendment 1 for a Popper watchdog and a D1 control; amendment 2, 62ca04b4, for the arms P_nopi / HP_nopi as their own family).
  - Design:
    - On set C (80 blind tasks of g8e and g8f), arm HB is the 4.8 M prior (prior_s3) over binder_g3_prior, and arm B is binder-G2
      alone. HP and P are Popper 5.0.1 with and without the prior.
    - The unit is a task's median evaluations over seeds; unsolved or missing runs count as CENSOR 15,100.
    - k0 = 3 was fixed on D1 by the frozen rule (D1 medians 1,902 / 34 / 17 for k0 1 / 2 / 3), before any C run.
  - **H-1 (primary), HB < B, fails:** fewer 0, more 2, tie 78 of 80 task medians, Wilcoxon one-sided p 0.910, Holm reject false.
    - B and HB each solved 618 of 800 runs; the median of task medians is 153 in both.
    - By the registration's own rule, the 4.8 M model adds nothing as a prior over binder-G2 here (PREREG_L1S3.md:136).
  - H-2 (HP < P): all 80 tied. Popper with predicate invention solved 13–14 of 400 runs; it was outside its language on 42 of 80
    tasks (negation).
  - Amendment 2, enable_pi off (its own family, registered before its data):
    - P_nopi and HP_nopi each solved 141 of 400 runs (28 task medians).
    - H-2n is all tied.
    - Paired against predicate invention on: fewer 26, more 2, tie 52 (descriptive).
  - Descriptive:
    - The reference's input predicates lie in the prior's top k0 in 80 / 430 / 750 of 800 runs for k0 1 / 2 / 3.
    - HB has 20 final-stage-only solves.
    - The proposer loop at 32 samples solved 3 of 80.
  - By the user's decision, L1S2 is not gated again (its gate failed at 23/236, row 0d7c1513 above).
  - Score: result.json sha256 4efe6206…, result_nopi.json 067821bc… (data directory; the evidence level is U, §0.1).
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
  - **Two development runs on g8h** (post hoc, not tests; docs/DEV_Z2_2026-12-04.md, sr-binder 8bed2d15).
    - Helper predicates from the teacher's failed samples, given to binder-G2 as inputs: a post hoc count of 30 against TB's 28. Of the
      fallback pairs, 12 are solved only with the helpers and 6 only without them; those 6 ran out of memory.
    - Failure feedback on the 35B, with one repair after each fresh sample: on the 64 pairs that were completed, 15 verified programs
      against 8 from fresh samples at the same 8 calls. The run stopped at its time limit after seeds 0–5, so there are no task medians.
- **Answer for Z2:** missed in both registered teacher tests (TH 26, TR 27; 35 needed). No reordering of these components reaches 35
  (oracle 29). On 06.12.2026 the user replaced the target of 35 with "a rule library must not hurt the search". That was not met
  either, and Z2 was stopped on 08.12.2026 (§2.15). *Added 12.12.2026:* the user corrected this end on 10.12.2026 (§2.16).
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
  - **H1 is not shown; the difference has the opposite sign, but it does not mean that derivations extend in depth.** At depth 7, D solves
    36.4 and G 0.7 of 300 per seed (D more in every seed, Holm p 0.0078); at depth 5 it is 45.6 vs 2.4.
    - **D is at chance at depth 7** (A, exploratory; RESULT_CT_S1A.txt): the answer is one of eight, so guessing gives 12.5 %. D has 12.1 % at
      depth 7 and 15.2 % at depth 5. The registered score for D had neither a chance correction nor a check of the steps: a design flaw.
    - So the significant difference sets D's credit for guessing against G's near-zero credit for exact programs. By the registered learning
      guard (below), H1 and H2 may not be read as "cannot extend in depth" either.
    - What remains: G solves 78.8 % at its trained depths 1–3 and almost nothing beyond them.
    - *Correction 08.12.2026:* this paragraph was headed "The opposite of H1" and lacked the chance level, which the result file had named
      on 26.11.2026.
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
  pretrained one wrote programs beyond its trained depth". (Corrected 08.12.2026 from "wrote the notation": part A's G solves 78.8 % at depths
  1–3, so it did learn to write programs there.) On sym items, solved of 300 per seed (guessing gives D 37.5):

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
- When this was written, more varied training wordings, a vote over samples and a larger model were untested (Appendix P.4). The first
  two have been tested since (§2.11.4); a larger model has not.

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

#### 2.11.4 Many solver-checked wordings: goal Z12 (levers 1, 1b and 2; pre-registered; state 09.12.2026)
*Pre-registrations: PREREG_CT_Z12_L2.md (sha 3ae5e403…, frozen in 5fbc3a5c); PREREG_CT_Z12_L1.md (sha 667477dd…, 221fcf40), Amendment 1
(the teacher; dab40af5) and Amendments 2 and 2a (80 new wordings; e18bb86e, 41f04c88); Z12_L1B_BALANCE_CHECK.md (22462da4). Results:
RESULT_Z12_L2.md (c7677f87), RESULT_Z12_L1_GATE.md (bf169b7b), RESULT_Z12_L1.md (df199561, corrected in 7073af86), RESULT_Z12_L1_A2.md
(32267ce9), RESULT_Z12_L1B_BALANCE.md (6f12ba25), RESULT_Z12_L1B_STAGE1.md (bd8769d3), RESULT_Z12_L1B_PROBE.md, with the analyses in results_z12/. Lever 1's rules were frozen; its analysis script
was not, and was written after the recount was known. All paths are in research/clingo_think on branch clingo-think. Level: recounted
within the project (§0.1), not yet in the examiner artifact.*

**The goal.** Z12 asks for C1 ≥ 0.80 on fresh items that include phrasings unseen in training, C1 above the derivation arm at equal
training, and ≥ 0.70 at depth 5–7. C1 is the program arm's first try plus at most two repairs with the item's own solver report. The
items are S2's (§2.11.3).

**Lever 2, a vote instead of repairs: not held.** With S2's adapters, the three calls were spent on sampled programs and a vote. On
testD7 the vote alone is right on 42 items against 8 for repair in seed 0 (Holm p 2.3e-6), but on 18 against 45 and 18 against 28 in seeds
1 and 2. Neither direction meets the registered rule. At most 7 of about 380 sampled programs per seed swap the inverse clause.

**Lever 1, many wordings: the criterion is met.** A teacher (Qwen4-35B-A3B) wrote new wordings of every rule form, the target and the
question. Each was formalised in a fresh call of the same teacher and kept only if clingo found that program equivalent to the gold
clauses on 20 random fact sets. Wordings with a word only the held-out families use, or with one of their word pairs, were dropped. The 10,000 S2 training items were
then reworded from the 20 to 49 wordings per slot; nothing else changed. The program arm is **GR-P**, the derivation arm **D-P**. Family 4,
one new sentence per slot, was frozen before any wording was written.

| of 600 (seeds 0 / 1 / 2) | GR-P first try | GR-P C1 | D-P trace-valid |
|---|---|---|---|
| testD7F4: depth 7, family 4 (unseen) | 560 / 545 / 563 | **566 / 566 / 564** | 176 / 244 / 220 |
| testD5F4: depth 5, family 4 (unseen) | 561 / 557 / 562 | **566 / 561 / 571** | 263 / 296 / 294 |
| testD7: depth 7, family 3 (S2's held-out) | 594 / 586 / 566 | 598 / 589 / 582 | 225 / 285 / 232 |
| testT7: depth 7, trained wordings | 599 / 597 / 599 | 599 / 598 / 600 | 189 / 292 / 201 |

- **L1-H1** (testD7F4, GR-P C1 > D-P): **held.** 397 items only GR-P against 7 only D-P in seed 0 (exact McNemar p 1.6e-107); 330:8 and
  349:5 in seeds 1 and 2.
- **L1-H2** (testD7, GR-P C1 > S2's GR C1, same seed): **held.** 598 against 358 (240:0, p 1.1e-72); 589 against 354 and 582 against 318.
- **The Z12 criterion: met.** C1 on both family-4 files is 1,132 of 1,200 = 0.943 in seed 0 (Wilson 0.929–0.955), 0.939 and 0.946 in seeds
  1 and 2. No item used more than three calls.
- The inverse clause that S2 copied unswapped in 204 of 207 cases is now right in 201, 195 and 177 of 207.

**What lever 1 does not show.**
- *That the solver's feedback helps.* On the family-4 files repair fixes 22 / 31 / 21 programs and breaks 11 / 6 / 11 of 1,200. With another
  item's report C1 on testD7F4 is 559 / 566 / 562, against 566 / 566 / 564 with the item's own.
- *That the derivation arm fails at the wording.* It is about as weak at depth 7 on trained wordings. L1-H1 compares a program plus solver
  with unaided derivation; the test of the wordings themselves is L1-H2.

**Amendment 2, 80 wordings by another author: the wider claim is not met.** A fresh language-model author who had seen no training
sentence wrote ten wordings per slot, put on testD7F4's fact sets. "Generalises to independently written wordings" required, among others, at
most 0.10 below testD7F4. GR-P's C1 is 428 / 433 / 464 of 600, a drop of 0.230 / 0.222 / 0.167. **The claim stays "two held-out wording families".**
Z12 is unaffected: Amendment 2 was never part of its criterion.
- GR-P stays ahead of D-P (100 / 170 / 96 of 600).
- Post hoc: 1,020 of 12,558 rule sentences are misread. Seven of the 80 wordings, misread in all three seeds, cause 663 of them. Similarity in
  words to the training sentences does not predict which wordings fail (Spearman −0.08, p 0.48).

**Is the training's imbalance the cause? Not supported.** 96 % of GR-P's union sentences in training share one frame, and union was the
sentence it misread most on family 4. S2's GR had three frames in equal shares, so if imbalance were the cause it should misread far fewer (registered: at most half as
many). It misreads more: 199 / 219 / 193 of 228, against 32 / 42 / 40. The two models differ in the whole pool, so this does not show what
causes GR-P's lead.

**Lever 1b, stage 1: more varied wordings help where they were added, and break one union sentence** (PREREG_CT_Z12_L1B.md, 9d872271;
Amendment 1, d5a68f51; RESULT_Z12_L1B_STAGE1.md; one seed, recounted by the coordinating session). The teacher wrote 222 further wordings in 12 prescribed
sentence frames, for five slots: plain, join, inverse, negation and target. **GR-P+** sees one of them in half of the places; its control **GR-Pr** redraws the old
wordings. The test is by a model of another family (Gemma 4 26B-A4B): 100 wordings of the same five slots, 1,000 items at depth 7.

| seed 0 | GR-P+ | GR-Pr | GR-P |
|---|---|---|---|
| first-try failures on the new test, of 1,000 | **4** | 114 | 104 |
| testD7F4, C1 of 600 (guard: at least 554) | **397, broken** | 584 | 566 |
| testD7, C1 of 600 (guard: at least 586) | 599 | 595 | 598 |
| testT7, first try of 600 (guard: at least 570) | 599 | 598 | 599 |

- **The registered rule passes:** 96.5 % fewer failures than the control (required: a third), sign-flip over wordings p 0.00001. Retraining alone is
  far smaller (114 against 104, p 0.60). Without the inverse slot it is 3 against 89; 17 of the 20 inverse wordings share one pattern.
- **The registered guard on testD7F4 is broken: harm.** Post hoc, all 202 first-try failures there are in the 205 items that need family 4's union sentence, "{R} leads
  wherever {A} leads and wherever {B} leads." GR-P+ writes it as a chain in 490 of 498 uses and is right in 5 (GR-Pr 449). On Amendment 2's ten union
  wordings it is right in 482 of 498, so union as such is not lost.
- **The cause is a phrase** (probe on the two adapters, registered, recounted; PREREG_CT_Z12_L1B_PROBE.md, f3470f9f; RESULT_Z12_L1B_PROBE.md). "Wherever … leads"
  occurs in 199 of GR-P+'s training sentences, always as a join, and in none of the control's; union got no new wordings. With that phrase replaced, in eight
  variants of the sentence, GR-P+ writes a chain in 8 of 320 uses instead of 114 (control 0 and 10; effect 0.30, exact sign-flip over the variants p 0.016). For a rival
  explanation, the missing noun "link", no effect is shown (p 0.63; only a mild form was tested). Unregistered: the cue is the word "wherever". In image classification, augmentation that makes one
  class resemble another hurts that other class in a similar way (Kirichenko et al. 2023).
- **On two forms without new wordings, no further harm is shown** (added 09.12.2026; recounted, descriptive). Gemma also wrote 80 wordings of the filter and union rules, half of
  them without easy words such as "or" and "link". First-try failures of 400: 25 (GR-P+) against 36 (GR-Pr) on the plainer half, and 5 against 79 on the other, where six of the 40 wordings carry 55 of the 79. So the gain
  reaches beyond the forms that got new wordings, and the broken sentence stays the only harm found. The checkers rejected none of these sentences, and some are loose.
- **What it does not show.** One seed: the gain and the harm are facts about two adapters. A few dozen test sentences may contain none of the kind that broke. Amendment 2's wider
  claim stays not met.

**Lever 1b, the repair (second and last try): the gain is kept, a guard fails, and the lever ends** (PREREG_CT_Z12_L1BR.md, d8d79caa, with Amendments 1–3;
RESULT_Z12_L1B_REPAIR.md; one seed, recounted by the coordinating session before the authors read it). Arm **GR-P2**: each sentence of the control has a
probability of 1/2 of being replaced by a new one, in all seven slots. Qwen4 wrote the new sentences, 369 of them. A trigram filter kept the test's phrases out, and a
connector rule kept out words that appear in one form only. The pre-registered rule needed four things at once: stage 1's gain, no slot more than
10 points worse than the control, at most 2 of 140 wordings broken, and the guards.

| seed 0, of 600 unless stated | GR-P2 | GR-Pr | GR-P | bar |
|---|---|---|---|---|
| first-try failures on stage 1's new test, of 1,000 | **22** | 114 | 104 | ≥ 1/3 fewer than GR-Pr, p < 0.05 |
| broken slots / broken wordings | 0 / 0 of 140 | – | – | 0 / ≤ 2 |
| testT7, first try | 600 | 598 | 599 | ≥ 570 |
| testD7F4, C1 | 555 | 584 | 566 | ≥ 554 |
| **testD7, C1** | **579, broken** | 595 | 598 | ≥ 586 |

- **The rule fails on one guard.** The gain holds (0.807 of the control's failures removed, p 0.00003). testD7F4's union failure is gone (555 against GR-P+'s 397).
  But testD7 falls 7 items below its bar. The registered consequence: lever 1b ends, with no third pool and no changed limit. Our sentence, fixed in advance: **varied wordings help where they are added; we
  found no version without harm.**
- *Reported only:* on the 400 stress items with independently written filter and union sentences, GR-P2 fails 3 (control 79, GR-P+ 5).
- *Post hoc, not registered:* GR-P2 loses 19 testD7 items that GR-P solves and gains none. All 19 need an inverse link, which testD7 states only by the
  held-out "Turning an A arrow around gives an R arrow." In the 17 lost items whose first try is wrong, the error is the dropped swap.
  Of the 207 needed inverse clauses, GR-P2 copies 29 without the swap, against 9 (GR-Pr), 6 (GR-P) and 0 (GR-P+).
  - So this is the same weak spot as in S2 (204 of 207 in every seed, §2.11.3). Lever 1 had nearly closed it; the repair reopens it partly.
  - On the inverse slot of the wording tests GR-P2 is not worse (21 against 25 of 200). *Hypothese, untested:* several of the new inverse sentences state the swap by
    renaming positions ("… connects the second item to the first, … connects the first item to the second"). Read word by word, these look like a plain copy.
- **What it does not show.** One seed. The 19-to-0 split and the 0.02 margin say nothing about another seed. That the harm comes from the pool's sentences is a
  hypothesis. That any version without harm exists stays unshown.

**Limits.**
- One sentence per slot in family 4: the p-values speak about items, not about wordings. Family 4's author knew S2's failures.
- The teacher wrote and formalised the wordings, so a shared misreading can pass. 14 of the 21 added target wordings were verified by a bounded,
  unrolled program.
- "Equal training" means the same items and recipe for one epoch. GR-P also has 2,000 repair rows: 750 steps against 625.
- Amendment 2's author and checker are Claude models, like the authors of every phrasing family: other wordings, not another kind of author.
- One model size, one GPU, synthetic items of one generator.

#### 2.11.5 Verifier-filtered expert iteration on the from-scratch model: INVALID by its audit rule (stage A; pre-registered; added 10.12.2026); stage B on Qwen3-0.6B: SFT on gold wins (added 25.12.2026)

*PREREG_CT_EI_A.md (9bee361f…) frozen in a41e7018 after the user's yes and before any training step; result RESULT_CT_EI_A.md,
875b0b24, branch clingo-think. The coordinating session counted first with the frozen scorer (ei_a_score.py 4210e8ad…); the
authors' recount is byte-identical (82ba04ad…). Run on one RTX 3060, 2026-12-10 09:38–19:23Z.*

- **Design:**
  - The ten CT S1A G checkpoints, each pinned by sha256 and reproduced exactly before use, are the start models.
  - Training questions and the sealed blind set (1,000 each) come from band A13, depths 1–3, which a pre-check selected.
  - Arm b: two rounds of expert iteration. Each round samples 8 programs at T = 1 per question; a hardened clingo verifier keeps
    at most 2 accepted programs per question; then the model trains from the start checkpoint on the original rows plus the
    kept programs.
  - Arm c′: b plus code-made equivalent variants of the gold program for questions without a hit.
  - Arm a: SFT on the original rows plus the gold program of every training question, token-matched to b's two rounds.
  - One primary metric: the greedy program accepted by the verifier.
- **Verdict: INVALID.**
  - The frozen audit (200 denser fact sets) refuses 471 of the 23,070 kept self-generated programs, against a limit of 115.
  - **H1 does not hold and would not pass anyway.** b − a is −9.85 points pooled (92 against 1,077 discordant items), and b is
    ahead in 1 of 10 seeds. H1c is untested.

| greedy accuracy on blind A13 | s0 | s1 | s9 | seven other seeds |
|---|---|---|---|---|
| start | 0.389 | 0.091 | 0.129 | 0.950–1.000 |
| a, SFT on gold | 1.000 | 0.112 | 0.977 | 0.999–1.000 |
| b, expert iteration | 0.869 | 0.111 | 0.125 | 0.998–1.000 |

- **Diagnosis** (post hoc, decides nothing):
  - **The oracle is weak.** On the training questions, 86.2 % of the verifier's 20 sparse random fact sets give the gold program
    an empty answer set (3,448 of 4,000), so a program that also answers nothing agrees trivially. Against 35.2 % of the audit's
    dense sets.
    - 349 of the 471 refused programs put a rule of the gold program under the wrong relation name, mostly a distractor's.
    - This is the code-test analogue of EvalPlus: about 10 tests per task let flawed programs pass, and 80× more tests lower
      pass@k by up to 19.3–28.9 % relative (Liu et al. 2023, arXiv 2305.01210, abstract and §3).
  - **The ceiling was real.** The pre-check measured one weak and one strong seed (greedy 0.10 and 0.93); their median
    qualified the band. Seven of the ten seeds start at 0.95–1.00.
  - **b does not collapse; a jumps.** The token match to b's two reset rounds gave a's final weights about 2,000 steps, against
    1,000 for b's final model. On s9, a reaches the strong seeds' loss (0.0026) and accuracy, and b2 does not (0.0174).
  - Whether the step count or the gold data decides this is untested. No primary source we read prescribes matching the final
    model's steps: STaR (arXiv 2203.14465, Table 2), ReST (arXiv 2308.08998) and ReST-EM (arXiv 2312.06585) match training data
    or samples, and Havrilla et al. match rollouts (arXiv 2403.04642).
- **For the division of labour:** a filter for self-written programs needs an oracle whose tests are informative. On this task
  family, sparse random worlds are not.
  - The next step, by the prereg, is a verifier amendment, for example an informativeness floor (only fact sets with a non-empty
    gold answer count) before any rerun.
  - Stage B (Qwen3-0.6B) waits for that and for the user.
- Limits:
  - One band, in distribution, with depths ≥ 4 untested.
  - The two P3 seeds hid the ceiling.
  - The invalid run cannot support any claim about expert iteration under a strong oracle.

**The valid rerun: EI-A1 (PREREG_CT_EI_A_AMEND1.md and _AMEND2.md, frozen at 0fd39c16; added 13.12.2026).** *Result
RESULT_CT_EI_A1.md, 8d1c3c6c, branch clingo-think. The coordinating session counted first with the frozen ei_a1_score.py
(571c89af…); the authors' recount is byte-identical (33b10a41…). Run on one RTX 3060 from 2026-12-11 15:49Z; it was
interrupted by an operating-system restart in the last seed and resumed on 2026-12-13 with the runner unchanged.*
- **What the amendments changed:**
  - **The verifier** (the next step named above): a program must agree with gold on the item and on informative fact sets,
    those where gold answers something. A mutation test with a registered ceiling was a precondition of the run (Amendment 1
    §1.1–1.2).
  - **Pre-check E:** a start model runs only if its greedy accuracy on 200 eligibility questions is at most 0.90.
  - **Ten more start models** were trained by the same recipe.
  - **A new sealed blind set** with 1,000 questions.
  - **Arm a** is matched to b's final steps, and a reported-only arm **a2** gets as many total steps as b's two rounds.
- **Seeds:** E admitted 8 of 20 (s0, s1, s9, s10, s11, s13, s17, s19). The frozen values for S = 8 are X = 1.6 points and at
  least 5 seeds ahead.
- **Verdict: valid.** The audit refuses 0 of the 17,050 kept programs.
  - **H1 holds**, at the margin. b − a is +2.263 points pooled (595 against 414 of 8,000; p 1e-8), and b is ahead in 5 of 8
    seeds. Three of those five lead by 1, 4 and 10 items, and two seeds favour a significantly.
  - **H1c does not hold.** c′ − b is +1.975 points, but c′ is ahead in only 4 of 8 seeds.
  - **Reported only.** a2 − a is +24.488 points, and b falls 22.225 points short of a2. By the reading registered before the
    data, steps matter here, not the source of the programs: expert iteration beats SFT at equal final steps, not at equal
    total steps.
  - **The pre-registered hand check is empty.** It covers items solved at a depth where the start model solved none, and every
    eligible start model solves some items at every depth.
- **For the division of labour:** with an informative oracle, self-written programs filtered by clingo are worth slightly more
  than the gold programs at the same final step count. More training on gold is worth far more.
- **Limits** (RESULT_CT_EI_A1.md):
  - Verifier and audit draw their fact sets from the same family of random worlds, so a program that is wrong only outside that
    family is invisible to both.
  - Only depths 1–3, in distribution.
  - One blind set.
  - The start models do not reproduce bit-exactly from their recipe, even on the same card, so they are identified by sha256.

**Stage B on Qwen3-0.6B (PREREG_CT_EI_B.md, frozen at 2a01c081; added 25.12.2026).** *Result RESULT_CT_EI_B.md, 98605b42, branch
clingo-think. The authors scored first with the frozen ei_b_score.py (output c5f9e962…). The coordinating session's independent
recount is identical on every decision field. Run on one RTX 3070, 2026-12-14T12:35Z → 2026-12-17T04:03Z, three seeds in sequence.*
- **Design:**
  - **Start:** three CT-S2 start adapters (§2.11.3).
  - **Training questions:** 985 per seed after removing uninformative ones, family 4 at depths 5 and 7.
  - **Arm b:** two rounds of expert iteration, each reset to the start adapter. Each round samples 8 programs at T = 1, and the
    stage-B verifier (n = 200 informative fact sets) keeps the accepted ones.
  - **Arm a_tot, the primary control:** SFT on the gold programs of the same questions, matched to b's **total** trained tokens.
    This is the comparison that EI-A1's reported-only arm a2 had shown to matter.
  - **Arm a_fin, reported only:** matched to b's final round.
  - **Arm c′:** b plus code variants.
  - **Test and blind set:** fixed-sequence testing, H1 (b against a_tot) at α = 0.025. 981 scored blind items per seed, after 1
    item excluded as seen before the freeze and 18 uninformative.
- **Verdict: R2,** fixed before the data as "SFT on gold at equal total trained tokens beats EI".
  - b − a_tot is **−7.373 points** pooled (1 against 218 of 2,943; p 5.2e-64), and b is ahead in **0 of 3** seeds.
  - b's confident-wrong rate is +7.204 points above a_tot's.
  - H1c is not tested.
  - The run is valid: the audit refuses 0 of 10,105 kept programs, and there are 0 time-outs.
- **Accuracies:**
  - a_tot is **0.999–1.000** on every seed, and so is a_fin;
  - b is 0.984, 0.867 and 0.928;
  - start is 0.396–0.460.
  - So both controls are at the ceiling. a_tot against a_fin is 1 against 1, and "steps matter" cannot be read here.
  - b against a_fin gives the same pooled counts as b against a_tot, by a different split, as checked by arithmetic.
- **Hand check, complete; 0 false positives:**
  - A code search on 2,000 dense fact sets per program finds no counter-example among the 90 listed programs.
  - 60 of 60 kept training programs have gold's answer cone.
  - The 30 blind entries were read by hand on 25.12.2026, with the user's own yes to that access. 30 of 30 agree. A code
    cross-check and the coordinating session's independent recount give the same counts.
  - The blind set is therefore spent for this strand.
- **What the verifier does not see:** 37 of 60 (61.7 %) accepted training programs derive something different from gold for a
  predicate **outside** the answer cone. Mostly a union is written as a conjunction, or a direction is flipped. The same kinds
  appear in 13 of the 30 blind entries read.
  - The verifier, the audit and the metric judge answer/1 only, so these errors are invisible to them by design.
  - *Hypothese,* not tested: b learns these wrong translations from its own kept programs. A test would need a new sealed blind
    set and the user's yes.
- **For the division of labour:** at equal total training cost, a model trained on the code's gold programs saturates, and the
  same model trained on its own clingo-filtered programs stays 7.4 points below. Here, the code's programs are worth more than
  the model's own. This continues EI-A1's finding that steps on gold data dominate.
- **Limits** (RESULT_CT_EI_B.md):
  - Both controls are at the ceiling, so only the size of b's deficit is measured. Whether EI could beat gold SFT on harder data
    is untested.
  - One task family, in distribution, and one base model.
  - The instrument judges answer/1 only.
  - pass@8 and entropy are reported only and not recounted.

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

**The lever test on fresh6 (pre-registered; state 08.12.2026).** *PREREG_Z1_levers.md frozen in b1ffcf8d before any fresh6 data; result
RESULT_Z1_levers.md, branch z1-levers.*
- The levers are code only, developed on the spent fresh5: title-alias binding, conflict-checked name joins, comparison at the bridge's
  end only, and a lexicon lookup without the leading article. Two further levers (conflict resolution, merge losses) did not help there
  and were left out.
- **Correction to the diagnosis above:** tracing the 15 "name binding" questions found 3 true binding failures, so that hypothesis is
  not supported.
- Gate: levered 8B-P0 T-FIRST ≥ 80.0 % on a new set of 400, and lever harm ≤ 3 per 100.

| reads, fresh6, right of 400 | no levers | levers |
|---|---|---|
| 0.6B readers (PREF) | 283 (70.75 %) | 289 (72.25 %) |
| 8B teacher first (T-FIRST) | 286 (71.50 %) | **290 (72.50 %)** |

- **Outcome: FAIL.** The EM gate is missed by 30 questions; lever harm is 1.40 per 100, within its gate.
- Post hoc: with the levers, the teacher gains 29 of PREF's 111 wrong questions and loses 28 of its 289 right ones. A perfect choice
  between the two per question would reach 318 (79.5 %), still below the gate for the answers as written.
- The development estimate of 81.28 % was too high. Step 1's estimator scaled one lost question in a sample of 100 to all PREF-right
  questions; on fresh6 the unlevered loss is 27 of 283.
- The levers on the 0.6B readers alone give +7 −1. This comparison was not registered as a test.
- **Decision of the owner (08.12.2026):** the 8B teacher route ends; the levers stay for the 0.6B reader. Not tested: a merge per fact, or
  a student trained on selected teacher facts.

**A second reader, asked where the derivation stops (fresh7, pre-registered; added 08.12.2026).** *PREREG_Z1_planb.md frozen in 2521ac30
before training; PREREG_Z1_fresh7.md frozen in 1b2f33a8 before any fresh7 question was drawn; result RESULT_Z1_fresh7.md, 6514746e, one inference corrected in d4b1f039, branch z1-levers.*
- **The line.** The pipeline is the 0.6B readers (PREF) with the code levers. Where its derivation stops at a missing fact, the program names
  that fact, and a second small model is asked for it in the paragraph about that entity: deberta-v3-base-squad2, 184 M parameters,
  extractive, able to answer "not stated".
- **Training.** 22,974 rows built from 2Wiki TRAIN, with no paragraph that also occurs in DEV or TEST; one run, one seed.
- **Choice of the line.** A gate on 1,200 spent questions chose the registered line: the trained reader, asked only where the derivation stops
  (920 right there; the untrained one 914).
- **Goal.** 80 %, 640 of 800. Computed on the spent questions before training: with perfect answers to its questions this line would have 79.5 %
  there. So the goal was hardly within its reach.

| line, fresh7, right of 800 | right | wrong | no answer | gained / lost |
|---|---|---|---|---|
| pipeline as before | 589 (73.6 %) | 106 | 105 | – |
| **+ trained second reader where the derivation stops (registered)** | **604 (75.5 %)** | 107 | 89 | 15 / 0 |
| + the same reader, untrained | 607 (75.9 %) | 109 | 84 | 18 / 0 |
| + trained, asked at every hop | 617 (77.1 %) | 102 | 81 | 29 / 1 |

- **Outcome: better than the pipeline, goal missed.** Exact one-sided McNemar p = 3.1e-5; 15 of its 16 new answers are right. The 95 % interval
  is 72.4 to 78.4 %.
- **The reader's training did not help in the registered line:** 604 against 607 untrained. The six-question lead at the gate did not carry over.
- Asked at every hop, the trained reader may also replace values the pipeline already has. This line scores higher, but it had missed a safety
  bar before the test (it invented 7 of 42 unstated facts, 4 allowed), so it could not be the registered one. No untrained reader was asked at
  every hop on fresh7, so the lead is not evidence for the training.
- A further rule was registered as reported only: where a derivation still stops, it takes the other given paragraph's entity as the missing link,
  which relies on getting only the matching paragraphs. It brings the four lines (in the table's order) to 622, 630, 633 and 639 right. None reaches 640.
- **The gap lies in the chain questions:** of 200 each, the registered line has 194 comparison, 189 bridge-comparison, 114 inference and 107
  compositional questions right.
- Limits: one draw, one training seed, only the matching paragraphs given. fresh7 is spent.

**Where the registered line still fails (exploratory, spent fresh7; added 08.12.2026).** *PLAN_Z1_miss.md with the classes and their order frozen in
d4b1f039 before anyone read a fresh7 question; result RESULT_Z1_miss.md, 517992e8, branch z1-levers.* One language-model labeller judged each gold fact
against the paragraphs; 40 correctly answered chain questions were mixed in as controls. Each missed question gets the first class that applies:

| class of the 196 missed questions | questions |
|---|---|
| a gold fact is not stated in the paragraphs | 41 |
| the answer is the right one in another form (46) or at another level (9), or the text gives another value than gold (9) | 64 |
| every gold fact is among the program's facts, but the answer is not right | 24 |
| otherwise: a gold fact was misread or left out | 67 |

- **The paragraphs do not appear to block the goal.** A second labeller, who saw only question and paragraphs, answered 96 of the 196 right by the official
  aliases; 36 more are needed. It also missed 5 of the 40 controls, so 96 is not a net gain.
- Four code rules for replacing values already read, chosen post hoc, bring the line to 621 of these 800 (77.6 %) and to 934 of 1,200 older spent questions (77.8 %).
- Limits: one model family gave all labels, and the second labeller may know Wikipedia. The rules were suggested by these 800 questions, which flatters the 77.6 %.

**Can the reader learn from its own corrected readings? Stopped before training (added 09.12.2026).** *PLAN_Z1_precheck.md frozen in 18bf5b2e before any
read; result RESULT_Z1_precheck.md, 18120082, branch z1-levers.* The deployed 0.6B reader read 2,000 unseen training paragraphs, and code corrected its lists
where a known training fact disagreed. Training required at least 100 lists to correct and at most 10 wrong corrections among 100 judged blindly.
- **The second condition fails:** 103 lists need a correction, but 17 of the 100 judged corrections are wrong.
- Of 2,405 checked values the reader has 2,297 right (95.5 %). Where fact and reader disagree, the fact's value often stands in the text in another role ("Archbishop of
  Dublin" taken as a place of death), so the corrections collect the facts' errors.
- Only 34 of the 103 lists hold another value, the kind behind 59 of the 67 read errors above. In the others the fact is missing, which the second reader is already asked for.
- Limits: one sample, balanced by question type; one model family judged. It says nothing about better corrections. The coordinating session
  recounted both counts.

**A reader that knows the question: the gate passes at the bar, reading is not shown, and a direct answerer does better (added 09.12.2026).**
*PREREG_Z1_qread.md frozen in d572d48f before any training step; result RESULT_Z1_qread.md, 9b6f3696, branch z1-levers. The coordinating session recounted every number
before the authors read it.*
- **Design:**
  - Qwen3-0.6B gets the question with the gold paragraphs and writes the two facts of the chain. Today's clingo program derives the answer from them.
  - Where it gives none, the answer of today's best line (S1) is used.
  - One training run, one seed; no setting was chosen on any question.
  - The gate is 660 right of the 1,000 spent compositional and inference questions of fresh4 to fresh7.
  - Three controls test whether the model reads:
    - (a) the bridge person gets another first name in paragraph 1;
    - (b) no paragraphs;
    - (c) no first paragraph.
- **The gate passes with zero margin:** 660 of 1,000, against S1's 571 (140 gained, 51 lost). Without the S1 fallback it is 631.
- **Control (a) fails, so the registered outcome is "PASS, reading not shown".** Of the 32 questions right unaltered, 21 still give the old answer (bar 10).
  - Post hoc, recounted: in 13 the model writes the second fact with the new name as subject, though paragraph 2 is about the other person. In 8 it takes the old name from the bridge person's own paragraph.
  - It reads the first fact and does not check that the second paragraph is about the same person. Why is a hypothesis.
  - (b) and (c) hold, (c) by one question.
- **The direct answerer, reported only:** a span reader without facts (deberta-v3-base-squad2, 184 M, trained on the same rows; S1 where it gives none) answers
  **730**, 70 more than N. Both are right on 613; only the span reader on 117; only N on 47.
  - On control (c) it still gives the old answer in 48 of 59, so it shows reading even less than N (22 of 47).
- **For the division of labour:** on these spent questions a model that answers directly beats "a model writes facts, the program derives" by 70.
  Neither line shows clean reading.
- **The owner's decisions (09.12.2026, 08:57:57Z; RESULT_Z1_qread.md §6, be25aec4):**
  - **No fresh test of 800.** The reserved set stays unread, and no question-blind twin runs. So this reader has no measurement on unseen questions.
  - **A span reader without facts does not count for Z1:** it bypasses the aim that clingo can check every answer. It stays a comparison.
- **Z1 was not reached as of 09.12.2026.** Its best confirmed result then stayed S1, 604 of 800 = 75.5 % on fresh7 (above). *Reached on 11.12.2026 by Z1-F (below).*
- Limits: one seed; only gold paragraphs; the gate questions are spent, and their misses led to this idea.

**A code check of the bridge person: it holds on its own controls and fails next to a rival paragraph (added 10.12.2026).** *PREREG_Z1_bridge.md frozen in
61ae3702 before any read of its material; result RESULT_Z1_bridge.md, c98cbb65, branch z1-levers. The coordinating session counted first; the recount is byte-identical.*
- **The check (OWN+A, code only).** A fact the reader writes counts only if two things hold:
  - its subject binds to exactly one paragraph title, directly or through a Wikidata alias table (stage 0, 0bab466b);
  - its object stands in that paragraph.
- **Material:** 400 new chain questions of the spent sets fresh2 and fresh3, read by the question-aware reader above. The controls are built by code before any read:
  - (a2) the bridge person gets another first name;
  - (c2) the first paragraph is dropped;
  - (d2) a rival hop-2 paragraph is added.
- **Results:**
  - The check costs 4.8 % of the reader's right answers (271 → 258; bar ≤ 5 %).
  - It brings the kept old answers to 0 of 29 (a2) and 1 of 56 (c2).
  - **Next to a rival paragraph only 43 of 65 = 66.2 % stay right, below the falsifier of 75 %. Outcome: FALSIFIED.**
- **Without the check**, control (a)'s failure replicates on new material: a2 15 of 29 keep the old answer, c2 29 of 59.
- **Post hoc, marked as such:**
  - None of the 22 d2 abstentions would have been right without the check (12 wrong, 10 no answer).
  - In 12 of them the reader took the fact from the rival paragraph, which the check then dropped.
  - The rival breaks the 0.6B reader itself. Guo et al. (2025, arXiv 2502.13913, §2.2 and Table 1, full text) measured something close to this:
    - Pretrained 7B base models, evaluated in context, guess at random among end entities once a distracting chain is present. For Llama2-7B, the probability of the right first token is 0.41 with one distractor and 0.82 without.
    - LoRA on 1,000 prompts with one distractor raises it to 1.00.
    - That our reader, trained only on single chains, fails for the same reason is our hypothesis.
  - *Correction 10.12.2026:* an earlier version of this paragraph said Guo et al. "report [this] for models trained on one chain per example". The paper makes no claim about such models. Its values are first-token probabilities of pretrained models, not accuracies of trained readers.
  - The bar mixed reader and check. A falsifier for a check alone must compare with and without the check on the same reads; on that comparison the check removes all 14 wrong d2 answers.
- Limits: one reader and one seed; gold paragraphs plus one rival; the Wikidata table is today's state.

**Training the reader with a rival paragraph: robust next to a rival, one control between its bars (added 10.12.2026).** *PREREG_Z1_distract.md frozen in 452a20b7
before any training step; result RESULT_Z1_distract.md, 293561d9, branch z1-levers. The reads went unread to the coordinating session, which counted first; the recount is
byte-identical (8c1942ff…).*
- **Design:**
  - A1 is retrained from the base with A0's settings on A0's 17,225 rows, unchanged, except that 25 % of the read rows (3,641) carry a rival hop-2 paragraph from another 2Wiki train question with the same relation.
  - Both arms read the 1,000 spent gate questions and new controls built from them before any read: a3 (another first name), c3 (paragraph 1 dropped), d3 (rival hop 2) and e3 (rival hop 1, a kind not trained).
  - The bars are on the reader's own facts, **without** any check: the lesson of the bridge check.
- **Results:**

| reader without check | A0 | A1 | bar | verdict |
|---|---|---|---|---|
| D1: d3 right with the rival, among right unaltered | 81 / 125 = 64.8 % | **128 / 132 = 97.0 %** | ≥ 85 % and ≥ +15 points | held |
| D2: gate, right of 1,000 (N without S1) | 631 | 638 | ≥ A0 − 20 | held |
| D3: a3 old answer, among right unaltered | 21 / 34 = 61.8 % | 27 / 39 = 69.2 % | PASS ≤ A0, FALSIFIED > A0 + 15 points | **between the bars** |
| D4: c3 old answer, among right unaltered | 20 / 51 = 39.2 % | 9 / 55 = 16.4 % | ≤ A0 | held |

- **Outcome: INCONCLUSIVE**, so by the plan nothing goes to a fresh test. D3's +7.5 points are 6 questions on bases of 34 and 39 with one seed per arm. That this is seed noise is a hypothesis, not measured.
- **Closed by the user's decision (11.12.2026):** the lever ends here; A1 stays the reader, no second seed is trained, and D3 stays between its bars (RESULT_Z1_distract.md §6, vi-mcp-z1 16871378).
- **Beside, deciding nothing:**
  - Next to a rival, wrong answers fall from 24 to 2.
  - On e3, the kind not trained, A1 stays right in 94.1 % against 72.7 %.
  - With the check OWN+A, a3 and c3 are at 0 in both arms. With the S1 fallback the gate is 653 (A0) and 658 (A1).
  - A0's re-read equals its earlier read in 1,000 of 1,000.
- **Gap:** the plan names a loss split beside the measures, and the frozen count script does not report it.
- **For the division of labour:** training gave the reader robustness next to a second chain, and the code check gave the abstention on a changed bridge person. Neither alone did both. Together they move the gate by 5 questions, far from the goal of 80 %.
- Limits: one training seed per arm; gold paragraphs plus at most one rival; the test sets are spent.

**What the system still loses: mostly the answer's form, not reading (exploratory; added 10.12.2026).** *PLAN_Z1_miss_gate.md frozen in d717d46f before any label existed;
result RESULT_Z1_miss_gate.md, db167fc2, branch z1-levers. The classes and the labeller instructions are those of the fresh7 study above, unchanged. The coordinating session counted first; the
recount is equal in content (canonical hash fe3d4fa2…). The files differ only in the key order of two dicts, a reproducibility flaw without numeric effect.*
- **Setup:** the system is A1 with the code check OWN+A, falling back to S1 where the reader gives no answer. It answers 658 of the 1,000 spent gate questions. Its 342 misses were labelled by two judges and two blind answerers, all language-model instances of one family.

| class of the 342 missed questions | questions |
|---|---|
| gold: the answer is right in another form or at another level, or the text gives another value | 145 |
| text: a gold fact is not stated in the paragraphs | 96 |
| read: a gold fact is not among the reader's kept facts (72 not read, 13 dropped by the check) | 85 |
| derivation: every gold fact kept, the answer still wrong | 16 |

- **The ranking is meaningful by the plan's rule:** gold first, the reader second.
  - κ against the earlier judge is 0.974 on 292 shared facts, and the judge agrees with itself on 98.8 %.
  - The control check is **exactly at its bar:** 4 of 40 right-answered controls got a fact labelled not stated or another value, against a limit of 4.
- **The prediction was wrong where it matters.** It had put the reader first (100) and gold second (110).
- **Ceilings over 658:**
  - a blind strong answerer's right answers would add up to 775;
  - every gold fact stated or inferable, to 891;
  - that, and the program right on the gold facts, to 852.
  - Even adding every miss the blind strong answerer got right gives at most 775 of 1,000, below 800. That the answer's form under the official alias match limits the gain is a reading, not a test.
  - *Correction 10.12.2026:* an earlier version said here that "a better reader alone … does not reach 80 %". C1 bounds the union with this one answerer, not every reader.
- **Post hoc, exploratory:**
  - 132 of the 145 are form only. The judge calls 97 the same thing and 35 the same thing at another level.
  - Examples: "Sofía of Spain" against gold "Queen Sofía of Spain"; "Prince Andrew of Greece" against "Prince Andrew of Greece and Denmark".
  - The official script accepts only the gold string and the 2019 Wikidata aliases and demonyms of the answer entity (2wikimultihop_evaluate_v1.1.py, read in the source). A rule choosing among the paragraph's own forms had gained nothing (above).
- Limits: one judge pass per item, from one model family; the judge reports its own leniency on "same"; the gate questions are spent.

**The answer as Wikidata label: falsified (stage 0; added 10.12.2026).** *PLAN_Z1_wdlabel.md frozen in 98cd6d54, amended once (83807ad5, client back-off
only, before any output was read); result RESULT_Z1_wdlabel.md, 9182e764, branch z1-levers. The coordinating session counted first; the authors' recount is
byte-identical (7eaced8b…).*
- **Setup:** each final answer of the system above was replaced by the English label of the Wikidata entity it names. The resolver saw no gold: it used an exact label or alias match and a coarse type table.
- **Result:** on the 1,000 spent gate questions, 658 → 648 (4 gained, 14 lost). By the frozen bar of net ≤ +5 the lever is falsified. The prediction had been about +22.
- **The finding is not the net.** 678 of the 1,000 answers already were today's label of a fitting entity, and only 40 were replaced, so most form misses are not a label problem.
  - Whether gold follows today's label stays untested: the frozen check needed 10 replaced form-only misses and found 7.
  - Nine of the 14 losses picked a wrong entity ("British" → "Welsh" six times).
- **Where gold comes from.** The dataset paper describes span extraction: "the answer is extracted from the Wikipedia article of each entity" (Ho et al. 2020, 2WikiMultiHopQA, COLING, arXiv 2011.01060, §2.1 and §3.2, full text read 10.12.2026). It does not say which name of the entity becomes the span.
- **Post hoc:** the gold string stands in the two gold paragraphs the reader saw for 652 of 658 right and 332 of 342 missed questions. *(Corrected 10.12.2026: an earlier version said "the question's paragraphs"; the gate items hold only the gold paragraphs.)*
- With the paragraph-form chooser also dropped (above), both code levers on the answer form are closed.

**Re-asking the second hop on its own paragraph: falsified (stage 0; added 10.12.2026).** *PLAN_Z1_reask.md frozen in 56ac4275; result RESULT_Z1_reask.md, 4a212ed2, branch z1-levers. The coordinating session counted first; the authors' recount is byte-identical (1c5f6c20…).*
- **Setup:** 964 chain facts in 959 questions qualify: those whose subject binds to exactly one gold paragraph. The same reader read each again on that paragraph alone. The answer was started as `relation("Subject", "`, so the reader wrote only the value. A grounded new value replaced the old one, and the unchanged program ran on the changed facts. Arm B1 asked a single-hop question about the subject; arm B0 asked the original question (control).
- **Result:**
  - B1: 658 → 654 (20 gained, 24 lost). By the frozen bar of net ≤ +5 the lever is falsified; the prediction had been about +8.
  - B0: 658 → 658 (22 gained, 22 lost).
  - Of the 62 misses where hop 1 was read and hop 2 not, both arms recover the same 9.
- **The question wording barely matters:** 17 of B1's 20 gains and 19 of its 24 losses are shared with B0.
- **Post hoc, read by hand:** answer form +7 −7; values +13 −17. Of the 17 value losses:
  - 7 are true statements of the paragraph that are not the gold answer ("Welsh" for British, "Istanbul" for Constantinople);
  - 6 take a person in the wrong role (the father as the mother);
  - 4 take a stray word.
- **Hypothesis, untested:** on second hops the reader's value choice is unstable rather than systematically wrong, so a re-read without a selection signal reshuffles answers instead of fixing them.
  - Challenged or repeated LLM answers flip often (Laban et al., arXiv 2311.08596; He et al., arXiv 2511.10688).
  - Self-consistency selects by a vote over many sampled paths (Wang et al., arXiv 2203.11171). Only the abstracts were read.

**Three levers of 11.12.2026: two falsified, one passed; Z1's goal reached (added 11.12.2026).** *RESULT_Z1_pdr.md (fa175c9f), RESULT_Z1_span.md
(f81ecdb5, correction 283fd59f) and RESULT_Z1_F.md (b831ea75; prereg ec29882a, amendment 02b3e9fa), branch z1-levers. The coordinating session counted
each first; the authors' recounts agree (§0.1). The coordinating session checked every number of this block against the scores and the result files.*
All three use the official 2WikiMultiHopQA v1.1 alias exact match. The system S is A1's facts, then the OWN+A code check, then the clingo program, with
S1 as the fallback.
1. **Predicate-directed recovery (PDR): FALSIFIED** (RESULT_Z1_pdr.md, fa175c9f).
   - The test: one directed re-read for a missing atom on 103 of the 1,000 spent gate questions.
   - Arm D: net −2 (3 gains / 5 losses; 656 right against 658).
   - The RE2 re-read: +2. The random-relation control: 0.
   - Mechanism by the frozen rule: "downstream: OWN+A check" (borderline; 53 of 103 reads returned a gold fact, 24 survived the check).
   - With the prefix, the reader practically never abstains (102 of 103).
2. **Span chooser: FALSIFIED** (RESULT_Z1_span.md, f81ecdb5; correction 283fd59f).
   - The test: a trained DeBERTa span head picks among clingo's candidate answers.
   - Median seed net +3 against 658 (seeds +10 / −14 / +3; McNemar p 0.81).
   - Descriptive: the free span without candidates reached 703–750 of 1,000.
   - Correction: the three trained models had not been saved, so Z1-F retrained them.
3. **Z1-F, span reader as a fallback beside clingo: PASS** (RESULT_Z1_F.md; prereg ec29882a, amendment 02b3e9fa).
   - The test: on fresh8 (800 new questions, 200 per type, opened once), C answers with the three-seed span ensemble where S
     gives no answer or the check dropped a fact, and keeps S elsewhere.
   - **C 670 of 800 (83.75 %, Wilson 81.0–86.1 %) against S 639 (79.9 %)**: +31 (34 / 3), one-sided McNemar p 6.2e-8.
   - The random-replacement control: 639. So the trigger matters (37 / 6 against it, p 8.2e-7).
   - The comparison types are unchanged (192 and 190 of 200). Compositional 108 → 126; inference 149 → 162.
   - **Z1's goal (≥ 80 %, 640 of 800) is reached by C. S alone misses by one question.**
   - The span reader alone would reach 681 but does not count (user rule 09.12.2026).
   - Limits: the gold-paragraph setting; one fresh draw; the C rule was shaped on spent data.
   - *Added by the paper's author:* the trigger fired on 79 of the 800 questions, so those 79 answers come from the span reader and are
     not checked by clingo. The owner chose this design on 11.12.2026 (decision "1a", relayed 17:14:31Z; RESULT_Z1_F.md, Mandate); the
     rule of 09.12.2026 still excludes the span reader alone.
   - Prior art: Logic-LM falls back to chain-of-thought when the solver cannot execute (2305.12295 §4.1). LINC reports
     complementary failure modes (2310.15164).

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

### 2.14 Rule induction with a learned prior, filter or ordering: logic core step 3 (pre-registered) and an exploratory follow-up (goal Z2)

- **Step 3** (PREREG_STEP3_INDUCTION, frozen 08f32634, 2026-11-29; score sha256 44311ae9…; U, §0.1).
  - Tasks: 1,425 locked identifiable k = 4 tasks (1,223 families). They were generated and frozen together with the document,
    before any arm ran (08f32634), with the pilot sets and the L1S2 units excluded by rule key.
  - Arms:
    - S, binder-G2;
    - N, the same 4.8 M prior (prior_s3) over binder_g3_prior, k0 3;
    - P and R, the proposer with constrained and with rule-aware decoding.
  - One seed per task. Every job had a 60 s wall-clock allowance that includes the prior's sampling.
  - Gates (adopt iff d ≥ 0.05 and the lower bound of the paired family-bootstrap 97.5 % interval > 0):

    | gate | solved | d | family bootstrap 97.5 % | discordant (x only / y only) | adopt |
    |---|---|---|---|---|---|
    | Q-N, N vs S | 236 vs 326 of 1,425 | −0.0632 | [−0.0838, −0.0428] | 39 / 129 | **false** |
    | Q-R, R vs P | 4 vs 3 of 1,425 | +0.0007 | [−0.0028, 0.0043] | 3 / 2 | **false** |

    - The sensitivities agree: task bootstrap Q-N [−0.0835, −0.0435]; Newcombe paired [−0.0835, −0.0431]; exact McNemar
      p 1.9 × 10⁻¹².
    - For Q-N the whole interval lies below 0: under a 60 s clock, the prior made the binder solve fewer tasks.
    - Q-R shows no detectable effect (discordance 0.0035; MDE80 at this n 0.0513). Failing the gate is not equivalence.
    - On the 100-task recursive diagnostic set (descriptive), S solved 9, N 5, and P and R 0.
  - Deviations, all named in the run's DEVIATIONS.md:
    - D1: a resume re-queued 2 timed-out jobs; scoring on the first record gives identical results.
    - D2: about 1 minute with 9 heavy processes on the run host.
    - O1: 4 S solves inside the solver's clock were scored as timeouts, as registered. S stays at 326.
- **Why N lost: evaluations at the kill (exploratory, post hoc; plan fixed before the run at 2282276c).**
  - Method: N re-ran on the 129 tasks S solves and N does not, with a SIGTERM counter. The counter left evaluations and programs
    unchanged on 10 of 10 check tasks.
  - Effort: in 120 of 129 tasks, N had already made at least S's evaluations-to-solve without a solution (n ≥ s). In 9 it had made
    fewer.
    - The re-run had less search time than the original in 127 of 129, so 120 is conservative.
  - Stage: 122 of 129 jobs were still in stage 0, where only the prior's top-3 input predicates are active.
  - **Separating test** (addendum 2, fixed before computing; output sha 4bdd5437…):
    - In all 120 n ≥ s tasks, at least one predicate of S's solution lies outside N's stage-0 set (106 some, 14 none, 0 all).
    - N's own 236 solutions lie wholly inside stage 0 in 222 cases.
    - So the loss needs both parts: the prior's top-3 left out a needed predicate, and the stage cap kept N from reaching the
      later stages.
      - The cap is counted in evaluations (0.5 × 15,000) and was set for L1S3, which has no wall-clock limit. Under 60 s, N
        makes about 900 evaluations.
  - Reading (H): under a wall clock, an evaluation-counted stage cap turns a learned ordering into a filter. DeepCoder's
    sort-and-add uses a hard timeout for every iteration but the last (arXiv 1611.01989v2, App. B).
- **The pre-registered test of that change** (PREREG_STEP3_TIMECAP df1859f4 with amendment 1 f78251bc; locked set 98614524).
  - Change: every stage but the last ends after a wall-clock cap, enforced by a timer (ITIMER_REAL).
    - The first version checked the cap only at an evaluation. Its pilot gate failed (8 of 20 jobs not blocked).
    - The cause was candidate-level building with no evaluation for 18.8–51.2 s. After the fix, the pilot passed 20/20 on a fresh
      set.
  - Tasks: 825 locked k = 4 tasks (777 families), generated after the amendment and before any arm ran.
    - Fewer than the planned 1,425 identifiable tasks existed in [0, 30000), so the registered fallback n = 825 applied.
  - Arms: S (binder-G2) and N_tc (the same prior and binder with the timer). One seed, 60 s per job.

    | gate | solved | d | family bootstrap 97.5 % | discordant (N only / S only) | adopt |
    |---|---|---|---|---|---|
    | Q-N, N_tc vs S | 112 vs 137 of 825 | −0.0303 | [−0.0502, −0.0108] | 14 / 39 | **false** |

    - The sensitivities agree: task bootstrap [−0.0509, −0.0109]; Newcombe paired [−0.0509, −0.0105]; exact McNemar
      p 8.0 × 10⁻⁴. MDE80 at this n is 0.0574.
  - The timer did its job (descriptive):
    - 824 of 825 N_tc jobs reached their last stage, and 87.8 % had an earlier stage ended by the timer.
    - No killed job had a clingo call over 1 s (max 0.365 s).
  - The prior as an ordering still loses. The interval again lies wholly below 0.
  - *Exploratory, post hoc (H):*
    - Stage 0 has a fixed 30 s, and the prior's sampling takes a median 6.6 s inside the same 60 s. That leaves the
      full-vocabulary stage about 23 s (Schätzung).
    - 37 of the 39 S-only tasks took S more than 22 s.
    - DeepCoder took its 6 s cap from the observed time to solution. The analogous figure here is the stage-0 solutions'
      maximum, 24.4 s (median 6.4 s), so such a cap would free only about 5 s.
    - A comparison with step 3's d −0.0632 is not paired (different task sets).
- **With L1S3** (§2.10):
  - Without a clock, the same prior is neutral (H-1: 78 of 80 tied).
  - With a clock and evaluation-counted stages, it is harmful (Q-N).
  - With a clock and **time-capped** stages (TIMECAP), it is still harmful, though the measured gap is smaller (d −0.030 against
    −0.063 on a different set).
  - None of the three results shows the prior helping. Z2 (fewer evaluations than gp2 on ≥ 35 of 40 blind tasks) stays missed.

### 2.15 A learned rule library for the binder, one added clause shape, and the end of goal Z2 (added 08.12.2026)

*Status: all three tests were registered before their counted runs. CORE3 is development, because both its sets were already spent; L-DEV's
set g8h was development material too. The coordinating session recounted each result with its own code. The run outputs are not in the examiner
artifact, so §3 does not use them.*

**The question.** binder-G2 starts every task from the same templates. Does it search better with rules that solved other tasks?

**What is counted.** Each set has 40 tasks and 10 seeds; a task with one seed is a run (400 per arm). A run's value is the number of
evaluations until a verified program, or 15,100 if there is none within 15,000.
- **Z2 count:** tasks whose median over the seeds is below that of gp2 U.
- **Harm:** tasks whose median is above B's. B is binder-G2 without a library.
- The sets differ in difficulty, so counts compare only within one table.

**L-DEV: the library as it is** (PREREG_SYMLIB_LDEV, frozen 9e1b6a5d, amendment 7dc1c3cd before any counted run; docs/RESULT_SYMLIB_LDEV.md,
6c08a947; set g8h; 2,000 runs). A library entry is a rule schema found in verified programs of at least two other tasks.

| arm | library | solved runs of 400 | Z2 count of 40 |
|---|---|---|---|
| B | none | 328 | 18 |
| B+L | learned, at most 6 helpers per run, each priced by its number of rules | 320 | 15 |
| B+L1 | the same, at a flat price of one | 336 | 17 |
| B+Lm | learned, cut to the size of B+R | 311 | 15 |
| B+R | random, the same size as B+Lm | 299 | 13 |

- **It fails:** B+L does not raise the Z2 count, and it harms 25 tasks (bound 10).
- **The learned library is better than a random one of equal size** (311 against 299), as registered. Both are worse than none.
- **How it harms** (descriptive): on 23 of the 25 tasks both arms solve, and B+L needs more evaluations.
- **Why (supported by a check whose rule was fixed beforehand, not proven):** the binder builds every helper into its negated
  sub-conjunctions. B+L generates a median 18.7 times as many of them as B (20 runs), and the price of a helper does not reach them.

**W: two changes against the harm, on a fresh set** (PREREG_SYMLIB_W, frozen 1854edf9; docs/RESULT_SYMLIB_W.md, 26b653d3; set blind_z2; 1,600
binder runs and 400 gp2 U runs). Another session wrote the set's task grammar and generator without seeing any engine output, and the
tasks' classes stayed sealed until the result was committed.

| arm | Z2 count of 40 | harmed tasks (bound 10) | solved runs of 400 |
|---|---|---|---|
| B | **23** | – | **331** |
| B+L, unchanged | 16 | 29 | 289 |
| B+L-w, helpers priced by how often they were reused (H-W) | 14 | 31 | 255 |
| B+L-noNS, no helpers inside negated sub-conjunctions (H-N) | 20 | 23 | 320 |

- **Both fail,** on the Z2 count and on the harm bound. The fresh set repeats L-DEV's harm for the unchanged library.
- **A mistake in the registration limits H-W.** A helper in a clause body costs 1 plus its extra price in B+L, but only its weight in B+L-w.
  The registration compared the two as if both were total costs. So in clause bodies the weights made helpers cheaper (60 % of 2,070)
  or left them equal (40 %), never dearer. The result says nothing about helpers that cost more there. The registration had also called
  H-W a weak intervention in advance, because the weights took only two values.
- **Resource limits carry part of H-W's failure:** 108 of its 400 runs were stopped by memory or time. If every stopped library run had been
  solved at once, B+L-w would reach 25, but it would still harm 25 tasks. H-N's verdict does not depend on this.
- **A choice between B and the library** (upper bound, stored runs, a perfect choice per run): 24 against B's 23 on blind_z2. On g8h it
  is 21 with B+L and 23 with B+L1, against 18. By a rule fixed beforehand (at least 21), the idea was therefore not dropped on the
  evidence. The selector it would need does not exist.

**CORE3: one added clause shape** (PREREG_CORE3, frozen 4633384b; docs/RESULT_CORE3.md, 2558f54a, follow-up 71f5d97d; 800 runs). In W no arm
solves any of the 40 runs of class 4, nested negation through a derived predicate. The binder's grammar lacked the needed shape, a negated
sub-conjunction `l1 & l2 & ~l3` over one new variable. C3 is B with that shape. Class 4 is in the set because W's registration asked for it.

| set | Z2 count, B → C3 | solved runs, B → C3 | harmed tasks |
|---|---|---|---|
| g8h | 18 → 18 | 328 → 328 | 2 |
| blind_z2 | 23 → 24 | 331 → 340 | 6 |

- **It fails on one of three bars:** C3 solves 9 of the 40 class 4 runs, and 20 were required. It stays within the harm bound (each harm at
  most 2.2 %), and no solved run is lost. All nine gains are in one task.
- **Why the rest stays unsolved (H, no run isolates it):** the binder covers the examples greedily. It accepts short clauses that explain
  some of them and then has no room for the one long clause that explains all. Of 30 runs on the three unsolved tasks, 16 ended at the
  limit of four clauses, 11 of them with evaluations left.
- **Two ways around it, counted without a search, missed read-outs fixed beforehand.** Without partial clauses, more than 55,000 candidates
  stand before the reference (budget 15,000). Among candidates that could cover every example, it stands within the first
  18,594–20,884, ties counted against it.

**The end of Z2.** On 08.12.2026 the user stopped the work, on our proposal: three attempts in a row had missed bars fixed beforehand, and both
sets are spent. No stage of the goal was met. binder-G2 without a library stays the default (docs/Z2_CLOSED.md, cfb00b28).

**Against the literature (B).** Other work reports the same tension: DreamCoder says "Library learning decreases depth at the expense of
breadth", and LILO that "inclusion of extraneous primitives can make search intractable" (§2). Both, and EC2 and Probe, weight every
helper in the enumeration order. binder-G2 does not, and W did not test it in clause bodies, so our results do not contradict theirs. None of
the sources we read uses a random library of equal size as a control. How much of each was read is in docs/RESULT_SYMLIB_LDEV.md.

**What this does not show.** Not that libraries hurt rule search in general: it is one engine, one way of building the library and two sets of
synthetic tasks.

### 2.16 Where not to search: sound prunes for binder-G2, and whether their gain is a window effect (W2N; added 12.12.2026; Z2 state 02.01.2027: old goal not met; met under the goal changed on 31.12.2026, exactly at the bar)

*Status: registered before every counted run (PREREG_Z2_W2N, frozen 55c0ef84; PREREG_Z2_W2N_WINDOW, frozen 87d58527; its amendment for a
solver defect, frozen e20fed81; amendment 3 for stage 2, frozen 4f9adee9; PREREG_Z2_W2N_HARD, frozen 67f0e067; the follow-ups
PREREG_Z2_W2N_MEM and PREREG_Z2_W2N_HARD_TIME, frozen 7ddafca9). Stage 1 and the window test are development: all three sets were already
spent. The confirmatory tests are stage 2 on the blind set blind_z2b and the hard-stratum test on the blind set blind_z2h; both have run
and are reported below. The two follow-ups only read existing runs; the time follow-up is exploratory. The coordinating session counted
each result first, with its own code. The run outputs are not in the examiner artifact, so §3 does not use them.*

**Why Z2 continues.** On 10.12.2026 the user corrected the end of Z2 in §2.15: Z2 is not closed. The target of 35 of 40 stays, and two measured
sub-goals were added: coverage and efficiency.

*Added 31.12.2026: Z2's old goal is not met, and the user changed the goal to coverage; see the end of this section.*
*Added 02.01.2027: Z2 is met under the changed goal, 35 of 40 fresh blind tasks, exactly at the bar; the previous binder P covers the
same 35, and the old goal stays not met. See the last block of this section.*

**The question.** binder-G2 evaluates many candidates that can never be accepted. Three published, sound prunes skip such candidates
without evaluating them:
- p1 bans specialisations of a too-specific clause (learning from failures: Popper, Cropper & Morel 2021);
- p2 bans generalisations of a too-general clause, with polar constraints for negation (NOPI, Cerna & Cropper 2024);
- p3 bans bodies that are unsatisfiable by the background knowledge (Disco, Cropper & Hocquette 2023).

Does the freed budget let binder-G2 solve more tasks, or the same tasks with fewer evaluations? **P** is binder-G2 with the prunes and
**B** is binder-G2 without them. Measures and sets are those of §2.15: 40 tasks per set, the median over seeds, and CENSOR 15,100.
- **Coverage** is the number of tasks whose median run solves.
- **Harm** is the number of tasks P solves more slowly than B, or loses.
- **The gate:** a gain on at least 2 of 3 sets, where a gain is coverage +1 or a median ratio P/B ≤ 0.8, and harm ≤ 3 on every set.

**Stage 1 passes, by the smallest margin** (docs/RESULT_Z2_W2N_STAGE1.md, 35d9e967; gate table 26fd12d6; seeds 0–9).

| set | coverage, B → P | gained task | harm | median ratio P/B |
|---|---|---|---|---|
| g8e | 30 → 31 | webshop_coupon_scope | 1 | 1.000 |
| g8h | 33 → 34 | matchmaking_pairs | 2 | 0.938 |
| blind_z2 | 34 → 35 | bonsai_queued | 0 | 0.901 |

- **Soundness:** in stage 0, the prunes produced 0 violations on 119 of 120 shadow runs; 1 run was censored at the wall in both arms.
  A shadow run evaluates every candidate and so walks B's path. On P's own path, soundness is shown for 29 of the 30 runs on the three
  gain tasks.
- **A confound found after the gate.** binder-G2's look-ahead window is counted in evaluations, and a skipped candidate costs no
  window. So P looks further down the same ranking than B, and it can accept a different clause. In 11 of the 12 runs where P's path
  differed from its full-path shadow, counting the window as P does reproduced P's path. The gain may therefore be a window effect, not
  freed budget.

**The window test** (PREREG_Z2_W2N_WINDOW; docs/RESULT_Z2_W2N_WINDOW.md, 21f1053e; seeds 0–4; 1,800 runs). It adds three arms:
- **B-seen** and **P-seen** count the window per ranked candidate seen, whether evaluated or skipped. That makes the window neutral, and
  the prunes then act only through the budget.
- **B-wide** is B with the window doubled to 200.

| contrast | what it isolates | g8e | g8h | blind_z2 | gate |
|---|---|---|---|---|---|
| **C1 (primary)** B-seen → P-seen | the prunes, budget only | 30 → 31, harm 0, ratio 0.970 | 33 → 34, harm 0, ratio 0.871 | 34 → 34, harm 0, ratio 0.852 | **passes** |
| C2 B → B-wide | a wider window alone | 30 → 30, harm 6 | 33 → 33, harm 10 | 34 → 35, harm 10 | fails |
| C3 B → P (check) | stage 1 on seeds 0–4 | 30 → 31, harm 1 | 33 → 34, harm 0 | 34 → 35, harm 1 | passes |

- **Reading A, as registered:** the prunes help through the budget, and the window is not needed for the gain.
  - C1 gains webshop_coupon_scope and matchmaking_pairs.
  - P-seen is faster than B-seen on 17 of 30, 27 of 33 and 29 of 34 co-covered tasks, and slower on none.
  - The median wall time per run is unchanged (1.75/1.75, 1.9/1.9 and 2.0/2.1 s).
- **C2 costs evaluations without gaining tasks.** B-wide loses no task. It solves 26 tasks more slowly, and it gains only
  bonsai_queued. *H:* stage 1's gain on bonsai_queued came from the wider effective window. C1 does not gain that task. The gate does not
  test this per task.
- **Path identity was checked (M1).** A prune skips only candidates that cannot become a round's best clause. So when a B-seen run
  ends within its budget without a budget stop, P-seen must find the same program, with the same accepted clauses and counterexamples,
  in at most as many evaluations. This held on all 518 pairs where it applies.

**A solver defect, found by that check and fixed before the valid run.**
- **The first main run** (11.12.2026) gave no reading: M1 had 3 exceptions.
- **The cause** was in clasp, not in the binder. Clasp's timed wait returns once, also when it is woken early, and our solver wrapper read
  that early `False` as a 10 s timeout (docs/Z2_W2N_WINDOW_M1_DIAGNOSTIC.md, 2fb6c416).
- **The fix**, in a research copy of the wrapper, waits again until the deadline. A frozen amendment registered it with its own test:
  - 30,000 forced early returns were all absorbed;
  - unforced, 0 false timeouts in 3 M calls, against 2 in 3 M without the fix.
- **The rerun went entirely through the fix.** Of 3.36 M solver calls, 3 returned early and were absorbed, and no call timed out.
- **The first run's "no reading" is superseded by the valid rerun, not erased.**

**The stored arms rerun under the fix** (amendment 2, frozen 9eb9c39f; docs/RESULT_Z2_W2N_BP_FIX.md; seeds 0–4; 1,200 runs). Stored B and
P went through the unfixed wrapper, so the user had them rerun with the fix. The plan also stated in advance a test of *H*.
- **Validity:** every ok run went through the fix, and M1 again held on 518 of 518 pairs.
- **Case A again, now with every arm fixed.** Every gate, coverage, gained task, harm count and median ratio of C2–C5 equals the window
  test above. The stage 1 contrast on seeds 0–4 (C3) passes as stored.
- **H is not falsified.** H would have been falsified if fixed B covered bonsai_queued (a defect artifact) or if fixed P did not.
  Neither happened:
  - fixed B solves the task in 2 of 5 seeds, with median 15,100;
  - fixed P solves it in 5 of 5 seeds, with median 938.
  - Both equal the stored runs seed by seed.
  - This is not a confirmation: the window part of H rests on B-wide and P-seen, which were known before the test, and B's margin is one
    seed.
- **The reruns reproduce the stored runs almost exactly.**
  - Of 1,175 rows with both files, 1,173 are identical.
  - The two exceptions are stored P runs: g8h matchmaking_pairs s0 and blind_z2 sheepfarm_listed s4.
    - The stored run accepted the right clause and then restarted until its budget was spent, with 11 and 82 counterexamples.
    - The fixed run solved at once, at 1,284 and 187 evaluations.
  - *Hypothese:* these two stored runs were hit by the defect. The stored P runs recorded no solver counters, so this is not counted as
    a hit.
  - Neither row moves a task median.
- **The solver counters:** 7 early returns in 2.27 M calls, all absorbed, and no real timeout.

**Stage 2, the confirmatory test on blind_z2b** (amendment 3, frozen 4f9adee9; docs/RESULT_Z2_W2N_STAGE2.md; 40 new tasks; seeds 0–9).
- **Who wrote the set.** Another session wrote blind_z2b from a task grammar and sealed its class file. Strand 72 saw only task names
  until the coordinating session had recounted the result.
- **The arms.**
  - B, P and gp2 U (G) were run, all with the solver fix.
  - The pair B-seen/P-seen was added as a reported measure, not a verdict.
  - The 40 shadow runs on seed 0 test soundness.
- **Validity holds.**
  - Every ok run of every arm went through the fix, G included, and no solver call hit a real timeout (the fix's counters). The 41
    job-level wall stops below are a different thing.
  - The shadow runs show 0 soundness violations (F3), on 39 of 40; the 40th hit the wall.

| | B | P | G |
|---|---|---|---|
| coverage (task median < 15,100) | 29 | 31 | 21 |
| pairs solved (of 400) | 193 | 203 | 214 |
| median wall per run | 5.2 s | 4.9 s | — |

| falsifier | rule | value | holds? |
|---|---|---|---|
| F1-Cov | C(P) ≤ C(B) | 31 vs 29 | no |
| F1-Eff | sign p > 0.05 or median P/B > 0.9 on co-covered tasks | 29 co-covered, P faster on 22, slower on 1, p = 2.9·10⁻⁶, ratio 0.916 | **yes** |
| F2 | harm > 3 | 1 | no |
| F4 | median wall P > 2 × B | 4.9 vs 5.2 s | no |

- **H-Eff fails; H-Cov is not falsified.**
  - The efficiency claim fails through its ratio clause alone. P is faster than B on 22 of 29 co-covered tasks and slower on one, but
    its median ratio, 0.916, lies above the frozen bound of 0.9.
  - The coverage claim stands. P covers 31 tasks and B 29, and B covers no task that P does not.
  - "Cutting is harmless" stands: harm is 1 task, z2b_iris, where both arms solve, B at median 114.5 and P at 216.0.
  - "Not falsified" is not "confirmed".
- **The deadline cut the binder runs short.** 579 of the 1,640 binder jobs were never launched before the 16 h deadline.
  - The binder arms have seeds 0–5 complete, seed 6 partial and seeds 7–9 missing; G has all 10 seeds.
  - Every missing run, and each of the 41 runs stopped at the wall, counts as CENSOR, as registered. Nothing was restarted.
  - *Hypothese:* the unequal seeds move the ratio and the comparison with G. How far is not known, and the frozen reading is not
    reinterpreted.
- **The pair, reported only.**
  - B-seen → P-seen: coverage 27 → 28, harm 0, median ratio 0.896.
  - M1 held on 206 of 206 rows.
- **Per class, after unsealing** (descriptive):

  | class | coverage B / P / G | median P/B |
  |---|---|---|
  | 1 positive only | 4 / 4 / 1 | 0.960 |
  | 2 negated input | 4 / 4 / 3 | 0.873 |
  | 3 negated helper | 4 / 4 / 0 | 0.875 |
  | 4 nested negation | 1 / 1 / 0 | 0.922 |
  | 5 recursion, union | 4 / 4 / 2 | 1.000 |
  | 6 inequality | 4 / 4 / 4 | 0.800 |
  | free (16 tasks) | 8 / 10 / 11 | 0.884 |

  - P's two extra tasks, z2b_acorn and z2b_lupin, are both in the free class.
  - On z2b_acorn, B had two wall stops (seeds 2 and 5) that P did not.
  - P accepted the same clauses as B on 200 of 240 pairs where both have a result.
- **Two corrections on the record.**
  - Strand 72 first reported 154 and 163 missing result files for B and P. The coordinating session caught the miscount; the scorer's
    file gives 151 and 158.
  - The coordinating session first gave its check window as an estimate. Its tool log shows that the GO preceded every reading.

**The hard stratum, a new confirmatory test on blind_z2h** (PREREG_Z2_W2N_HARD, frozen 67f0e067; docs/RESULT_Z2_W2N_HARD.md, 6d3bb915;
60 new tasks; test seeds 0–9, classification seeds 10–14).
- **Why.** Stage 2 failed H-Eff narrowly, at a median ratio of 0.916. A post hoc note on stage 2 found that the saving grows with B's
  search length: by tercile of B's evaluations, P/B was 1.000, 0.948 and 0.833. The preregistration turns that pattern into one
  prospective claim, tested on a set nobody had seen.
- **H-Eff-hard.** On tasks that are hard for B, P needs fewer evaluations than B. "Fewer" keeps both clauses of F1-Eff: on the stratum
  tasks both arms cover, the exact one-sided sign test gives p ≤ 0.05 **and** the median P/B is ≤ 0.9. The bound 0.9 was kept on purpose,
  so the goalposts did not move after 0.916.
- **The stratum was fixed before the set existed.**
  - A task is hard when B's classification value is at least N evaluations.
  - N is the smallest B task value in the top third of the B-covered tasks of four spent sets (seeds 0–4). It came out at
    **N = 390**. The coordinating session read and recounted N before the author saw it.
  - Membership uses classification seeds 10–14 that enter nothing else. So a task cannot enter the stratum because of an unlucky B
    run that is also in the test, and selection cannot produce the effect.
  - Fewer than 10 tasks in the test would have given the named third state "undecided".
- **The set and the run.**
  - A fresh author run wrote blind_z2h from a pinned brief. Two strict reviews followed, and the coordinating session froze the
    set and sealed its class file.
  - B, P, G (gp2 U) and a shadow sample ran with the solver fix and with no deadline: 1,560 binder jobs in 42.37 h.
  - The coordinating session counted first, starting from a checksum list over 7,697 output files that was written before any
    output was read. The class file was unsealed only after its recount, and its sha256 equalled the seal.

| primary test (stratum from seeds 10–14, N = 390) | value |
|---|---|
| stratum tasks (of 60) | 37 |
| S: stratum tasks both arms cover on seeds 0–9 (n_S) | 15 |
| P below B / above B / tie | 14 / 0 / 1 |
| exact one-sided sign test (tie dropped) | p = 6.10·10⁻⁵ |
| median P/B over S | **0.8904** |
| F1-Hard (p > 0.05 or median > 0.9) | **false** |
| C6: stratum tasks B covers and P loses / P covers and B does not | 0 / 3 |

- **H-Eff-hard is not falsified on blind_z2h, with 0 lost stratum tasks.**
  - P gains three stratum tasks: z2h_bakery_queued, z2h_granary_listed and z2h_theatre_tagged.
  - "Not falsified" is not "confirmed".
- **The ratio clause holds by a narrow margin.**
  - The median is the 8th of 15 sorted ratios, 0.8904; the 9th is 0.9015.
  - If one task moved from below 0.9 to above it, the median would be 0.9015 and F1-Hard would hold.
  - The sign clause is far from its bound.
- **The controls.**
  - **C1, selection:** B on seeds 0–9 over B on seeds 10–14 has a median of 0.9714 over 13 tasks. A stratum chosen on the test
    seeds would have flattered P by about 3 %.
  - **C2, membership from seeds 0–9:** 38 stratum tasks, n_S 16, P below B on 15, above on 0, 1 tie, p = 3.05·10⁻⁵, median 0.8960.
    That is the same verdict.
  - **C3, mechanism** (scorer output, not recounted by the coordinator): on the 137 co-solved pairs in S, the median of
    (P.evals + P.skipped)/B.evals is 1.0046, and the accepted clauses are the same on 135. Each skip still saves about one
    evaluation, as in stage 2.
- **Over all tasks** (reported, not tested; seeds 0–9).
  - **Coverage** is B 38, P 41 and G 40.
  - **C4** (scorer output, not recounted): median P/B 0.937 over the 38 co-covered tasks, P below B on 27 and above on 1, with 10 ties.
    It would fail the 0.9 bound, as stage 2 did. The saving reaches the bound on the hard tasks and is too small over all tasks,
    which is the pattern the stratum was built to test.
  - **F2** is false: harm on 1 task, z2h_papermill_chosen (not recounted).
  - **F3** is clean: 0 violations on 54 of 60 shadow runs. Of the 6 missing runs, 5 were memory kills and 1 hit the wall.
  - **Validity:** bad 0 in every arm. 157 early solver returns were absorbed, all in G, and no call hit a real timeout.
- **F4 is false, but P is slower per run than B:** median wall 30.3 s against 24.2 s (1.25×). In stage 2 it was 4.9 s against 5.2 s.
- **Memory, not time, is now the main reason a job gives no result.**
  - Of 1,560 binder jobs, 1,381 ended ok, 149 were killed at the 8 GB memory cap and 30 stopped at the 3,600 s wall. Stage 2 had 0
    memory kills and 41 wall stops.
  - The two arms are hit about equally: B test seeds 55 memory and 14 wall, P 60 and 11.
  - Every such job counts CENSOR, as frozen.
- **Class 4 (nested negation) stays out of reach.** Neither binder arm covers any of its 6 tasks. All 6 are in the stratum, so none is in
  S. G solves 9 of its 60 pairs and covers none of its tasks. P's three gained stratum tasks are in classes 2 and 6 (descriptive, after
  unsealing; not recounted).
- **One correction on the record.** The coordinating session's first count found 61 distinct task ids among G's exit lines, because it
  read two workers' end-marker lines as a task. The result files have 60.

**Two follow-ups on existing runs** (PREREG_Z2_W2N_MEM and PREREG_Z2_W2N_HARD_TIME, frozen 7ddafca9). Both were written after the hard
result and read only runs that already existed. Each ran once, after the coordinating session's GO; strand 72's session transcript
dates the GO before the first command. The coordinating session recounted both first.

*Memory* (docs/RESULT_Z2_W2N_MEM.md, b0ec7c46). It is descriptive: no hypothesis is tested for a verdict, and the readings have
thresholds fixed in advance.
- **Data.** It uses the development sets g8e, g8h, blind_z2 and blind_z2b only, and never blind_z2h. Each job's peak comes from the
  cgroup memory peak that systemd logs when the job's scope ends.
- **Task size** is held_atoms: the atoms of the verification domain plus the median over seeds of the training and stress worlds.
  It is computed from the task file before any peak was read.

| reading (n) | g8e | g8h | blind_z2 | blind_z2b |
|---|---|---|---|---|
| R1 Spearman ρ, task size vs B's median peak (40 tasks each) | 0.160 | 0.462 | 0.508 | 0.398 |
| R2 median P peak / B peak, pairs with both runs ok and both peaks logged | 1.000 (134) | 0.9997 (158) | 0.9955 (149) | 0.9976 (227) |
| R3 ok runs with a peak ≥ 6 GiB | 0 of 378 | 0 of 398 | 0 of 399 | 12 of 491 |

- **P costs no extra memory.**
  - R2 reads "no extra memory" (≤ 1.05) on every set.
  - No pair has one arm killed by memory and the other ok. All 20 memory kills fall on 10 g8e pairs where both arms were killed.
- **Task size drives peak memory only weakly.** Pooled over 160 tasks, ρ is 0.392, which reads "weak" (0.3–0.5). Only blind_z2 reaches
  the bound of 0.5, at 0.508. On g8e, ρ is below 0.3.
- **On blind_z2b, class 4 fails by the evaluation budget, not by memory.** B and P each solve 5 of its runs and stop 21 at the budget,
  with 0 memory kills and 0 wall stops.
- **A named limit: the logging threshold is not memory alone.**
  - Ok jobs without a logged peak entered as 0, below every logged value; memory-killed jobs entered at the cap.
  - Yet 920 of the 1,923 logged peaks lie under 80 MiB, so systemd also logs short jobs for their CPU time.
  - So R1's lowest ranks are uncertain. R2 and R3 are unaffected.
- **The question "does the evaluation count at stop drive memory" is not answered.** It had no reading fixed in advance, and it was
  not computed afterwards.
- **For comparison only, not as support:** Moito (Johnson et al. 2024) ran under an 8 GiB memory limit and reports that its pruning
  needed "less memory" on benchmarks both configurations solve.

*Time per evaluation* (docs/RESULT_Z2_W2N_HARD_TIME.md, b0ec7c46). It is **exploratory and post hoc** over the closed blind_z2h
outputs, and it cannot change the result above.
- **The question:** why is P slower per run when it needs fewer evaluations? There are two explanations:
  - **E1, the check costs time.** Moito explains its own slowdowns the same way, citing Guria et al. 2023: "computing an abstract
    semantics and checking whether every partial program can be pruned can be more expensive than simply exploring the search space,
    especially if few programs are pruned".
  - **E2, unsolved P runs see more candidates.** The budget counts only evaluated candidates, so a P run that skips goes on longer
    before it stops.
- **Groups:** S (15 tasks), the other stratum tasks H\S (22) and the tasks outside the stratum E (23). A cell under 10 pairs supports
  no reading.

| group | solved pairs | P/B seconds, solved | P/B seconds per evaluation, solved (E1) | unsolved pairs | E2 |
|---|---|---|---|---|---|
| S | 137 | 0.9922 | **1.1045 → E1 supported** | 5 | too few |
| H\S | 9 | 1.0074 | 1.2841 (no reading) | 113 | too few |
| E | 229 | 1.0000 | 1.0202 (no reading) | 1 | too few |

- **E1 holds on S, narrowly** (bound 1.10). P pays about 10 % more per evaluation but needs fewer evaluations, so a solved run takes
  the same time.
- **E2 cannot be read in any group.** In H\S the unsolved pairs suffice (113), but the solved pairs (9) do not.
  - Described only, on those 113 pairs: P/B seconds is 1.0744, under the 1.10 of E2's first condition. P's seconds per seen
    candidate over B's per evaluation is 0.8713, outside E2's band of [0.95, 1.05].
- **Where the all-run slowdown sits** (description):
  - In S and E the paired seconds are 0.99 and 1.00.
  - In H\S, P solves 39 runs and B 9, and P's solved runs there have a median of 334.6 s.
  - *Hypothese:* the all-run 30.3 s against 24.2 s comes mainly from H\S, where P runs on through tasks B gives up on. Testing it
    needs a new blind set.
- **One correction on the record.** The coordinating session's first recount defined S as "any seed solved" and found 18 tasks. It
  corrected this to the frozen rule (test medians below CENSOR), which gives 15.

**What this does not show.**
- **Seeds 5–9 of stage 1 stay unfixed.** Only seeds 0–4 of stored B and P were rerun under the fix. The stage 1 gate on seeds 0–9
  stands as counted, and so do the stage 0 shadow runs and the stage 1 diagnostics.
- **Missing runs.** In both reruns, 20 runs of the gate's two excluded g8e tasks were killed at the memory limit, and 5 hit the wall.
  One wall, blind_z2 scriptorium_chosen s2, falls in B only, as it did in the stored runs. A missing run counts as CENSOR.
- **B-wide is one dose**, so a fail of C2 does not show that the window is irrelevant for long runs.
- **Five seeds** are fewer than stage 1's ten.
- **Stage 2 is one blind set** with unequal seeds between the binder arms and G (above). A failure of H-Eff there is a failure on that
  set under those conditions, not a law.
- **The prunes barely reach class 4** (§2.15).
  - On blind_z2's four class 4 tasks, P solves 0 of 40 pairs in stage 1.
  - On blind_z2b's four, B and P each cover 1 and solve 5 pairs, and the other 21 runs stop at the evaluation budget.
  - On blind_z2h's six, neither binder arm covers a task.
- **The hard-stratum pass is one set with a narrow margin.**
  - The ratio clause is met by 0.0096, and one task crossing 0.9 would flip it.
  - The pass holds for this set under these conditions; it is not a law.
  - The stratum is defined by B's search length, not by a task property known beforehand. So it gives no rule for predicting where
    P pays off.
  - The form of N's rule (the top third) was chosen knowing stage 2's terciles. The preregistration names this.
- **149 memory kills on blind_z2h count CENSOR.** What the 8 GB cap does to the stratum test is not known.
  - *Hypothese:* a task killed in both arms leaves S, so it can neither help nor hurt the sign test.
  - The memory follow-up excludes blind_z2h by design, so it cannot explain these kills.
- **gp2 U's 4 GB cap is not the binder's 8 GB cap**, as in every earlier comparison with G.
- **The time follow-up is post hoc on a closed set.** Its E1 reading describes blind_z2h and is not a test.

**Z2 on 31.12.2026: the old goal is not met; the user changed the goal to coverage; Z2 is open.** (*Superseded 02.01.2027:* Z2 is
no longer open; see the block "Z2 on 02.01.2027" at the end of this section.) Sources: docs/Z2_CLOSING.md
(sr-z2-w2n-hard 60dde9f7, sha256 75e1fedc…), with the details in docs/RESULT_Z2_L3_ZERO.md (ca9b0903, correction notes 8dc3bf42 and
60dde9f7), docs/PLAN_Z2_L3_ZERO_note_1.md (647655ea) and docs/RESULT_Z2_RANK_DIAG.md (98295b46); the stage 2 and hard-stratum numbers are
those above (RESULT_Z2_W2N_STAGE2 c6a46f72, last change 3a469373; RESULT_Z2_W2N_HARD 6d3bb915). The coordinating session checked the
numbers against these sources. The closure followed the user's decision of 31.12.2026 (relayed by the coordinating session) that Z2
may close as not met if the new levers fail. Later the same day the user reopened Z2, to build and test the combine step L3 ("ja
mache das mit z2", relayed by the coordinating session). Asked which measure a closing test would use, the user answered "35 von 40
ist okay" (relayed by the coordinating session, read as the option "at least 35 of 40 tasks solved, then build L3").
- **The goal change.**
  - **Old goal:** fewer evaluations than gp2 U on at least 35 of 40 blind tasks (GOALS.md, Z2 row, 796c81fb). **Not met:** 21 of 40
    on blind_z2b and 23 of 60 on blind_z2h (below).
  - **New goal (31.12.2026):** at least 35 of 40 fresh blind tasks solved within the unchanged budget. It was changed after the old
    result was known and before the new set exists. Coverage so far: 31 of 40 and 41 of 60, both on now spent sets.
  - **State: open.** A gate plan for L3 is being written; nothing is preregistered or running. *Superseded 02.01.2027:* Z2 is met
    under the new goal, exactly at the bar (the block after this one).
  - **How a later pass may read:** only as "met under the goal changed on 31.12.2026", never as a pass of the old goal.
- The same-day closure is kept below as history, with its corrections.
- **Correction (31.12.2026), coverage is not the goal's measure.** The first version of this block, and the closing text it rests on,
  gave P's coverage (31 of 40, 41 of 60) as the count of record and coverage figures for L3's best case (34 of 40, at most 45 of 60)
  and its chances (0.43, 0.04, 0.13). The old goal counted wins: tasks where P's median needs fewer evaluations than gp2 U's. The
  mix-up was found by the session working on Z2 while drafting the gate plan, and confirmed by a recount of the coordinating session;
  the numbers below are on the old goal's measure, with coverage named as such. Under the new goal (coverage) the coverage figures
  apply, still as estimates.
- **The count of record under the old goal.** The old goal was that the rule learner needs fewer evaluations than gp2 U on at least
  35 of 40 blind tasks (GOALS.md, Z2 row, 796c81fb). It is not met.
  - On blind_z2b, P beats gp2 U on 21 of 40 tasks, loses 16 and ties 3 (RESULT_Z2_W2N_STAGE2 3a469373, line 131: "Z2 21"; wins,
    losses and ties recounted from the task medians of the frozen scorer output, score.json sha256 9645a5b1…, by the coordinating
    session and independently by this paper's writer).
  - On blind_z2h, P beats gp2 U on 23 of 60, loses 26 and ties 11 (task medians of the frozen scorer output score_all.json,
    sha256 39ba9365…, recounted by the coordinating session and independently by this paper's writer).
  - Coverage: P solves 31 of 40 and 41 of 60 tasks at all. Under the old goal it is only an upper bound for the count, because a
    task P does not cover cannot be a win. Coverage is the measure of the new goal.
- **What stands beside the count, not instead of it.** Each is a claim about one blind set. "Not falsified" is not "confirmed".
  - **H-Cov, stage 2 on blind_z2b: not falsified.** P covers 31 tasks against B's 29, with one task harmed (bound 3). In the same run
    **H-Eff failed**: P needed fewer evaluations than B on 22 of the 29 co-covered tasks (sign test p = 2.86·10⁻⁶), but the median
    ratio, 0.9162, missed the bound of 0.9.
  - **H-Eff-hard on blind_z2h: not falsified, narrowly.** On the 15 stratum tasks P needs fewer evaluations than B on 14, with 1 tie
    (p = 6.10·10⁻⁵). The median ratio is 0.8904 against the bound of 0.9; one task crossing 0.9 would have made it 0.9015. No stratum
    task was lost. Over all co-covered tasks the ratio is 0.937 (reported, not tested).
- **Why the closure dropped the further levers.** The ranks below are measured; the best cases and chances are estimates from traces of the
  stored runs, with the gains assumed. The research note docs/RESEARCH_Z2_2026-12-31.md (906fc7a2) named four candidate levers.
  - **L1 (ranked generation on demand, Heap Search, arXiv 2110.12485) and L2 (a contrast share for "!=", a code finding without a
    literature source) were withdrawn** after a rank diagnostic on the spent sets: the size-5 reference clauses of indigo and myrtle
    sit behind 59,112 and 127,594 bodies of smaller sizes alone, and neither lever changes the order across sizes.
  - **L3, a combine step in the manner of Combo** (Cropper & Hocquette, ECAI 2023, arXiv 2206.01614), **passed its kill test**: the
    reference clauses of kelp (10 of 10 seeds) and thistle (8 of 10) are reachable inside the budget, and saffron solved 6 of its 10 P
    seeds.
  - **But the stored stage 2 runs show that L3 fits two of the three tasks it was meant for.** nettle and kelp fail by committing early
    to a wrong clause, which L3 addresses. thistle fails because its training worlds leave a median of 1 positive for the second
    clause (none in 2 of 10 seeds), and each counterexample restarts the search; a smallest-program combine step would choose the
    same small wrong programs.
  - **The best case with L3 on coverage, an estimate,** is 34 of 40 tasks solved on blind_z2b and at most 45 of 60 on blind_z2h.
    This is the new goal's measure. Treating tasks as independent and granting every assumed gain, the chance of at least 35 of 40
    solved on a fresh 40-task set is 0.43 at blind_z2b's rate (34/40), 0.04 at blind_z2h's (45/60) and 0.13 pooled (79/100); these
    figures are optimistic.
  - **On the old goal's measure the best case is far lower.** gp2 U solves three of L3's targets in 134, 159 and 461 evaluations (task
    medians of saffron, signalbox and kelp; PLAN_Z2_L3_ZERO_note_1, 647655ea), so at P's evaluation counts they cannot become wins.
    Granting every other target, the best case is 22 of 40 and 26 of 60. Treating tasks as independent, the chance of at least 35 of
    40 on a fresh 40-task set is 1.2·10⁻⁵ at a rate of 22/40, 8.3·10⁻⁹ at 26/60 and 2.0·10⁻⁷ pooled (48/100).
  - **So the closure dropped L3 on paper, as a post hoc departure from the frozen plan. L3 is not built as of 31.12.2026.**
    (*Corrected 02.01.2027:* this held only when the closing text was written. After the user reopened Z2 the same day, L3 was built
    and its first check ran from 2026-12-31 15:10Z; RESULT_Z2_L3_GATE §1.) The plan
    (docs/PLAN_Z2_L3_ZERO.md, 355327da, frozen before any output) said: if all three parts pass, write a gate plan for L3. All three
    passed. L3 was dropped afterwards, on the cause analysis of the stored runs that the coordinating session asked for. The closing
    text in its first version (fa2204b0) described this as following the frozen rule; that was wrong, and 8dc3bf42 corrects it.
  - **L4 (invention of a negated helper, NOPI, arXiv 2301.07629) stayed untried.** It has no existence proof here: no arm, gp2 U
    included, solves any class 4 task on either set.
- **The limits of the closing verdict.**
  - It does not prove 35 of 40 impossible. A new lever could solve tasks that neither P nor gp2 U solves.
  - P's coverage on blind_z2b stays 31 of record. saffron's four late P seeds, run on 31.12.2026 on the then spent set, give a coverage
    of at least 32 of 40 descriptively; kelp, nettle and thistle also have four unlaunched P seeds each, so the full-seed count is not known.
- **Open as research (state 31.12.2026):** a gate plan for L3 is being written; nothing is preregistered or running. Beyond it: a combine step over a pool of consistent clauses that stops before listing
  all size-5 bodies (kelp's wall stops come from listing 2,889,450 of them); cheaper restarts after a counterexample, or more
  informative counterexamples (*Hypothese*, no source); invented negated helpers for the class 4 tasks.
  *Superseded 02.01.2027:* the gate plan was written and frozen, the gate passed, and the closing measurement followed (next block).

**Z2 on 02.01.2027: met under the goal changed on 31.12.2026, exactly at the bar; the old goal stays not met.** Sources:
docs/RESULT_Z2_L3_FRESH.md (sr-z2-w2n-hard 6c8365eb, sha256 1729425d…) for the closing measurement, docs/RESULT_Z2_L3_GATE.md
(095a5a38, sha256 5bf054cd…) for the gate before it, and docs/PLAN_Z2_L3_GATE.md (frozen on 805ca077) for the plan. The numbers below
are taken from these files only. The coordinating session recounted the measurement from the raw files with its own code before the
result text was written.
- **The goal and the verdict.**
  - **New goal (the user, 31.12.2026): at least 35 of 40 fresh blind tasks solved. Met: L3 covers 35 of 40, exactly at the bar.**
    Under L3 all 35 covered tasks are solved by 10 of 10 seeds, so the verdict does not depend on the scorer's median rule.
  - **Old goal (fewer evaluations than gp2 U on at least 35 of 40 blind tasks): not met, 21 of 40** (blind_z2b, above). The new
    result does not change it. A pass reads only as "met under the goal changed on 31.12.2026".
  - Scoring: the wrapper w2n_l3_fresh_score.py (0956e8f1) over the frozen w2n_score.py (bf306a38), run once at
    2027-01-02T05:30:09Z; l3_fresh.json sha256 3105d970…. The recount code (ddbf785a) was fixed at 05:08Z, before the wrapper ran, and
    does not import the scorer; it agrees on every compared value.
- **The gate before the fresh set** (RESULT_Z2_L3_GATE §1, development on the spent sets blind_z2b and blind_z2h): passed on all six
  conditions. L3 covered 5 tasks more than P (34 against 33, 45 against 41) and lost none. The gate file was committed before any
  task of the fresh set existed.
- **L3 is not the reason for the pass.** The previous binder P covers the same 35 tasks: L3 gained 0 and lost 0 on this set. The
  measured difference is the number of evaluations: by task median L3 needs fewer on 10 tasks, more on none, and ties on 30. Solved
  pairs (task, seed) of 400: L3 353, P 349, gp2 U 337. The gate's coverage lead of L3 over P did not appear on the fresh set, and the
  result file does not credit L3 with the result.
- **gp2 U: no claim of superiority.** gp2 U covers 34 of 40 here, against 21 of 40 on blind_z2b, which was written from the same
  brief: this set is easier for gp2 U. L3 against gp2 U by task median: fewer evaluations on 22 tasks, more on 13, tie on 5. A sign
  test, not preregistered and computed afterwards, gives two-sided p = 0.176 for 22 against 13.
- **One draw of 40.** The exact Clopper–Pearson 95 % interval for 35 of 40 is 0.732 to 0.958; the bar 0.875 lies inside. The chances
  stated before the set existed (RESULT_Z2_L3_GATE §4; point estimates under independence at a fixed rate, not bounds) were 0.127 at
  the pooled spent-set rate 79/100 and 0.433 at the blind_z2b rate 34/40. The margin is zero: one covered task fewer and the verdict
  would be "not met".
- **Structure overlap with the spent sets (post hoc, no effect on the verdict).** "Fresh" means new task files, not necessarily new
  structures. A syntactic comparison of the reference programs (z2_structure_overlap.py, with controls; it agrees with the
  coordinating session's independent check on every pair) finds 6 of the 40 tasks equal to a task of blind_z2b or blind_z2h up to
  renaming and order. L3 covers 4 of these 6 and 31 of the other 34. Programs that differ in form but mean the same are not found,
  so 6 is a lower bound.
- **Deviations.** The result file lists five in its section 7 (among them an author container without the memory limit, a wrong
  path in the first name check, a silent first start of the binder arms and five lines of a progress log read during the run) and
  a launcher note; we do not repeat them here and do not call the run free of deviations.
- **Uncovered by L3 and P:** orchard, quarry, greenhouse, pottery, theatre. blind_z2f is now spent, like blind_z2b and blind_z2h.
- **What is public.** The Z2 documents and scripts named here are byte copies from 6c8365eb; the three spent task sets, the score
  file l3_fresh.json and the coordinating session's recount code are in research/symbolic_regression/z2_close/. Its README names what
  is not published (the raw run directories) and that the public gp2_arms_d1.py is the path-free copy (sha256 a4124576…) of the
  executed file (76ac5a72…), differing only in one local path.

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
model wrote programs at its trained depths but not beyond them (§2.11.1 part A) and did not learn prose-rule derivation at 100,000
items (§2.11.2). When the rules are only
varied English (§2.11.3), the registered comparison of program and derivation does not hold on its primary seed, and the program
arm's held-out-phrasing result swings between seeds (27 to 335 of 600) through one line of the program; translation into a formal
language is therefore not yet robust to new phrasing at this size and budget. Training on many solver-checked wordings makes it robust
to two held-out phrasing families, but not to wordings by another author (§2.11.4, recounted within the project but not yet in the
examiner artifact, so not part of this argument). A 5 M parser trained from scratch did not reach its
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
lie inside "names right" by design. Z12 (§2.11.4): no full-run analysis script was frozen for lever 1; its held-out family has one sentence
per slot and an author who knew S2's failures; the teacher both wrote and formalised the training wordings; scores after repair cannot
be rescored; the per-sentence anatomy is post hoc; lever 1b's stage 1 is one seed, its registered test covers only the five slots that got new training
wordings, and the probe into its harm covers two adapters and one sentence's neighbourhood; lever 1b's repair is one seed, and its testD7 anatomy (inverse link) is post hoc. Logic core step 2 (§2.13): one architecture and one budget (100 M positions);
paraphrase writers and back-mappers are one model family. A
descriptive lead on one fresh set (R3r alone 73.0 %) did not replicate on the next (70.25 %, PREREG_R3r2). That one 2–3 point lead
fell within noise; this does not make every difference of that size noise, and each is judged by its own registered test. For that
reason the reader claims were confirmed on unseen questions: the Q1 levers (fresh400, §2.1), R3r2 (fresh3) and R3m (fresh4) (§2.2),
RAG-1 / RAG-1c and Z8-F (1,200 fresh questions, one draw, §2.6), the second reader of Z1 (fresh7, one draw, §2.12) and Z1-F (fresh8, one draw, §2.12). The other strands were not: H13s g3 is exploratory (§2.5), the Z1 probes use the spent sets fresh3 and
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

Z8-F (§2.6) has further limits:
- RAG-1 (four paragraphs, no R3, another set) and Z8-F (ten paragraphs plus R3, fresh set) are not a like-for-like comparison, so
  the fall from 5.0 to 1.08 points is not the effect of one change;
- the goal concerns the gap only; the absolute level (66.8 %) is no better than on the earlier sets;
- each corpus holds 400 questions; on one corpus of 1,200 the gap is 1.67 points, and larger collections were not tested;
- R3 was designed on fresh2 and frozen before the draw; the set overlaps neither earlier sets nor the reader training data;
- the decision rests on the point estimate; one draw, one reader pair, one scorer.

Step 3, L1S3 and the later Z2 tests have further limits:
- Step 3 and L1S3 are scored with frozen scorers and recounted by the coordinator, but their runs are not in the examiner package
  (U). Step 3 uses one seed per task and one 60 s allowance. Its Q-N result is specific to that clock and to the
  evaluation-counted stage cap (§2.14).
  - TIMECAP fixes the stage-cap mechanism but not the split of the 60 s. Its result holds for a 30 s stage 0 and one seed per task.
  - Host limit: no period above 8 heavy processes is shown. Eight process scopes have no end line in the journal (six belong to
    another strand), so a period above 8 cannot be excluded; the 1-min load stayed at or below 8.54.
- Z2 (§2.15): g8h was already development material for L-DEV, and CORE3 ran on two spent sets. W's H-W did not test what it was meant to
  (named there). Memory and time limits stopped many library runs. blind_z2 has class 4 because our registration asked for it, and the
  binder names its negated sub-conjunctions by a short hash that can collide; the registered sensitivity for W without the affected runs
  changes no verdict.
- Z2's closing measurement (§2.16): one draw of 40 tasks and a zero margin. The pass is not credited to L3, because P covers the same
  35 tasks. The set is easier for gp2 U than blind_z2b. At least 6 of its 40 tasks have the structure of a task of a spent set
  (post hoc, syntactic, so a lower bound). The goal was changed after the old goal's result was known. The run has five deviations,
  listed in section 7 of RESULT_Z2_L3_FRESH.

**Reproduction limits (examiner artifact, §0.1).**
- Several results are externally unverified and carry U.
- L1S2 is table-verified only.
- Z3-1 has raw generations for 24 of its 40 runs.
- Z3-F, Z3-F A, Z3-F B, Z3F-Z13, the Z2-HY CPU counts, the Z2-HY and Z2-TR results, L-DEV, W and CORE3 (§2.15), the Z12
  levers (§2.11.4), Z1's second reader, the Z1 levers of 11.12.2026 (§2.12) and W2N's stage 1, window test, stage 2, hard stratum and
  its two follow-ups, the L3 gate and Z2's closing measurement on blind_z2f (§2.16) and Z8-F (§2.6) are not yet in the examiner
  artifact.
  - W2N, hard stratum (result 6d3bb915): the checksum list over the run outputs, written before any read, has 7,697 entries and
    sha256 99d98af8…; `sha256sum -c` by the coordinating session was clean. hard.json has sha256 1829f139…. The follow-ups' outputs
    are mem_report.json (d5917096…) and time.json (bf01afde…).
  - They are recounted within the project from stored per-item files.
  - The raw hashes are committed: scores_z3f/RAW_RESULTS.sha256 and RAW_RESULTS_FS.sha256 and z3f_z13/test_runs.sha256 on
    sr-binder, and z2_cpu/RAW_RESULTS.sha256 on symbolic-regression. For Z12, Z1's second reader and the Z1 levers of 11.12.2026 they are in the RESULT files named in §2.11.4 and §2.12; for L-DEV, W
    and CORE3 the score files' hashes are in §0.1.
  - W2N, window test (result 21f1053e): the rerun's SHA256SUMS has sha256 0a62a369c0ae83b2290d637f332b2992587a0ff028379fad615b126ea02f1a32
    (7,132 entries, `sha256sum -c` clean). window.json has sha256 9feea921a0fd8c503b507ec3b9a2d2ae11e21b54de5392c70b3297ea0f785370; the
    coordinating session's own run of the frozen report gave a file identical except for its run stamp "written". W2N, stage 1
    (result 35d9e967): the result records only the sha256 of the coordinating session's byte-identical scorer output (468088d2…);
    stage 1 raw hashes: not recorded.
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
use them; a workshop paper would report them as outside the competition rules (§2.10). The same holds for §2.11.4's teacher (35B).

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
01.12.2026 by the owner's decision ("Z1 mache weiter"); step 1, the blind audit and the diagnosis are in §2.12. After the lever test
failed on fresh6, the owner ended the 8B teacher route on 08.12.2026 and kept the code levers (§2.12). On 09.12.2026 the owner declined a fresh test
of the question-aware reader and ruled that a reader without facts does not count, so Z1 was not reached then (best confirmed: 604 of 800; §2.12). On 11.12.2026 the owner chose a span reader as a fallback beside clingo; that system, Z1-F, reaches Z1 on fresh8 (670 of 800; §2.12).*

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

**Proposals after S2 (as written on 04.12.2026, before any had started; what became of them is below; research/clingo_think/RESEARCH_Z12_2026-12-04.md §4).** Three levers toward goal
Z12 (C1 ≥ 0.80 on fresh items, which include phrasings unseen in training by the user's decision of 04.12.2026), each with a pre-stated test and falsifier, all needing the user's decision and their own
pre-registration:
1. Train the program arm on many more wordings of each rule form, keeping a wording only if an independent formalisation of it
   is equivalent to the gold clause under differential testing; test on a new phrasing family frozen before any wording is
   generated.
2. Spend the three calls on three sampled programs and a vote instead of two repairs (a matched-budget comparison; it needs
   sampling, while goal Z12 names greedy decoding).
3. The same recipe on a larger model (Qwen3-1.7B).

*State 10.12.2026:* EI stage A on the from-scratch model is INVALID by its audit rule, and as counted expert iteration loses to SFT on gold (§2.11.5). *Added 13.12.2026:* its valid rerun EI-A1 holds H1 at the registered minimum (+2.263 points, 5 of 8 seeds) and fails H1c; more steps on gold data give +24.488 points, reported only (§2.11.5). *Added 25.12.2026:* EI stage B on Qwen3-0.6B gives reading R2: at equal total trained tokens, SFT on gold beats expert iteration by 7.373 points (p 5.2e-64, 0 of 3 seeds), with the control at the ceiling; the hand check finds no false positive, and blind_BF4 is spent (§2.11.5). Z1's bridge check was falsified and its rival-paragraph training was inconclusive (§2.12). *Added 11.12.2026:* Z1's PDR lever and span chooser were falsified, and Z1-F, clingo with a span-reader fallback, reached goal Z1 on fresh8 (670 of 800 against 639; §2.12). *Added 12.12.2026:* Z2 continues after the user's correction of 10.12.2026; sound prunes for binder-G2 pass stage 1 and the window test, which reads their gain as budget, not window, on spent sets (§2.16). *Added 26.12.2026:* two confirmatory tests on new blind sets followed. On blind_z2b (stage 2), the efficiency claim failed narrowly (median P/B 0.916 > 0.9) and the coverage claim was not falsified. On a hard stratum of blind_z2h fixed in advance, the efficiency claim was not falsified (14 of 15 tasks faster, p = 6.1·10⁻⁵, median 0.890 ≤ 0.9, no task lost), by a narrow margin. Two follow-ups on existing runs find that the prunes cost no extra memory on the development sets and, exploratory and post hoc, that on solved pairs of the stratum tasks both arms cover, P pays more time per evaluation but needs fewer evaluations (§2.16). Lever 1 met goal Z12 and lever 2 did not hold; lever 1b, a follow-up to lever 1, passed its first stage with a broken guard, and its registered repair failed another guard, which ends lever 1b (§2.11.4); lever 3 has not started. A pilot of reinforcement learning with clingo as
the reward was withdrawn before its freeze, without a scored run (PREREG_CT_Z12_RLVR_WITHDRAWN.md, 6675225f): lever 1 answers its
question more cheaply.

## References (level B unless stated)
- Kirichenko, Ibrahim, Balestriero, Bouchacourt, Vedantam, Firooz, Wilson 2023: Understanding the Detrimental Class-level Effects of Data Augmentation,
  NeurIPS 2023; arXiv 2401.01764 (abstract, §1, §5 and §6 read in the arXiv PDF, 08.12.2026).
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
- Johnson, Krishnan, Reps, D'Antoni 2024: Automating Pruning in Top-Down Enumeration for Program Synthesis Problems with Monotonic
  Semantics (Moito), arXiv 2408.15822v1 (read in full in the arXiv PDF, 24.12.2026; the quotes in §2.16 rechecked against the PDF
  text, 26.12.2026).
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
  Validity-Correctness Tradeoffs in Structured Outputs for Small Language Models, preprint, arXiv 2605.26128 (main sections). Further sources for Z1 and their reading level: research/symbolic_regression/q1/z1/LITERATURE_Z1.md. Z1-F's prior art (§2.12), read by the Z1 session on 11.12.2026 (RESULT_Z1_F.md §6): Logic-LM §4.1 and LINC's abstract, in the versions listed above.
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
