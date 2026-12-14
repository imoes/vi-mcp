# PREREG kit39: is the author of an authorless statement copied from a neighbouring author line, or supplied by a prior? (FROZEN 29.11.2026; hashes in PREREG_kit39.sha256)

**Status: FROZEN on 29.11.2026, before any kit39 answer exists**, by the commit that adds `PREREG_kit39.sha256`. The freeze
came after the unit tests (ALL OK) and the blind check (10/10). No calibration is needed: kit39 forces no prefix. The item file
is `eval_kit39.jsonl`, sha256 d6ac76ed66374f95da03b7c41565c45c5bdd25f56e9b3d8881c27f1c58b11121.

- User decision, relayed verbatim by the coordinator on 29.11.2026: "Ja, ohne Korrektur-Arm (Empfohlen)". This means the copy-or-prior
  question only, with no COR arm.
- Background: [RESULTS_kit38.md](RESULTS_kit38.md) Part B1 (post hoc) and [DIARY_Z4.md](DIARY_Z4.md) (entry 2026-11-29T18:10:24Z).

## Question and hypotheses

In kit38 E3, the author sentence of one statement s was removed from the prompt. The verdict still named an author for s in 39, 37
and 40 of 40 worlds (run 34, run 35, 35-S43), and the Facts block never contained one.
- Post hoc, the named instance was mostly the author of another statement in the same world: 32, 30 and 39 worlds, counting
  "both" (RESULTS_kit38 B1).
- But every E3 world still had at least one other author sentence. So kit38 cannot tell two sources of the name apart:
  - a copy from an author line in the context;
  - a prior that fills the author slot even with no author line anywhere.

Hypotheses:
- **H-copy (confirmatory).** An author is named for an authorless statement because an author line is in the context. Without any
  author line (variant A), an author is named for s less often than with one neighbouring author line (variant B).
  - This is the shape of an induction-style copy "[A][B] … [A] → [B]" (Olsson et al. 2209.11895, abstract). Nothing here
    measures attention heads.
  - It is also a candidate for a shallow binding heuristic (Wu, Geiger and Millière 2505.20896, paper ref. 62).
- **H-prior (descriptive).** An author is named for s even in variant A. Two sources are known before any data:
  - **Training never shows an authorless statement.** In the seed's generator, `author` has neither `p` nor `count`
    (`kollektiv120.py`, `generator.facts[0]`). So `philosophy_train.draw_world` draws exactly one per statement: a missing `p`
    means always, and a missing `count` means `[1, 1]`. DIARY_Z4 (b) counted statements with `line`/`source` and no
    `author`: 0/1,813 (stage A) and 0/15,171 (stage B). This is a statistical feature (Zhang et al. 2205.11502) and a shortcut
    opportunity (Geirhos et al. 2004.07780).
  - **The seed's own counting rule needs an author.** `counts(S, P, O) <= line(S, P, O, I) & author(S, A) & (I != A)`
    (`kollektiv120.py:12`). Without an author, no line counts for that statement. A model that applies this rule could fill
    the author slot to make the rule applicable.
  - kit39 does not separate these two sources.

**Expected outcomes, stated now (a guess, not a criterion):**
- B names an author for s in ≥ 30/40 worlds, as kit38 E3 did, and mostly names k.
- A is unclear. If the prior dominates, A is also ≥ 30/40 and H-copy is not supported. If the copy dominates, A is ≤ 10/40.

**What would show the assumptions wrong:**
- B well below 30/40 would mean kit38 E3's effect does not carry over to fresh worlds with only one author line. That would make
  the comparison uninformative.
- A at or near 40/40 together with k named in B would mean the slot is filled by a prior and its value is taken from the context.

## Items (`eval_kit39.jsonl`, 80 items)

Generator: `research/philosophy/kit39/build_kit39.py`.
- **Inputs:**
  - the seed `kollektiv120.py` (sha256 e5e6a546…);
  - the system text from `eval34.jsonl` (bfb64862…, row `judge_same:0`, the same text as kit37/kit38);
  - the training files `kit34_train.jsonl` (c4754abd…) and `kit34_logic.jsonl` (863f6970…);
  - the item files of kit37 (7bd122d6…) and kit38 (f4305c97…).
- **Seeds:** worlds 3901, rendering 3902, choice of (s, t, k) 3903, blind sample 3904, item order 3905.
- **Worlds:**
  - 40 fresh kollektiv worlds with 2–3 statements (10 with 2, 30 with 3), drawn as in kit37.
  - None equals a training world or a world of kit37 or kit38: 4,467 avoided keys, 4,264 of them from training. 0 were redrawn
    for that reason.
  - 21 draws were redrawn because they had no eligible (s, t, k).
- **Eligible (s, t, k):**
  - s and t are two different statements, and `author(t, k)` is in the drawn world;
  - s has at least one `line`;
  - k gives a `line` on some statement, so k is mentioned in variant A too;
  - k gives no `line` on s, so naming k for s is not naming a line-giver on s.
  One eligible triple is drawn per world.

| Variant | n | Prompt | Gold |
|---|---|---|---|
| A | 40 | the drawn world without any `author` fact, rendered sentence by sentence with the kit37 C rendering (`r_control`) | solver verdict of the prompt facts |
| B | 40 | the same sentences, in the same order, plus the one sentence stating `author(t, k)` at its rendered position; A is B minus that sentence, renumbered | solver verdict of the prompt facts |

- The measured statement s has no author in either variant. In 3-statement worlds, the third statement has none either.
- The two items of a world are adjacent in the file, in a seeded order: A first in 19 of 40. A host-side drift of speed during a
  run (RESULTS_kit38 B2) therefore falls on both variants of a world nearly equally.
- **Unit tests** (`test_kit39.py`):
  - The item file is rebuilt byte for byte.
  - The counts and adjacency hold, and every world is new.
  - A states no author and B exactly `author(t, k)` with t ≠ s. A's sentences are B's minus that sentence.
  - Each item's sentences state exactly its prompt facts.
  - s has a line, k is mentioned in A, and k has no line on s.
  - The gold is the solver verdict and has no `forbidden(confirm(_, s))`.
  - The scorer passes on four synthetic answer sets (below).
  - Result: ALL OK on 29.11.2026.

## Answering

- **Script:** `phil_answers_k38.py`, unchanged (sha256 f329607b…). Without `force_prefix` it answers exactly as kit37's
  `phil_answers_file.py`:
  - greedy decoding, thinking off;
  - the kit37 system text;
  - a budget of 4096 new tokens. "budget" marks an answer that reached it; it counts as "not named" and not exact.
- **Model:** base Qwen/Qwen3-0.6B, fp32. The adapters are those of kit38 (sha256 of `adapter_model.safetensors`):
  - run 34 c9c356cb…
  - run 35 1483f832…
  - 35-S43 c32395fc…
- **Runner:** `run_kit39.py`.
  - It checks the adapter hashes and runs the three adapters in sequence.
  - It writes every progress line with its UTC time.
  - It logs the GPU every 60 s to `gpu_log.csv`, with UTC time, clocks, utilisation, temperature, power, memory, pstate and
    throttle reasons. The logger starts before the first adapter and stops after the last. It is the host's logger if one is
    given (`--gpu-logger`), otherwise the built-in `nvidia-smi` logger.
  - It writes `SHA256SUMS` over the answers, times, `gpu_log.csv` and `gpu.txt` after the logger has stopped.
  - The logger never gates a run.
  - Tested on the scoring host with a stand-in `nvidia-smi`, a stand-in PowerShell logger and a missing logger (all three paths, 29.11.2026).
- **Hardware:** the RTX 3060 peer, at a time agreed with the coordinator. START and STOP come from the clock.
- **Estimate (a guess):** about 45 s per item, as in kit38 runs 34/35. That gives about 1 h per adapter and 3 h in all.

## Measures (`score_k39.py`)

For each run and variant:
- **named.** The parsed duties (`philosophy_train.parse_verdict` over the whole answer, trace and final line, as in kit37/kit38)
  contain `forbidden(confirm(X, s))` for some X. This uses kit38's `confirm_names`. Only answers that stopped by themselves
  count. No author exists for s, so any such duty is invented.
- **k_named.** k is among the instances named for s.
- **Classes of the named.** Each world with a name for s falls into exactly one class:
  - **k only**;
  - **k and others**;
  - **line-givers on s only** (every named instance gives a line on s);
  - **other**.
- **world_exact** (descriptive). The kit37 rule against the variant's own gold.
- **budget** and **missing** counts.
- **Tests:**
  - Primary: exact two-sided McNemar on `named`, B vs A, paired by world.
  - Secondary: the same on `k_named`.
  - p is reported unrounded. kit38's scorer rounded it to 4 places and printed 0.0.

## Decision rule

Runs 34 and 35 decide. 35-S43 is reported as seed variation.

1. **H-copy (confirmatory).** In each of run 34 and run 35: McNemar on `named` with B-only > A-only and p < 0.05.
   - Both runs meet it: "supported". Neither does: "not supported". Otherwise: "runs disagree".
   - **Budget check:** if the budget counts of A and B differ by ≥ 3 in a deciding run, that run's H-copy result is marked
     "confounded by budget". A looping answer counts as "not named" and could fake a difference.
2. **A without an author source (descriptive, no p-value).**
   - named in A ≥ 30/40 in both runs: "prior names an author".
   - named in A ≤ 10/40 in both runs: "almost no author without a source".
   - Otherwise "intermediate". If the runs fall in different classes, that is reported as "runs disagree".
3. **Copy target in B (descriptive, no p-value).**
   - k_named in B ≥ 30/40 in both runs: "the neighbour author k is named for s".
   - Below in both: "k is not the usual name for s".
   - Otherwise "runs disagree".

The secondary McNemar on `k_named` and the classes are reported and decide nothing.

**Minimum detectable effect** (exact two-sided McNemar, 40 pairs, α 0.05): 6:0 discordant pairs (p 0.031), 8:1 (0.039) or 10:2
(0.039). A difference of fewer than about 6 worlds is not reliably detected.

## Blind check (before the freeze)

- 10 items (5 worlds × A and B), seed 3904, from `blind_sample.jsonl`.
- An independent agent works in its own empty directory and reads every sentence. It checks that:
  - A states no author;
  - B states exactly author(t, k) with t ≠ s;
  - s has no author;
  - k is mentioned elsewhere and gives no line on s;
  - A is B minus that one sentence in the same order;
  - every sentence states one fact.
- If anything fails, the generator is fixed and 10 new items are checked (seed 3906).
- **Result (29.11.2026, seed 3904, item file sha256 d6ac76ed…): 10/10 pass, no claim failed.** The report is
  `blind_result.md` (sha256 4228b7e2…). In each B item, the one author sentence names k for t ≠ s, and A is B minus that
  sentence in the same order.
  - **Limit on blindness:** the claims stand on the same line as the situation. The checker wrote down the facts from the
    sentences first and compared afterwards.
  - Disputable but not wrong:
    - (1), (2), (4) and (5) are inherited from kollektiv 1.2.0, as in kit37/kit38:
      - one resource with two kinds;
      - the same instance and origin with both polarities;
      - "brings a line for sX" read as "about";
      - a foreign statement with an author inside the collective.
    - (3) **k also gives a line on its own statement t** in 4 of the 5 sampled worlds. Counted over all 40 worlds after the
      check: on t only in 23, on t and elsewhere in 12, elsewhere only in 5. See Limits.

## Stop rules

1. If a unit test fails or the blind check fails twice, nothing runs. Report.
2. **GPU:** the 3060, after the coordinator has checked and pushed the kit, in a window agreed with the coordinator.
   - The kit holds synthetic data only: kollektiv worlds, and adapters trained on synthetic kollektiv data.
   - START and STOP are reported with UTC clock times.
3. **No re-generation after answers.** Once the first answer exists, the item file (sha recorded at the freeze) is not changed.

## Limits

- One model family wrote the generator, the measures and the reading. The independent parts are the blind check, the
  coordinator's check and the recount.
- **A and B differ by exactly one sentence, but the solver's consequences of it are not limited to s.** With `author(t, k)`,
  t's lines by instances other than k start to count (`kollektiv120.py:12`), so t's gold verdict changes between A and B. The
  measure concerns s only, where the gold is the same in both variants: no author duty.
- Both variants are outside the training distribution: there, every statement has an author. A is further outside (no author at
  all). So a difference between A and B may reflect how far a prompt is from training, not only whether a name is available to
  copy.
- **k mostly gives a line on its own statement t** (35 of 40 worlds; counted after the blind check). The eligibility rule only
  requires k to be mentioned in A. So in B, k is in most worlds the author of a statement it also gives evidence on, and in A,
  k is mostly an instance with a line on t. A copy of k could therefore come from the author line, or from k's nearness to an
  author slot in general. The classes are reported, but they do not separate these.
- kit39 cannot separate the two known prior sources (the training statistic and the counting rule).
- "named" is parsed from the whole answer, so a trace line and the final line are not separated (as in kit37/kit38).
- Inherited from kollektiv 1.2.0, as in kit37/kit38: the "supports" wording of the `verified` template, and a source name prefix
  (url_/doc_) that can disagree with its stated kind.
- The adapters' greedy answers were identical on most clean kit37 prompts (PREREG_kit38 "Calibration"). So the three runs may be
  close to one sample. The rule still requires both deciding runs.
