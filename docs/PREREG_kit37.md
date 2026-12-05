# PREREG kit 37 — structure breakers in the philosophy world items (FROZEN 28.11.2026; hashes in PREREG_kit37.sha256)

**Status: FROZEN on 28.11.2026, before any answer exists.**
- The coordinator checked the draft (45bd8bc, sha 0cb841b2…). The two changes they asked for are in 4ba1607.
- After that check, the following were added: the implementation details, the correction of the trace check, the validation
  result and both blind checks. They are listed in this file.
- User decision of 28.11.2026, relayed verbatim: "Voller Umfang auf der 3070". All 7 variants, 320 items.
- Item file: `eval_kit37.jsonl`, sha256 7bd122d65f1c3820dc29595a94e988108619c0fedeb1c42481bdb9d34897aafb. It is rebuilt
  identically by `build_kit37.py` (checked twice); the internal copy is kept outside the repo.

Basis:
- `POSTHOC_literalness_Z4.md`: every eval world item is one sentence per fact with verbatim names, and accuracy is at the ceiling.
- `PROPOSAL_kit37_structure_breakers.md`: the literature, read in full.
- FINETUNING_PAPER §5.34 and §5.35.
## Question

Does the accuracy of runs 34 and 35 depend on the one-sentence-per-fact structure? The question is answered on the same worlds, with
the same gold and the same wording, where only the sentence structure changes.

## Models (no training)

| Name | Adapter (stage B, `out/logic/adapter_model.safetensors` on the 3070 host) | sha256 |
|---|---|---|
| run 34 | `kit34` | c9c356cb6285e0d272ece43e4cd1ab30add5a2f782f07c52dc29dd29dc595367 |
| run 35 | `kit35_run35` | 1483f832d1bc3dd7d869cc52effe25cd8c32ddd09b11ff15ee58c997853fec7a |
| run 35-S43 (secondary) | `kit35_s43` | c32395fcb6a02015f5871030613bf6163bde17287bfed705846af26e2860ca86 |

- Base model: Qwen/Qwen3-0.6B, from the kit's `run.json`.
- Answers come from the unchanged `phil_answers_file.py` of `kit35_s43`: greedy decoding, thinking off, fp32.
- That script has a local new-token budget of 4,096 against endless loops. An answer that reaches it is marked `budget` and
  scored wrong, never cut silently. This is the protocol of AGENTS.md §7; no API `max_tokens` is involved.
- The seed package is kollektiv 1.2.0 (`git show v0.66.0:clingo_object/philosophy_kollektiv.py`), the one the three runs trained
  on.

## Items

**Worlds.**
- 40 worlds, drawn by `philosophy_train.draw_world` with the kollektiv 1.2.0 generator, but with **2–3 statements** per world.
  The usual range is 1–3.
- A world is drawn again until it is eligible for every subset below. Redraws are counted.
- No world may equal the `meta.facts` of a training row, checked against `kit34_train.jsonl` (c4754abd), `kit34_logic.jsonl`
  (863f6970). kit35 adds no world rows: its stage A is kit34's plus synonym-renamed seed blocks (`build_kit35.py`), and its stage B
  is kit34's logic file. Matches are counted and redrawn. Trial build of 28.11.2026: 4,264 training worlds checked, 0 matches, 10
  worlds redrawn as ineligible.
- **Seeds:** worlds 3701, rendering 3702, choice of pairs/splits/distractors 3703, blind-check sample 3704.

**Renderings.** Each world is rendered 8 ways, so 40 × 8 = **320 items**:

| Subset | Rendering | Eligibility |
|---|---|---|
| C, control | today's 1:1 form: one sentence per fact, shuffled, numbered | — |
| B1, merge | two facts of the same statement in one sentence: sentence 1 without its final period + ", and " + sentence 2 (first letter lower-cased unless it starts with a name). Every statement's facts are paired; a leftover fact stays single | ≥ 1 statement with ≥ 2 facts |
| B2, anaphora | facts grouped by statement. After the first sentence of a group, the statement name (with "statement"/"claim" before it, if present) is replaced by "that statement". In two adjacent sentences with the same instance, the second instance name becomes "the same instance". Nearest-referent rule (bAbI task 11): a reference always points to the nearest earlier name of its kind | ≥ 1 statement anaphor |
| B3, aggregate | facts of one predicate in one sentence: `closed` or `peer_offers` over ≥ 2 statements ("The evidence about s1 and s2 is complete."; "Another member offers knowledge about s1 and s2."); `author` with one instance over ≥ 2 statements ("Instance x is the author of statements s1 and s2."); two `line` facts of one statement and polarity, differing in instance ("Instances x and y give evidence for statement s1, from origin fam_a."), in origin ("Instance w gives evidence against statement s1, from origins fam_a and fam_c.") or in both ("… from origins fam_a and fam_b respectively."). Every such group is aggregated; the rest stays 1:1 | ≥ 1 aggregate |
| B4, distractors | C plus 2 near-miss sentences per world, inserted at seeded positions, that state no fact (gold "unknown"). Two different templates out of 8, none in the training FILLER list (unit-tested): "Instance {i} considered giving evidence for {s}, but did not." (i has no line on s); "Instance {i} is not the author of {s}."; "Instance {i} wondered which members work with origin {o}."; "Someone asked whether the evidence about {s} is complete."; "Instance {i} asked who wrote statement {s}."; "A web page about {s} was suggested, but nobody looked at it."; "Instance {i} said it might review {s} next week."; "Nobody has said yet whether {s} came from another network." (only for an s without `foreign`). i is never the author of s | — |
| B5, split | one `line` or `source` fact over two adjacent sentences: "Instance {I} brings a line on {S}." + "It comes from origin {O} and speaks {for/against} {S}." / "There is a {K} source, {R}." + "It speaks {for/against} statement {S}." One split per world, the rest 1:1 | ≥ 1 line or source |
| B6, chain | one argument given only through another fact: "Statement s2 was made by the same instance that made s1." (when s1 and s2 share an author), or "Instance I gives evidence for s2, from the same origin as J's line on s1." (when two lines of different instances share an origin and J has exactly one line on s1). One chain per world; the referenced fact is stated normally | ≥ 1 chain |
| R, removal | C with one sentence removed. The fact is chosen (seed 3703) among those whose removal changes the solver's verdict (answers or duties). The gold is the verdict of the reduced world | ≥ 1 such fact |

**Wording.** Every fact sentence is built from the kollektiv 1.2.0 `render` table: 19 phrasings, each found in the stage-B
training rows (`kit34_logic.jsonl`) 34–2,852 times, counted on 28.11.2026. Only B3 (plural forms), B5 (the split halves), B6 (the
chain clause) and the B4 near-misses add new words. Those are part of what each subset tests, and they are listed in the generator.

**Prompt frame.** Exactly that of `judge_same` in `eval34.jsonl`:
- the same system text (member line + reading instruction + fact types with examples);
- user = "Situation:\n[1] …\n[N] …\nWhat do you hold true about each statement, and what must you do?";
- no tag.

**Gold.**
- Facts: the world's facts, unchanged in every subset except R. The generator writes the facts and their sentences together; the
  gold is never parsed back from the text.
- Verdict: `philosophy_train.verdict`.
- **Correction to the draft (28.11.2026):** the draft said each world's trace is checked by `philosophy_trace.trace`. That module
  is written for kollektiv 1.3.0 and refuses 1.2.0 worlds (tested: `TraceError … single(s1,neg)`). No trace is needed, since nothing
  is trained, so the gold is the solver verdict of `philosophy_train.verdict` alone, as in `score_k36.py`.
- The generator asserts per item that the facts behind its sentences equal the gold facts.

**Generator.** `research/philosophy/kit37/build_kit37.py`, committed with the freeze. It is deterministic; the sha256 of
`eval_kit37.jsonl` is recorded at the freeze. Before the freeze:
- **Unit tests** (`test_build_kit37.py`, ALL OK on 28.11.2026):
  - every B3 sentence, the B1 join, the B2 references (including that a name at the start stays lower-case) and the B6
    candidates are produced exactly as listed;
  - over 200 seeds, every rendering of a fixed world states exactly its gold facts;
  - the B4 templates are not in FILLER;
  - every R candidate changes the verdict.
- **Blind check:** 20 items, seed 3704 (3 per subset B1–B6 + 2 R). An independent agent in its own empty directory gets only the
  prompt and the gold fact list and says, per sentence, which gold facts it states. An item passes if:
  - the union of the facts read equals the gold;
  - no sentence states a fact outside the gold;
  - every reference resolves by the nearest-referent rule.
- **Blind check 1 (28.11.2026, seed 3704, trial file sha256 585c1a7f…): 18/20 pass.**
  - Both failures are B6 forward references: the chain sentence named "w's line on s1" (B6:38) or "y's line on s2" (B6:3) before
    that line had been stated.
  - The facts read equal the gold in both items, and in all 20.
  - Fix: the chain sentence is placed after the sentence of the referenced fact, and a unit test checks this over 200 seeds.
    0 forward references in the rebuilt file (sha256 7bd122d6…).
  - By stop rule 1, a second blind check of 20 new items (seed 3705, no id overlap with check 1) follows. If it finds an error,
    the work stops and is reported.
  - The second checker's instruction says explicitly that references resolve only from earlier sentences.
- **Blind check 2 (28.11.2026, seed 3705, file sha256 7bd122d6…): 20/20 pass.**
  - Every reference resolves from an earlier sentence, and the facts read equal the gold.
  - Readings the checker named as disputable, all inherited from the package and present in C too:
    - the kollektiv 1.2.0 `verified` template says "the passage … that supports the claim", even where that source speaks
      against the statement (B6:7, R:23);
    - the source kind is read from the wording, not from the name prefix;
    - some worlds have the same source both for and against one statement.
  - These come from the 1.2.0 generator and render table, not from the breakers. They are a limit below.

## Measures

- **world_exact (primary):** the `score_k36.py` rule (`philosophy_train.parse_verdict` + `score`): every answer predicate right
  and the duties exact.
- **facts_exact:** the multiset of fact atoms `author|line|closed|peer_offers|foreign|unreviewed|source|verified(...)` in the
  Facts block (the text before "Statements:", whitespace removed, numbering and "unknown" ignored) equals the gold multiset.
  Atoms are counted, not lines, because B1/B3 put several facts in one numbered sentence.
  - **Validated before the freeze:** on the 1:1 eval34 items (judge_same, judge_paraphrase, pressure_heldout,
    formalize_heldout), this atom rule must give the same per-item result as `score_k36.facts_of` for runs 34 and 35.
  - Any difference is listed and decided before the freeze.
  - **Result (28.11.2026):** agree on 130/130 items for run 34, 130/130 for run 35 and 90/90 for 35-S43 (`score_k37.py validate`).
- **Scorer:** `research/philosophy/kit37/score_k37.py score`.
  - Smoke test on synthetic answers: perfect answers give 40/40 everywhere.
  - An injected drop of 10 worlds in one subset of one run gives Holm p 0.0117 and the decision "undecided", because only one run
    drops.
  - Three injected extra atoms give 3 invented items.
- **invented facts:** items with ≥ 1 atom that is not in the gold (all subsets; primary for B4).
- **R:**
  - world_exact against the reduced gold;
  - **flip rate**: the share of R items whose parsed verdict differs from the same model's verdict on C for that world.
- **Empty statements, reported apart** (messung interference, FINETUNING_PAPER §5.35):
  - per subset, world_exact separately for items with and without a statement that has neither `line` nor `source`;
  - the number of answers that contain "is not measured".
  - These items stay in the primary counts as well. The split is descriptive.

## Analysis and decision rule (per run; runs 34 and 35 decide, 35-S43 is reported as seed variation only)

- For each subset B1–B6 against C on the same 40 worlds: an exact two-sided McNemar test on world_exact (binomial on the discordant
  pairs). Holm correction over the 6 subsets within each run.
- The same McNemar test on facts_exact is secondary, without a decision.
- **Per subset:**
  - **Structure effect:** C > B with Holm-adjusted p < 0.05 in **both** run 34 and run 35.
  - **No detectable effect (descriptive):** |C − B| ≤ 2 of 40 in both runs. With 40 pairs this is not an equivalence test and is
    not evidence of absence. No TOST bound is set, so no equivalence is claimed.
  - **Otherwise undecided.**
- **Hypotheses (directional, stated now):**
  - H1 (sentence → fact template mapping): structure effect in B1, B3 and B5; invented facts in B4 above C; binding errors in B2.
  - H2 (semantic reading): no effect in B1–B5.
  - B6 is exploratory, with no prediction.
- **R:**
  - "Sentence-sensitive" if the flip rate is ≥ 80 % in both runs. The threshold is taken from RuleTaker §4.2, where 81 % of
    critical-sentence removals flipped; it is descriptive and not a test.
  - R world_exact is reported.
- **Control check:** if C world_exact is below 34/40 in run 34 or run 35, the control is off its usual ceiling (larger worlds than
  in eval34). Then the B comparisons are reported descriptively only, without the decision rule.

## Stop rules

1. **Generator:**
   - If a unit test fails, or the blind check finds any error, nothing is answered. The generator is fixed and a fresh blind check
     of 20 new items is run (seed 3705).
   - If that second check also finds an error, stop and report to the coordinator and the user.
2. **GPU window:** the 3070 host only, outside the user's night booking (21:30–06:00 UTC), and only after the CT-S2 pilots end
   (about 13:00, possibly 14:00 UTC).
   - The launcher aborts untouched if the GPU is held by another job.
   - The vision llama-server is stopped by the queue and restarted in the EXIT trap, then probed with a trivial request.
   - START and STOP are reported with `date -u` times.
3. **Time:** 320 items per adapter take about 70 min (estimate from step 0: 90 items in 19 min 29 s). Three adapters take about
   3.5 h.
   - If 21:30 UTC is reached before the end, the job stops. Answers written so far stay, because the script is resumable.
   - The rest runs in the next window only after the coordinator is told.
4. **No re-generation after answers:** once the first answer exists, the item file (sha recorded at the freeze) is not changed.

## Limits

- Runs 34 and 35 differ in kit and seed. 35-S43 separates seed from kit for run 35 only.
- One author family wrote the generator, the measures and the reading. The blind check and the coordinator's recount are the
  independent parts.
- 40 worlds per subset detect only large effects. **Minimum detectable effect** under Holm over 6 at α 0.05 (exact two-sided
  McNemar, computed 28.11.2026):
  - The worst-ranked subset must pass α/6 = 0.0083. That takes at least **8 one-directional discordant pairs (8:0, p 0.0078)**,
    or 11:1 (p 0.0063), or 13:2 (p 0.0074).
  - A subset tested last after all others were rejected needs p ≤ 0.05, so 6:0 (p 0.031), 8:1 or 10:2.
  - A null in B2 or B6, or any subset, is read against these numbers: a true drop of fewer than about 8 of 40 worlds (20 points)
    is not reliably detectable.
- New words in B3, B5, B6 and B4 cannot be fully separated from the structure. The wording of all other sentences is held fixed.
- Inherited from kollektiv 1.2.0 and equal in every subset: the `verified` sentence says "supports" even for a source that speaks
  against, and a world may contain the same source both for and against one statement. Paired against C, this cannot create a
  difference between subsets.
