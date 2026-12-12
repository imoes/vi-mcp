# kit42: the code, the build checks B1–B4 and the new blind set (a record before any TASK)

Written on 06.12.2026 (14:12Z, date -u). The rules are those of `PREREG_kit42_reader.md`, frozen in 6300afe5; this note changes
none of them.
- Every script below is committed with a test or smoke run.
- Every check ran twice with byte-identical output, under `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0`,
  `OMP_NUM_THREADS=4`, `-B`.
- No R adapter, no R answer and no answer on the new set exists. No item of the new set was read by the author; only counts and
  shas were taken.
- Points 1–4 of § Interpretations need the coordinator's OK before any TASK.

## Code (research/philosophy/kit42/)

| File | sha256 | Test or smoke | Result |
|---|---|---|---|
| `build_kit42.py` | 3731d9f5… | `test_build_kit42.py` (f7c49134…) | ALL OK. One row per rule, two undeterminable cuts, a B1 catch, two-run identity, an existing output refused. |
| `b2_principles.py` | 7353d5d5… | — | B2 below |
| `b3_tokens.py` | 036893f9… | — | B3 below |
| `run_kit42.py` | d8bd32e4… | `test_run_kit42.py` (932644bf…), GPU-less, on the built kit | ALL OK. Seeds 44 and 46 run the exact recipe in both stages; seed 43 is refused; another stage B is refused; a changed runner is refused; s44, c6s44, r2s44, c7s44 and run35 are refused; k42s44 is accepted for reader answers and smoke; no bytecode is written. |
| `score_kit42.py` | e3b35972… | smoke with `smoke/make_smoke42.py` (66c32f49…) | Self (the kit40 controls against themselves, reader answers on T and kit40 H): 0 discordant everywhere, H1 "not decided", no harm (output 17b09cc1…). Synthetic "perfect vs first fact dropped": H1 holds 3/3 (320:0), no harm (output 8a191b22…). |
| `make_blind42.py` | 8ef773db… | `test_make_blind42.py` (6d190fef…), with synthetic tables only | ALL OK. A clean table gives 160 items, two runs are identical, the round trip passes. A template shared by two keys is refused, as are an ambiguous sentence, a missing placeholder, a code word and too few templates. |

**A cross-check that came for free.** The self smoke reads the kit40 controls' real reader answers. Its numbers reproduce earlier
measurements:
- facts_exact on T for s44 is 31, inside C8's reported 27–32;
- the answer shas are bba72d0f, b73737c2 and 80d5292d (kit40 reader) and 8a4cb6f3, 92c4ff31 and 8b04a2f7 (C8 T).

## B1, the builder on kit35 (report 728217cd…)

- **Stage A:** 11,264 → 2,364 rows. Kept: formalize 864 and read_sentence 1,500. Removed: write_rules 4,470 and explain_rules 4,430.
- **Stage B:** 5,372 → 4,154 rows.
  - Kept, 1,884: read_sentence 724, formalize 700, find 460.
  - Cut, 2,270: judge 1,726 (kollektiv 1,513, messung 213) and pressure 544 (kollektiv 477, messung 67).
  - Removed, 1,218: recite_code 560, explain_rules 333, write_rules 325.
- 0 undeterminable cuts, as pre-stated. **B1 PASS:** 0 kept or cut targets carry a trace or verdict marker.
- All 1,990 kollektiv cuts equal `phil_answers_k40.reader_block` byte for byte, checked with the original function. Every prompt is
  unchanged.
- All 16,636 kit35 lines round-trip through `json.dumps(ensure_ascii=False)`, so kept rows are byte-identical.
- **Kit files.** `split/train.jsonl` 7656fd53…, `split/logic.train.jsonl` 6fd1343d…. Copied unchanged: `train.py` d5acfc3b…,
  `training_runtime.py` 34e18797…, `run.json` 6e5c2ae9…, `split/test.jsonl` f4c938d7…, `split/logic.test.jsonl` 9eeca37f…,
  `BUILD31.json` b945547d…, `requirements-train.txt` 07acd08d….
- **Named:** `run.json`'s descriptive fields (stage_a, stage_b) still describe kit35. The runner checks the file's sha, so it stays
  kit40's.

## B2, the principles on gold facts (output, all three sets: ac96c654…)

| Set | Items | value differs | acceptance differs | duties differ | solver errors |
|---|---|---|---|---|---|
| T | 160 | 0 | 0 | 6 | 0 |
| kit40 H | 160 | 0 | 0 | 17 | 0 |
| N (new) | 160 | 0 | 0 | 59 | 0 |

- On T and kit40 H, every duty difference is one-directional. Kollektiv 1.3.0 **adds** `obligatory(name_refuter(…))` and
  `permitted(name_refuter(…))` (23 of each), and 1.2.0 has no duty that 1.3.0 lacks. The N differences were counted but not
  classified, because that would mean reading its items' facts. Their class is reported after scoring.
- **The coordinator's decision (06.12.2026, option i):** H2 stays as frozen and is reported as "answers: empty by B2; duties:
  1.3.0 ⊇ 1.2.0", descriptive.
- Genuinely different principles are a separate code step without retraining: HERA's three defined principles over the kollektiv
  vocabulary, with test worlds that include a HERA-style disagreement. It gets its own small prereg.
- The item gold equals `philosophy_train.verdict` under 1.2.0 in 320 of 320 items (T and kit40 H). Arm 2 on the gold facts is
  right in 320 of 320 under both packages. So the 1.3.0 gold that H2 uses is well defined.

## B3, the token audit (07046acb…)

The method is the kit's own `training_runtime.prepare` in the ct312 venv (transformers 5.24.1, offline tokenizer). It is not
`train.py --tokenizer-only`, because that venv has no trl. The coordinator accepted this as a named deviation; the 3060's
preparation reports stay binding.

| | rows A / B | target tokens A / B | sequence tokens A / B | longest A / B | rejected |
|---|---|---|---|---|---|
| kit35 (C) | 11,264 / 5,372 | 886,949 / 3,469,691 | 2,361,532 / 6,985,418 | 1,529 / 5,806 | {} |
| kit42 (R) | 2,364 / 4,154 | 104,281 / 1,144,986 | 397,027 / 4,551,096 | 687 / 3,313 | {} |

The kit35 row equals earlier measurements exactly: target 3,469,691 (PREREG_kit41_c7) and 886,949 (C6's sft audit).

**Hard stops for the TASK** (rows = examples, rejected {}, `optimizer_steps` = 2 × rows, as in kit40):
- sft: 2,364 / 2,364 / 4,728 / {};
- logic: 4,154 / 4,154 / 8,308 / {};
- `masked_prefix_turns` absent, which counts as 0 (kit40's runtime; C6R amendment 1).

**Time per R seed (an estimate, linear in sequence tokens from kit40 s44's measured 2 h 08 min and 5 h 25 min):** sft about 0.36 h,
logic about 3.5 h, together about 3.9 h. R s44, R′ s44, R s45 and R s46 together take about 15.5 h.

## B4, the new blind set N

**Spec.** `docs/SPEC_kit42_wordings.md` (69b59937…), committed in 68f900c4 before the writer was spawned.
- **Error in the spec:** its heading says "eight kinds of fact", but its table lists ten keys (line and source split by polarity).
  The writer noticed it and wrote all ten, which is the intended table.

**Writer.** One general-purpose agent in a new empty directory. It was told:
- to read nothing outside it;
- to write only `wordings42.json` and `NOTES.md`;
- to write and run no program, except `sha256sum` at the end.

Its report says it kept to that. It wrote `wordings42.json` (6b93a358…) with 9–10 templates per key, and `NOTES.md` (e5e33e7a…).
Both are copied into `research/philosophy/kit42/wordings/`. The author did not read the table before generating N, only the
checker's counts.

**Generation (`make_blind42.py`).** Seed 4201. Excluded worlds: T, V and kit40 (`eval_c8_T`, `eval_c8_V`, `eval_kit40`). M shares
its worlds with T and V, so it is excluded without being opened. Report d8e94859…:
- **Table check:** PASS. Kit35's prompts give 3,694 normalized sentence templates, from 118,127 numbered situation sentences. 4
  writer templates equal a kit35 phrasing and were dropped (author 1, closed 2, unreviewed 1). 7–10 templates per key remain.
- **Worlds:**
  - 160 accepted in 160 draws: 0 duplicates, 0 equal to one of the 4,264 kit35 training worlds, 0 equal to one of the 478
    earlier eval worlds.
  - The overlap detection itself was checked: it finds 200 of 200 sampled kit35 judge worlds and 160 of 160 T worlds.
  - Statements: 1 in 61 worlds, 2 in 54, 3 in 45.
  - Worlds per predicate: author 160, closed 149, line 145, source 133, verified 95, peer_offers 76, foreign 53, unreviewed 40.
    Each is at least 20 %.
- **Sentences:** 1,752. The round trip passes: every sentence matches exactly one reading among all templates of all keys, and
  that reading is its own fact. Kit40's builder checks pass.
- **Output:** `eval_kit42_N.jsonl` sha256 **23118fae424e8d586914d6b3f0f31cee83350249375370fbacc9cef79848b998**, 160 items, ids
  `kit42N:L:0…159`, kit40's frame, gold = the seed solver's verdict. Four runs (two before and two after an unused constant was
  removed from the code) are byte-identical.

## Interpretations of the frozen text (approved by the coordinator on 06.12.2026 as pre-data clarifications, before any R answer)

The coordinator's check of this note (e44d832f) approved all four, as written below. They stand here, dated, before any R adapter
or R answer exists. The kit for the 3060 is `kit42/` (25 files, SHA256SUMS 7f568796…, KIT CLEAN), and its TASK is
`TASK-KIT42.md`; the coordinator pushes both.

1. **H1 pools T and kit40 H.** The prereg says "Exact McNemar on T and on kit40 H … Per seed: holds / …", one label per seed,
   without saying how two sets make one label. `score_kit42.py` decides on the pooled 320 items per seed and reports T and kit40 H
   apart, descriptively. The alternative is two tests per seed, with a rule for combining them.
2. **Reading table vs the three-seed labels.** The three-seed rule has no "no effect" label: 0 hold with ≥ 2 decided gives "does
   not hold". The scorer maps:
   - "does not hold" with at least one per-seed "reverse" → the row "C's extra rows help reading; content vs amount not
     separated";
   - "does not hold" without any reverse, and with no harm → the row "R reads about as well … not a proof of equality";
   - "holds" → the "holds" rows, with or without harm;
   - anything else → no pre-stated reading.
3. **The seed of N.** The prereg says "a seed fixed in the prereg" but gives no number. It is 4201, fixed in the code and here
   before any answer on N exists. It follows the 41xx seeds of kit41.
4. **Yardstick calls.** Y1 is `44=C′_T,C_T,C′_H,C_H` and Y1R is `44=R′_T,R_T,R′_H,R_H`, one seed each. The sentence follows the
   per-seed H1 verdict of the pooled 320.

## Answers needed (all with `phil_answers_k40.py reader`)

| Adapter | T (160) | kit40 H (160) | N (160) |
|---|---|---|---|
| R k42s44, k42s45, k42s46 | new | new | new |
| C kit40 s44, s45, s46 | exist (C8: 8a4cb6f3, 92c4ff31, 8b04a2f7) | exist (kit40 reader: bba72d0f, b73737c2, 80d5292d; H subset) | new |
| C′ r2s44 | new | new | new |
| R′ k42r2s44 | new | new | new |

kit40 H is answered as the whole `eval_kit40.jsonl` in reader mode through `run_kit42.py answers --mode reader`, which is the tested
path; the scorer takes the H subset.

**Time (estimate, 5.8–7.0 s per reader item):**
- C′ on T, kit40 and N, about 1.2 h;
- the controls on N, about 0.9 h;
- R and R′ (4 adapters) on T, kit40 and N, about 4.3 h.
