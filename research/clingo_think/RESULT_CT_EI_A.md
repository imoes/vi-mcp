# Result of EI stage A: INVALID by the audit rule; H1 does not hold and would not pass anyway

**In short:**
- **INVALID.** By the frozen invalidity rule of PREREG_CT_EI_A.md §4 (9bee361f…, frozen at a41e7018), the run is **INVALID**:
  471 of the 23,070 kept self-generated programs fail the independent audit, against a limit of max(5, 0.5 %) = 115.35. It is
  reported as a verifier-gap case.
- **H1 (b against a) does not hold, and would not pass anyway:**
  - the pooled difference is **−9.85 points** (b only 92 items, a only 1,077 of 10,000, exact sign test p < 10⁻⁸);
  - b is strictly ahead in **1 of 10** seeds;
  - falsifiers 1 and 2 hold, falsifier 3 does not (confident-wrong difference +0.14 points).
- **H1c (c′ against b)** is **not tested**, because H1 does not hold (frozen order).
- **Reported only, not decisive:** the strata, pass@8 and the sample entropy.

**Counting:**
- The coordinating session (d3) counted first with the frozen ei_a_score.py (4210e8ad…): exit 0, empty stderr, output
  ei_a_coord.json sha256 82ba04ad9cef177e1184f94a24a63a3bdc427f974823a5ec8dc05fa20a58f0f9.
- af then recounted with the same command and inputs, 2026-12-10 20:44–22:04:53Z (date -u). It gave the same sha256,
  byte-identical, sent to d3 before it was read; d3 checked both with sha256sum at 22:06Z.
- Inputs: blind_A13 58a5a18a…, train_A13 7cc3912f…; the results are vi-ft-kits f2b0e5a, ct-ei-a-3060, SHA256SUMS 142/142 OK
  (that file 000daa63…).
- The run (3060, run_ei_a.log): 2026-12-10 09:38:49Z to the last seed's end at 19:23:12Z. All ten start checkpoints passed their pin
  (no skip in the log). The token match of arm a is within 0.05 % in every seed (train_stats.json).

## Greedy accuracy on blind_A13 (1,000 per seed; the primary metric)

| seed | start | a (SFT on gold, token-matched) | b (EI, 2 rounds) | c′ (EI + variants) | b only / a only |
|---|---|---|---|---|---|
| s0 (weak) | 0.389 | **1.000** | 0.869 | 0.858 | 0 / 131 |
| s1 (weak) | 0.091 | 0.112 | 0.111 | 0.089 | 90 / 91 |
| s2 | 0.998 | 1.000 | 1.000 | 0.997 | 0 / 0 |
| s3 | 1.000 | 1.000 | 1.000 | 1.000 | 0 / 0 |
| s4 | 0.950 | 1.000 | 0.998 | 0.995 | 0 / 2 |
| s5 | 1.000 | 1.000 | 1.000 | 1.000 | 0 / 0 |
| s6 | 0.999 | 0.999 | 1.000 | 1.000 | 1 / 0 |
| s7 | 1.000 | 1.000 | 1.000 | 0.999 | 0 / 0 |
| s8 | 1.000 | 1.000 | 1.000 | 1.000 | 0 / 0 |
| s9 (weak) | 0.129 | **0.977** | 0.125 | 0.146 | 1 / 853 |

**Strata (reported only):**
- weak {s0, s1, s9}: b − a = −32.8 points (91 against 1,075);
- strong: −0.014 points (1 against 2).

**pass@8 (200 items, reported only):** s1 a 0.675, b 0.560; s9 a 0.995, b 0.65; every strong seed 1.0 in every arm.

**Token entropy of samples (reported only):**
- the trained arms are narrower than start on every seed, a the most (s0 start 0.0144, a 0.0007, b 0.0045);
- s1 and s9 stay the widest (b 0.028 and 0.020).

## What the numbers say, and what they do not

- **(b) does not collapse against its start; (a) jumps.**
  - s9: start 0.129, b 0.125, a 0.977.
  - s0: start 0.389, b 0.869, a 1.000.
  - On the seven strong seeds every arm is at the ceiling.
  - So H1 fails because the control is very strong on two of the three weak seeds, not because EI harmed the model.
- **The ceiling was expected.**
  - P3 measured two seeds, s1 (weak, greedy 0.10 on 100 A13 questions) and s4 (strong, 0.93). The band qualified on their
    median (0.515).
  - On the blind set the same two seeds start at 0.091 and 0.950. The seven strong seeds are the ones with published testI
    counts of 285–300 of 300.
  - PREREG_CT_EI_A §4 named this risk before the data ("the seven strong seeds have little room").
  - The diagnosis below (D2) checks that blind set, checkpoints and decoding are the same.

## Diagnosis (post hoc, read-only on the existing files; asked for by the coordinator; decides nothing)

**D1. The 471 audit failures** (ei_a_audit_diag.py; results_ei/ei_a_audit_diag.json; 6 CPU processes, 22:06–22:19Z).

- **Count:** the rerun of audit() on all 23,070 kept programs finds the same 471 failures as the frozen count. verify() still
  accepts all 471, so the result is deterministic.
- **Per seed (b / c′):**

  | s0 | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 |
  |---|---|---|---|---|---|---|---|---|---|
  | 2 / 20 | 34 / 35 | 32 / 27 | 22 / 14 | 41 / 42 | 12 / 15 | 60 / 65 | 11 / 13 | 8 / 7 | 4 / 7 |

  So 226 in b and 245 in c′, of 11,546 and 11,524 kept. Every seed has some; strong seeds have as many as weak ones.
- **Kinds** (rule-level difference to G after renaming variables):
  - **349 of 471:** a rule of G stands under the wrong head. The same body is "missing" under one relation and "extra" under
    another, mostly a distractor that the answer rule never uses.
  - **62:** one rule changed (for example the filter q1 instead of q2).
  - **60:** mixed; 2 of these also change the answer rule.
  - Every failure is "answer set differs"; none is an error, unsat or timeout.
- **Five examples** (seed, arm, question: what the program does):
  1. s0 b A13-524: s27 filters with q1 where G filters with q2.
  2. s0 b A13-812: G's inverse rule s65(X,Y) :- p3(Y,X) is written under s44, so s65 loses one of its two branches.
  3. s6 b A13-509: the inverse rule of s27 is written under s51.
  4. s2 c′ A13-403: the filter rule of s82 is written under s37.
  5. s3 c′ A13-956: the copy rule of s74 is written under s27.
- **Mismatch between code and audit, or a model gap?** It is a gap in the verifier's test coverage, not a code mismatch.
  - verify() and audit() compare the same way; they differ only in the fact sets.
  - Measured on 200 training questions (results_ei/ei_a_oracle_strength.json): **86.2 % of verify()'s 20 sparse fact sets give
    the gold program an EMPTY answer set** (3,448 of 4,000), against 35.2 % of audit()'s dense sets (14,095 of 40,000).
  - A program that also answers nothing agrees trivially. So verify() checks only about 2.8 informative fact sets per question,
    and a rule under the wrong head, or a missing branch, rarely changes a non-empty answer there.
  - The model produces wrong programs that a weak oracle accepts. This is the class EvalPlus measured for code (arXiv 2305.01210,
    §1, Table 2: 9.6 tests per task, against 764.1 in the extended set, which lowers pass@k by up to 19.3–28.9 % relative).
  - The verifier's name for this rule, "perturbed variants", promised more than 20 mostly empty sets deliver.
    **Correction to PREREG_CT_EI_DRAFT §3 and §10:** the "20 fact sets" were not 20 informative tests.

**D2. The ceiling: same blind set, same checkpoints, same decoding.**

- **Blind set:** the 3060 used blind_A13.jsonl, sha256 58a5a18a…, identical to the sealed file (~/Dev/data/ct/ei/blind) and
  to the frozen pin.
- **Checkpoints:** all ten passed the pin check in run_ei_a_3060.py (the log shows no mismatch or skip). They are the
  P7-reproduced G_sN.
- **Decoding:** ei_sample at T = 0, which is gpt.greedy token for token (test_ei_sample.py). Budget 2 × max(max_target, the
  longest gold G of the training and blind questions). No eval output hit the budget.
- **Eval files:** eval_start s0 446d51f8…, s1 1e89a368…, s4 e3a70a25…, s9 f8b02d69….
- **P3 against the blind set:**
  - P3 used other questions of the same band (p3a_questions.jsonl, bbafdcf5…), with 100 per band and seeds s1 and s4 only.
  - P3 greedy: s1 0.10, s4 0.93. Blind start: s1 0.091, s4 0.950. They agree.
  - The "median 0.515" was the median of one weak and one strong seed. The other seven seeds were never measured in P3. By their
    published testI counts (285–300 of 300) they were expected to be strong, and they are (0.998–1.000).
- **Conclusion:** the P3 rule with two seeds hid that A13 has room only in three of ten seeds. That is a design flaw of P3
  (the median over one weak and one strong seed), not a data error.

**D3. Arm b on s0 and s9: not a collapse of b, but a jump of a.** All of this is read from train_stats.json and the logs; the
causes are Hypothesen.

- **b against its own start:** s9 0.129 → 0.125 (unchanged), s0 0.389 → 0.869 (up). b does not collapse against its start;
  a jumps (s9 → 0.977, s0 → 1.000).
- **The difference in the final weights:**
  - b's final model b2 is trained from G_sN for 1,000 steps (reset);
  - a's final model is trained from G_sN for 2,000 steps (1,999 to 2,006): the token match is to b1 **plus** b2, as frozen.
  - So a's final weights saw twice the steps of b's.
- **Losses at the end** (train_stats.json):
  - s9: b2 0.0174, a 0.0026; s0: b2 0.0015, a 0.00009. For comparison, the strong seed s4: b2 0.0021, a 0.0002.
  - The start checkpoints ended S1A with high loss on the weak seeds (G_sN.train.json at step 4,999: s1 0.040, s9 0.018,
    s0 0.013, against s4 0.002).
- **The data were not worse:**
  - b's kept programs pass the verifier, and their audit failure rate is low (s9 4 of 967).
  - b2's data on s9 cover 940 of the 1,000 questions, against all 1,000 gold for a.
- **Hypothese (untested):**
  - The weak seeds stop in an undertrained state. Twice the steps of continued training brings s9 to the strong seeds' loss and
    accuracy, while 1,000 steps do not.
  - s1 does not jump even under a (0.112; a's loss 0.022), so step count is not the whole story.
  - Separating "steps" from "gold against own programs" needs an arm a with 1,000 steps. That would be a new run and needs the
    user.
- **Design lesson for stage B:**
  - Token-matching to the SUM of reset rounds gives the control twice the final-model steps.
  - No primary source we read sets the rule. STaR, ReST and ReST-EM match data or samples; Havrilla et al. match rollouts
    (literature check below).
  - A clean design reports both matches, or matches the final model's steps and reports the summed cost.

## After-result research (primary sources read 10.12.2026 by a research subagent, pdftotext full text or named sections)

- **STaR** (arXiv 2203.14465):
  - Fine-tuning restarts from the original model each round "to avoid overfitting" (§3.1).
  - False positives ("correct answer despite incorrect reasoning") are described, not counted (§4.4, §5, App. G).
  - Training steps per round grow by 20 % (§4.1); the baseline is matched by "Train Data Used (%)" (Table 2).
- **ReST** (arXiv 2308.08998): does not reset. Repeated Grow steps overfit the learned reward model: "one Grow step is the best
  option when considering human evaluation scores" (§5). This is the same mechanism as a weak oracle being exploited.
- **ReST-EM** (arXiv 2312.06585):
  - Fine-tunes from the base model each iteration (§3).
  - "exceeding a couple of iterations … leads to diminishing improvement … potential overfitting" (§1); APPS regresses in
    iteration 2 (§5.1).
  - Rationalization was dropped because it raised false positives (§4).
- **EvalPlus** (arXiv 2305.01210): a weak test set accepts flawed programs. 80× more tests lower pass@k by up to 19.3–28.9 %
  relative (abstract, §3). This is the code analogue of D1.
- **Havrilla et al.** (arXiv 2403.04642):
  - Expert iteration plateaus after two iterations from SFT (Fig. 2) and "fail[s] to explore significantly beyond solutions
    already produced by SFT models" (abstract).
  - pass@96 barely moves (§4.1). "models with worse generalization engaged in less diverse exploration" (§4.3).
  - The data accumulate over rounds (Dᵢ = Rᵢ ∪ Dᵢ₋₁), as our keep rule did.
- **Model collapse:**
  - Shumailov et al. (Nature 2024, arXiv 2305.17493): the tails vanish under indiscriminate recursive training; keeping 10 %
    original data limits the damage.
  - Alemohammad et al. (arXiv 2307.01850): selection bias keeps quality but drains diversity faster.
  - Both are unfiltered and verifier-free settings, so they do not explain this result by themselves.
- **Compute matching on the final model's steps:** no primary source found (searched the papers above plus a web search). Our
  choice in D3 is therefore a design question, not a known rule.

## What it means

- **Shown:** on the in-distribution band A13, expert iteration with a 20-set equivalence check does not beat SFT on the code's
  gold programs at summed-token parity. On seven of ten seeds there was nothing to gain (ceiling). On two weak seeds, the
  longer-trained control on gold wins by far.
- **Shown:** the verifier's equivalence check is weak on this task family. 86 % of its fact sets are uninformative, and 2.0 %
  of the kept programs are wrong (471 of 23,070). By the frozen rule the run is INVALID.
- **Not shown:**
  - that EI helps or hurts once the oracle is strong;
  - whether the steps or the data decide D3;
  - anything about depth 4 or more, or about Qwen (stage B).
- **Next, by the prereg (§4):** the verifier is fixed by an amendment before any rerun. Concretely, an informativeness floor:
  a fact set counts only if the gold answer is non-empty, with a minimum number of such sets. Any rerun, and stage B's design,
  need the coordinator's check and the user's decision.
