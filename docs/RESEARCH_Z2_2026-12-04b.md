# Z2 research note 2 (2026-12-04): four candidate levers, their evidence, and the one with a real chance at 35/40

**Correction (2026-12-04, after 09:05Z):** the teacher called "the 27B" in this document is the 177B model Qwen3.8-Flash-Next (UD-IQ4_XS, 176.9 B parameters), served under an alias named 27B. No number changes. Evidence and scope: docs/CORRECTION_Z2_TEACHER_SIZE.md.

Written by strand 72 after the user's decision "research and keep trying". The coordinating session relayed it; received at
07:55:22Z (date -u). Exploratory: nothing here is a registered test. It follows RESEARCH_Z2_2026-12-04.md (74496c05), which found
the oracle over the five registered arms at 29/40 and bounded a complete 27B run at about 34.

## 1. The arithmetic every lever must pass

- Z2 counts the tasks where the arm's median over seeds 0–9 is below gp2 U's median. Ties do not count. Every teacher call is one
  evaluation. The teacher's inference cost is outside the measure (PREREG_Z2_HY §3).
- On g8h, 4 tasks are solved by no method we have: gp2, binder-G2, either teacher at K = 8, or the repair. They are
  dye_workshop_orders, grant_fundable, space_station_escape and standards_citations, all kind c. So 36 is the practical ceiling,
  and 35 allows exactly one more loss.
- So a lever "with a real chance" must win almost every other task in **one** registered arm. An oracle over arms does not count.

## 2. New descriptive evidence: combining the two teachers' samples (z2/explore_z2_union.py)

- **Unit:** the pairs on which the stopped 27B run (T.jsonl) is complete: 8 rows, or a verified row. Every task has 6 or 7 such
  seeds, from seeds 0–6: 24 tasks with 6 seeds, 16 with 7.
- **Why the arms can be computed:** every sample is an independent call with a fixed sampling seed. So an arm that interleaves the
  two models is determined by each model's first verified index. The binder-G2 fallback values exist for all 400 pairs, and the
  repair values for the 196 pairs the 35B failed.
- **Run:** twice at 08:02:44Z with identical output (sha256 54ec54af…0386, local `~/Dev/data/z2/score/union.1.json`); script sha256
  in §6.

| arm (on the common seeds) | tasks with median < G (same seeds) | bootstrap P(count ≥ 35) | 5 / 50 / 95 % | mean teacher calls per pair |
|---|---|---|---|---|
| T35+B (35B, then binder-G2: the registered TB) | 27 | 0.000 | 26 / 27 / 29 | 5.07 |
| T35+RB (35B, then repair and binder interleaved) | 28 | 0.000 | 27 / 28 / 30 | 5.07 |
| T27+B (27B, then binder-G2) | 34 | 0.138 | 32 / 34 / 35 | 3.86 |
| **U16+B** (27B#1, 35B#1, 27B#2, … 16 calls, then binder-G2) | **35** | **0.369** | 32 / 34 / 35 | 6.39 |
| U16+RB (U16, then repair and binder interleaved) | 35 | 0.368 | 32 / 34 / 35 | 6.39 |
| U8+B (4 + 4 samples interleaved, then binder-G2) | 35 | 0.279 | 32 / 34 / 36 | 3.92 |

- **How the bootstrap works:** per task, it draws 10 of the common seeds with replacement. The draw is paired, the same for the arm
  and for G. It uses 2,000 replicates with random.Random(72).
- **Comparing against all 10 G seeds** instead of the same seeds gives the same counts (union.1.json, `wins_vs_G_all_10_seeds`).
- **Consistency check:** T35+B gives 27 on the common seeds. The registered TB gave 28 on all 10 seeds (RESULT_Z2_HY §1).
- **What the union adds over the 27B alone:** magazine_missed_issues. Its U16 median is 6 against G 2,302 on the same seeds (1,056.5
  on all 10). On its 6 common seeds (0–5), the two models verify on different seeds: the 35B on seeds 0 and 4, the 27B on seeds 1 and
  5. The union solves 4 of 6 (values 3, 3, 4, 8, C, C). Neither model alone gets more than 2.
- **What the 27B adds over the 35B:**
  - the cheap tasks kite_flying_days, origami_easy_folds, encyclopedia_mutual_links, soap_allergen_labels and lighthouse_relief,
    where the 27B often verifies at sample 1;
  - consent_data_flows;
  - ice_sculpture_rivals.
- **What stays lost under every arm:**
  - the 4 tasks no method solves;
  - amusement_ride_access. Binder-G2 needs 127 evaluations against G's 122 on the same seeds, and neither teacher verifies there.
- **Limits:**
  - This is post hoc on g8h, whose results we have read: it chooses the lever, it does not test it.
  - It covers 6–7 seeds per task, not 10.
  - The bootstrap resamples only those seeds, so it cannot see seed effects outside them.
  - U16+RB uses the repair results seeded with the 35B samples only. That is a proxy; the U16+B row needs no proxy.

## 3. Primary sources, read for this note (2026-12-04, by fetch, quotes from the HTML full text)

| source | what it says | bearing on Z2 |
|---|---|---|
| **Olausson et al.**, "Is Self-Repair a Silver Bullet for Code Generation?", ICLR 2024, https://arxiv.org/html/2306.09896 | §3.2: a repair tree is compared with "k=\|programs(T)\| i.i.d. samples" (budget = program samples). Abstract: "when the cost of carrying out repair is taken into account, performance gains are often modest … and are sometimes not present at all". §1: "pass rates are higher or equally high with i.i.d. sampling (without repair), especially when the budget is small". §4.1: "On APPS, only GPT-4 significantly benefits … both Code Llama and GPT-3.5 mostly lag behind or match their baselines". §4.1: "the most important factor … is the diversity of the base samples that are generated up-front, rather than the diversity of the repairs". §4.3, Table 1: repair success with GPT-4's feedback 33.3 %, with human feedback 52.6 %. | Z2 counts every call, which is exactly their matched-sample budget. Our budget is small (8–16 calls) and our models are local, which is the regime where repair did not beat resampling. Their strongest lever is diversity of the first samples, and a second model is a direct source of it. |
| **Chen et al.**, "Teaching Large Language Models to Self-Debug", ICLR 2024, https://arxiv.org/html/2304.05128 | §5: at most 10 turns, "successful debugging processes mostly end within 3 turns"; §5.2.1: one turn usually suffices. Table 2, MBPP: StarCoder (15.5B) 47.2 → 53.2 with trace feedback, Codex 61.4 → 70.8. §5.2.1, Spider: self-debugging on greedy output "matches the baseline accuracy using 16 samples". | Gains are against greedy or reranking baselines, not against independent samples at a matched call count. For an open model the gain is about 6 points. This is weaker evidence than Olausson for our counting. |
| **Brown et al.**, "Large Language Monkeys", arXiv 2407.21787, https://arxiv.org/html/2407.21787 | §3.1: coverage ≈ exp(a·k^b), often log-linear in k. §2.3, Table 1: DeepSeek-Coder-V2 with 5 attempts solves 29.62 % of SWE-bench Lite against GPT-4o's 24.00 % with 1, at under a third of the price. §5: "all attempts … are generated independently … using the exact same prompt"; temperature is "the sole mechanism for creating diversity". §6 cites ensembling only as prior work. | Supports more independent samples from a cheaper or other model when a verifier exists, as ours does. **No source we read measures mixing two models' samples**: the union lever rests on our own g8h numbers (§2). |
| **Li, Parsert, Polgreen**, "Guiding Enumerative Program Synthesis with LLMs", CAV 2024, https://arxiv.org/html/2403.03997 | §5.1: pCFG weights count full production rules in the LLM's derivations, smoothed (§5.3, γ = 0.4). Table 1 (609 SyGuS benchmarks): LLM alone 49.8 %; A\* 50.7 %; A\*-pCFG-synth 52.9 %; the union LLM ∪ A\*-pCFG-synth 80.1 %; cvc5 68.1 %. §7: pCFG guidance "barely increases the number A∗ can solve". | A rule-structure prior is a small lever for a strong enumerator (+13 benchmarks of 609). The large gain is the union of two complementary solvers, the same shape as §2. |
| **Probe**, Barke, Peleg, Polikarpova, OOPSLA 2020, https://arxiv.org/html/2010.08663 | §5.3: p(R) = p_u(R)^(1−Fit)/Z from partial solutions; §5.4: a cycle limit of 6·C, and a restart after every update. §6.2: on Circuit "Probe performs worse … the Circuit grammar is very small", slowed by "the restarting overhead". | g8h's binder vocabulary is 2–4 inputs (RESEARCH_Z2_2026-12-04 §2). Probe's own evidence says restarts cost more than they save on very small grammars. |
| Luby, Sinclair, Zuckerman 1993; Gomes & Selman 2001 (restart and portfolio theory) | **Not read.** The open copy tried answered 404, and no other primary copy was reached. | Not used. The repair-and-binder interleave below is measured on our own data instead. |

## 4. The four candidates, ranked

| # | lever | evidence | expected gain on g8h (descriptive, §2) | counting in Z2 |
|---|---|---|---|---|
| **1** | **combine the 27B and 35B samples, interleaved, 27B first (U16+B)** | our g8h numbers (§2); Olausson §4.1 (diversity of the first samples); Li et al. Table 1 (union of complementary solvers) | 27 → 35 against T35+B on the common seeds; P(≥ 35) ≈ 0.37 (bootstrap, Schätzung) | each call is 1 evaluation; the fallback pays 16 before the binder |
| 2 | ALBI-style failure feedback (a counterexample after a failed sample) | ALBI: frontier models only, no one-shot control (RESEARCH_Z2_2026-12-03 §2); Olausson: no gain at small matched budgets for GPT-3.5 or CodeLlama | **not estimable without new calls.** The only place it could add beyond lever 1 is the 4 tasks no method solves. On g8e they were near misses or missing concepts (RESEARCH_Z2_2026-12-03 §2). | a feedback call replaces an independent sample at the same price |
| 3 | teacher on the full vocabulary with a rule-structure prior (clause shapes, not predicate presence) | Li et al. §7: barely helps A\*; HySynth §4.3: a guide is only as good as its samples | at most 1 task: amusement_ride_access, if the prior saves at least 6 of binder-G2's 127 evaluations. No other loss is a binder-cost loss. Unbuilt. | binder evaluations as before |
| 4 | budget allocation between fallbacks (Probe-like; here repair and binder interleaved) | Probe §6.2: restarts hurt on very small grammars | +1 over T35+B (ice_sculpture_rivals); **0** over U16+B | binder plus repair evaluations |

- Levers 2 to 4 do not reach 35 on their own. Lever 1 reaches 35 in the point estimate, which is exactly the ceiling minus one.
- **Hypothese:** lever 2 is the only candidate for the 4 tasks no method solves. If it worked there, it would lift the ceiling
  above 36. It needs its own development round on development tasks first. It is not part of the draft prereg.

## 5. What a test of lever 1 must look like

- **Not on g8h.** The U16+B count on seeds 0–6 is already known (35). Completing the 27B run on seeds 6–9 (144 pairs) would add 3
  seeds to a result we have read: that is a replication of a few seeds, not a test of the count.
- **A new blind set (g8i)**, with the same brief and every arm run on it, gp2 included. That costs a new author run, about 22 CPU-h of
  gp2, about 6 CPU-h of binder, and about 3,600 teacher calls. The call count is a Schätzung: 400 × (3.86 + 5.07) calls to each
  model's first verified sample.
- **The risk is named in advance:** the set's count of tasks no method solves decides the ceiling. g8e had 7 tasks of that class,
  and g8h had 4. With 6 or more, 35 is impossible for any arm, and the result says so (as W1, a descriptive line).
- The draft prereg is docs/PREREG_Z2_U_draft.md.

## 6. Files

- research/symbolic_regression/z2/explore_z2_union.py:
  - sha256 cfe1a3cec1d1b78cb994d2daf2c471c5a17eb22a56ae52126c4d58e2664a9ec6;
  - standard library plus score_portfolio (gval, CENSOR);
  - reads only our outputs and prints no program text;
  - run twice at 08:02:44Z, identical output 54ec54af…0386.
- Read, not changed: T.jsonl (27B, 991 rows), T35.jsonl (35B, 2,003 rows), the TB, TR and gp2U result files.
