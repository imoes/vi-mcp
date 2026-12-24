# RESULT Z18b: a code rewrite of ProntoQA's plural sentences repairs the Z18 readers (14.12.2026)

**Status: scored.**
- Prereg: PREREG_Z18B.md, frozen at 1b344e6e (11:01:19Z), with Amendment 1 (1379aba0) and Amendment 2 (f4e4b011), both accepted
  by the coordinator before the step they change.
- The coordinator counted every output first.
- The frozen scorer (`z18b_score.py`, b74ef61f…) gave a byte-identical `score.json` in the coordinator's run and in mine
  (sha256 e486a291ab391742f4111e5359c29fe6c766ee43b36fdeb01e83367dd96bc6bf; my run 11:20:33Z, exit 0, empty stderr).

## 1. Decision

**(ii) SUPPORTED** (PREREG_Z18B §7). On fresh ProntoQA items, rewriting every plural universal sentence "Xs are [not] Y" into
"Every X is [not] Y" by code raises R1.7 from 37/500 to 344/500 on the median seed.

**What "(ii) supported" means here.** (ii) is supported in its core: the plural surface form is the main break. Its coverage
wording in RESULT_Z18 and paper §5.50 ("only 21 of 21,544 training sentences have the plural-subject form") is not supported: the
frequent "All" frame with invented plurals also fails (arm A, §2). The outcome label stays SUPPORTED, as frozen; this only states
what it means.

| R1.7 | U (as generated) | W ("Every X is …") | Δ(W − U) | W only / U only right | McNemar p (one-sided, exact) |
|---|---|---|---|---|---|
| seed 1 (**median**) | 37 (7.4 %) | **344 (68.8 %)** | **+61.4 points** | 309 / 2 | 1.2 × 10⁻⁸⁹ |
| seed 2 | 55 (11.0 %) | 413 (82.6 %) | +71.6 | 358 / 0 | 1.7 × 10⁻¹⁰⁸ |
| seed 3 | 48 (9.6 %) | 346 (69.2 %) | +59.6 | 298 / 0 | 2.0 × 10⁻⁹⁰ |

- The rule asks for Δ ≥ +20 points and p < 0.01 on the median seed, and Δ > 0 in all three seeds. All three hold.
- **Names on the rewritten W lines** (strict, median seed): 662 of 701, which is 0.944 ≥ 0.90. The reading table therefore gives
  **"(ii) supported: the plural form was the main break on ProntoQA"**.
- The plural-tolerant share is the same, 0.944. Seeds 2 and 3 have 0.987 and 0.986.

**What this does and does not say.**
- 68.8 % is R1.7 on **rewritten** fresh items. It is not a score on the ProntoQA test file and not a pipeline result on unaltered
  input. **No claim is made that Z18's bar (64.40 % [122]) is met.** The rewrite is a preprocessing step chosen after looking at
  the spent items, and it is specific to one generator and one sentence form.
- It says the plural form was the **main** break on ProntoQA, in the sense fixed in advance. It does not test (i), reading one
  sentence per call without a shared vocabulary (PREREG_Z18B §1). The remaining 31 % of W errors are not analysed here.
- ProverQA-hard and FOLIO are untouched; their Z18 failures broke earlier, at the statement (RESULT_Z18 §5.5).

## 2. Secondary reading: frame against morphology (arm A, decides nothing)

| R1.7 | U | A ("All Xs are …") | Δ(A − U) | A only / U only right | p |
|---|---|---|---|---|---|
| seed 1 (W's median) | 37 | 32 (6.4 %) | −1.0 | 2 / 7 | 0.98 |
| seed 2 | 55 | 31 | −4.8 | 1 / 25 | ≈ 1 |
| seed 3 | 48 | 27 | −4.2 | 4 / 25 | ≈ 1 |

- Arm A: **NOT SUPPORTED**. Δ(A − U) − Δ(W − U) = −62.4 points.
- The fixed cell (§7) is **"W gains, A does not: invented-noun plural morphology"**. Removing the plural helps; the frequent "All"
  frame with the plural kept does not. In seeds 2 and 3, A is a little worse than U.
- **Names** on the same 701 lines in their A form: 166 of 701, which is 0.237. In their U form ("Xs are …"): 0.292, plural-tolerant
  0.382. In the A form the reader coins the names about as badly as in the original plural form. In the W form it gets them right
  (0.944).

**Scope of this reading** (the coordinator's note, and PREREG_Z18B §11):
- It is the fixed reading of **this** design: one generator, one rewrite target per arm, one set of readers trained on one corpus.
- **W and A differ in more than the plural noun.**
  - W has a singular subject and object, an article ("a tumpus") and the verb "is".
  - A has plural nouns and "are", and no article.
  - So "invented-noun plural morphology" names the bundle that W removes and A keeps: plural noun forms together with plural
    agreement. This design cannot separate the noun suffix from "are". A form such as "Every X is …" against "All X are …" with
    the singular noun kept would be needed, and it is ungrammatical English.
- **In this design, frame frequency is neither needed nor enough.** It is not needed, because W's rare frame works ("Every" occurs
  13 times in the reader training data). It is not enough, because A's frequent frame fails ("All" occurs 2,284 times; training
  census, §1 of the prereg). The bundle caveat above applies to this statement too.
  - **Hypothesis:** the readers learned plural forms only for real English nouns ("things", "people") and have no rule for invented
    ones. "wumpuses" → `wumpuse` or `wump` is then a guess.

## 3. Reported beside, deciding nothing

| arm | seed 1 U → W (Δ) | seed 2 | seed 3 | outcome W | seed 1 U → A (Δ) | outcome A |
|---|---|---|---|---|---|---|
| R0.6 | 36 → 232 (+39.2) | 79 → 422 (+68.6) | 43 → 300 (+51.4) | SUPPORTED | 36 → 10 (−5.2) | NOT SUPPORTED |
| E1.7 (end-to-end label) | 321 → 302 (−3.8) | 414 → 409 (−1.0) | 337 → 330 (−1.4) | NOT SUPPORTED | 321 → 339 (+3.6, p 0.009) | NOT SUPPORTED (Δ < +5) |

- **R0.6** moves the same way, by less on the median seed. Names on its W lines: 0.904.
- **E1.7:** the rewrite does not make the task easier in general. Δ(W − U) is between −3.8 and −1.0 points in all seeds.
  - Its A arm on seed 1 gains +3.6 points with p = 0.009. That is below the +5-point line, so it is NOT SUPPORTED by the fixed rule.
    It is named here, not interpreted.
- **U against Z18:** R1.7 7.4 / 11.0 / 9.6 % against 45/500 (9.0 %) on the spent items. This is inside the expected 3–20 %, so
  there is no sign that the fresh items differ from the spent ones.
- **Falsifier on singular sentences** (§7): names on the "Every/Each" U lines are 0.965 / 0.986 / 0.962 for R1.7. Each is ≥ 0.90,
  so the falsifier is not met. The Z18 finding that singular sentences are read well (6 of 157 deviations) holds on fresh items.
- **Failure classes:** the only failure class in any R1.7 run is "unparsed": 12, 35 and 41 items per seed. Within a seed the count
  is the same in U, W and A.
  - **Hypothesis:** these come from lines that the rewrite does not change, the facts or the statement. This was not checked.
- **By gold label**, R1.7 W on the median seed: True 169 of 240, False 175 of 260. The gain is not a bias towards one label.

## 4. Predictions (PREREG_Z18B §9, before data)

| prediction | outcome |
|---|---|
| U, R1.7 about 9 % (3–20) | 7.4 % (held) |
| W, R1.7 about 55 % (25–80) | 68.8 % (held, upper half) |
| SUPPORTED about 0.6 | SUPPORTED |
| names on W lines about 0.93 | 0.944 |
| A, R1.7 about 30 % (10–60); "both gain" 0.5, "W gains, A does not" 0.35 | **6.4 %, outside the range**; "W gains, A does not" |
| R0.6 the same direction, lower | held (+39.2 against +61.4) |
| E1.7 Δ about 0 (±5) for W and A | held (−3.8, +3.6) |

The prediction for A was wrong, and in the direction of the less likely cell. The frequent frame does not carry the plural.

## 5. Run

**Generation and items** (CPU).
- ProntoQA v1 generator, commit 066f73fc, seed 181214, the frozen flags.
- First attempt at 11:01:26Z: the generator failed at import because `python -I` drops the script's directory from `sys.path`.
  Nothing was generated.
  - **Amendment 1** (1379aba0): `-E -s` instead of `-I`; a failed generation exits 1; an end-to-end test reproduces the
    development run of seed 7.
  - **The GEN_PINS guard:** with `-E -s` the generator's own directory is importable again. This is safe here only because
    `z18b_fresh.generate` checks the sha256 of every generator file (GEN_PINS) before the call. The check ran before the call in
    main_a1.
- Rerun into `main_a1` from 11:04:59Z to 11:05:05Z: every step exit 0. 500 items; gold 240 True / 260 False.

**Gate G1** (the coordinator counted it first, at 11:06:44Z).
- Rerun of the frozen code on the coordinator's copies: byte-identical.
- An independent recount with the coordinator's own rewrite rule: 0 mismatches.
- 0 of 500 contexts equal a spent one.

| check | W | A |
|---|---|---|
| sentence pairs | 8,670 | 8,670 |
| rewritten / unchanged / unrewritable | 4,018 / 4,652 / 0 | 4,018 / 4,652 / 0 |
| G1a meaning equal (generator's parser) | 8,670 / 8,670 | 8,670 / 8,670 |
| G1b form check (for W it includes "no are"); rewritten sentences parsed by the generator | true; 4,018 / 4,018 (the coordinator's recount: 0 W sentences with "are") | true; 4,018 / 4,018 |
| G1c clingo label = gold | 500 / 500 (U too) | 500 / 500 |

**GPU slot** on the RTX 3070, booked by the coordinator at 11:06Z (1 h, hard end 12:36Z). Image pinned by id, `--network none`,
`HF_HUB_OFFLINE=1`, the nine Z18 adapters at their Z18 hashes.
- 11:08:28Z: smoke and the six reader runs exit 0 (35–48 s each). The first E1.7 label step exited 1 after 0 s.
- Cause: frozen `z18_infer.py` takes exactly one item file in label mode (line 43), but the slot script passed three. No model had
  been loaded.
  - **Amendment 2** (f4e4b011): one label call per condition, all appending to the same output file. Three tests now check the
    slot script's call arguments, and the frozen script fails them.
- 11:14:52Z: rerun of only E1.7. The nine calls exit 0 (25–26 s each). ALL DONE at 11:18:43Z, peak GPU memory 4161 MiB.
- Outputs: fol files 3,152 keys each (the distinct sentences of U + W + A plus the statements); label files 1,500 keys each.
  Every row ends with EOS; no row ran out of memory.
- `SHA256SUMS_slot` (64 files): 314391f7…. The coordinator's check: 64/64.

**Commits** (branch z18, local): 1b344e6e freeze, 1379aba0 Amendment 1, f4e4b011 Amendment 2, and this file.

## 6. Limits

- One generator (ProntoQA v1), one rewrite per arm, one benchmark, readers from one training run of three seeds.
- The rewrite rule was chosen from the exploratory look at the spent items; that was the purpose of the study. The test items are
  fresh and were not read by me.
- W against A cannot separate the plural noun suffix from plural agreement ("are") or the article (§2).
- The strict name measure is a proxy for "the chain connects". The decision rests on accuracy, the names only on the reading table.
- What the 31 % of remaining W errors are is not known. They are not analysed, because any analysis would be exploratory.
- (i) is not tested. An inventory-conditioned reader (open point 17 of the paper) is still the test for it.
