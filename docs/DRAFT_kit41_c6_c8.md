# DRAFT (not frozen): candidates 6–8, a new kit after kit40

Status: draft for the coordinator, 02.12.2026. **Not a prereg.** Nothing is built and nothing is trained.
- The user approved candidates 6, 7 and 8 on 02.12.2026 (RESEARCH_kit40_after §5).
- C1–C3 (RESULTS_kit40_posthoc) shaped them as described below.
- Each gets its own frozen prereg before any data.

Measured costs this rests on (RESULTS_kit40, RTX 3060):
- one seed of the kit35 recipe trains in 7.5–7.6 h (sft about 2.1 h, logic about 5.4 h);
- a reader pass takes 5.8–7.0 s per item;
- a full pass takes 21–25 s per item.

## C8 first: a seed-selection rule, tested without new training

**Why first.** It needs no training. The five kit35-recipe adapters already exist: run35, run35s43, s44, s45, s46.

**Question.** Can a frozen literal validation set, made **before** the rule is applied, reject a seed like s45? C3 showed that s45
reads the unseen verb "opposes" as support (97/97). A validation set built from the training render table would pass it.

**Design.**
1. A new run of an independent sampler, the same process as kit40 (SPEC_kit40_sampler: an agent that never sees the model, the
   training data or the earlier tests). It writes two literal sets of 160 worlds each, one sentence per fact, in its own wording:
   **V** (validation) and **T** (test), from different worlds.
   - The spec asks for varied wording "including verbs of support and opposition the reader may not have seen".
   - It does **not** name "opposes". Naming it would turn the test into a check of a known gap.
2. The rule is frozen in the prereg before any answer. A seed is **accepted** if its facts_exact on V is ≥ 0.85 (the kit40 A1 bar,
   136/160).
3. All five adapters answer V and T in reader mode: 5 × 320 × ~6.5 s, about 3 h on the 3060.
4. **Prediction:** every accepted seed reaches ≥ 0.85 facts_exact on T, and every rejected seed stays below it there.
   - It is scored as a 2 × 2 table (accept/reject × pass/fail on T).
   - It is "confirmed" if no seed falls off the diagonal.

**Named limits.**
- Only 5 seeds, so this shows whether the rule can work, not how reliable it is.
- The seeds were trained before the rule. That is fine for a selection rule, because selection happens after training anyway.
- C3 already told us s45 has a gap. The test is fair only because V and T come from a blind sampler that does not target
  "opposes".

## C6: counterfactual-block rows (FRODO 2402.13950 §3.2)

**Question.** Training never rewards following the Facts block when the block and the prompt disagree, because every kit35 row
pairs the world's own block with its verdict. Do rows whose block is changed by one atom, with the solver's verdict *on that block*
as the target, make the verdict follow the block?

**Rows.**
- For a share of the logic-stage training worlds, the block gets one-atom changes of the C4 kinds: polarity flip, drop, author
  swap.
- The target is the seed's trace and verdict on the changed block.
- FRODO's loss is −log P(y_l | x, r_l): the counterfactual steps r_l are **conditioned on, not trained**. So the changed block must
  be a **masked** prefix of the assistant turn. Otherwise the model learns to *write* wrong blocks.

**Design decision needed (Q1).** The kit's `training_runtime.py` masks only user text and earlier assistant turns (line 60: "Each
SFT assistant turn is a complete target").
- **(a)** Add a masked assistant prefix: one row field, the audit extended, tests in `tests/test_training_runtime*`. This changes
  vi-mcp code, with its own commit and tests. Recommended.
- **(b)** Put the changed block into an earlier assistant turn followed by a short user turn. No code change, but it is a different
  conversation shape from inference.

**Arms and seeds.**
- The kit35 recipe plus counterfactual rows, 3 seeds: about 23 h of 3060 time.
- The control is the existing s44, s45 and s46 (same recipe, same GPU, same kit except the new rows).

**Tests.**
- C4's frozen items (follow rate on H-mut and L-mut).
- kit40 L/H world_exact (does accuracy fall?).

**Pre-stated expectation.** RESEARCH_kit40_after §5.6: if the prompt shortcut is what makes arm 1 beat arm 2 on H, arm 1's H
accuracy may drop. That is a hypothesis to test, not a reason against the arm.

## C7: multi-fact render rows with a held-out construction

**Question.** C2 showed that F2's semicolon lists under a topic header lose 0.13–0.32 of their facts, while ", and" pairs lose
0.014. Do training rows with several facts per sentence fix multi-fact reading on a construction *never trained*?

**Rows.** Training situations with 2–3 facts per sentence, in constructions that are **not** F2's ("On statement sN: …; …") and not
F4's ("There is …, and there is …"). Examples: relative clauses ("instance w, who made s1, argues against s2"), "both … and …", and
participial lists.

**Test.**
- kit40 F2 and F4 H items. Both are held out, because the training constructions differ and kit40's sampler is independent.
- The literal set T from C8, as the no-harm control.

**Arms and seeds.**
- The kit35 recipe plus multi-fact rows, 3 seeds: about 23 h.
- The control is again s44, s45 and s46.

**Named limit.** The construction list is written after F2 was seen, so "held out" holds for F2's form, not for the idea of several
facts per sentence. A blind third family from the C8 sampler run would be the cleaner test. That is Q3.

## Questions for the coordinator / the user

- **Q1** (C6): masked assistant prefix in `training_runtime.py` (a, recommended) or the two-turn workaround (b)?
- **Q2:** C6 and C7 as separate arms (2 × 3 seeds, about 46 h of 3060 time, recommended: each effect can be read on its own), or one
  combined arm (about 23 h, confounded)?
- **Q3:** should the C8 sampler run also produce a blind multi-fact family as C7's out-of-design test, and C5's? That would cost one
  more sampler pass and would close the in-sample limit C5 named.
- **Order:** recommended is C8 (inference only, about 3 h) → C6 → C7. Each with a frozen prereg before any data, and the TASK into
  vi-ft-kits only after the coordinator has the prereg sha.
