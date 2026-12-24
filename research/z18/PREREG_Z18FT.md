# Z18 step 4 PREREG (Z18FT): does the fallback target matter, and can the route add to chain of thought, on fresh items?

Status: **FROZEN** (2026-12-22). The coordinator checked the candidate 513d2153 (by 10:42:20Z). This version applies its two
text fixes (§6 driver as a Hypothese, §10 list) and the exact/near split of the removal counts it made a condition (§2). It replaces `PREREG_Z18FT_DRAFT.md` (ac4f9eb1, sha256 d3cc80ee…). The draft
stays in the history. The coordinator reviewed that draft on 2026-12-22: 4 decisions and 6 points, all handled below.
Nothing runs before:
1. the coordinator checks this frozen version and the hashes in `KIT_Z18FT.sha256`;
2. the build (`z18ft_data.py`, frozen here) runs, and its report hash goes to the coordinator;
3. the coordinator books a GPU slot.

**One change against the coordinator's decision 1, accepted by the coordinator on 2026-12-22** (§2, step 3). Items that overlap a reference are removed from the
pool *before* the draw, instead of stopping the build after it. Without this change, one shared sentence would make the whole
study NOT TESTABLE.

## 1. Why, and where the comparators come from

- **Z18FB** (RESULT_Z18FB, SUPPORTED against R1.7 on ProverQA medium) froze the rule "W's answer; if the frozen solver finds W's
  theory `inconsistent`, R1.7's answer". That rule was chosen post hoc on ProverQA-hard.
- **Post-hoc observation, RESULT_Z18FB §9** (recounted by the coordinator):
  - R1.7 answers Uncertain on 93–95 % of medium items.
  - Fallback minus W, per seed: +12 / +20 / +22 Uncertain, +1 / +1 / +1 False, 0 True.
  - So "inconsistent → R1.7" behaves on medium almost like "inconsistent → Uncertain". The coordinator asked (2026-12-21) that this
    simpler rule becomes a named, preregistered rule here.
- **Z18COT** (RESULT_Z18COT, FALSIFIED, recounted): a same-size chain-of-thought model C (Qwen3-1.7B, thinking off) is not beaten by
  the fallback on medium (272 against 270 greedy and 274 for the sampled median). No difference was detected (two-sided p 0.95);
  this is not an equivalence test.
- **Rules (a) and (b) were proposed AFTER the Z18COT result on items D** (D = the dev items medium and hard).
  - I proposed them on 2026-12-22 after reading arXiv 2611.10319 v1 (§8). The coordinator accepted them for this study, with
    conditions.
  - Their motivation is post hoc; their test is fresh, on F only.
  - The rule against reuse stands (PREREG_Z18COT §3): no threshold, rule or choice here is tuned on C's outputs on D.
  - D-derived notes that shaped the expectations (§5) are named there. None is used for tuning.
- **Earlier proposal** (RESEARCH_Z18FB §5, 2026-12-21, before any C output existed): vary the fallback target (baseline, chain of
  thought, abstain); score abstention by selective accuracy (SatLM §4.4); use fresh items. This study is that proposal plus (a)
  and (b).

**The coordinator's decisions on the draft (2026-12-22):**

| # | open point | decision | its reason, in short |
|---|---|---|---|
| 1 | items F | three-option records only, N = 500, `random.Random(20261222).sample` over the pool sorted by record index | format and label set equal the dev sets |
| 2 | W-other control | dropped | the vocabulary question is settled on medium; this study asks about the target |
| 3 | L\* for C | reuse Z18COT's L\*, as a gate condition: only if slot 2's host equals Z18COT's on six fields (§6), else re-measure | an unattended driver upgrade on this host happened before (2026-12-05) |
| 4 | form of H-T | non-inferiority of R-U against R-B, margin δ = 1 point (5 of 500) | the study asks whether the second reader can be replaced by a constant, a parsimony question; superiority could not tell "equal" from "underpowered" |

## 2. Items F

- **Source:** ProverQA train `provergen-5000.json`, sha256 c5895d323f88c456cededb28b0935155a61dc9b3d3f573addf4200d552abdc46. It
  comes from the same generator as the test sets. It was excluded from all Z18 training (PREREG_Z18.md §4, line 78) and was never a
  Z18 test set.
- **Format, counted by code on 2026-12-22, item text masked** (`z18ft_shape.py`, `z18ft_shape2.py`, committed with this
  prereg; only shapes seen at least 50 times were printed):
  - 5,000 records, each with system / instruction / input / output.
  - Every instruction is `Context:\n<context>\n\nQuestion: <question>\n\nOptions:\n<options>`.
  - 3,199 records have the options "A) True / B) False / C) Uncertain"; 1,801 have only "A) True / B) False".
  - Every three-option question starts with "Based on the above information, is the following statement true, false, or
    uncertain? " and has exactly one "?". No three-option context contains a blank line.
  - The output is JSON with keys reasoning and answer in 3,196 of the 3,199; 3 do not load as JSON. In every output that loads,
    the JSON answer equals the letter of the last "correct option is: X." phrase.
  - Labels by that phrase: True 2,124, False 2,103, Uncertain 773 over all 5,000. Uncertain occurs only in three-option records:
    773 of 3,199 (24.2 %), against 199 of 500 (39.8 %) on dev medium.
- **The build rule** (`z18ft_data.py`, in this order):
  1. **Pool:** every record whose instruction ends with the three options (3,199 by the count above).
  2. **Parse each pool record** (`parse_record`). It is never repaired. Reject classes:
     - `markers`: the markers are not exactly the shape above;
     - `options`: the options are not exactly the three;
     - `question`: the stem is not the dev stem, or there is not exactly one "?", or the statement is empty;
     - `context`: empty, a blank line, or no sentence after `z18_split.sentences`;
     - `gold_missing`: no "correct option is: X." phrase;
     - `gold_conflict`: the output loads as JSON and its answer differs from the phrase.

     The gold is the letter of the last phrase. A JSON form that does not load is no reason to reject (3 known cases).
     **If more than 1 % of the pool is rejected (more than 31), the build stops.**
  3. **Overlap exclusion — CHANGED, needs the coordinator's yes.** A parsed record is removed from the pool if any of its lines
     (context sentences and statement, `z18_split`) equals a reference line exactly (`z18v_data.norm`) or nearly
     (`z18fb_data.loose`). These are the thresholds of Z18FB. The references are:
     - the training rows of B, K, R1.7 and V (`z18fb_data.train_sentences`; files pinned by sha256, PREREG_Z18FB §2);
     - the dev items of ProverQA medium and hard (sentences and statement, `z18_data.read_test`) — coordinator point 5;
     - the two pinned CoT templates `medium_CoT` and `hard_CoT`: their demonstration contexts, statements and reasoning sentences
       — coordinator point 5. C's prompt carries these demonstrations.

     Removals are counted per reference, split into exact and near (a record can count in both). **The coordinator accepted
     this change on 2026-12-22**, on two conditions: the build report gives these counts, and the RESULT names F as "the pool
     minus overlapping records", with the counts. The stops stay as listed. **Why the change:** the coordinator asked for 0 exact and 0 near on F. F comes from the
     same generator as D, so a shared sentence is possible, and I have not counted it, so as not to look at the pool before the
     freeze. Under the draft rule, one hit after the draw would stop the build and make every claim NOT TESTABLE. Removing hits
     before the draw meets the same requirement on F and keeps N = 500. **Defect:** F is then "the pool without overlapping
     records", not the whole pool; the number removed is reported.
  4. **Draw:** `random.Random(20261222).sample` of **N = 500** from the remaining records sorted by record index; then sorted by index.
     Fewer than 500 remaining stops the build. Item ids: `pg5000_<record index, 4 digits>`.
  5. **Recount on F:** the overlap of the 500 drawn items with every reference, with `z18fb_data.overlap` for the training files.
     It must be 0 exact and 0 near against each (gate condition 1).
- **Outputs** (no gold in any file that goes to the GPU host; a test checks the field sets):
  - `records_ft.json` and `gold_ft.jsonl`, CPU host only;
  - `items_ft.jsonl`: the `z18_data.read_test` format, for R1.7 and the scorer;
  - `v_items_ft.jsonl`: V and W items, with every item testable (no FOL exists);
  - `cot_items_ft.jsonl`: C's prompts, built with `z18cot_data.messages` and the **medium_CoT** template. F has no level; medium is
    the level of the Z18COT comparison.
  - `ft_report.json`: counts and hashes only.
  - The partner field in `v_items_ft.jsonl` is a seeded derangement of the ids. The frozen `z18v_items.build` needs it and writes a
    W-other file that is never run.
- **The build report** holds the pool size, rejections by class, removals by reference (exact, near, any), N, the label counts of F, the overlap on F,
  the input pins and the output hashes. The label counts are the only property of F seen before scoring.
- **Disclosed defects:**
  - **The difficulty of F is unknown.** The file has no level field and no FOL. The FOL-based descriptive counts of Z18FB are not
    made.
  - **Its Uncertain share** (about 24 % in the pool) is lower than dev medium's 39.8 %. "Inconsistent → Uncertain" has a lower base
    rate here. This is reported; no rule depends on it.
  - **I read the file's text on 2026-12-13 during Z18**, where reading the train file was allowed (PREREG_Z18.md line 184). So F is
    fresh for every model and run, but not strictly unseen by me. From the coordinator's review on, no item text of F is read by a
    person or an AI session before scoring. Format checks read keys, masked shapes and counts only.

## 3. Arms and inference (no training)

| arm | what | seeds | code |
|---|---|---|---|
| V | writes the vocabulary per item (frozen Z18V adapters `V_s<i>`) | 1, 2, 3 | `z18ft_infer.py vocab` = `z18v_infer_a1.py` (sha256 36782933…), unchanged |
| W | the B reader (`B_s<i>`) reads each sentence with V's vocabulary; the frozen solver decides | 1, 2, 3 | `z18v_items.py` (6ffa6626…), then `z18ft_infer.py inv` = `z18v_infer_a1.py` |
| R1.7 | the Z18 baseline reader (frozen adapters `R1.7_s<i>`), one FOL line per unique sentence | 1, 2, 3 | `z18ft_infer.py reader` |
| C | Qwen3-1.7B as released, chain of thought, thinking off, ProverGen CoT prompt, fixed parser (PREREG_Z18COT §4–§5) | greedy; sampled 0.7 / 0.8 / 20 / 0 with seeds 1, 2, 3 | `z18cot_infer.py` (d4dd4ff0…) and `z18cot_score.parse` (737a9831…), unchanged |

- **Adapters** are pinned by sha256 in `z18ft_slot.ADAPTER_PINS`: B and V from `KIT_Z18FB.sha256`, R1.7 from `Z18INV_KIT.sha256`.
  The kit builder refuses a mismatch, and the slot checks the kit's `expected.sha256` before any step.
- **R1.7's inference is infrastructure-new.**
  - On D, R1.7 ran with `z18_infer.py` (batch 64, then a batch-1 rerun of its OOM rows).
  - On F it runs with `z18ft_infer.py reader`. That is `z18v_infer_a1.py` unchanged, plus one mode whose work list is
    `z18inv_infer.work_list("reader")`: the Z18 reader prompt `z18_data.R_PROMPT`, keyed by sentence. A test checks the prompt and the
    work list against both.
  - So R1.7 gets the batch, OOM recovery and `oom_total_len` of V and W. Only that makes its infrastructure OOM classifiable
    (gate condition 4).
  - Greedy outputs at batch 8 may differ from batch 64 in bf16. That is a named difference. R1.7 on F is a fresh run either way.
- **W-other: dropped** (decision 2).
- **No token cap anywhere** (user rule). Batch 8, bf16, greedy for V, W and R1.7.
- **L\* preflights:**
  - `lstar` with adapter V_s1, for V and W, as in Z18FB;
  - `lstar_R17` with adapter R1.7 s1, for R1.7 (coordinator point 9);
  - for C, decision 3 (§6, secondary condition 4).

## 4. Rules, all frozen here (per item; "correct" = answer equals gold)

Shared definitions, all from existing code:
- **Consistent:** W's failure class is not `inconsistent` (`z18v_step1.fallback`, unchanged). Every other W failure (unparsed,
  writer_unparsed, runaway and the rest) counts as wrong, exactly as in Z18FB.
- **Seeds:**
  - R1.7's deciding run: the median of its three accuracies on F (`z18_score.median_seed`, ties by seed number).
  - W's deciding seed: the median of R-B's three accuracies (the same function), as in Z18FB.
  - Every rule uses this one W seed and this one R1.7 run, so all comparisons are paired on the same W.
- **C's answer:** `z18cot_score.per_item_c`. A runaway, unparsed or missing answer is "none", which is wrong.
- **C's run in (a) and (b):** each rule is formed twice, with C-greedy and with the C-sampled median run (the median of the three
  sampled accuracies on F). **No other sampled run enters a rule** (coordinator point 7).

The rules (`z18ft_score.rules`; a test checks every branch, and R-B against `z18v_step1.fallback`):
- **R-B** (the Z18FB rule): W's answer if consistent, else R1.7's answer.
- **R-U** (the named rule): W's answer if consistent, else "Uncertain".
- **R-C, rule (a):** W's answer if consistent, else C's answer.
- **R-G, rule (b):** in this order:
  1. if C's answer is True or False, C's answer;
  2. else, if W decided (no failure), W's answer;
  3. else, if W is `inconsistent`, R1.7's answer (R-B's routed answer; "none" if R1.7 failed);
  4. else, W failed in another way and R-B's answer is wrong: **C's own answer** (Uncertain or "none"). This is a free choice,
     named here.
  - The rule never compares two answers, so it needs no tie-break (coordinator point 7). Example: C says Uncertain and R-B's answer
    is Uncertain. Then step 2 or 3 gives Uncertain, so R-G = Uncertain.

## 5. Hypotheses and verdicts

**Primary H-T: R-U is non-inferior to R-B, margin δ = 1 percentage point** (decision 4). This asks whether the second reader can be
replaced by the constant "Uncertain".
- **Estimate:** d = p(R-B) − p(R-U) on the deciding W seed, paired, n = 500.
- **Bound:** the one-sided 95 % upper confidence bound for d. It is minus the lower limit of **Tango's score interval** at level
  90 % for p(R-U) − p(R-B) (Tango 1998, eqs. (24)–(26), (32)–(33); §8).
  - Tango (Sec. 4): testing equivalence "at one-sided significance level α is equivalent to judging whether the lower limit of the
    1 − 2α level confidence interval is greater than −Δ".
  - Implementation: `z18ft_score.tango_z`, `tango_limits` (bisection, 200 steps), `noninferiority`.
  - It is tested against every number the paper prints: Table I (9 rows of Z and 90 % limits); Sec. 6.1 (Z = 1.709, one-tailed
    p = 0.044, lower limit −0.096); Sec. 6.2 (Z = 1.73, 95 % interval −0.027 to 0.390); and the closed forms (29), (31), (34).
  - Tango's Z at Δ = δ and its one-sided p are reported beside the bound.
- **Rows** (coordinator, 2026-12-22), checked in this order:

| row | condition | verdict |
|---|---|---|
| 1 | a §6 gate condition for the primary holds | NOT TESTABLE |
| 2 | point estimate d ≥ δ (in counts: 100 · (R-B correct − R-U correct) ≥ n) | FALSIFIED (the second reader is worth at least δ) |
| 3 | upper bound ≥ δ | NOT SHOWN |
| 4 | upper bound < δ | SUPPORTED (R-U non-inferior: the second reader can be replaced by "Uncertain" at this margin) |

- **What the bound needs** (computed by `tango_limits`, n = 500). Let b = R-U right only and c = R-B right only.
  - With b = 0: SUPPORTED needs c ≤ 1 (bounds: c = 0 → 0.0054, c = 1 → 0.0089, c = 2 → 0.0120).
  - With b = c: SUPPORTED needs c ≤ 3 (c = 3 → 0.0097, c = 4 → 0.0107).
  - So the verdict rests on a handful of routed items.
- **Expectation** (Schätzung): leans SUPPORTED, near the margin.
  - **Source, D-derived:** RESULT_Z18FB §9. Fallback minus W was +1 False and 0 True per seed on medium. So R1.7 was right with a
    decisive answer on a routed item about once per seed, which gives c ≈ 1.
  - F's lower Uncertain share and unknown difficulty can move this either way. This prior comes from D and is stated, not hidden.
- **Descriptive, never gating:** the exact one-sided McNemar test "R-B better than R-U" on the deciding seed, and per seed.

**Secondary S-a and S-b: tested, Holm over the two at family α = 0.05.**
- **S-a:** R-C beats C. **S-b:** R-G beats C.
- **Each is an intersection-union test.** It holds only if both of these hold, each by an exact one-sided McNemar test:
  - the rule with C-greedy beats C-greedy;
  - the rule with the C-sampled median beats the C-sampled median.

  Its p is the larger of the two (PREREG_Z18COT §4: a claim must hold against both decodings). Both p then go into Holm
  (`z18ft_score.holm`, step-down).
- **Verdict per secondary**, in this order:
  - NOT TESTABLE if a §6 condition for the secondaries holds;
  - FALSIFIED if the rule is ≤ C under either decoding on the point estimate;
  - NOT SHOWN if its Holm-adjusted p ≥ 0.05;
  - SUPPORTED otherwise.
- **Expected direction** (Schätzung; coordinator point 8):
  - **S-a: NOT SHOWN, direction positive but small.**
    - Source: D, fallback ≈ C (272 against 270 / 274; RESULT_Z18COT §2).
    - R-C differs from R-B only on routed items, where C answers instead of R1.7. C is far better than R1.7 on medium (two-sided
      p ≤ 2.35·10⁻⁵, RESULT_Z18COT §3).
    - So R-C should sit a few items above R-B ≈ C, too few for the test.
  - **S-b: FALSIFIED or NOT SHOWN.**
    - Source: D, RESULT_Z18COT §3, C-greedy on medium. Of its 392 True/False answers, 195 are right (107 + 88), about 50 %. Of its
      103 Uncertain answers, 75 are right, about 73 %.
    - R-G keeps the weaker half of C's answers and replaces the stronger half.
    - These counts were read in RESULT_Z18COT after (b) was proposed. They are named here and tune nothing.

**Descriptive, never gating:**
- every rule on all three W seeds;
- W alone and R1.7 alone, per seed;
- C per run, with per-label recall, parse rules and runaways;
- the constant answer "Uncertain";
- per W seed: the number of routed items, R1.7's answers on them and their gold labels;
- **W's selective accuracy:** abstain on inconsistent theories; report accuracy on the kept items and the coverage (the SatLM §4.4
  view, beside R-U);
- R-G's branch counts;
- C against R1.7 and against R-B, two-sided.

## 6. Gate (the one list for each claim)

**Primary H-T is NOT TESTABLE if, and only if, one of these holds** (`z18ft_score.route_gate`):
1. **The build failed:**
   - a build output differs from its hash in the build report;
   - the overlap on F is not 0 exact / 0 near against every reference;
   - the rejections are above 1 % of the pool;
   - a pin in the report differs (source file, `z18_split`, the four training files, the templates);
   - the ids of `items_ft` and `v_items_ft` differ, or N differs from the report.

   Code and adapter pins are checked by the slot (`expected.sha256`, `ADAPTER_PINS`). A mismatch there stops the slot, and condition
   3 follows.
2. **A preflight is missing:** `lstar.json` (V/W, adapter V_s1) or `lstar_R17.json` (R1.7, adapter R1.7 s1).
3. **A row is missing:** on any seed, V's vocabulary for any of the N ids; W's item file; any W reader row of a W item; or R1.7's row
   for any sentence or statement of F.
4. **More than 5 items of one run are touched by an `infra` out-of-memory row** (oom_total_len < 0.9 · L\*), as in Z18FB and Z18COT:
   - V and W together per seed, against the V_s1 L\*;
   - R1.7 per seed, against the R1.7 L\*. A sentence row counts for every item that contains the sentence.

**S-a and S-b are NOT TESTABLE if, and only if** (`z18ft_score.c_gate`):
1. primary condition 1, 2, 3 or 4 holds;
2. C-greedy or any of C-s1, C-s2, C-s3 is missing or partial;
3. one C run has more than 5 infra items, against C's L\*;
4. **C's L\* (decision 3):**
   - `host_facts.json` or `lstar_source.json` is missing; or
   - L\* was reused although a host field differs, or the reused file differs from its pin; or
   - `lstar.json` is missing.

   **The rule:** slot 2 records six fields inside the container, `z18ft_slot.host_facts`:

   | field | read by | Z18COT value |
   |---|---|---|
   | `gpu_name` | nvidia-smi | NVIDIA GeForce RTX 3070 |
   | `driver_version` | nvidia-smi | 580.196.07 |
   | `torch` | package metadata | 2.7.1+cu128 |
   | `transformers` | package metadata | 5.23.0 |
   | `cuda` | `torch.version.cuda` | 12.8 |
   | `image_id` | `Z18_IMAGE_ID`, passed by the launcher from `docker image inspect` | sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84 |

   - If all six equal the Z18COT values, Z18COT's `lstar.json` (sha256 5a6a756c…, L\* = 38,497) is reused.
   - If any differs or is missing, L\* is measured in slot 2 before the C runs.

   **How the Z18COT values were obtained:**
   - `gpu_name`, `torch` and `transformers`: Z18COT's `out/host.json` (sha256 bafb232d…), recorded at slot start.
   - The other three were not recorded by Z18COT. They are reconstructed, and I disclose this:
     - `cuda` from the torch build tag "+cu128";
     - `driver_version` 580.196.07 for 2026-12-21 is a **Hypothese**, an inference, not a record. The facts are these:
       - The GPU host's `/var/log/dpkg.log` shows the last NVIDIA package change at 2026-12-05 06:10:35 (580.178.04 →
         580.196.07), and none later (read 2026-12-22).
       - The host was not rebooted after it: `uptime -s` gives 2026-11-12 13:27:52, host local time.
       - `/proc/driver/nvidia/version` shows kernel module 580.196.07 on 2026-12-22 (the coordinator's check, 10:42Z). So the
         module was reloaded without a reboot, at an unknown time after the upgrade. The kernel journal is not readable for the
         account used.

       **Why the inference holds:** a kernel module older than the 580.196.07 user-space libraries would have refused CUDA
       initialisation with an API mismatch, and Z18COT ran on 2026-12-21. The reuse rule itself is unchanged. If slot 2 reads a
       different driver, L\* is re-measured;
     - `image_id` from `docker inspect` of the stopped Z18COT container (created 2026-12-21T09:59:47Z), read 2026-12-22.

**Missing or partial files** are reported with their state and are never extrapolated. HARD_END changes nothing in these lists.

## 7. Cost, slots and HARD_END

All times below are measured on the RTX 3070 in the pinned image, from the logs named. The sums are **Schätzungen** for F, whose
difficulty is unknown.

- **Slot 1, the route** (`z18ft_slot.py run-route`). The order:
  1. `lstar`
  2. `lstar_R17`
  3. `vocab_V_s1`, `vocab_V_s2`, `vocab_V_s3`
  4. per seed: `items_W_s<i>` and `inv_W_s<i>`
  5. `fol_R17_s1`, `fol_R17_s2`, `fol_R17_s3`

  | step | measured on | seconds |
  |---|---|---|
  | L\* preflight, 3 repeats | Z18FB `lstar` / Z18COT `lstar` | 4,199 / 3,632 |
  | V s1, s2, s3 (500 medium items) | Z18FB slot log | 6,483 + 3,512 + 5,718 = 15,713 |
  | W s1, s2, s3 (5,439 lines each, batch 8) | Z18FB slot log | 565 + 561 + 756 = 1,882 |
  | R1.7 s1, s2, s3 on D (24,664 lines each, six benches, batch 64) | Z18 `slot_z18_1.log` | 490 + 472 + 478 |
  | R1.7 s1 batch-1 rerun of 16 OOM rows | Z18 `rerun_z18.log` | 1,415 |

  - R1.7 on F has about 5,400 lines per seed at batch 8 with a short prompt. W's reader time (565–756 s) is the closest measure.
    About 600–800 s per seed plus runaways (Schätzung). **About 2,000–4,000 s for R1.7 in all** (Schätzung).
  - **Slot 1 in all: about 8,000 s of preflights + 15,700 s V + 1,900 s W + 2,000–4,000 s R1.7 ≈ 7.5–8.5 h** (Schätzung). V can take
    longer if F is harder.
  - **HARD_END = slot start + 24 h.**
  - **What a cut means:** every file of slot 1 is needed for H-T. A cut at HARD_END leaves a step partial and the later steps
    missing. H-T is then NOT TESTABLE by condition 3, or by condition 2 if a preflight was cut. The order does not change this.
    The preflights come first because they define the infra classes. R1.7 comes last because it does not depend on V.
- **Slot 2, C** (`z18ft_slot.py run-c`). The order:
  1. host facts
  2. L\* reused or measured
  3. `cot_greedy_ft`, `cot_s1_ft`, `cot_s2_ft`, `cot_s3_ft`

  - Z18COT took 13,895 + 3,708 + 4,502 + 6,617 = 28,722 s (8.0 h) for the four medium runs.
  - Hard greedy alone took 54,046 s to a cut at 448 of 500 items. Failed OOM attempts took 52,711 s of that (RESULT_Z18COT §5).
  - **About 8–24 h**, plus about 1 h if L\* is re-measured (Schätzung).
  - **HARD_END = slot start + 24 h.** If F behaves like hard, a sampled run may be cut. Then S-a and S-b are NOT TESTABLE by
    condition 2. This risk is stated in advance.
- **Scoring:**
  - `z18ft_score.py primary` after slot 1, with the slot's hashes to the coordinator first.
  - `z18ft_score.py secondary` after slot 2. It also recomputes the primary, which must equal the first result.

## 8. Sources (read in full where cited; PDFs hashed)

The arXiv PDFs were fetched on 2026-12-22T10:14:18Z (`date -u`) into the data directory `sources/`. Tango's article was fetched on
2026-12-22T10:20:42Z (the fetched file's modification time, UTC) into `sources/tango1998/`. Quotes were checked against `pdftotext`
output.

| ref | version, sha256 of the PDF | cited for, verbatim |
|---|---|---|
| Tango, "Equivalence test and confidence interval for the difference in proportions for the paired-sample design", Statist. Med. 17, 891–908 (1998) | the publisher's typeset article (journal header and page numbers on every page; PDF created 1998-03-10), from a course-page copy; 71dea8eddc08c73f15e2454d69b7f46d8bfa61b550c6246173fdfa4307df7ecd, 18 pages | eqs. (24)–(26): Z = (b − c + nΔ)/√(n(2q̂₂₁ − Δ(Δ+1))), q̂₂₁ the larger root of 2nx² − (b + c + (2n − b + c)Δ)x + cΔ(Δ+1) = 0. Sec. 4: "Testing clinical equivalence with an acceptable difference Δ at one-sided significance level α is equivalent to judging whether the lower limit of the 1−2α level confidence interval is greater than −Δ." Appendix II: "regardless of the sign of Δ and of the values of (b, c), q̂₂₁ is always shown to be the larger root". Sec. 6.1: "Z=1.709>Z0.05=1.645 (one-tailed p-value=0.044)", "the 90 per cent confidence lower limit is … −0.096". Sec. 6.2: "The proposed score-based confidence interval is −0.027 to 0.390." (`pdftotext` renders Δ as `*`, α as `a`, minus as `!`, "=" as `"` and the decimal point as `)`; with that mapping every quote here was found by code, except that in the Appendix II quote the subscript "21" stands on its own line between "the" and "larger root".) **Erratum:** one web search on 2026-12-22 found none. This was not an exhaustive check. |
| Canoğlu, Qara, arXiv 2611.10319 | v1 (06.11.2026), 58ddfdee454f691e332d0d8258b98aee63896452e53d42be6775e79e605ededd, 32 pages | Sec. 5: "The raw proof-tree verdict is barely better than CoT (Figure 2); validation and gated repair supply most of the gain, most visibly on ProverQA (raw 65.0, final 78.8; …)". Sec. 3.4: "If the raw verdict r is decisive (True or False), Hybrid Reasoning preserves it." Five hosted models without stated sizes; ProverQA hard split only. Table 11 and Appendices C–L are not cited. |
| Olausson et al., LINC, arXiv 2310.15164 | v2 (14.02.2024), 53d1692d97c45aa93e4f2545ac21a4c90060132bed8d69cfb924ce4dce51480f, 24 pages | §5.2: "LINC predicts Uncertain much more frequently than CoT (57% vs. 41%)"; "LINC's precision when predicting True or False is very high (93%) compared to that of CoT (81%), but this comes at the cost of lower recall on True/False predictions (60% for LINC vs. 75% for CoT)". GPT-4 on FOLIO validation (182 items). "LINC and CoT are complementary methods which fail under distinct circumstances". No fallback or hybrid is reported there. |
| Pan et al., Logic-LM, arXiv 2305.12295 | v2 (19.10.2023), ccf392ba733b5d557a860f1140c93ac6b7fd5b9fe43d90f4763986b55e0cafc7, 19 pages | §4.1: "For these un-executable cases, we fall back on using chain-of-thought to predict the answer". The fallback is tied to grammar or execution errors; an unsatisfiable theory is not mentioned. §3.3: "If the symbolic solver returns an execution error, we instruct the LLM to refine the incorrect logical form". Hosted GPT models only; none has 2B parameters or fewer. |
| Ye et al., SatLM, arXiv 2305.09656 | read on 21.12.2026 (paper ref 144) | §4.4: it abstains on ERROR, UNSAT and AMBIG ("allows our SatLM to abstain from potentially incorrect predictions"). |

- **Rule (a)** moves the Logic-LM fallback from "un-executable" to "inconsistent". To our reading, no paper does this.
- **Rule (b)** turns the 2611.10319 gate around. There, the LLM's decisive verdict is kept and the prover acts on Uncertain. Here,
  C's decisive verdict is kept and the route acts on C's Uncertain and "none".
- LINC's precision and recall (GPT-4, FOLIO) motivate (b), but they are no evidence for a 1.7B model.

## 9. Process

1. The coordinator checks this version and `KIT_Z18FT.sha256`, including the change in §2 step 3.
2. The build runs once, after that check, under the research-host limits:
   `z18ft_data.py build <data dir> B=…/b_train.jsonl,K=…/k_train.jsonl,R=…/r_train.jsonl,V=…/v_train.jsonl <out>`.
   Its report hash and output hashes go to the coordinator. It prints counts only.
3. Kits:
   - slot 1: `z18ft_slot.py kit-route <build> <A1 kit> <Z18 main> <kit>`;
   - slot 2: `z18ft_slot.py kit-c <build> <Z18COT lstar.json> <kit>`.
4. Slot 1, then its hashes, then `z18ft_score.py primary`, then the coordinator's recount.
5. Slot 2, then its hashes, then `z18ft_score.py secondary`, then the recount.
6. RESULT, then the paper.

## 10. Code (pinned in `KIT_Z18FT.sha256`)

- **New:**
  - `z18ft_data.py`
  - `z18ft_infer.py`
  - `z18ft_slot.py`
  - `z18ft_score.py`
  - `test_z18ft.py`: 26 tests (the whole Z18 suite: 412 passed, 2026-12-22). They cover Tango against the paper, the parser classes, the draw, the overlap exclusion, the
    rejection stop, a build dry run on 900 synthetic records, every rule branch, both verdict tables, Holm, the host rule, and a
    scorer dry run on synthetic slot outputs (both gates, the counts recomputed by hand, a missing file → NOT TESTABLE).
- **Format counts of §2** (run once on 2026-12-22, not part of the kit): `z18ft_shape.py`, `z18ft_shape2.py`.
- **Frozen and reused unchanged:**
  - `z18_data.py`, `z18_split.py`, `z18_score.py`, `z18_fol.py`
  - `z18fb_data.py`, `z18fb_score.py`, `z18fb_labels.py`
  - `z18inv_data.py`, `z18inv_score.py`, `z18inv_infer.py`, `z18inv_slot.py`
  - `z18v_data.py`, `z18v_items.py`, `z18v_infer.py`, `z18v_infer_a1.py`, `z18v_score.py`, `z18v_gate_a1.py`, `z18v_step1.py`
  - `z18c_breaks.py`, `z18cot_data.py`, `z18cot_infer.py`, `z18cot_score.py`
