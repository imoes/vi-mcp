# PREREG Z1-F: a span reader as a fallback beside clingo, on the fresh 800 (11.12.2026)

**Status: frozen** by its own commit and PREREG_Z1_F.sha256, before any retraining and before `dev_fresh8_800.json` is opened.
Written after 17:29:50Z (date -u).

**Mandate.** The user's decision "1a", relayed by the coordinator at 17:14:31Z. The user's yes covers:
- opening `dev_fresh8_800.json` ONCE for this test;
- the design change: a span reader as a fallback beside clingo.

**The retraining.** The trained span models were never saved (RESULT_Z1_span.md §7). The coordinator decided at 17:18:51Z to retrain
the three seeds with a save step (option A). The user was told that "no new training" no longer holds and can veto.

**The coordinator's check** of the draft (DRAFT_PREREG_Z1_F.md, a2447b56) at 17:22:31Z required two changes, both made here:
- S also counts for the goal;
- a band on C.

Background: RESULT_Z1_span.md, f81ecdb5 and 283fd59f.

## 1. Question

Does the system get more questions right on 800 questions nobody has looked at when, on chain questions, a span reader answers where
clingo is silent or the OWN+A check has dropped a fact? Does Z1 reach its goal, 640 of 800, with the pure design or with the fallback?

## 2. Lines

| line | what | role |
|---|---|---|
| **C** | S, except on chain questions where the trigger holds: there, F-ens's span | **decides against S** |
| **S** | the unchanged system (below) | the reference; **counts for the goal** (the pure clingo design) |
| C-rand | the same number of replacements as C, on chain questions drawn with seed "z1-F-2026-12-11:C-rand"; elsewhere S | control of the trigger; it **can keep S's answer** |
| C\|none, C\|dropped | C restricted to one branch of the trigger | descriptive |
| F-ens | F-ens's span on every chain question, S elsewhere | beside; **cannot count for Z1** (user decision 09.12.2026: a span reader without facts does not count) |

**S, the unchanged system** (`fz1_score.system_chain`, `miss_gate.final_answer`):
- Chain questions (compositional, inference): A1's facts → OWN+A check (Wikidata table 082a2355…) → program; where it gives no
  answer, S1's answer. This is the system that gave 658 on the gate.
- Comparison and bridge-comparison questions: S1's answer. S1 is the fresh7 line (PREREG_Z1_fresh7.md), computed by
  `fresh7.py score`. Re-run on the spent fresh7 at 17:24:47Z, that command gave a byte-identical score7.json (40698bb5…).

**F-ens.** The element-wise mean of the start and end logits of the three retrained seeds. Then the free span of at most 30 tokens
(`span_score.free_span`, unchanged). The input is the question and the item's two gold paragraphs, cut at 512 tokens, exactly as on the
gate. Checked on fresh7: `fz1_open.py`'s items, rows and contexts equal the gate's for all 400 chain questions.

**Trigger (gold-free; chain questions only).** Either holds:
1. S has no answer;
2. OWN+A dropped at least one of A1's parsed facts: fewer kept than parsed with a non-empty object.

**F only on chain questions.** F was trained and measured only there, and it cannot write "yes" or "no". On comparison questions
C = S. Type routing uses the dataset's `type` field, as the gate of PREREG_Z1_qread.md did.

## 3. Steps and order (a failed step stops everything; fresh8 stays closed)

1. **Freeze** (this commit). The coordinator checks it.
2. **Slot 1, retrain** T1, T2 and T3 (`fz1_slot1.sh`, kit `$HOME/z1fz` on the 3070 host).
   - Seeds 1, 2, 3; rows train_rows.jsonl 5762401c…; gate_rows.jsonl 586d45a0…; DeBERTa source as at 2b932a92; the image as there.
   - `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` for all three seeds.
   - The **only** change to span_train.py is one line after the gate logits:
     `torch.save(model.state_dict(), out / "model.pt")`. `test_fz1.py` checks that it is the only save call.
3. **Reproduction check** (§4): `fz1_score.py repro`. The coordinator counts first, then I recount.
4. **Pin commit:** the sha256 of `out/T{1,2,3}/model.pt` and `gate_logits.jsonl` go into `expected_fz1_ck.sha256`, committed. The
   coordinator says "verified".
5. **Open fresh8 once:** `fz1_open.py open … 2026-12-10T23:59:59Z …` (§6). Its manifest.json and its output hashes are committed.
   The data lines of `expected_fz1_slot2.sha256` (`dev_fresh8_800.json`, `items_fresh8.json`, `rows_fresh8.jsonl`) are taken
   mechanically from the manifest.
6. **Slot 2, reads** (`fz1_slot2.sh`, kit `/data1/claude-wikt/z1fresh8`):
   - R3r and base list reads of all 800 (z1_slot_7.sh's commands and pins);
   - A1 on the 400 chain items;
   - the F logits of the three checkpoints.
7. **CPU, in this order:**
   - `fresh7.py score $K/dev_fresh8_800.json read_fresh8_r3r.jsonl read_fresh8_base.jsonl $Z/step1/rt/kin ~/Dev/data/hf-planb
     cache_untrained_f8.jsonl s8.json ~/Dev/data/safe_noise/2wiki_val_wrong.txt S1 S1 $Z/planb/out/model cache_trained_f8.jsonl
     11.826129913330078`
     (empty caches; the command reproduced fresh7 exactly);
   - `fz1_score.py fresh $Z/step1/rt/kin $Z/planb/out/model $Z/bridge/wikidata_aliases.jsonl $K/dev_fresh8_800.json s8.json
     $K/items_fresh8.json reads_A1/fresh8.jsonl $K/ctx_fresh8.json out $Z/step1/rt/ids/dev.json $Z/step1/rt/ids/id_aliases.json
     fz1_fresh.json`.
   - The outputs go to the coordinator unread, with sha256. The coordinator counts first, then I recount.

## 4. Reproduction check (before fresh8)

**What is reproduced is the recipe, not the weights.** The first run used TF32 and no deterministic kernels (`span_train.setup`).
The same seed need not give the same weights (Hypothese). So each retrained seed is treated as a new draw of the recipe.

All checks are on the spent 1,000 gate questions (`fz1_score.py repro`, BANDS):

| check | band | basis |
|---|---|---|
| each new seed's F | 680 to 775 | the stored 703–750, widened by about one sd (23.7) on each side |
| new F-ens | 706 to 746 (726 ± 20) | sd/√3 ≈ 13.7 for a mean of three; ± about 1.5 of that |
| new S | exactly 658 | S does not depend on F; an integrity check |
| **new C** (the line that decides) | **686 to 716 (701 ± 15)** | Schätzung: the trigger set is fixed and F enters only there, so C moves less than F |
| every seed's logits cover all 1,000 rows | – | – |

- **Any check outside its band: NO TEST.** fresh8 stays closed, and it is reported to the coordinator. **No seed is retrained
  without the coordinator's release.**
- Beside, deciding nothing: C-rand and the branches on the gate; per seed, how many free spans equal the stored ones.
- **Chance of passing (Schätzung):** about 3 in 4 if every retrained seed is a fresh draw; close to 1 if the retraining is nearly
  deterministic.

## 5. Decision on fresh8 (the first line that applies)

| condition | outcome |
|---|---|
| reproduction check failed | NO TEST |
| below 95 % read by any reader: R3r, base, A1 on chain, any F seed | UNDETERMINED |
| C − S ≤ +5 | **FALSIFIED:** the fallback adds nothing |
| C − S ≥ +6 but exact one-sided McNemar p ≥ 0.05 | INCONCLUSIVE |
| otherwise | **PASS:** C beats S, and C becomes Z1's system |

**Z1's goal** is reached if **S ≥ 640** (the pure clingo design) **or C ≥ 640** (the design with the fallback). The report names
which line reaches it. F-ens does not count. The goal is reported whatever the outcome above.

- **Trigger qualifier,** beside the outcome: "trigger not shown" if C − C-rand ≤ +5.
- Reported for every line: right, gains and losses against S, by type, the right share of C's replacements, and the read shares.

## 6. Integrity

**fresh8 is read only by frozen code, after this freeze, the reproduction check and the coordinator's "verified", in one pass
(§3 step 5).**

`fz1_open.py` writes the manifest before any byte is read:
- `os.stat` of the file: size, mtime, atime, ctime, mode, uid.
- **Stop if atime is later than 2026-12-10T23:59:59Z.**
  - The known code reads, none by a person: the draw with its sha256sum (09.12.); the overlap ban of the qread rows (`qread_rows.py
    train`, TEST = fresh8, 09.12.); the same ban for the distractor rows (10.12.).
  - ext4 relatime moves atime only when it is older than mtime or than 24 h. So the check shows "no read since about 24 h after the
    last atime update", not more.
  - If the check stops, the coordinator first checks whether another strand used the same overlap ban (a code read). Anything
    after that is a new decision.
- Then the sha256, which must be d471df7f0fc8c4ad224dcec0ce4ca9ba95d2b7d96a9aa883926b073ef05ad31c.
- Then the one pass (`fz1_open.py` docstring). `test_fz1.py` checks both stops and that the code holds no gold field name.
- The directory listing was looked at on 11.12.2026 (`ls -la`, metadata only).

**Pins:**
- **Committed now:** PREREG_Z1_F.sha256 (code), DATA_Z1_F.sha256 (inputs), expected_fz1_slot1.sha256 (the slot-1 kit), and the code
  part of expected_fz1_slot2.sha256.
- **Committed at step 4:** expected_fz1_ck.sha256.
- **Committed at step 5:** the data lines of expected_fz1_slot2.sha256, from the manifest.
- **Checked by the slot scripts on the host:** the image sha256:cd9009f1…, the base snapshot c1899de2…, the R3r adapter f94be8b9…
  (inside the container), and the A1 adapter bcc086ca….
- Present on the host before the freeze: the fresh7 kit, the R3r adapter, A1 bcc086ca…, and the image id.

**Contamination:**
- F's training rows leave out every TRAIN question whose supporting title is a title of any DEV context, and fresh8 ⊂ DEV.
- A1's rows leave out every overlap with fresh8.

## 7. Expected effects (before data; Schätzung where marked)

**Disclosed: two dry runs on spent data before the freeze.** The trigger and the idea of C were shaped on the gate, so the fresh8
expectations are optimistic.

1. **Gate**, 1,000 chain questions. `fz1_score.py gate` at 17:19:34Z; rerun after the refactoring at 17:26:25Z with the same numbers.
   Output gate_expect2.json dca0e62c….

   | line | right | gains / losses against S |
   |---|---|---|
   | S | 658 | – |
   | **C** | **701** | 46 / 3 |
   | C\|none | 695 | 37 / 0 |
   | C\|dropped | 679 | 24 / 3 |
   | C-rand | 668 | 19 / 9 |
   | F-ens | 726 | 139 / 71 |

   - Trigger: 123 questions, 58 without an answer and 91 with a dropped fact.
   - The per-seed F check reproduces 750, 703 and 721.

2. **fresh7**, spent; its 400 chain questions are part of the gate. `fz1_score.py fresh` end to end with the stored logits. Output
   eedd518e….
   - All 800: S 653, C 669 (+18 / −2), C-rand 659, F-ens 679.
   - By type, S: comparison 194, bridge-comparison 189, compositional 131, inference 139.
   - **On fresh7, S alone is above 640.**

**Transfer to fresh8 (Schätzung).** 200 per type (the draw command), so 400 chain and 400 comparison questions.

| part | basis | expected |
|---|---|---|
| comparison + bridge-comparison (S = C) | S1 on fresh7: 383 of 400 | 376 to 388 |
| chain, S | gate 65.8 %, fresh7 67.5 %; minus up to 3 points for questions nobody has seen | 250 to 270 |
| chain, C − S | gate +4.3 points, fresh7 +4.0 | +8 to +22 |
| **S total** | | **about 645 (626 to 658)** |
| **C total** | | **about 660 (640 to 676)** |

**Chances (Schätzung):**
- PASS about 4 in 5; FALSIFIED (C − S ≤ 5) about 1 in 10.
- Goal: **C ≥ 640 about 4 in 5. S ≥ 640 about 3 in 5.**

On the gate and on fresh7, F-ens alone beats C. It is reported, but by the user's rule of 09.12 it does not count.

## 8. Cost

| part | basis | estimate |
|---|---|---|
| slot 1: retrain 3 seeds, with gate logits and save | measured 11.12.: 3,078 / 3,077 / 3,085 s | about 2.6 h on the 3070 |
| slot 2: R3r + base list reads of 800 | fresh7: 57.5 + 112 min | about 2.8 h |
| slot 2: A1 on 400 chain items | gate: 0.96 s per question | about 7 min |
| slot 2: F logits, 3 seeds × 400 rows | U on 1,000 gate rows: 21 s | about 2 min |
| CPU | fresh7 ask: 6 min; fz1 dry runs under 1 min | under 30 min |

## 9. Limits

- **Gold-paragraph setting.** Every reader gets the gold paragraphs; this is not the 10-paragraph distractor setting.
- One fresh set, one draw of 800. The 95 % Wilson interval at 80 % is about ±2.8 points.
- **The retrained seeds are new draws of the approved recipe, not the approved weights** (§4).
- Type routing uses the dataset's type field. F covers only chain questions.
- The C rule and the expectations come from spent data (§7).
- **The control flaw of the span plan does not recur.** C-rand keeps S's answer outside its draws (`test_fz1.py`).
- The GPU host gets the fresh8 file for the list reads, as with fresh7. No person reads it.

## 10. Files (at freeze)

- **Code** (PREREG_Z1_F.sha256): fz1_score.py, fz1_open.py, fz1_logits.py, fz1_slot1.sh, fz1_slot2.sh, test_fz1.py, span_train.py
  (with the save step), and unchanged fresh7.py, ask_pipeline.py, qread_rows.py, qread_read.py, qread_own_alias.py, qread_score.py,
  miss_gate.py, span_data.py, span_score.py, audit_draw.py.
- **Tests:** `test_fz1.py` (18 tests) passes. test_span.py, run as a script, passes.
- **Inputs:** DATA_Z1_F.sha256.
