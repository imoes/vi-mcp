# RESULT Z1-F: the span reader as a fallback beside clingo — PASS on fresh8; Z1's goal reached by C (670 of 800)

- **Written:** 11.12.2026 after 23:28:33Z (date -u).
- **Prereg:** [PREREG_Z1_F.md](PREREG_Z1_F.md), frozen at ec29882a (PREREG_Z1_F.sha256 d6aec0b0… at the freeze). Amendment 1 at
  02b3e9fa ([AMENDMENT_Z1_F.md](AMENDMENT_Z1_F.md); PREREG_Z1_F.sha256 33649e84… after it).
- **Mandate:** the user's decision "1a", relayed by the coordinator at 17:14:31Z: open `dev_fresh8_800.json` once, and the design
  change "span reader as a fallback beside clingo".
- **Measure:** the official 2WikiMultiHopQA v1.1 alias exact match (`audit_draw.em`, `golds_for`), the only measure.
- **Set:** fresh8, 800 questions, 200 per type, sha256 d471df7f0fc8c4ad224dcec0ce4ca9ba95d2b7d96a9aa883926b073ef05ad31c.

## 1. Count

Both frozen step-7 commands (PREREG §3) ran verbatim in `~/Dev/data/z1/fz1_fresh8/`: ct312 venv, OMP 4, empty caches, worktree
clean, `fz1_score.py` 67524abf… (as frozen), `fresh7.py` 7063c330….

| step | ran (date -u) | rc | output sha256 |
|---|---|---|---|
| `fresh7.py score` | 23:11:51Z – 23:18:21Z | 0 | s8.json 4715161526b3…, s8.stdout 1c04e1db… |
| `fz1_score.py fresh` | 23:18:33Z – 23:18:38Z | 0 | fz1_fresh.json d6d378333e72…, fz1_fresh.stdout 384ab4d2…; stderr 0 bytes |

- Caches written by the run: cache_untrained_f8.jsonl 56 lines 1ce872e9…, cache_trained_f8.jsonl 1,975 lines ff15bd8c….
- **The outputs went to the coordinator unread, with their sha256.**
- **The coordinator counted first.** The coordinator reran both commands from the git archive of ec29882a in its own scratch
  directory, with empty caches and an 8G scope each. The reported end was 23:25:34Z. All six files came out byte-identical.
- **My recount** at 23:26:25Z used an independent script over the 800 per-question lines, not the script's summary. It:
  - re-applied the alias EM to every stored prediction against the stored gold: 0 mismatches over 6 lines × 800;
  - checked that C = F-ens where the trigger holds and S elsewhere: 0 violations;
  - checked that C-rand is the seeded sample ("z1-F-2026-12-11:C-rand", m = 79) of the 400 chain ids: 0 violations;
  - checked that every non-chain line equals S and equals s8's S1: 0 differences;
  - found no trigger outside the chain questions.
  
  Every number below is identical in both counts.

## 2. Decision (PREREG §5)

| line | right of 800 | gains / losses against S | one-sided exact McNemar p |
|---|---|---|---|
| S (clingo alone, the reference) | **639** | – | – |
| **C (S + span fallback where triggered)** | **670** | **34 / 3 (net +31)** | **6.2e-8** |
| C-rand (same 79 replacements at random) | 639 | 8 / 8 (net 0) | 0.60 |
| C\|none (only "S has no answer") | 664 | 25 / 0 | 3.0e-8 |
| C\|dropped (only "OWN+A dropped a fact") | 664 | 28 / 3 | 2.3e-6 |
| F-ens (span on every chain question; **does not count**) | 681 | 66 / 24 | 5.5e-6 |

- **Read shares:** R3r, base, A1, T1, T2 and T3 all 1.0 (≥ 95 %), so the outcome is not UNDETERMINED.
- C − S = +31 ≥ +6 and p < 0.05: **PASS.** By the prereg, C becomes Z1's system.
- **Trigger qualifier:** C − C-rand = +31 > +5, so the trigger is shown to matter. C against C-rand: 37 / 6, p 8.2e-7.
- **Goal (S ≥ 640 or C ≥ 640): reached by C, 670 of 800 = 83.75 %** (Wilson 95 % 81.0–86.1 %).
  - S misses by one question: 639 = 79.9 % (Wilson 77.0–82.5 %).
  - F-ens does not count, by the user's rule of 09.12.2026.
- Counts:
  - Trigger: 79 chain questions (34 without an answer, 69 with a dropped fact; they overlap).
  - S right on chain questions: 257 of 400.
  - C's replacements right: 60 of 79 = 0.759.

**By type** (200 each):

| type | S | C | C-rand | C\|none | C\|dropped | F-ens |
|---|---|---|---|---|---|---|
| bridge_comparison | 192 | 192 | 192 | 192 | 192 | 192 |
| comparison | 190 | 190 | 190 | 190 | 190 | 190 |
| compositional | 108 | 126 | 111 | 123 | 122 | 147 |
| inference | 149 | 162 | 146 | 159 | 160 | 152 |

## 3. Against the expectations (PREREG §7, written before data)

| part | expected (Schätzung) | measured | |
|---|---|---|---|
| comparison + bridge-comparison | 376 to 388 | 382 | inside |
| chain, S | 250 to 270 | 257 | inside |
| chain, C − S | +8 to +22 | **+31** | **above: my estimate was too low** |
| **S total** | **about 645** (626 to 658) | **639** | inside the range, 6 below the point |
| C total | about 660 (640 to 676) | 670 | inside |

- The estimated chances were: PASS about 4 in 5; C ≥ 640 about 4 in 5; S ≥ 640 about 3 in 5. S missed 640 by one question.
- The trigger fired on a larger share of the chain questions than on the gate: 79 of 400 = 19.8 % on fresh8, against 123 of 1,000 =
  12.3 % on the gate. With more replacements at a similar loss count (3 on both sets), C − S came out above my range. This is
  descriptive and decides nothing.

## 4. Steps and disclosures

**Step 2, slot 1 (retraining, the 3070).** T1, T2 and T3 were retrained with the one save line.
- Finished: T1 18:23:39Z (3,086 s), T2 19:15:01Z (3,082 s), T3 20:06:26Z (3,085 s).
- Peak memory 7,233 MiB.
- Checkpoints and gate logits were pinned in expected_fz1_ck.sha256 (4a237069).

**Step 3, reproduction check: PASS.** The coordinator counted first (20:09:12Z), and my recount was identical (repro.json 48adca69…).

| check | band | measured |
|---|---|---|
| seed F | 680–775 | 718 / 721 / 715 |
| F-ens | 706–746 | 725 |
| S | 658 | 658 |
| C | 686–716 | 699 (+44 / −3) |

- Beside the bands: C-rand 667, C\|none 693, C\|dropped 679.
- The same free span as the stored logits gave: 878, 873 and 891 of 1,000.

**Observation, decides nothing:** the retrained seeds' F spread is narrower (715–721) than the first training's (703–750). With
three draws per recipe, this is an observation and not a finding about determinism.

**Step 5, fresh8 opened once.** `fz1_open.py` ran at 20:10:27Z (commit 6dd74328, FZ1_OPEN_manifest.json 37c2a422…).
- atime 2026-12-10T10:32:31Z, which is ≤ the stop 2026-12-10T23:59:59Z.
- sha256 OK.
- 400 chain items; 102 rows cut at 512 tokens.
- **Timing:** the coordinator's "verified" (step 4) arrived between 20:09:55Z and 20:10:27Z. The bounds are measured stamps; the
  coordinator's own stamp was an estimate.

**Amendment 1 (02b3e9fa).** One line in `fz1_slot2.sh`: `W=$HOME/z1fresh8` instead of `/data1/claude-wikt/z1fresh8`.
- The reason was a permission boundary: the directory belongs to another account.
- A login under that account was refused by the permission system and was not worked around.
- The coordinator released exactly this line.

**Step 6, slot 2 (reads, the 3070).** It ran from 20:12:31Z to 23:10:26Z; pins were 11 of 11 and 6 of 6.
- Step times: R3r 3,510 s, base 6,739 s, A1 391 s, logits T1/T2/T3 11/12/11 s.
- No out-of-memory error; peak 5,091 MiB.
- The longest A1 prompt was 7,137 characters. The coordinator accepted that out-of-memory risk before the slot; it did not happen.
- Output sha256, identical on the host and after the copy:
  - read_fresh8_r3r 04a3bad2…
  - read_fresh8_base 5d38d076…
  - reads_A1/fresh8 dc00bdd1…
  - T1 6fc7b447…, T2 7cdd0f05…, T3 3ab7aa54…
  - slot log 31eedef6…

**Test environment:** pytest 9.2.0 was installed into the shared venv ct312 at 2026-12-11 17:28:48Z, measured with `stat` on its
METADATA. It is needed to run `test_fz1.py`; nothing else in the venv was changed by me.

## 5. Limits

- **Gold-paragraph setting.** Every reader gets the two gold paragraphs; this is not the distractor setting.
- **One fresh draw of 800.** C's 95 % Wilson interval is 81.0–86.1 %. Its lower end is above 80 %, but that holds for this one set.
- **The C rule was shaped on spent data** (gate and fresh7, PREREG §7). fresh8 is the first test that rule did not see.
- **F-ens beats C again** (681 against 670), as on the gate and on fresh7. It does not count: a span reader without facts is not the
  design (user rule 09.12.2026).
- The retrained seeds are new draws of the approved recipe, not the approved weights.
- Type routing uses the dataset's `type` field.

## 6. Research after the result (primary sources)

**1. Logic-LM (Pan et al., Findings of EMNLP 2023, arXiv 2305.12295).**
- The paper's own fallback, §4.1 "Main Results", verbatim: "For these un-executable cases, we fall back on using chain-of-thought to
  predict the answer."
- The code makes it a flag (`--backup_strategy random|LLM`, github.com/teacherpeterpan/Logic-LLM, README "Backup Strategies").
- The abstract reports +18.4 % over chain-of-thought on average.
- Our C is the same pattern with a gold-free trigger wider than "not executable": it also fires when the check dropped a fact.
  Without the "dropped" branch (C\|none), only part of the effect is kept: 664 instead of 670.

**2. LINC (Olausson et al., EMNLP 2023, arXiv 2310.15164).**
- The abstract, verbatim: the prover route and chain-of-thought "exhibit distinct and complementary failure modes".
- Our fresh8 shows the same thing: F-ens and S differ in correctness on 90 chain questions (66 right only under F-ens, 24 right
  only under S).

**3. Selective question answering (Kamath, Jia, Liang, ACL 2020, arXiv 2006.09462).**
- A calibrator is trained to predict whether the QA model's answer is right; the system abstains where it predicts an error.
- The abstract reports 56 % of questions answered at 80 % accuracy, against 48 % from the model's own probabilities.

**4. Cascades (Chen, Zaharia, Zou, FrugalGPT, arXiv 2305.05176).**
- A scoring function decides whether to accept one model's answer or pass the question on.

**What follows (Hypothese, no run without a prereg and a release).** C's trigger reads only S's internal state, and it fires on
79 of 400 questions. F-ens's surplus over C (+11) lies on the 321 chain questions without a trigger. There, F-ens gains 32 and loses
21 against S (66 − 34 and 24 − 3). A calibrator
in the sense of Kamath et al. could decide per chain question between S and F, from gold-free features: number of facts kept,
program depth, F's span score, whether S and F agree. Two conditions apply:
- It would have to be trained on spent data only.
- It would be tested on a new fresh set.

Whether such a router still counts as "clingo with a fallback" under the user's rule of 09.12 is a question for the user, not
for me.

## 7. Paper block (for the division-of-labour paper §2.12; integrated by the paper session after the coordinator's check)

> **Z1 levers, 11.12.2026: two falsified, one passed; Z1's goal reached.** All three use the official 2WikiMultiHopQA v1.1 alias
> exact match. The system S is A1's facts, then the OWN+A code check, then the clingo program, with S1 as the fallback.
>
> 1. **Predicate-directed recovery (PDR): FALSIFIED** (RESULT_Z1_pdr.md, fa175c9f).
>    - The test: one directed re-read for a missing atom on 103 of the 1,000 spent gate questions.
>    - Arm D: net −2 (3 gains / 5 losses; 656 right against 658).
>    - The RE2 re-read: +2. The random-relation control: 0.
>    - Mechanism by the frozen rule: "downstream: OWN+A check" (borderline; 53 of 103 reads returned a gold fact, 24 survived the check).
>    - With the prefix, the reader practically never abstains (102 of 103).
> 2. **Span chooser: FALSIFIED** (RESULT_Z1_span.md, f81ecdb5; correction 283fd59f).
>    - The test: a trained DeBERTa span head picks among clingo's candidate answers.
>    - Median seed net +3 against 658 (seeds +10 / −14 / +3; McNemar p 0.81).
>    - Descriptive: the free span without candidates reached 703–750 of 1,000.
>    - Correction: the three trained models had not been saved, so Z1-F retrained them.
> 3. **Z1-F, span reader as a fallback beside clingo: PASS** (RESULT_Z1_F.md; prereg ec29882a, amendment 02b3e9fa).
>    - The test: on fresh8 (800 new questions, 200 per type, opened once), C answers with the three-seed span ensemble where S
>      gives no answer or the check dropped a fact, and keeps S elsewhere.
>    - **C 670 of 800 (83.75 %, Wilson 81.0–86.1 %) against S 639 (79.9 %)**: +31 (34 / 3), one-sided McNemar p 6.2e-8.
>    - The random-replacement control: 639. So the trigger matters (37 / 6 against it, p 8.2e-7).
>    - The comparison types are unchanged (192 and 190 of 200). Compositional 108 → 126; inference 149 → 162.
>    - **Z1's goal (≥ 80 %, 640 of 800) is reached by C. S alone misses by one question.**
>    - The span reader alone would reach 681 but does not count (user rule 09.12.2026).
>    - Limits: the gold-paragraph setting; one fresh draw; the C rule was shaped on spent data.
>    - Prior art: Logic-LM falls back to chain-of-thought when the solver cannot execute (2305.12295 §4.1). LINC reports
>      complementary failure modes (2310.15164).

**Pointer line for FINETUNING_PAPER §5.43:**

> - Z1, 11.12.2026: PDR FALSIFIED (fa175c9f); span chooser FALSIFIED (f81ecdb5, 283fd59f); **Z1-F PASS: clingo + span fallback
>   670 of 800 on fresh8 (S 639), Z1's goal reached** (RESULT_Z1_F.md; details in the division-of-labour paper §2.12).

## 8. Files

- Outputs (local, `~/Dev/data/z1/fz1_fresh8/`): s8.json, s8.stdout, fz1_fresh.json, fz1_fresh.stdout, the caches, the slot-2 copies
  and logs (sha256 above).
- Recount script: `fz1_recount.py`, committed beside this file.
- No push without the user.

## 9. Closed (written 12.12.2026 after 11:58:46Z, date -u)

**Z1 is closed as reached, by the owner's decision "1a" of 12.12.2026,** relayed by the coordinator. The coordinator's stamp
"about 08:30Z" is not a measured time. Z1's system is C, clingo with the span fallback: 670 of 800 on fresh8.
- The gold-paragraph limit (§5) stays named. There is no distractor follow-up and no new fresh set. No further Z1 runs.
- **The audit is open.** The ratings of the 40 blinded audit questions come from the owner later, and the key stays unread until
  then.
- The publication goes through the coordinator.
