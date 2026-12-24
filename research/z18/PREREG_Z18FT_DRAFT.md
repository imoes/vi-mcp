# Z18 step 4 PREREG (Z18FT, DRAFT, not frozen): does the fallback target matter, and can the route add to chain of thought, on fresh items?

Status: **DRAFT for the coordinator's check** (written 2026-12-22). Nothing runs before:
1. the open decisions below are settled;
2. the build code and tests are written and committed;
3. the freeze;
4. the coordinator's check of the frozen version;
5. a GPU slot from the coordinator.

**Open decisions** (each with my recommendation, marked OPEN in its section):
- §2: N, the sample seed, and three-option items only.
- §3: whether the W-other control runs.
- §3: whether C reuses the pinned L\*.
- §5: the form of the primary hypothesis H-T.

## 1. Why, and where the comparators come from

- **Z18FB** (RESULT_Z18FB, SUPPORTED against R1.7 on ProverQA medium) froze the rule:
  - take W's answer;
  - if the frozen solver finds W's theory `inconsistent`, take R1.7's answer instead.

  That rule was chosen post hoc on ProverQA-hard.
- **A post-hoc observation from RESULT_Z18FB §9** (my count, then recounted):
  - R1.7 answers Uncertain on 93–95 % of medium items.
  - The routing gains are almost all Uncertain items.
  - So "inconsistent → R1.7" behaves almost like "inconsistent → answer Uncertain".
  - The coordinator asked (2026-12-21) that this simpler rule becomes a **named, preregistered rule** here, not a post-hoc claim.
- **Z18COT** (RESULT_Z18COT, FALSIFIED, recounted): a same-size chain-of-thought model C (Qwen3-1.7B, thinking off) is not beaten by
  the Z18FB fallback on medium. The fallback scores 272; C scores 270 greedy and 274 sampled median. No difference was detected
  (two-sided p 0.95); this is not an equivalence test.
- **The two secondary rules (a) and (b) were proposed AFTER the Z18COT result on items D.**
  - I proposed them on 2026-12-22, after reading arXiv 2611.10319 v1 (§8 of this prereg).
  - The coordinator accepted them for this draft with conditions.
  - **Their motivation is post hoc. Their test is fresh, on F only.**
  - **The rule against reuse stands** (PREREG_Z18COT §3): no threshold, rule or choice in this prereg is tuned on C's outputs on
    D. Both rules are fully specified from the existing definitions of W, R1.7 and C.
  - Two of my notes looked at D's outputs. They are D-derived and are named here, not used for tuning:
    - "R1.7 answers Uncertain on 93–95 %" (Z18FB);
    - "C's runaways are about 1–5 %" (Z18COT).
- **Earlier proposal** (RESEARCH_Z18FB §5, 2026-12-21, before any C output existed):
  - vary the fallback target: baseline, chain of thought, abstain;
  - score abstention by selective accuracy (SatLM §4.4);
  - use fresh items.

  This prereg is that proposal, plus (a) and (b).

## 2. Items F — OPEN: N, seed and format filter (recommendations given)

- **Source:** ProverQA train `provergen-5000.json`, sha256 c5895d323f88c456cededb28b0935155a61dc9b3d3f573addf4200d552abdc46. It is
  made by the same generator as the test sets.
  - It was excluded from all Z18 training (PREREG_Z18.md §4, line 78).
  - It was never a Z18 test set.
- **Format, counted by code on 2026-12-22. No item text was printed; keys, markers and counts only:**
  - 5,000 records, each with the fields system / instruction / input / output. There is one system prompt and one input value.
  - 3,199 instructions list the options "A) True, B) False, C) Uncertain".
  - **1,801 list only "A) True, B) False"**: a two-option format that the dev sets (500 of 500 three-option per level) do not have.
  - Every three-option instruction has the markers "Context:", "Question:" and "Options:", and the question stem "Based on the
    above information". Each has 5–9 line breaks, so the context is one paragraph, as in the dev files.
  - The label, read by code from the output's last "correct option is" phrase and mapped through each item's own option list, is:
    True 2,124, False 2,103, Uncertain 773 over all 5,000. Uncertain occurs only in the three-option items: **773 of 3,199
    (24.2 %)**, against 199 of 500 (39.8 %) on dev medium.
- **Recommendation:**
  - **only the three-option items** (3,199), so that the format and the label set equal the dev sets;
  - **N = 500**, drawn by code with `random.Random(SEED).sample` over the pool sorted by record index;
  - **SEED = 20261222**.
- **Disclosed defects:**
  - **The difficulty of F is unknown.** The file has no level field and no FOL (PREREG_Z18.md §7 note).
  - **Its Uncertain share (about 24 %) differs from dev.** "Inconsistent → Uncertain" therefore has a lower base rate here than on
    medium. This is reported, and no rule depends on it.
  - **The file's text was read during Z18 on 2026-12-13, where reading the train file was allowed** (PREREG_Z18.md line 184:
    "Checked on the train file after 11:08:10Z, where reading text is allowed"). So F is fresh for every model and for every
    run, but not strictly unseen by me. From now on, no item text of F is read by a person or an AI session before scoring
    (blind-set rule). Format checks read keys and counts only.
- **Build, new code, `z18ft_data.py`, with tests:**
  - It parses Context / Question / Options from the instruction by the markers above, and the gold from the output's last option
    phrase.
  - Sentences and the statement come from `z18_split.sentences` and `statement` (sha256 8c11d631…, unchanged). The dev records go
    through the same splitter.
  - It writes records in the dev format (context, question, options, answer) and feeds them to the unchanged Z18FB/Z18V item code.
    No FOL exists, so the FOL-based descriptive counts of Z18FB are not made.
  - It writes the C items with `z18cot_data` (template pins unchanged).
  - **Overlap check by code** against the training files of B, K, R1.7 and V, as in Z18FB: 0 exact and 0 near required. It is a
    gate condition (§6).
  - It rejects an item that does not parse into exactly 3 options and one gold label. If the rejections exceed 1 % of N, the build
    stops; the item is never repaired by hand.
- **The build report** holds: N, label counts of F, rejections, the overlap counts, and the shas. The label counts of F are
  counted by the frozen build code after the freeze; they are the only property of F seen before scoring.

## 3. Arms and inference (no training)

| arm | what | seeds | code |
|---|---|---|---|
| V | writes the vocabulary per item (frozen Z18V adapters `V_s<i>`) | 1, 2, 3 | `z18v_infer_a1.py`, unchanged (sha256 36782933…) |
| W | the B reader (`B_s<i>`) reads each sentence with V's vocabulary; the frozen solver decides | 1, 2, 3 | as above |
| R1.7 | the Z18 baseline reader, frozen | 1, 2, 3 | the Z18 inference code for R1.7, unchanged; its file and sha are pinned at the freeze |

- **Freeze-time check:** the adapters V_s1–s3, B_s1–s3 and R1.7 s1–s3 must still be present on the GPU host, with their Z18 hashes.
| C | Qwen3-1.7B as released, chain of thought, thinking off, ProverGen CoT prompt and fixed parser (PREREG_Z18COT §4–§5) | greedy; sampled 0.7 / 0.8 / 20 / 0 with seeds 1, 2, 3 | `z18cot_infer.py` (d4dd4ff0…) and `z18cot_score.parse` (737a9831…), unchanged |
| W-other (control) — **OPEN, recommendation: drop** | V's vocabulary of a deranged partner item | 1, 2, 3 | as W |

- **No token cap anywhere** (user rule). Batch 8, bf16, greedy for V, W and R1.7, as in Z18FB.
- **W-other:** it was the Z18FB control that the gain needs the item's own vocabulary. That question is settled on medium
  (158 / 181 / 176, below the baseline). This prereg asks about the target of the fallback, not about the vocabulary.
  Recommendation: drop it, which saves about a third of the route's reader time (Schätzung). If kept, it is descriptive only.
- **L\* for C — OPEN, recommendation: reuse.**
  - The model, GPU, image and code are identical to Z18COT. Its `lstar.json` (sha256 5a6a756c…, L\* = 38,497) is pinned and
    reused.
  - Re-measuring costs about 1 h (3 × 20 min).
  - V, W and R1.7 keep their own L\* preflight, as in Z18FB.

## 4. Rules, all frozen here (per item; "correct" = answer equals gold)

Shared definitions, all from existing code:
- **Consistent:** the frozen solver's failure class for W's theory is not `inconsistent` (`z18v_step1.fallback`, unchanged).
  Every other W failure (unparsed, writer_unparsed and the rest) counts as wrong, exactly as in Z18FB.
- **Seeds.**
  - W's deciding seed: the median of R-B's three accuracies (`z18_score.median_seed`, ties by seed number), as in Z18FB.
  - Every rule that uses W uses this one seed, so all comparisons are paired on the same W.
  - R1.7's deciding run: the median of its three accuracies on F.
- **C's answer:** `z18cot_score.parse`. A runaway or unparsed answer is "none", which is wrong.

The rules:
- **R-B** (the Z18FB rule): W's answer if consistent, else R1.7's answer.
- **R-U** (the named rule): W's answer if consistent, else "Uncertain".
- **R-C, rule (a):** W's answer if consistent, else C's answer.
- **R-G, rule (b):** C's answer if it is True or False; else R-B's answer. "Else" covers C's Uncertain and "none".
  - **Free choice, named here:** if R-B's answer is itself a W failure that counts as wrong (not `inconsistent`, so not routed),
    R-G keeps C's own answer.
- **Decoding of C in (a) and (b):** each rule is formed twice, with C-greedy and with the C-sampled median run (the median of the
  three sampled accuracies on F, `z18_score.median_seed`).

## 5. Hypotheses and verdicts

**Primary H-T — OPEN: its form.** My recommendation:
- **H-T:** on F, R-B beats R-U. That is, the second reader R1.7 is worth more than answering "Uncertain" on inconsistent theories.
- **Test:** exact one-sided McNemar test, R-B better, α = 0.05, n = N.
  - R-B and R-U differ only on routed items. So the test compares R1.7's answer with "Uncertain" on those items, and its power
    depends on how many routed items exist. That number is unknown on F; on medium it was 42–63 per seed.

| row | condition | verdict |
|---|---|---|
| 1 | a §6 gate condition for the primary holds | NOT TESTABLE |
| 2 | R-B ≤ R-U on the point estimate | FALSIFIED (the target R1.7 adds nothing beyond "Uncertain") |
| 3 | R-B > R-U, p ≥ 0.05 | NOT SHOWN |
| 4 | otherwise | SUPPORTED |

- **Alternative form, if the coordinator prefers it:** a non-inferiority test of R-U against R-B. This needs a margin, for example
  1 percentage point (5 of 500), chosen now and named.
- **Expectation** (Schätzung, from the D-derived note in §1): FALSIFIED or NOT SHOWN, because R1.7 answered Uncertain on 93–95 % of
  medium items. **This prior comes from D and is stated, not hidden.**

**Secondary S-a and S-b: tested, with Holm over the two at family α = 0.05.** I decided Holm, not descriptive, because only two
hypotheses enter.
- **S-a:** R-C beats C. **S-b:** R-G beats C. Each asks whether the route adds anything to plain chain of thought on fresh items.
- **Each is an intersection-union test.** It holds only if both of these hold, each by an exact one-sided McNemar test:
  - R-C(greedy) beats C-greedy;
  - R-C(sampled median) beats the C-sampled median.

  This follows PREREG_Z18COT §4: a claim must hold against both decodings. Its p is the larger of the two. The two p values (one
  per secondary) then go into Holm.
- **Verdict rows per secondary:**
  - NOT TESTABLE if its §6 condition holds;
  - FALSIFIED if it is ≤ C under either decoding on the point estimate;
  - NOT SHOWN if its Holm-adjusted p ≥ 0.05;
  - SUPPORTED otherwise.

**Descriptive, never gating:**
- every rule on all three W seeds;
- W alone and R1.7 alone;
- C per run, with per-label recall, parse rules and runaways;
- the constant answers;
- the number of routed items per seed and R1.7's answers on them;
- **selective accuracy of W with abstention on inconsistent theories:** accuracy on the non-routed items, and the coverage. This is
  the SatLM §4.4 view, reported beside R-U;
- C against R1.7 and against R-B, two-sided.

## 6. Gate (the one list for each claim)

**Primary H-T is NOT TESTABLE if, and only if, one of these holds:**
1. The build failed:
   - the overlap is not 0 / 0;
   - the rejections are above 1 %;
   - a pin differs (source file, `z18_split`, inference code, adapters, templates).
2. An L\* preflight output for the route is missing.
3. V, W or R1.7 is missing, or lacks a row, for any of the 500 ids on any seed.
4. More than 5 items of one run are touched by an `infra` out-of-memory row (oom_total_len < 0.9 · L\*), as in Z18FB and Z18COT.

**S-a and S-b are NOT TESTABLE if, and only if:**
- primary condition 1, 2 or 3 holds;
- or C-greedy or any of C-s1, C-s2, C-s3 is missing or partial;
- or one C run has more than 5 infra items.

**Missing or partial files** are reported with their state and are never extrapolated. HARD_END changes nothing in these lists: a
step cut at HARD_END is a missing or partial file, and only these lists decide what that means.

## 7. Cost, slots and HARD_END

- **Two slots, so that the primary does not wait on C:**
  - **Slot 1, the route:** L\* → V s1–s3 → W s1–s3 → R1.7 s1–s3.
    - Z18FB took 19.1 h for V, W and W-other on 500 medium items. Without W-other, plus R1.7: about 15–25 h (Schätzung; F's
      difficulty is unknown).
    - HARD_END = slot start + 24 h.
  - **Slot 2, C:** greedy → s1 → s2 → s3, with L\* as decided in §3.
    - Z18COT took 8.0 h for the four medium runs. Hard greedy alone took 15.0 h for 448 items, and failed attempts that ran out of
      memory took 14.6 h of that (RESULT_Z18COT §5).
    - About 8–24 h (Schätzung).
    - HARD_END = slot start + 24 h. If F behaves like hard, the sampled runs may be cut, and §6 then makes S-a and S-b NOT
      TESTABLE. This risk is stated in advance.
- **Scoring:**
  - The primary is scored after slot 1, with its hashes to the coordinator first.
  - The secondaries are scored after slot 2.
  - Each is a separate frozen scorer call on the same frozen code.

## 8. Sources (read in full where cited; PDFs hashed)

Fetched on 2026-12-22T10:14:18Z (`date -u`) from arxiv.org/pdf/<id><version>. The files are in the data directory `sources/`.
Quotes were checked by code against `pdftotext` output.

| ref | version, sha256 of the PDF | cited for, verbatim |
|---|---|---|
| Canoğlu, Qara, arXiv 2611.10319 | v1 (06.11.2026), 58ddfdee454f691e332d0d8258b98aee63896452e53d42be6775e79e605ededd, 32 pages | Sec. 5: "The raw proof-tree verdict is barely better than CoT (Figure 2); validation and gated repair supply most of the gain, most visibly on ProverQA (raw 65.0, final 78.8; …)". In the PDF text, "proof-tree" breaks at the line end and the HTML has it whole. Sec. 3.4: "If the raw verdict r is decisive (True or False), Hybrid Reasoning preserves it." Five hosted models without stated sizes; ProverQA hard split only. **Table 11 and Appendices C–L are not cited.** |
| Olausson et al., LINC, arXiv 2310.15164 | v2 (14.02.2024), 53d1692d97c45aa93e4f2545ac21a4c90060132bed8d69cfb924ce4dce51480f, 24 pages | §5.2: "LINC predicts Uncertain much more frequently than CoT (57% vs. 41%)"; "LINC's precision when predicting True or False is very high (93%) compared to that of CoT (81%), but this comes at the cost of lower recall on True/False predictions (60% for LINC vs. 75% for CoT)". This is GPT-4 on FOLIO validation (182 items). Also: "LINC and CoT are complementary methods which fail under distinct circumstances". **No fallback or hybrid is reported there.** |
| Pan et al., Logic-LM, arXiv 2305.12295 | v2 (19.10.2023), ccf392ba733b5d557a860f1140c93ac6b7fd5b9fe43d90f4763986b55e0cafc7, 19 pages | §4.1: "For these un-executable cases, we fall back on using chain-of-thought to predict the answer". The fallback is tied to grammar or execution errors; an unsatisfiable theory is not mentioned. §3.3: "If the symbolic solver returns an execution error, we instruct the LLM to refine the incorrect logical form". The models are hosted GPT models; none has 2B parameters or fewer. |
| Ye et al., SatLM, arXiv 2305.09656 | read on 21.12.2026 (paper ref 144) | §4.4: it abstains on ERROR, UNSAT and AMBIG ("allows our SatLM to abstain from potentially incorrect predictions"). |

- **Rule (a)** is the Logic-LM fallback moved from "un-executable" to "inconsistent". To our reading, no paper does this.
- **Rule (b)** is the 2611.10319 gate turned around:
  - there, the LLM's decisive verdict is kept and the prover acts on Uncertain;
  - here, C's decisive verdict is kept and the route acts on C's Uncertain and "none".
- LINC's precision and recall numbers (GPT-4, FOLIO) motivate (b), but they are no evidence for a 1.7B model.

## 9. Process

1. The coordinator settles the open decisions.
2. Build code and tests are written, then a dry run on synthetic records. The F label counts are made after the freeze, by the
   frozen code.
3. Freeze (`PREREG_Z18FT.md`, `KIT_Z18FT.sha256`).
4. The coordinator checks the frozen version.
5. Slot 1, then its hashes, then the primary is scored, then the coordinator's recount.
6. Slot 2, then its hashes, then the secondaries are scored, then the recount.
7. RESULT. Then the paper.
