# qread3 stage 5, Amendment 3: the mechanical joiner (FROZEN)

**FROZEN 2026-12-14 (time in the freeze commit, from `date -u`).** Pins: `PREREG_qread3_stage5_AMEND3.sha256`.

History:
- Draft ec0deb50 (sha256 `5076cbeb…`).
- The coordinator checked the draft and its shas (AMEND3 `5076cbeb`, `join_s5.py` `1e71a80a`, `test_join_s5.py` `1b9ca7ea`,
  `night_j_s5.sh` `516c3254`). They accepted it with four points, which are added here:
  1. the addendum's deadline, in § 5;
  2. the row counts of Tn, in § 5;
  3. Claude's audit record, in § 4.5;
  4. the hours per 3060 run, in § 10.
- The coordinator booked the server window for today, 17:30–19:30Z, with an earlier start from 16:00Z allowed once the freeze and
  `sample.txt` exist. The hard end is 19:30Z, so `night_j_s5.sh` runs with UNTIL `2026-12-14T19:30:00Z`.

Nothing has run before the freeze except the CPU code and tests named below.

**Status.** This amends `PREREG_qread3_stage5.md` (frozen 813e12e5) and its Amendments 1 (61e42c87) and 2 (023c6e06). Where it says
nothing, they hold unchanged.

**Why.** On the decision sheet of 2026-12-14 the user chose item "5b": "qread3 next step = a mechanical joiner by code". The coordinator
relayed this before 10:37Z and asked for six things:
- a plan before any data;
- the join rules as code with unit tests;
- the worlds it runs on (spent data only, under the framework release);
- the measure and the floors unchanged from Amendment 2;
- a control;
- falsifiers.

Amendment 2 item 5 named the joiner as an option, with its risk: the joined sentences are templated, so a control against the test
texts is needed.

**What has been looked at.** Only writer data: the kept Q and Q3 texts and the spent K and Wspent texts, which are training sources.
- No test text exists; the W5 draw has not been made.
- No model has been trained, no reader has been called, and no audit verdict of Q or Q3 exists.
- Claude's check sample has not been drawn.

## 1. The measure and the floors (unchanged)

- **The floors** are `s5_common.shares_hold`, unchanged:
  - at least 2,374 of 2,722 (87.2 %) of an arm's deduplicated rows have two or three facts;
  - at least 532 of 2,722 (19.5 %) have three facts;
  - both are read cumulatively, in both deciding arms Tq and Tw.
- The floors are tested on the rows the kit trains on, after joining and after deduplication (`build_kit_s5.dedup`, unchanged). They are
  not lowered.
- **The measure is unchanged:** exact item, lenient of record and strict beside it, the bars, "not measurable", "undetermined", E1, E2,
  the decision table, the mechanism falsifier and its precedence, and every reported table.
- The question and the hypothesis are unchanged. Tq's row in the table decides the stage's question, and Tw's row is reported beside it.

## 2. What the joiner does (code: `qread3s5/join_s5.py`)

It replaces Q3 writing (ended by Amendment 2) as the way to the floors. It works inside one world text at a time and calls no model.

**A join.** Two checked and audited sentences of the same world text become one sentence.
- **Join "12":** a one-fact sentence and the nearest two-fact sentence of its text make one three-fact sentence.
- **Join "11":** a one-fact sentence and the nearest other one-fact sentence make one two-fact sentence.
- **How the joined sentence is written:**
  - take the earlier sentence without its final period;
  - add `, and ` (`CONNECTIVE`, the only connective);
  - add the later sentence, with its first word lower-cased if that word is a plain capitalised word (`^[A-Z][a-z]+$`). Names such as
    `s1`, `fam_a`, `url_b`, `x` are never changed.
- **The gold line** is the earlier sentence's facts, then the later sentence's facts, in the writer's order.
- **Where it goes:** the joined sentence takes the earlier sentence's place, and the later sentence is removed.
- A joined sentence is never part of a further join.
- **The candidate order** is fixed:
  - every unjoined one-fact sentence in text order;
  - each with its nearest partner;
  - when two partners are equally near, the later one.
- **Check after each join.** A join is kept only if the whole world text still passes stage 2's code check (`check_text`): every fact
  exactly once, one to three facts per sentence, every name of a fact said and no other name. Otherwise the next candidate is tried. The
  refusal is counted with its reason class.

**Which joins: deterministic, no choice left.**
- **Tq** joins inside Q, Q3 and K.
  - The units are visited round robin in a seeded order (`JOIN_SEED` 51220).
  - While the three-fact floor is missed, each step makes one "12" join in the next unit that has one.
  - Once that floor holds, each step makes one "11" join. A "12" join is used only where no "11" join is left anywhere.
  - After every join the arm's rows are deduplicated and both floors are tested. **Joining stops at the first join after which both
    hold.** So the joiner adds only as many templated sentences as the floors need.
- **Tw** = Tq's joined units, unchanged, plus Wspent. Wspent is joined, with the same rule and its own seeded order, only if Tw still misses
  a floor.
- **Tn, the control** = the same Q, Q3 and K units as Tq, **not joined** (§ 5).
- If no join is left while a floor is still missed, the build is refused (exit 3) with the counts. No kit is then built, and the floors
  are not lowered.

**The build.** `join_s5.py build` writes the three kits `kit_Tq`, `kit_Tw` and `kit_Tn` with `build_kit_s5.kit`, unchanged:
- the rows, shuffled as before;
- `run.json`, which also names the amendment, the joins, the joined rows, and `"control": true` for Tn;
- the runtime files, copied unchanged;
- `train_s5.py`.

It also writes the joined texts, the join logs and `join_report.json`. The share check is the same as in `build_kit_s5.py build`, which is not
run, because it has no joiner. Tn's seeds are 44, 45 and 46. They are set in `join_s5.py`, and `s5_common.py` is unchanged.

**No frozen program is changed.** `join_s5.py` imports `s5_common`, `build_kit_s5` and stage 2's check unchanged. The frozen suite
`run_tests.sh` is unchanged.

## 3. The worlds (spent and synthetic data only; framework release)

| Source | Texts | What they are |
|---|---|---|
| Q | 602 | the kept Q texts. All are in `q_set/worlds_train.jsonl` (1,360 decided worlds, sha256 `a2393ec5…`). The 758 failed worlds give nothing. |
| Q3 | 14 | the kept Q3 texts: 13 L10 and 1 L20. One of their worlds is outside `q_set`, as Q3 runs in its own seeded order. |
| K | 240 | stage 2's spent Claude texts, through stage 2's audit (pinned) |
| Wspent | 717 | the spent `gpt-6.1-sol` texts of stages 2–4 that passed their audits (pinned); arm Tw only |

- Q and Q3 enter only if Qwen4's audit (D7) says pass. Their worlds are checked against `train/worlds_train.jsonl`, the full training draw
  with the frozen training digest.
- Joining makes no new world and no new fact. It only regroups audited sentences of one text, so an audited text stays audited.
  - The connective adds no content word, so it cannot state a fact.
  - The code check is run again on every joined text.
- **The L40 limit (Amendment 2) stands.** The joiner cannot make L40 Q text. Q has none, and Q3 has one L20 text and no L40 text.

**Feasibility on the pre-audit pool.** `join_s5.py pool` ran on 2026-12-14 before 10:45Z: Q and Q3 without audit, as `pool_s5.py` counts
them. Output: `<DATA>/qread3s5/join/join_pool_preaudit.json`, sha256 `fcf8ecb4…`. This decides nothing, and the audit will remove texts.

Counts are deduplicated sentences with 1 / 2 / 3 facts; the shares are two or three facts, and three facts.

| Arm | Counts | Shares | Joins | Joined rows |
|---|---|---|---|---|
| Tn (natural) | 1,657 / 4,055 / 475 | 73.22 % · 7.68 % | none | 0 |
| Tq | 727 / 3,828 / 1,142 | 87.24 % · 20.05 % | 667 "12" + 378 "11" = 1,045 | 1,041 of 5,697 (18.3 %) |
| Tw | 1,256 / 7,934 / 2,507 | 89.26 % · 21.43 % | none in Wspent | 1,041 of 11,697 (8.9 %) |
| The test (stage 4's W) | 348 / 1,842 / 532 | 87.2 % · 19.5 % | | |

- Tq after joining is 12.8 / 67.2 / 20.0 % by facts, against the test's 12.8 / 67.7 / 19.5 %.
- Tw needs no join in Wspent, so the test writer's spent text enters unchanged.
- No candidate was refused by the check.

Joined examples (Tq, pre-audit, drawn with seed 7 from the joined rows; facts first):
- 3 — "Instance y made statement s1, and instance z is the author of s2, and the external source url_b, a rag, speaks for s1."
- 3 — "y offered evidence for s2 from fam_b, and x offered evidence for s2 from fam_c, and the evidence about s2 is now complete."
- 3 (K) — "Instance v provides evidence for s2 from fam_d, and statement s2 came from another network and has not been reviewed yet."

## 4. The order of the steps

1. **Now, CPU:** this draft, `join_s5.py`, `test_join_s5.py` and `run_tests_join.sh`. Done (§ 7).
2. **At the freeze, CPU, before any audit verdict:** Claude's check sample.
   - Command: `build_kit_s5.py sample <DATA>/qread3s5/q_set <DATA>/qread3s5/run_q 4`, as Amendment 1 item 6 prepared it. `q_set` is exactly
     the decided Q worlds, so the program's "every training world decided" check holds.
   - `sample.txt` and its sha256 go into the record before step 3.
3. **The LLM server slot:** `qread3s5/night_j_s5.sh UNTIL_UTC`. It runs `write_q_s5.py` unchanged, at 3 parallel, pinned to
   `qwen4-35b-a3b` and build `b12977-1579b0254`. It takes a server snapshot before and after each step.
   1. Qwen4 audits the 602 Q texts. This is refused unless `sample.txt` exists.
   2. Qwen4 audits the 14 Q3 texts.
   3. Qwen4 writes the 120 dev worlds (`prompts_D.jsonl`, at most three attempts). The epoch choice needs them, and no dev text exists yet.

   A step that ends with a non-zero exit (a server pin changed, failed calls, the window's end) stops the night; nothing after it starts.
   - Estimate (a guess, not measured): the audits take about 30 min (616 calls) and the dev writing about 60 min (the Q probes ran about 25
     min per 60 worlds). **Requested: 17:30Z–19:30Z.**
   - Expected (estimate from the Q yields 55 % / 17 % / 0 %): about 22 L10, 7 L20 and 0 L40 dev worlds. The epoch choice then rests on
     L10 and L20 only. This is named as a limit and changes no rule.
4. **CPU, after the audit:** `join_s5.py build`, giving the kits Tq, Tw and Tn. If an arm is unreachable, the build is refused and recorded,
   and the stage ends there.
5. **Claude audits the 200 sample worlds blind** (stage 2's prompt, four subagents). The miss rate and agreement are reported, and nothing
   is removed (frozen F7).
   - Before the subagents start, the record names:
     - the model (Claude Opus 5.5, `claude-opus-5-5`);
     - the sha256 of the subagent prompt;
     - the sha256 of each audit batch file.
6. **The frozen path, unchanged:**
   - the smoke run on kit Tq (seed 99, 200 steps);
   - the runs Tq44–48, Tw44–46 and **Tn44–46** on the 3060, through the coordinator, with TASKs of at most 12 h each;
   - the epoch choice on the dev set;
   - the W5 draw by Codex;
   - the answers and the score.

## 5. The control Tn

- **What it is:** Qwen3-0.6B with LoRA, the same recipe, seeds 44–46, trained on the same audited Q, Q3 and K units as Tq, but **not joined**.
  - It misses the floors by construction. It is named "control below the floors" everywhere, decides nothing, and is never an arm of the
    decision table.
- **What it separates:** Tq and Tn differ only by the joins. Any W5 difference between them in a seed is the joiner's effect on that seed,
  together with seed noise.
  - The joins also change, by construction, Tn's **row count** and its **share of multi-fact rows**. Each join turns two rows into one,
    and joining is what raises the multi-fact share. On the pre-audit pool, Tn has 6,187 rows (73.2 % / 7.7 %) and Tq has 5,697
    (87.2 % / 20.0 %).
  - Tn is therefore **not a same-size control**. Its difference from Tq is the joiner's whole effect: the composition, the size and the
    seam, together. It does not isolate any one of them.
- **Scored like every run:** dev epoch choice, "collapsed", E1 against B1, E2. All of it is reported.
- **The comparison of record**, per seed s in {44, 45, 46}:
  - Tq_s against Tn_s on the deciding W5 sentences with two or three facts;
  - the exact sentences of each;
  - exact McNemar, two-sided, Holm over the three seeds.
  - Sentences are clustered within worlds, so the p-values are optimistic. This is named.
- **The leak rule** is applied over the training rows of all three kits. Tn holds natural sentences that Tq and Tw do not.
- **Code for Tn's reader steps.** `score_s5.py` and `run_s5.py` know only the eight runs of Tq and Tw. Tn's epoch choice, its W5 guard,
  the three-kit leak check and the comparison above go into a short **code-only addendum**. It implements exactly this section, with
  tests, and its sha256 is pinned **before the first reader call of any arm**: dev or W5, B0 and B1 included, not only Tn's.
  - The coordinator checks it before that call.
  - The definitions are fixed here. If the addendum is not frozen in time, Tn is not answered. The control is then reported as missing,
    and the joiner falsifier below is "cannot be decided".

## 6. Falsifiers and the joiner's verdict (fixed now; reported beside the table row; they replace nothing)

**F-mech (unchanged).** This is the stage's mechanism falsifier on Tq, with its precedence and its word "falsified (mechanism)".

**F-join: does joining help?** Over the three seed pairs (Tq_s, Tn_s), on W5's deciding two- and three-fact sentences:
- **"falsified (joiner)"**: in **no** seed does Tq_s have more exact sentences than Tn_s. Joining did not help the reader on the other
  family's multi-fact sentences.
- **"joiner helps"**: in **every** seed Tq_s has more exact sentences, with p_holm < 0.05.
- **"not shown"**: every other case.

**F-pattern: did the reader learn the connective instead of reading?**
- Split W5's deciding two- and three-fact sentences into:
  - those that contain the string `, and `;
  - those that do not.
- Per seed, the gain on each part is Tq_s's exact rate minus Tn_s's exact rate. The difference of interest is gain(with) − gain(without).
- **"joiner pattern"**: the difference is at least 10 percentage points in every seed. The gain then sits on the connective's surface.
- **"cannot be decided"**: either part has fewer than 40 sentences.
- **"no pattern shown"**: otherwise.

**Precedence.** The verdict prints the joiner lines after the table row and the mechanism line:
`joiner: <F-join label>; pattern: <F-pattern label>`. They never change the row. A row 1 with "joiner pattern" is still row 1, and the
report names the pattern beside it.

## 7. Code and tests (CPU; run before this draft)

| File | sha256 | What |
|---|---|---|
| `qread3s5/join_s5.py` | `1e71a80ae594a0c1a8e926c4b1ae77e614f0b024478e080b8a5777443dc0af5f` | the joiner, `pool` and `build` |
| `qread3s5/test_join_s5.py` | `1b9ca7ea256aae864360f5e6fd7833b72ee1682704b57ad3d235ad84a353dff4` | 72 checks |
| `qread3s5/run_tests_join.sh` | `d53d2034442da6722d097e7606bd7b0154c80e3eb7d4269c64fe60994d39bbd7` | the exact test command |
| `qread3s5/night_j_s5.sh` | `516c325463f5b1903b9bf3974c64a320f0910dfaea903056278ad274982ad421` | the server steps of § 4.3 (syntax checked with `bash -n`; it has not run) |

**What the 72 checks cover:**
- **The join string:**
  - the period is dropped;
  - the first word is lower-cased only when it is plain;
  - names, all-capital words, one-letter words and hyphenated words stay as they are;
  - a sentence without exactly one final period is refused.
- **The join's position and gold order.**
- **The candidates:** nearest partner first, a tie goes to the later partner, and a joined sentence is never used again.
- **Refusals:** both refusal classes are counted.
- **The floors:** `floors` agrees with `shares_hold` on a grid of counts. The test's own composition holds them, and one three-fact
  sentence fewer misses.
- **The stopping rule, on a synthetic pool:**
  - minimality: one join fewer misses a floor;
  - the phase order: "12" while the three-fact floor is missed, "11" after it;
  - replaying the log gives the same texts;
  - the result is deterministic, and the seed fixes the order;
  - no partner left gives Unreachable; floors already held mean no join.
- **The arms:**
  - the sources are unchanged;
  - Tw's Q, Q3 and K rows are Tq's;
  - Tn is the unjoined Q, Q3 and K;
  - Tw joins only in Wspent.
- **End to end with `join_s5.py build`** on the real texts, with a stand-in audit in a scratch copy that passes every text (no verdict is
  written in `run_q`):
  - three kits, and `run.json` counts its train file;
  - the rows by facts match the report;
  - every row is a stage-5 training row;
  - the seeds are right, including Tn 44–46;
  - the runtime files are copied unchanged;
  - Tq and Tw hold the floors, and Tn misses them;
  - every joined Q and Q3 text passes stage 2's check;
  - refusals: a kit already exists, a Q text has no audit verdict, an audit fail removes texts (with Q all failed the joiner still
    reaches the floors on Q3 + K), a bad revision, and the usage.

**The run:** `bash qread3s5/run_tests_join.sh` from `research/philosophy/`, 2026-12-14 10:47:09Z–10:50:36Z (`date -u`), exit 0, "ALL 72
PASSED". Output: `<DATA>/qread3s5/join/tj.out`, sha256 `121b7b7c…`. The command:

```
systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<VENV_SITE> \
  /usr/bin/python3.12 -B qread3s5/test_join_s5.py <DATA>/kit41/c7_score/in/kollektiv120.py <DATA>/qread3s2/texts \
  <DATA>/qread3s2/audit_batches/audit.jsonl <DATA>/qread3s3/texts <DATA>/qread3s4/texts <DATA>/qread3/calls_qread3.jsonl \
  <DATA>/kit42/build2 <DATA>/qread3s5/train <DATA>/qread3s5/run_q
```

## 8. What this changes, and the risks (named before any data)

- **The training source is no longer "written by Qwen4" alone.** In the pre-audit pool, 18.3 % of Tq's rows are code-joined. Every
  report states the joined share per arm.
- **One connective.** Every joined sentence has `, and ` between two writer sentences. A three-fact join often reads
  "A, and B, and C", because the two-fact part has its own "and".
  - The reader may learn that a fact boundary sits at `, and `. On W5 that is partly right and partly wrong.
  - F-pattern measures this. The "nearest partner" rule keeps the joined parts close in the text, but it does not make them natural prose.
- **L40.** There are no L40 Q texts, and the joiner cannot make any. W5's L40 cell is read by a reader that saw L40 worlds only through K
  (and Wspent in Tw).
- **The dev set is the training writer's natural text and is never joined.** The epoch choice therefore does not reward the joiner's
  pattern.
- **Seeds.** Three paired seeds give F-join little power. "not shown" is the likely label unless the effect is large. That is accepted
  for a control and named.

## 9. Predictions (author's, before any data; estimates)

- After Qwen4's audit, both Tq and Tw hold the floors through joining: 90 %.
- F-join: "joiner helps" 25 %, "falsified (joiner)" 25 %, "not shown" 50 %.
- F-pattern: "joiner pattern" 20 %.
- Tq reads (5 of 5): 10 %.
- **Basis.**
  - Stage 4's clause split did not reach the bars with an untrained 1.7B reader.
  - AutoQA found template-made text far below paraphrased text (frozen § Literature).
  - The joined sentences are natural writer sentences with one fixed seam, not templates from scratch.

## 10. Cost

| Step | Estimate |
|---|---|
| Joiner and kits (CPU) | about 1.5 min (pre-audit pool: 87 s) |
| LLM server (§ 4.3) | about 1.5 h, in a booked window. Requested: 17:30Z–19:30Z today. |
| 3060 | 11 training runs (Tq 5, Tw 3, Tn 3) and the smoke run, instead of 8. TASKs of at most 12 h each; the coordinator sequences them with EI-B (about 21 h on the 3060) once the kits exist. No 3060 run is booked yet. Estimate per run below. |
| Answers | 11 adapters plus B0 and B1. Tn adds about 3 × 2,720 W5 calls and 3 × 3 dev passes. |

**Hours per 3060 run (estimate, replaced by the smoke run's measurement).**
- **The anchor.** Stage 4 trained nothing, so the nearest measured anchor is the 3070 run of 21.11.2026 (VI insight d60067fa): the same
  recipe (Qwen3-0.6B, LoRA r64, fp32, batch 1) at 1,300 trained tokens/s on rows of about 520 tokens.
- **The 3060's speed.** Assumed at 0.65 of that, about 845 tokens/s. This is a hypothesis from the two cards' fp32 throughput, quoted
  from memory and not measured.
- **The rows.** About 450 tokens per row with the short prompt (the frozen prereg's estimate), 3 epochs, and the pre-audit row counts.

| Run | Rows | Tokens (3 epochs) | Hours at 845 tok/s | Runs | Hours |
|---|---|---|---|---|---|
| Tq | 5,697 | 7.7 M | 2.5 | 5 | 12.6 |
| Tw | 11,697 | 15.8 M | 5.2 | 3 | 15.6 |
| Tn | 6,187 | 8.4 M | 2.7 | 3 | 8.2 |
| Smoke (200 steps) | | | < 0.1 | 1 | < 0.1 |
| **Sum** | | | | 12 | **about 36 h**, without the dev and W5 answers |

If the smoke run measures a different rate, the hours scale with it, and the TASK split follows the measured hours.

## Pins (at the freeze)

`PREREG_qread3_stage5_AMEND3.sha256` will hold:
- this file;
- `join_s5.py`, `test_join_s5.py`, `run_tests_join.sh` and `night_j_s5.sh`;
- `<DATA>/qread3s5/join/join_pool_preaudit.json` and `<DATA>/qread3s5/join/tj.out`.
