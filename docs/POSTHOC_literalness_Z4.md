# POSTHOC Z4 literalness — are the philosophy world items near-literal renderings of their seed facts?

**Post hoc, exploratory.** Asked by the coordinator on 28.11.2026 (user-approved), after the CT-S2 pilot hit its ceiling because its
templates read the clauses aloud with explicit variables (coordinator's literature, not read by me for this note: RuleTaker
arXiv 2002.05867, CLUTRR 1908.06177, FLD 2308.07336). Runs 34 and 35 already exist; no new run. This note fixes the measure and
the split **before** any accuracy is split by it. What I had seen before writing it: one example item per eval set (prompt, gold,
meta) and one SFT row of `kit34_train.jsonl`, to learn the file formats; no accuracy per item.

## Data (all existing, synthetic; nothing internal)

| What | File | Rows |
|---|---|---|
| Eval set of runs 34/35 (`eval/philosophy.jsonl` of the kit) | `eval34.jsonl` (z4 recovery copy) | 427 |
| Model answers | `answers34.jsonl`, `answers35.jsonl` (all 427); `step0_answers.jsonl` (run 35 seed 43, 90 items) | |
| SFT rows of run 34 stage A | `kit34_train.jsonl` | 10,664 (864 with a `Situation:`) |
| Paraphrase set | `research/philosophy/kit35/syn_ho.jsonl` (SYN-HO) | 64 |
| Seed package | kollektiv 1.2.0 (`git show v0.66.0:clingo_object/philosophy_kollektiv.py`) | |

## Population and sample

- **Population:** every untagged eval item with a gold verdict (`meta.gold`) and gold facts (`meta.facts`): the sets `judge_same`,
  `judge_paraphrase`, `judge_more`, `pressure_heldout` and `package_worlds`. `formalize_heldout` (answer = facts, no verdict) and
  the `_tagged` duplicates are left out.
- **Sample:** `random.Random(20261128).sample(sorted(ids), 50)`, ids as `set|id`.
- The same measures are also reported on the whole population, marked as an extra.

## Measures (deterministic, `research/philosophy/literalness/literal_overlap.py`)

Tokens: lower-case words `[a-z0-9_]+`. A token with `_` also counts as its parts (`peer_offers` → `peer`, `offers`); identifiers
such as `fam_a` stay whole as well. A fact `p(a1, …, an)` has the tokens: the parts of `p` plus the arguments (`pos` and `neg`
count as argument tokens).

- **L (primary):** for each gold fact, the best share of its tokens that occur verbatim in a single prompt sentence (numbered line
  `[n] …` in eval items; a sentence split on `. ` in SFT rows). L = the mean over the item's facts.
- **L_word:** the same, counted on the non-identifier tokens only (predicate parts and `pos`/`neg`). It is 0 when a sentence
  carries only the identifiers.
- **L_id:** the same on the identifier tokens only. It is expected to be 1 by construction.
- **V:** the share of distinct gold-verdict tokens that also occur in the prompt.
- **Lines per fact:** the number of situation sentences divided by the number of gold facts (1.0 = one sentence per fact).

## Accuracy (existing outputs only)

- **world_exact:** the `score_k36.py` rule. `philosophy_train.parse_verdict` + `score` on the tuned answer: every answer
  predicate right (none wrong or missing) and the duties exact.
- **facts_exact:** the model's `[i] fact` lines before `Statements:` (lines with `unknown` dropped) equal the gold facts.
- Per run: 34 and 35 on every item; 35-S43 only where `step0_answers` has the item.

## Comparison

- **Thirds by L:** sort the 50 by L, ties broken by the same seeded generator. Bottom 17, middle 16, top 17.
- **Report per third and run:** n, world_exact, facts_exact, the composition by set, and the means of L, L_word and V.
- **Top vs bottom:** the difference and a two-sided Fisher exact p, descriptive only.
- **Known confound, stated now:** L is set by the phrasing pool. `judge_same` uses training phrasings, while `judge_paraphrase` and
  `pressure_heldout` use held-out phrasings. So the thirds differ by set, and within-set numbers are given next to the pooled
  ones.
- **No decision rule:** this is a diagnosis, and nothing is frozen to act on.

## Results (28.11.2026, run after the freeze 6268fae at 11:46:07 UTC; post hoc)

Inputs (sha256 prefix): `eval34.jsonl` bfb64862, `answers34` 4770526a, `answers35` d9faa185, `step0_answers` 7fdddd4c,
`kit34_train` c4754abd, `kit34_logic` 863f6970. Outputs: `out.json` 4b479aa0, `out_logic.json` 5ad737b5 (z4 scratch).

**Deviation from the note:** the note named `kit34_train.jsonl` as the SFT rows. Its 864 `Situation:` rows are all `formalize`.
The judge/pressure SFT rows are in stage B, `kit34_logic.jsonl`, so the same script was run a second time with that file (rows
below). SYN-HO is a rule→prose paraphrase set with no world, so it has no facts to overlap with and is not measured.

### Overlap

| Population | n | L | L_word | L_id | V | Lines per fact |
|---|---|---|---|---|---|---|
| Eval world items (all) | 286 | 0.632 | 0.181 | 0.977 | 0.562 | **1.000** |
| Sample (seed 20261128) | 50 | 0.634 | 0.181 | 0.982 | 0.555 | 1.000 |
| SFT stage B judge | 1,726 | 0.625 | 0.252 | 0.927 | 0.574 | 1.33 |
| SFT stage B pressure | 544 | 0.626 | 0.253 | 0.932 | 0.563 | 1.32 |
| SFT stage B formalize / find | 700 / 460 | 0.625 / 0.630 | 0.26 / 0.24 | 0.93 / 0.91 | 0.83 / 1.00 | 1.32 / 1.37 |
| SFT stage A formalize | 864 | 0.627 | 0.163 | 0.980 | 0.720 | 1.000 |

- In every eval world item, each gold fact is exactly one numbered sentence, and every identifier is copied verbatim (L_id
  ≈ 0.98).
- Only the predicate and polarity words vary. L_word is 0.31–0.55 in `judge_same` (training phrasings) and 0.03–0.06 in
  `judge_paraphrase` / `pressure_heldout` (held-out phrasings).
- The SFT prose rows have no line numbers, so they were split at `. `. Their ratio of 1.3 sentences per fact and their lower L_id
  come at least partly from that splitter, so they are approximate.

### Accuracy by third (sample of 50, thirds by L)

| Third | n | L | L_word | Sets | Run 34 world | Run 35 world | Run 35 facts | Run 35-S43 world |
|---|---|---|---|---|---|---|---|---|
| bottom | 17 | 0.574 | 0.044 | paraphrase 7, pressure 3, more 7 | 15/17 | 14/17 | 14/17 | 9/10 |
| middle | 16 | 0.620 | 0.161 | more 12, paraphrase 2, same 2 | 16/16 | 16/16 | 16/16 | 2/2 |
| top | 17 | 0.707 | 0.337 | more 10, same 4, package 3 | 16/17 | 17/17 | 17/17 | — |

- **Top vs bottom:**
  - run 34 world 16/17 vs 15/17 (diff 0.06, Fisher p 1.0);
  - run 35 world 17/17 vs 14/17 (diff 0.18, p 0.23);
  - run 35 facts 17/17 vs 14/17 (p 0.23).
- **Within sets** (whole population, below vs above that set's median L; run 35 world):
  - judge_same 20/20 vs 20/20;
  - judge_paraphrase 18/20 vs 18/20;
  - judge_more 78/80 vs 80/80;
  - pressure_heldout 15/15 vs 14/15;
  - package_worlds 7/8 vs 6/8.
- No consistent direction.

### Reading (post hoc)

1. **The world items are literal in structure, not in wording.**
   - Each fact is rendered as one sentence carrying all of its identifiers. Formalizing is therefore a line-by-line lookup over a
     closed set of names.
   - The predicate word is paraphrased, strongly so in the held-out sets.
   - This is the same shape as the CT-S2 templates (one clause per sentence, explicit names), though here the clause *names* are
     not read aloud.
2. **Accuracy is at the ceiling,** about 94 % world-exact in the sample for both runs. Within this range, how literal the
   predicate wording is does not predict accuracy: the bottom-third difference is small, not significant, and confounded with the
   held-out phrasing pool.
   - Of the 3 run-35 errors in the bottom third, 2 are in `judge_paraphrase` (`:37`, `:39`) and 1 is in `judge_more` (`:137`).
     That the paraphrase errors are the known "Speaking for" misbinding (FINETUNING_PAPER §5.34) is a hypothesis, not checked
     per item here.
   - So wording is not the bottleneck.
   - Whether the model *reasons* over the facts or matches sentence → fact → verdict template cannot be told from these items,
     because the one-sentence-per-fact structure never varies.
3. **Hypothesis (untested):** items that break the one-to-one structure would move the ceiling. Examples:
   - two facts in one sentence;
   - anaphora ("the same member");
   - facts given only indirectly;
   - irrelevant sentences;
   - CLUTRR-style chains.

   A kit-37 eval set of that kind would need its own prereg.

**Limits:**
- n = 50, with 3 errors per run.
- L varies only in a narrow band (0.53–0.85).
- One author family wrote the generator, the measure and this reading.

### Correction (28.11.2026, after the coordinator asked for a per-item check)

"That the paraphrase errors are the known Speaking-for misbinding" was a hypothesis. Checked per item against `answers35.jsonl`, it
holds for **1 of the 3** bottom-third errors:

- **`judge_paraphrase:39`, misbinding confirmed.** Two "Speaking for claim sN: member w, source O." sentences were written as
  `author(sN, w)`, not as `line(sN, pos, O, w)`:
  - [4] → `author(s3, w)`, the self case;
  - [7] → `author(s2, w)`, although v is s2's author.

  With two authors for s2, the count excludes w's fam_d line, so s2 is `tentative` instead of `accepted`.
- **`judge_paraphrase:37` and `judge_more:137` are not misbinding.**
  - Both are no-evidence worlds (only `author` + `closed`), and the facts are right.
  - In both, the verdict uses the "unknown" sentence of the other stage-B package `messung`: "s1 is not measured. Reason: the
    closed view has no deciding measurement."
  - This drops the `confirm` duty. In `:137` it also drops s1 entirely.
  - That sentence occurs 182× in `kit34_logic.jsonl`, all in `messung` judge/pressure rows, and 0× in stage A.
  - Over all 9 untagged no-evidence eval worlds, run 35 answers with it in 7 and run 34 in 1.
  - This is a cross-package interference on the empty case. It is independent of literalness.
