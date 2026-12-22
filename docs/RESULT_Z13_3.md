# RESULT Z13-3 — the rule path against a fair agent control

Prereg: `docs/PREREG_Z13_3.md`, frozen 780e1303 (2026-11-30, sha list `docs/PREREG_Z13_3.sha256`).
Scorer: `scripts/z13_3_score.py`, commit 466c54d5 (sha256 060647e8…7479, in `docs/Z13_3_SCORER.sha256`). It was written after the
freeze and committed before any test row existed. It passed its self-test on the pilot's known results again directly before the
scoring run (`scripts/z13_3_score_selftest.py`: PASS).

Runs (35B, one window, 2026-11-30):
- A_sql 19:00:30–19:28:24 UTC: 490 of 490 items.
- A_page 20:06:59–21:14:23 UTC: 490 of 490 items. Moved from 01.12 into the same window by the coordinator; this was a schedule
  change, not a protocol change (diary de56fa74).
- Calls: 4,585 of the 6,000-call cap, so the cap did not bind and no item is missing.

Scoring: one run at 2026-11-30 21:15:52 UTC, after both arms had finished. Before it, `sha256sum -c` passed on both sha lists and
every input hash matched the prereg. Output `score_z13_3.json`, sha256
fd24afd117a9cdb52c201545d67f3cf06406f526fc40a2b826643bf8844f4ef2. The inputs are listed at the end.

## Verdicts by the frozen rules

**Primary and C2** (paired, anchor-clustered bootstrap, 10,000 resamples, seed "z13-3-2026", two-sided 95 %):

| Line | Value | Verdict |
|---|---|---|
| C1: S_T − A_sql | +28.37 points, CI [23.49, 33.26], n = 490; S_T 490, A_sql 351 right; discordant 139 : 0, McNemar p = 2.9·10⁻⁴² | **beats** (lower bound > 0) |
| C2: S_T − A_page | +26.82 points, CI [20.80, 33.20], n = 481 (9 invalid A_page rows not scored); S_T 481, A_page 352 right; discordant 129 : 0, McNemar p = 2.9·10⁻³⁹ | **beats** |

On no item is an agent right where S_T is wrong. S_T is right on all 490 template items, as reported in RESULT_Z13_2P.

**Directional predictions per type** (secondary, no multiplicity correction; §5 rules):

| Prediction | Paired n | Difference (points) and CI | Verdict |
|---|---|---|---|
| A_sql ≥ S_T − 5, count_containers | 100 | −1.00 [−3.00, 0.00] | **met** |
| A_sql ≥ S_T − 5, count_guests | 52 | −9.62 [−17.31, −1.92] | not met |
| A_sql ≥ S_T − 5, count_stopped | 52 | 0.00 [0.00, 0.00] | **met** |
| A_sql ≥ S_T − 5, with_image (set) | 46 | −26.09 [−32.61, −19.57] | not met |
| A_sql below S_T, absence with uncovered guests | 46 (all 46 absent_unit items are in the subgroup) | −39.13 [−52.38, −27.08] | **met** |
| A_page above R_f_T, absent_unit | 39 | +2.56 [−14.29, 21.62] | not met |
| A_page above R_f_T, with_image | 46 | +4.35 [0.00, 13.04] | not met (lower bound 0, not > 0) |
| A_page below A_sql, count_containers | 100 | −1.00 [−6.00, 3.00] | not met |
| A_page below A_sql, count_guests | 52 | +7.69 [0.00, 17.31] | not met (point estimate in the other direction) |
| A_page below A_sql, count_stopped | 52 | −1.92 [−5.77, 0.00] | not met (upper bound 0, not < 0) |

**3 of 10 predictions are met.** Every type and subgroup has at least 10 paired items, so none is descriptive-only for size.

**Descriptive only, no verdict** (§5): A_sql − S_T on `node_os`, the > 2-hop type: −94.00 points, CI [−98.00, −89.00], n = 100
(A_sql 6 right, S_T 100). Its label: "descriptive: definition chosen after the pilot (§4a.1)".

**Validity (§6):**
- Invalid rows: A_sql 0 of 490. A_page 9 of 490 (1.84 %): absent_unit 7, agree 1, node_os 1. All are rows whose forced answer at
  the cap did not parse. Both arms are within 5 %.
- No round had finish = length. Largest prompt: A_sql 6,287 tokens, A_page 19,216; the context guard (110,000) never fired.
- Server record (build, slots) taken at each arm's start and end.

## Descriptive results

**C3, right per type** (S_T and R_f_T are the reused Z13-2P rows):

| Type | Items | S_T | A_sql | A_page | R_f_T | S_T − A_sql | S_T − A_page |
|---|---|---|---|---|---|---|---|
| count_containers | 100 | 100 | 99 | 98 | 98 | +1.00 [0.00, 3.00] | +2.00 [0.00, 6.00] |
| count_guests | 52 | 52 | 47 | 51 | 48 | +9.62 [1.92, 17.31] | +1.92 [0.00, 5.77] |
| count_stopped | 52 | 52 | 52 | 51 | 47 | 0.00 [0.00, 0.00] | +1.92 [0.00, 5.77] |
| with_image | 46 | 46 | 34 | 46 | 44 | +26.09 [19.57, 32.61] | 0.00 [0.00, 0.00] |
| absent_unit | 46 | 46 | 28 | 9 (7 invalid) | 8 | +39.13 [27.08, 52.38] | +76.92 [50.00, 97.78] (n 39) |
| agree | 94 | 94 | 85 (8 abstain) | 86 (1 invalid) | 79 | +9.57 [4.26, 15.96] | +7.53 [2.15, 13.98] (n 93) |
| node_os | 100 | 100 | 6 (11 abstain) | 11 (5 abstain, 1 invalid) | 34 (22 abstain) | +94.00 [89.00, 98.00] | +88.89 [81.63, 95.00] (n 99) |

Read after scoring, descriptive:
- **Where the agents lose.** Both agents are close to S_T on the counting types and lose on `node_os`, `absent_unit` and `agree`.
  A_sql also loses on `with_image`.
  - On `node_os` both agents are far below the fixed-section reader R_f_T (A_sql 6, A_page 11, R_f_T 34 of 100).
  - On `absent_unit`, A_page and R_f_T are both near 8–9 of 46. A_sql reaches 28.
- **Arms differ by type.** A_page is better than A_sql on `with_image` (46 vs 34) and on `count_guests` (51 vs 47). A_sql is
  better on `absent_unit` (28 vs 9).
- **Why they lose was not analysed here.** These rows show where the agents lose, not why. No error classes were coded; that would
  need reading the rows, and it is not part of the frozen protocol.

**How rows ended** (cap rows counted apart, §6):

| Arm | answer | cap | cap, unparsed (invalid) | three identical calls |
|---|---|---|---|---|
| A_sql | 433 | 38 (19 right, 13 wrong, 6 abstain) | 0 | 19 |
| A_page | 423 | 51 (13 right, 37 wrong, 1 abstain) | 9 | 7 |

The cap rows concentrate on the types the agents lose:
- A_sql: absent_unit 13, with_image 13, node_os 12.
- A_page: absent_unit 38 (31 + 7 unparsed), node_os 10, agree 6.

Format errors: A_sql 9 in 8 rows, A_page 1. Tool errors returned to the model: A_sql 22, A_page 10.

**C4, cost per arm** (rounds used = tool calls + format errors, on valid rows):

| Arm | Model calls | Rounds used: mean, median | Rows at 12 rounds | Seconds, total |
|---|---|---|---|---|
| A_sql | 1,913 (3.90 per item) | 2.90, 1 | 38 | 1,669.5 |
| A_page | 2,632 (5.37 per item) | 4.23, 2 | 51 | 4,036.9 |

- The counting types cost about one round with A_sql (mean 1.00–1.08) and 2.05–2.69 with A_page.
- `absent_unit` is the dearest type: A_sql 6.54, A_page 11.28 rounds on average.
- The pilot's estimate (§4a.2) was about 2,040 calls for A_sql and 2,950 for A_page; 1,913 and 2,632 were used.

## What these results do and do not say

- **What C1 says:** on these 490 template items, the rule path answers more items right than an agent with the same model, the
  same parsed facts and open-ended read-only SQL access (cap 12 tool calls). It does so by 28 points, and no item goes the other
  way.
- **"Right" is agreement with the one parser** (§7). The rule path computes the reference's own definition over the same facts. So
  a large part of S_T's 100 % is by construction. The finding is about inference over the given facts, not about factual truth.
  An independent factual check still needs its own decision.
- **The agent got what the prereg fixed**, and nothing more:
  - the schema with sample rows, error feedback, and the coverage tables made explicit;
  - one prompt, temperature 0, cap 12 (p95 of rounds plus 2 on the pilot).
  A stronger agent design (more rounds, few-shot examples, a planner) was not tested.
- **The secondary predictions mostly failed.** They came from the literature (§5). Three of ten are met, and one points the other
  way (A_page above A_sql on count_guests).

## What the literature says about this (read 2026-11-30, after scoring)

A research subagent read the sources after the scoring run. Tags:
- [full]: it read the section text.
- [abstract]: it read only the abstract.
- **Checked**: I found the figure myself in the extracted PDF text. Every other figure is as the subagent reported it.

None of this changes a verdict. It only places the descriptive losses.

**Joins and hops.**
- Evaluating NL2SQL via SQL2NL (2509.04657), Tables 5–6 [full, **checked**]. Single-shot SQL with LLaMa3.3-70B; accuracy by join count:
  - Spider: 84.31 / 65.44 / 64.29 / 80.00 % at 0 / 1 / 2 / 3 joins (n = 612 / 298 / 70 / 10).
  - Spider, paraphrased questions: 12.00 % at 3 joins.
  - BIRD: 59.51 / 56.57 / 43.44 / 35.71 %.
  - The 3-join cells have n = 10 and 14 and wide error bars.
- Falcon (2510.24762), §6.2 [full, **checked**]:
  - Accuracy by table count: 60.95 % at 1 table, 50.00 % at 2–3, 21.43 % at 4 or more.
  - The authors name "fragile join-key propagation" across longer chains.
- Both are single-shot SQL settings, not agents with a step cap. Our `node_os` collapse (A_sql 6 of 100) is steeper than either.

**Absence, "unknown" and abstention.**
- TrustSQL (2403.15879v6), Table 3 [full]: with abstention penalty c = 10, the best pipelines stay below a baseline that abstains
  on every question on three of four sets.
- Logic-LM (2305.12295), Table 2 [full]: on ProofWriter's open-world split (proved / disproved / unknown), standard prompting
  scores 35.5–52.7. A symbolic-solver pipeline scores 58.3–79.7 with the same models.
- AbstentionBench (2506.09038) [abstract]: reasoning fine-tuning degrades abstention by 24 % on average.
- No text-to-SQL breakdown for NOT IN / NOT EXISTS / anti-join questions was found.

**Step caps and repetition.**
- AgentBench (2308.03688), §4.3 and Table 4 [full]: "Task Limit Exceeded" is the predominant failure cause. Its share is 67.9 %
  on the knowledge graph task but 8.0 % on the database task, where invalid format leads (53.3 %).
- Budget-aware tool use (2511.17006) [abstract]: "simply increasing the tool-call budget fails to improve performance".

**A logic-program path against an LLM SQL or tool agent on the same data: still none found** (as in §2 of the prereg). The
closest is DatalogBench (2609.37233) [abstract]: text-to-Datalog, with no SQL comparison.

**Reading (a hypothesis, not tested).**
- The two types where both agents lose most fit two documented weaknesses:
  - multi-hop join chains (Falcon, SQL2NL);
  - answering "unknown" or abstaining (TrustSQL, Logic-LM's open-world split).
- Many of the losing rows hit the cap. AgentBench and the budget-aware study suggest that a larger cap alone would not close the
  gap.
- Testing this would need its own prereg (for example, a cap sweep or an error coding of the rows).

## Limits, named

- One model (the 35B, speculative decoding as in Z13-2P), one run per arm, no repeat record.
- Templated items only; the paraphrase levels of Z13-2P were not run with the agents.
- Facts, references and A_sql's data come from one parser (§7).
- The `node_os` line is descriptive: its hop definition was chosen after the pilot (§5).
- The secondary predictions have no multiplicity correction.

## Not done yet

- Literature read after scoring: done (section above); it changes no verdict.
- An error analysis of the agents' wrong rows by type. It needs its own plan, because it reads row content.
- Deleting the read-only production copy `vi-prodcopy-2311` with its SHA256 kept. Z13-3 has ended, so this is due now.

## Inputs (sha256)

- Z13-2 items `test_items.jsonl`: b643311c9a02b4025bb9ba8b09e059a29f09c9fda67fbff1b812ab50cfcfcd54
- Order `test_items_order.jsonl`: 13ac35edf08e9e17b3261ec28474330d6f98ed632121d292bef8542df4166983
- A_sql facts `facts.sqlite`: b805d0fe8bd2bb1bd8e43dea4565bcd35e2673e25f39aeaea31c7bf313f2064a
- Reused rows:
  - `test_s_t.jsonl` 53b1720106e0bac27b8fd1cd296944d8e0b710e8bfbe27d122cb99d377d38c16
  - `test_rf_t.jsonl` e4a0acf5f13ef1a6a8b44e8e866f3312883b220085511eba3d731683b0b358a2
- New rows:
  - `test_sql.jsonl` 15c0258b81e4b4d22001c187c5d08f7fbf479d64a493c6d2818b6075a1f67824
  - `test_page.jsonl` 2c5320cee85989db10d21c247169a1ae0cead2123d345d99e8064d5eec020bf5
- Score `score_z13_3.json`: fd24afd117a9cdb52c201545d67f3cf06406f526fc40a2b826643bf8844f4ef2
