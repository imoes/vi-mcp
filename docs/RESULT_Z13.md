# RESULT Z13 — the model reads the question, clingo reasons over the candidates' facts

Prereg: `docs/PREREG_Z13.md`, frozen 27.11.2026 07:19:30 UTC at commit 59ae30d (`docs/PREREG_Z13.sha256`: the prereg and the six
pipeline files; `sha256sum -c` passed at the start of the test run). Test run 27.11.2026 07:25:38–11:59:42 UTC. Aggregates (counts
only, no names): `research/z13/test_score.json` (frozen scorer), `research/z13/test_oracle.json`, `research/z13/test_describe.json`
(descriptive script added after the freeze, see "Deviations and notes"), `research/z13/test_copy_rows_delta.json`.

## Verdict

**H1, H2 and H3 hold on the test set.** Translating the question into one goal atom and letting clingo answer over the K = 4
candidates loses nothing against today's retrieval (both@4) and guesses nothing: 691 of 844 right in both, 0 wrong, every other
question an abstention with a named missing fact. The 27B model translated all 844 test questions right in the first round, with
and without the grammar.

What this shows, and what it does not (as stated in PREREG §1/§5 before any data): on this question family each answer is a
single-hop lookup after retrieval, and the oracle-goal ceiling at K = 4 equals both@4. The result shows that the chain retrieval →
goal → rules works without loss and without guessing on template questions. It cannot show that rules beat ranking, and it does
not test reading (facts and reference come from the same parser).

## Data

- Test questions `z6_test.jsonl` (846 questions, 141 VMs, sha256 88cbd911…), VM-disjoint from development.
- One production copy, approved by the user through the coordinator (27.11.2026, "Ja, Kopie erstellen (Empfohlen)"), made
  07:22:30 UTC, sha256 97133081…; deleted 12:00:35 UTC, with a KEEP_SHA256 file on the analysis host.
- Facts: the fixed vi-facts `kb_pages` rules over the copy, opened read-only. Output **byte-identical** to the 22.11 snapshot used
  on development (kb.lp sha256 0dd7f508…, 29,881 facts, 590 inventory pages): the inventory pages did not change between 22.11
  and 27.11. Development and test therefore share the fact base; they differ in questions, VMs and searches.
- Searches: release-0.72.0 `scripts/anchor_eval.py search` (unchanged against the release), 4 passes, 844 of 846 valid
  (0.24 % invalid; limit 5 %, PREREG §7). Reference drift: 0.

## Hypotheses (frozen scorer, `research/z13/test_score.json`)

| | criterion | test | holds |
|---|---|---|---|
| H1 | answer-right(Z4) − both@4, lower bound of the 95 % VM-clustered bootstrap CI > −2.0 points | 691 vs 691; 0 / 0 discordant (McNemar p = 1.0); diff 0.00 points, CI [0.00, 0.00] | yes |
| H2 | wrong ≤ 1 % and one-sided 95 % Clopper–Pearson upper bound ≤ 2 % | 0 / 844 wrong; upper bound 0.35 % | yes |
| H3 | every non-answer has a named state; every unknown names its missing fact | 0 unexplained of 153 (K = 4) and 133 (K = all) abstentions | yes |

Validity: 0 invalid rows in both arms (limit 5 %); repeat check 0 of 20 mismatched (limit 1); verbalisation check failures 0.

## Goal translation

| arm | goal right, first round | goal right, final | repaired | raw reply already the exact atom |
|---|---|---|---|---|
| Z4 (grammar) | 844 / 844 | 844 / 844 | 0 | 844 / 844 |
| U4 (no grammar) | 844 / 844 | 844 / 844 | 0 | 0 / 844 (all without the final period) |

100 % in every relation × language cell (gateway, os, ip × de, en; 140–141 each). U4 vs Z4 goal: 0 / 0 discordant.

## Answers and descriptive arms (`research/z13/test_oracle.json`, `research/z13/test_describe.json`)

| arm | candidates | right | unknown_host | contradiction | wrong |
|---|---|---|---|---|---|
| A (both@4) | top 4 | 691 | — | — | — |
| Z4 = U4 = O4 | top 4 | 691 | 153 | 0 | 0 |
| O10 | top 10 | 706 | 138 | 0 | 0 |
| Zall = Oall | all placed (≤ 267 facts) | 711 | 133 | 0 | 0 |
| F | all 590 inventory pages (6,117 facts) | 844 | 0 | 0 | 0 |

- Translation loss O4 − Z4: 0; Z4 equals O4 in state and score on all 844 questions.
- More context, Zall − Z4: +20 questions (+2.37 points), 20 / 0 discordant, exact McNemar p = 1.9·10⁻⁶.
- Retrieval loss F − Oall: 133 questions, all `unknown_host` (the node's page is not among the placed candidates).
- The 2 contradictions of development (K = all) and the 6 of F on development do not occur on test.

## Predictions (PREREG §6) against the test

| prediction | test | met |
|---|---|---|
| O4 equals both@4 | 691 = 691 | yes |
| goal accuracy ≥ 98 % (before dev); ≥ 99 % in Z4 (after dev) | 100 % | yes |
| 0 wrong answers in all oracle arms | 0 | yes |
| Zall +1 to +2 points over Z4 | +2.37 points | **no** (slightly above the range) |
| H1 holds; H2 and H3 hold | all hold | yes |
| Z4 = O4 on every question where the goal is right | 844 / 844 | yes |
| U4 final within 1 point of Z4, ≥ 95 % of raw U4 replies need normalisation | 0 points; 844 / 844 | yes |

## Cost

- Model calls: Z 844 (median 5.73 s, p95 21.79 s, max 52.39 s, 18 calls > 30 s), U 844 (median 4.12 s, p95 11.87 s, max 35.84 s,
  1 call > 30 s). The server was shared with other research strands (weekend window); the guard's production probe stayed < 60 s
  throughout (69 probes, 0.51–18.86 s in the log). On development (quieter server) the median was 1.42 s.
- clingo: grounding ≤ 0.0011 s, solving ≤ 0.0002 s, ≤ 267 facts, ≤ 366 ground rules per question.

## Deviations and notes (named, none changes a frozen file)

1. **Descriptive script added after the freeze:** `scripts/z13_describe.py` (commit 51fdf95) computes the §6 descriptive arms (O4,
   Oall, F, paired comparisons, latency with calls > 30 s). It is not in `PREREG_Z13.sha256`. It decides no hypothesis; the
   hypotheses come from the frozen `z13_score.py`.
2. **Correction of the frozen §8:** it says "one Z call took 53 s" on development. Dev run 2 had **two** calls above 30 s (35.03 s
   and 53.13 s).
3. **Operational note — the copy was opened read-write by the search** (coordinator decision (a), 27.11.2026): the frozen search
   code writes session rows by design. The copy's sha as made (97133081…) is the record; after the run it was 5374316a…. The search
   added 4 objects (+16 tag rows, +4 full-text rows); no conversation rows. The facts side opened the copy read-only (its sha was
   unchanged after it). Nothing went back to production.
4. **Operational note — the weekend window** (user decision relayed by the coordinator, 27.11.2026: all /qwen27b slots for research
   until 01.12 07:00 UTC) was offered and **not used**: the frozen guard keeps its 17:00–06:00 UTC stop, and the run ended at
   11:59:42 UTC.
5. **Named limits added** (session-86, 27.11.2026): `z6_test` was searched and scored once before for PREREG_Z6 (retrieval only,
   BASE vs M1); Z6b has since moved `z6_test` to development use (retrieval only). Nothing of Z13 was designed on `z6_test`.
6. The limits of PREREG §10 stand: template wording (6 sentences), no reading tested, model size not varied, candidate-relative
   abstentions, a fact base identical between development and test.
