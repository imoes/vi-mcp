# Z18 step 4 RESULT (Z18FT): on fresh items the second reader can be replaced by "Uncertain" (H-T SUPPORTED); the route adds to chain of thought only behind C's decisive answers (S-b SUPPORTED, S-a FALSIFIED)

Status: **counted; both scores recounted by the coordinator on 2026-12-23.**
- **Primary:** recount finished at 09:45:21Z (`date -u`).
  - The rerun of `z18ft_score.py primary` is byte-identical (`score/primary.json`, sha256 c8da684e…).
  - The coordinator's own script (`recount_z18ft_primary.py`, sha 39ceb35d…) checks the rules, deciding seeds, paired counts and
    Tango's Z, p and limits.
  - L\* and the out-of-memory classes were checked by hand.
- **Secondary:** recount finished after 18:08:12Z.
  - The rerun of `z18ft_score.py secondary` is byte-identical (`score/secondary.json`, sha256 9b906a3d…).
  - Every key it shares with the primary file is identical, so the primary is reproduced.
  - The coordinator recomputed the exact McNemar p values, the intersection-union step and Holm with its own code. The pair
    consistency (a_correct − a_only = b_correct − b_only) holds in all four tables.
- **Named limit of both recounts:** per-item correctness of W and R1.7 comes from the project's prover chain; it was not
  re-derived independently.
- **My count only, not recounted:**
  - the comparison with the expectations (§5);
  - the cost figures (§6);
  - the precision figures of C in §4 (simple ratios of recounted counts).

Prereg: `PREREG_Z18FT.md`, frozen in bc7bd306, sha256 b6130975…. Code and adapter hashes: `KIT_Z18FT.sha256` (sha256 237ff819…,
after deviation D1). Scorer: `z18ft_score.py`, sha256 85216002…, unchanged since the freeze. Output hashes:
`OUT_Z18FT_slot1.sha256` (31 lines) and `OUT_Z18FT_slot2.sha256` (12 lines); score hashes: `SCORE_Z18FT.sha256`.

## 0. Deviations and disclosures

1. **D1, a slot-driver fix after the freeze, accepted by the coordinator before any step ran.**
   - The first start of slot 1 (2026-12-22T10:48:36Z) crashed at once with `TypeError: 'float' object is not callable`.
   - Cause: the base class `z18inv_slot.Slot` sets `self.start` to the start time, which shadowed the method `start()` of
     `z18ft_slot.py`.
   - Fix in commit 8d54daa4: the method is renamed `begin()`. Two dry-run tests run both slot orders end to end with stub steps.
     `KIT_Z18FT.sha256` was updated to the new hashes (`z18ft_slot.py` c1bdbeec…, `test_z18ft.py` 25c4320d…).
   - No inference, rule, gate or scoring code changed. No step had run.
2. **`items_W` steps write no `.done` marker.** They take 0 s and are recomputed on a rerun from V's file. Their output is in the
   hash list. This changed nothing here; it is named because the other steps have markers.
3. **The Z18COT container and its data directory on the GPU host were removed** on 2026-12-22 at 10:52:46Z, before the restart of slot 1 at 10:53:03Z. The
   reused L\* file of slot 2 is the kit copy (`lstar_z18cot.json`, sha256 5a6a756c…), checked against its pin.
4. **The end of slot 1 was reported late.** The slot ended at 2026-12-23T02:57:47Z; I reported it at 09:38:24Z. The background
   notifications arrived about 6.7 h late. Nothing ran in between and no data changed. For slot 2 an end watcher on the GPU host
   wrote the exit code, finish time and output hashes itself (`SLOT_END.json`), and I read the host directly.
5. **The build's rejections sat exactly at the limit.** 31 records were rejected, all of class `context`. The stop rule is "more
   than 31" (1 % of 3,199), so the build passed, at the boundary.
6. **Overlap counts: "near" includes "exact".** The build report counts a removed record under every reference and class it hits.
   117 records were removed in all: 107 for dev medium and 107 for dev hard, each of them both exact and near. No record was
   removed for the training files or the templates.
7. **Slow batches in slot 2 are a note, not a deviation** (the coordinator's ruling). Some batches of the C runs took 20–40 min
   with the GPU at 97–98 %; these were long generations that ended out of memory (§2).
8. **Two of my statements about the slot-2 hash list were wrong and were corrected before the commit.** I had called it
   "line-by-line identical" to the watcher's list and "the same convention as slot 1". It has the same line set, not the same
   order, and it was first sorted by locale. It was regenerated in C-locale order (commit a1bd1c4d, sha256 81253d13…).
9. **The first secondary-score attempt used the wrong Python environment.** It stopped at the import of `clingo` before reading
   any file and wrote nothing. The run that counts used the environment of the primary score.

## 1. Items F

- **F is the pool minus overlapping records**, as the prereg requires this to be named (§2 step 3).
  - Source: ProverQA train `provergen-5000.json`, 5,000 records; 3,199 three-option records form the pool.
  - Rejected: 31 (`context`). Removed for overlap: 117 (above). Eligible: 3,051.
  - Draw: `random.Random(20261222).sample` of N = 500.
- **Labels of F:** True 200, False 192, Uncertain 108 (21.6 %). Dev medium had 39.8 % Uncertain.
- **Overlap on F:** 0 exact and 0 near lines against every reference (B, K, R, V training files; dev medium; dev hard; both CoT
  templates), over 6,298 lines.
- **Build outputs** (sha256): `items_ft.jsonl` ea639e39…, `v_items_ft.jsonl` 20f74cc0…, `cot_items_ft.jsonl` 06d96f17…,
  `gold_ft.jsonl` afea3dc5…, `records_ft.json` 711fffc5…; report `ft_report.json` 75d1135a….
- No item text of F was read by a person or an AI session before scoring (prereg §2). The OOM checks read only keys, lengths and
  flags.

## 2. The slots

Both slots ran on the RTX 3070 in the pinned image (sha256:cd9009f1…; torch 2.7.1+cu128, transformers 5.23.0, Python 3.11.13), bf16,
batch 8, with no token cap.

**Slot 1, the route.** Start 2026-12-22T10:53:03Z, HARD_END + 24 h; ended "ALL DONE" at 2026-12-23T02:57:47Z (57,884 s), exit 0.
Peak memory 7,839 MiB.

| step | seconds | rows | OOM rows (all long) |
|---|---|---|---|
| lstar (V_s1, 3 repeats) | 4,203 | — | 3 / 3 at 37,928 tokens |
| lstar_R17 (R1.7 s1, 3 repeats) | 4,192 | — | 3 / 3 at 37,928 tokens |
| vocab_V s1 / s2 / s3 | 9,822 / 16,219 / 17,147 | 500 each | 3 / 5 / 5 |
| items_W s1 / s2 / s3 | 0 | 492 / 491 / 493 W items | — |
| inv_W s1 / s2 / s3 | 692 / 3,233 / 675 | 6,152 / 6,174 / 6,171 | 0 / 1 / 0 |
| fol_R17 s1 / s2 / s3 | 502 / 697 / 499 | 6,272 each | 0 / 0 / 0 |

- L\* = 37,928 for both preflights, so the infra threshold 0.9 · L\* is 34,135.2. All 14 OOM rows ended at 37,045–37,046 tokens:
  class long; infra 0 on every seed.

**Slot 2, C.** Start 2026-12-23T09:57:23Z, HARD_END 2026-12-24T09:57:23Z; container exit 0 at 18:05:09Z (29,266 s wall time; the four runs sum to 29,264 s). Peak memory
7,835 MiB.
- **Host facts:** all six fields equal the Z18COT values (`differs {}`), so Z18COT's L\* was reused: 38,497 (3 repeats),
  threshold 34,647.3.

| run | seconds | rows | OOM batches | OOM rows (all long) | out sha256 |
|---|---|---|---|---|---|
| cot_greedy_ft | 7,019 | 500 | 14 | 2 (pg5000_0086, pg5000_3401) | f1672f44… |
| cot_s1_ft | 5,552 | 500 | 18 | 1 (pg5000_3401) | 51106219… |
| cot_s2_ft | 8,116 | 500 | 17 | 2 (pg5000_0086, pg5000_3401) | 543557f7… |
| cot_s3_ft | 8,577 | 500 | 20 | 2 (pg5000_3831, pg5000_3401) | 0504ce06… |

- All seven OOM rows ended at 38,361 tokens, above the threshold, so infra is 0. Rows that ran away without an OOM: 0 in every run.
  Both counts are computed from the row fields (`oom`, `oom_total_len`, `end`) with the frozen `z18v_gate_a1.oom_class`; the slot
  log only counts batches and rows.

## 3. Gates and verdicts

**Primary gate: TESTABLE**, reasons none. Every V, W and R1.7 file is complete with 0 missing and 0 unexpected keys; route and
R1.7 infra items are 0 on every seed.

**H-T: SUPPORTED** (row 4). Deciding W seed 2 (the median of R-B's 258 / 252 / 235); R1.7's deciding run is seed 3 (118).

| | R-U correct | R-B correct | R-U only | R-B only | d = p(R-B) − p(R-U) | 90 % Tango interval, p(R-U) − p(R-B) | upper bound for d | Tango Z, p (Δ = δ) |
|---|---|---|---|---|---|---|---|---|
| seed 2 | 255 | 252 | 3 | 0 | −0.006 | [0.000586, 0.014917] | −0.000586 < δ = 0.01 | 2.843, 0.00224 |

- **What it says:** on F, the second reader R1.7 can be replaced by the constant "Uncertain" on routed items at a margin of one
  point. R-U is not worse; on this seed it is 3 items better.
- **Why:** R1.7 answers almost only "Uncertain" or nothing on routed items. Its answers there: seed 1 Uncertain 70, False 1, none 6;
  seed 2 Uncertain 78, none 7; seed 3 Uncertain 74, True 1, none 6. "none" is wrong under R-B and becomes "Uncertain" under R-U.
- Per seed, R-B / R-U: 258 / 258, 252 / 255, 235 / 235. The descriptive superiority test "R-B better than R-U" gives p = 1.0 on
  seed 2 (0 : 3).

**Secondary gate: TESTABLE**, reasons none (host facts equal, L\* reused from its pin, four complete C runs, infra 0).

**Secondaries** (exact one-sided McNemar on W seed 2, rule better than C; the larger p of the two decodings; Holm over S-a and S-b).
The sampled median is C-s2 (341 / 344 / 349).

| hypothesis | decoding | rule correct | C correct | rule only : C only | p (one-sided) | verdict |
|---|---|---|---|---|---|---|
| S-a: R-C beats C | greedy | 283 | 347 | 65 : 129 | 0.99999876 | **FALSIFIED** (rule ≤ C on the point estimate) |
| | sampled median | 282 | 344 | 65 : 127 | 0.99999775 | |
| S-b: R-G beats C | greedy | 361 | 347 | 16 : 2 | 0.000656 | **SUPPORTED**, Holm-adjusted p = 0.00131 |
| | sampled median | 358 | 344 | 16 : 2 | 0.000656 | |

- **S-a FALSIFIED:** putting C behind the route ("W if consistent, else C") is 64 items below C alone. The route's own answers on
  the items it keeps are worse than C's.
- **S-b SUPPORTED:** keeping C's True/False answers and letting the route answer only where C says Uncertain or nothing gains 14
  items over C under both decodings (+2.8 points). It is the first preregistered gain of the route over a same-size
  chain-of-thought model in Z18. It is small, it rests on 18 discordant items, and it holds on F only.
- **R-G's branches** (greedy / sampled median): C's answer kept 401 / 396; W's answer 79 / 82; R1.7's answer 10 / 13; C's own
  Uncertain or "none" kept 10 / 9.

## 4. Descriptive (reported, never gating)

**C per run** (n = 500; gold True 200 / False 192 / Uncertain 108):

| run | correct | runaways | parse rules json / answer_key | predicted True / False / Uncertain / none | recall True | recall False | recall Uncertain |
|---|---|---|---|---|---|---|---|
| greedy | 347 | 2 | 496 / 2 | 236 / 165 / 97 / 2 | 156/200 | 123/192 | 68/108 |
| s1 | 341 | 1 | 497 / 2 | 225 / 170 / 104 / 1 | 149/200 | 123/192 | 69/108 |
| s2 | 344 | 2 | 496 / 2 | 227 / 169 / 102 / 2 | 152/200 | 124/192 | 68/108 |
| s3 | 349 | 2 | 496 / 2 | 235 / 165 / 98 / 2 | 156/200 | 128/192 | 65/108 |

- C against the constant "Uncertain" (108): every C run is above it, two-sided p ≤ 3.8·10⁻⁴⁴.
- **C against R1.7** (two-sided McNemar, deciding R1.7 seed 3 at 118): greedy 347, 268 : 39, p = 3.5·10⁻⁴³; sampled median 344,
  266 : 40, p = 4.1·10⁻⁴².
- **C against R-B** (seed 2 at 252, two-sided): greedy 171 : 76, p = 1.4·10⁻⁹; sampled median 167 : 75, p = 3.2·10⁻⁹.
- **C's precision by answer type, greedy (my ratios of recounted counts):** its True/False answers are right 279 of 401 times
  (69.6 %); its Uncertain answers 68 of 97 (70.1 %). On D (C-greedy, medium; RESULT_Z18COT §3) the same ratios were 195 of 392
  (49.7 %) and 75 of 103 (72.8 %).

**The route per W seed:**

| seed | W correct | routed (inconsistent) | gold of routed True / False / Uncertain | W selective: kept, coverage, accuracy on kept | R-B | R-U | R-C greedy | R-G greedy |
|---|---|---|---|---|---|---|---|---|
| 1 | 244 | 77 | 26 / 37 / 14 | 423, 0.846, 0.577 | 258 | 258 | 299 | 357 |
| 2 | 235 | 85 | 33 / 32 / 20 | 415, 0.830, 0.566 | 252 | 255 | 283 | 361 |
| 3 | 224 | 81 | 29 / 41 / 11 | 419, 0.838, 0.535 | 235 | 235 | 274 | 350 |

- W's other failures (seed 1 / 2 / 3): unparsed 38 / 32 / 26; writer_unparsed 8 / 9 / 7; runaway 0 / 1 / 0.
- R1.7 alone: 116 / 119 / 118 correct; it answers 91.6–94.6 % of items, and it is right on 98–101 of the 108 Uncertain items and on
  8–11 of the 200 True and 9 of the 192 False items per seed.

## 5. Against the expectations of PREREG_Z18FT §5 and §7 (written before data; my count)

- **H-T "leans SUPPORTED, near the margin":** held. c = 0, b = 3; the prereg had computed that SUPPORTED needs c ≤ 1 at b = 0.
- **S-a "NOT SHOWN, direction positive but small":** did not hold. FALSIFIED, by 64 items.
- **S-b "FALSIFIED or NOT SHOWN":** did not hold. SUPPORTED.
- **Why both secondary expectations failed** (descriptive only, not a tested explanation): they were built on D, where C was
  weaker (270 of 500) and its decisive answers were right only about half the time. On F, C is much stronger (341–349 of 500), and
  its decisive answers are as precise as its Uncertain answers (69.6 % against 70.1 %, §4). So the route's answers on the items it
  keeps (53–58 % on kept items) lose against C, which sinks R-C, while R-G replaces only C's 99 (greedy) or 104 (sampled median) non-decisive answers. F's
  difficulty is unknown (prereg §2), so this is no statement about ProverQA medium.
- **Slot 1 cost "about 7.5–8.5 h":** did not hold. It took 16.1 h; V alone took 43,188 s against the 15,713 s measured in Z18FB.
- **Slot 2 cost "about 8–24 h":** held. It took 8.1 h, without a re-measured L\*.

## 6. Cost (my count)

- **Route, slot 1:** 57,884 s wall time, start to "ALL DONE" (about 3 s more than the step sum). V is 74.6 % of it (43,188 s).
  The two L\* preflights took 8,395 s. W and R1.7 together took 6,298 s.
- **C, slot 2:** the four runs sum to 29,264 s; the wall time from start (09:57:23Z) to the container exit (18:05:09Z) is
  29,266 s. 69 OOM batches in all. Batches that end out of memory are split and retried, as in RESULT_Z18COT §5; they explain the
  20–40 min batches.
- **R-G needs both:** the route on every item (it must be ready for C's non-decisive answers) and C on every item. Only V, W and
  R1.7 scale with the items (49,486 s here); the two L\* preflights (8,395 s) are fixed. Computing the route only for C's
  Uncertain or "none" items (99 or 104 of 500) would cut the per-item route compute by about 80 %, or about 68 % of slot 1's route
  time including the fixed preflights (0.8 × 49,486 / 57,884) (Schätzung, not measured).

## 7. What it changes

- **The second reader is not needed on fresh items.** R-B's fallback R1.7 acts like the constant "Uncertain"; the named rule R-U
  is non-inferior at one point. The parsimonious route is "W, else Uncertain". This sharpens the post-hoc observation of
  RESULT_Z18FB §9 into a preregistered result on fresh items.
- **The route does not replace chain of thought, but it can complete it.** At 1.7B, a route that answers first and hands its
  failures to C loses clearly (S-a). A gate that keeps C's decisive answers and asks the route only where C abstains gains 2.8
  points (S-b), with 16 : 2 discordant items.
- **Comparison with prior work** (sources read in full and quoted in PREREG_Z18FT §8):
  - Logic-LM falls back to chain of thought on un-executable logical forms (Pan et al., arXiv 2305.12295 v2, §4.1). R-C is that
    fallback moved to inconsistent theories. On F at 1.7B it loses to C alone.
  - Canoğlu and Qara (arXiv 2611.10319 v1, Sec. 3.4) keep a decisive LLM verdict and let the prover act on Uncertain. R-G turns
    this around and keeps the decisive verdict of C. Our gain is in the same direction as theirs, at 1.7B instead of hosted models,
    and on fresh ProverGen items instead of the ProverQA hard split.
  - LINC reports chain of thought and the logic route as "complementary methods which fail under distinct circumstances"
    (Olausson et al., arXiv 2310.15164 v2, §5.2). S-b is consistent with that at 1.7B; it does not test it.
- **Research after the result** (2026-12-23; for the next step only, nothing here changes a verdict): see §9.

## 8. Bounds

- One base model family (Qwen3-1.7B for C; the Z18 adapters for V, W and R1.7), one prompt for C, one fixed parser, n = 500.
- **F is the pool minus 117 overlapping records**, from ProverQA's train file; its difficulty is unknown, and its Uncertain share
  (21.6 %) is lower than dev medium's (39.8 %).
- The verdicts use one deciding W seed (2), as frozen. The other seeds are descriptive (§4): R-G greedy beats C greedy on all three
  (357 / 361 / 350 against 347), R-C loses on all three.
- **Rule (b) was proposed after the Z18COT result on D** (prereg §1). Its test here is fresh and preregistered; its motivation is
  post hoc.
- Per-item correctness of W and R1.7 comes from the project's prover chain (named limit of both recounts).
- S-b is a gain over C, not over a stronger comparator. It says nothing about larger models.

## 9. Research after the result

On 2026-12-23, after both recounts, the arXiv PDFs below were fetched, converted with `pdftotext`, and every quote was found in
that text. Logic-LM v2 and LINC v2 are byte-identical to the copies pinned in PREREG_Z18FT §8. The new PDFs are kept in the data
directory `sources_result/` with a `SHA256SUMS` file (written 18:10:43Z, `date -u`). Page numbers are PDF pages.

| ref | version, sha256 of the PDF | what it says, verbatim |
|---|---|---|
| Pan et al., Logic-LM, arXiv 2305.12295 | v2, ccf392ba… (pinned); v1, 8e331290… | v2 §4.1, p. 7: "For these un-executable cases, we fall back on using chain-of-thought to predict the answer." The paper does not report the backup's share; it gives execution rates (Table 3, p. 8: GPT-4 "Exe_Rate scores of 79.9% and 32.6%" on FOLIO and AR-LSAT). v1 has no fallback. |
| Olausson et al., LINC, arXiv 2310.15164 | v2, 53d1692d… (pinned) | Abstract: "they exhibit distinct and complementary failure modes." §3, pp. 3–4: "K-way majority voting … reported accuracies reflecting K=10-way majority voting". §5.2: "LINC's precision when predicting True or False is very high (93%) compared to that of CoT (81%)" (GPT-4, FOLIO). |
| Ye et al., SatLM, arXiv 2305.09656 | v3, bdd028cf…, 33 pages | §4.4, p. 8: errors "allow us to abstain from making likely incorrect predictions". Conclusion, p. 10: "Future research can explore an integration or ensemble of these two prompting styles." No fallback to chain of thought. |
| Zhao et al., Automatic Model Selection with LLMs for Reasoning, arXiv 2305.14333 | v2, 7fb3c842…, 26 pages | §2.2, p. 3: "When ACoT and APAL yield different results, we move to the model selection phase. The LLM is prompted again … and tasked to select the better method". Mainly arithmetic tasks. |
| Liu et al., Plan, Verify and Switch (XoT), arXiv 2310.14628 | v2, e4b5aef4…, 16 pages | Abstract: XoT "actively checks the validity of the generated answer and incorporates the feedback from external executors, allowing it to dynamically switch among different prompting methods." Only the abstract was read. |

**What this places, and what it contradicts:**
- **R-C is the Logic-LM order** ("route first, chain of thought behind"), with the fallback moved from un-executable forms to
  inconsistent theories. At 1.7B on F it loses to C alone (S-a).
- **LINC's precision finding points the other way.** With GPT-4 on FOLIO the solver's True/False answers are more precise than
  chain of thought's (93 % against 81 %), which would favour "trust the solver's decisive answer". At 1.7B on F the route's answers
  on kept items are right 53–58 % of the time (W selective, §4), below C's decisive 69.6 %. So at this size the trust order is
  reversed. This is a descriptive comparison across models, datasets and definitions, not a test.
- **R-G is a selection by C's own abstention.** Zhao et al. select by disagreement and an extra LLM call; XoT switches after a
  verification step. R-G needs neither: C's Uncertain or missing answer is the switch. I found no logic-solver paper that uses
  exactly "chain-of-thought answer unless it abstains, then the solver route". That search was not systematic, so this is no
  claim of novelty.

**Proposals for the next step** (none is tested; each needs a prereg and fresh items, because F is now used):
1. **A lazy R-G:** run V, W and R1.7 only on C's non-decisive items (99 or 104 of 500 here). The rule is the same; outputs can still differ slightly, because a different batch composition can change bf16 greedy outputs (prereg §3). About
   80 % less per-item route compute, about 68 % of the route's slot time with the fixed preflights (Schätzung, §6). This is an engineering change, testable on F without a new claim.
2. **The route's branch by majority over the three W seeds** (LINC's K-way vote). On F, R-G greedy is 357 / 361 / 350 per seed;
   whether a vote helps is open. It must be judged on fresh items, not chosen on F.
3. **R-U instead of R-B inside R-G**, since H-T shows the second reader can be replaced by "Uncertain". This removes R1.7 from the
   whole stack (R1.7 decided 10–13 items of R-G here).
