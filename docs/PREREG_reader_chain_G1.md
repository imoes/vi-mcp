# Reader chain, gate G1: clause split in front of the version 1.0 reader (prereg addendum, DRAFT for the coordinator's review)

**Status.**
- Draft, written 2026-12-26 after R0 passed and the coordinator recounted it (PASS, byte-identical R0.json from a git archive).
- Nothing runs before the coordinator has approved this addendum and booked a GPU slot.
- No G1 answer exists. The trivial baselines below were counted from gold only and committed (3783d7ed) before this addendum.

**Parent documents.**
- `docs/READER_CHAIN.md` revision 2 (2ab7e49d, approved), §5 "G1".
- R0: code 393c4efe, result 6e9a2b4b, PASS.
- Stage 4 of qread3: `PREREG_qread3_stage4` (vi-mcp-sr c6b56692), `RESULTS_qread3s4` (vi-mcp-sr 3b29ff53).

## 1. Question

The user's approved chain reads "Zerlegung in Teilsätze, dann ein Satz pro Aufruf mit Qwen3-4B, dann clingo".
- The clause split was tested only in front of Qwen3-1.7B (stage 4). For the version 1.0 reader, untrained Qwen3-4B, it is untested.
- **Does the clause split (arm P) read more items exactly than plain sentence calls (arm S) for the 4B?**
- The answer decides whether `CHAIN["clause_split"]` becomes true in version 1.0.

## 2. Material (non-blind, spent by stage 4 for the 1.7B only)

**Items.** Stage 4's new W draw: seed 51215, 240 worlds, L10/L20/L40 with 80 each, written by the other model family.
- All 240 passed the code check and the audit (`audit.jsonl`: 240 pass), so all 240 are deciding items.
- The 4B has never read these texts.
- Input sha256s: worlds 99a600d4…, texts_W 35da3cbb…, audit 061d0029… (`results/G1_constant_baseline.json`).

**Calls.** Stage 4's frozen call file, `calls_s4.jsonl`, unchanged:
- sha256 f1706d72b6643458d6785cb5709b6bb0e0cd605a2b91d2d7c1b87e4ba27bd109, the same as stage 4's run record 984c4f11;
- 11,396 rows: 14 pilot, 2,722 S (new W), 4,346 P (new W), 4,234 P.W3 (replay on stage 3's W texts), 40 R3 and 40 R;
- head = stage 3's o0 (system text, SEVERAL sentence, five examples); one-line grammar; the same call for both readers.

**Stage-3 inputs.**
- Stage 3's W texts are unchanged and pinned by stage 4.
- Stage 3's **4B** S answers come from `run_4b/S.W.L{10,20,40}.1.jsonl` (sha256 51256ab6…, 3352b739…, 41deea39…). All three are listed in
  `run_4b/SHA256SUMS`, sha256 5c000e068c977a64ab0545795805ad04871f8b194f78707f80f57f085373e3ef, which the coordinator recounted in stage 3.

## 3. Reader, server, request (stage 3's pins for the 4B)

**Reader.** `Qwen/Qwen3-4B-GGUF`:
- revision bc640142c66e1fdd12af0bd68f40445458f3869b, file `Qwen3-4B-Q8_0.gguf`;
- sha256 8c2f07f26af9747e41988551106f149b03eb9b5cb6df636027b6bf6278473300;
- untrained, no adapter.

**Server.** llama.cpp image `server-cuda-b12973` (image id aeea46f3…), all layers on the GPU, `--jinja`, and stage 2's 4B flags
`-c 12288 -np 2` (PREREG_qread3_stage3 lines 128–129, vi-mcp 4076bf50).
- Build, model id and slot count are read from the server before the run, pinned in the run command, and checked at the start and end
  of every block, as in stages 2–4.

**Request.** Stage 2's, unchanged (`run_qread2.py:73`):
- temperature 0, seed 0, `cache_prompt` false, thinking off;
- the call's GBNF grammar;
- one request at a time;
- **no token cap**.

**Run program.** `research/philosophy/qread3s4/run_s4.py`, a byte copy of vi-mcp-sr c6b56692 (sha256 083bde40…), unchanged:
- all blocks in `s4_common.blocks()` order, with a pilot first;
- at most three attempts per block; a void block stops the run.

**Server log.** Saved into the run directory before any `docker rm`, by stage 3's rule.

## 4. The one named deviation from stage 4

`score_s4.py` pins stage 3's **1.7B** S files (`s4_common.S3_PINS`, entries `S.W.L10/L20/L40.1.jsonl`) and reads them from `S3_RUN_DIR`.
- For G1, `S3_RUN_DIR` is `run_4b`, and those three pins are replaced by the 4B files' sha256 above. Nothing else in the scorer changes.
- The replacement is done by `research/reader_chain/g1_score.py` at run time. No frozen file is edited.
- The scorer and its helpers are byte copies: `score_s4.py` 36cc3111…, `s4_common.py` ed6c9d05…, `split_s4.py` ef9fe91e…

**Validation of the scorer path, done.** On stage 4's spent 1.7B run, with stage 4's own pins, `g1_score.py` reproduces the stored
stage-4 score **byte for byte**: sha256 8a1c4a02917637bb423110575c84551c960cf0a89d4590b3baefdf167598a4e3, the coordinator's score of
record.
- Its R3 gate gives 40/40.
- Its decision block gives stage 4's numbers: P 109, S 71, P_only 48, S_only 10, under both readings.
- The result is `results/G1_validation_1p7b.json` (f344aaef…). It is spent data and decides nothing.

## 5. Gate R3, before any primary count

**R3 block.** 40 of stage 3's S calls are sent again, seeded and fixed in the call file.
- With the same build, GGUF and request, each answer must be **byte-identical** to the stored stage-3 4B answer.
- Stage 3's own repeat check was 40/40.

**`g1_score.py` checks R3 first.**
- On any mismatch (fewer than 40 answers, or fewer than 40 identical), it writes `G1.json` with "STOPPED at R3", computes **no primary
  count**, and exits 8.
- Then the work stops and goes to the coordinator, with the R3 counts and the server log. A mismatch means the server does not
  reproduce stage 3. Its cause (build, GGUF, request, driver) is investigated first.
- There is no rerun without the coordinator's decision. G1 counts as "not reproduced", and the split stays out of version 1.0 until a
  reproduced run exists.
- The primary counts of a run that failed R3 are never opened.

## 6. Primary decision (fixed before data)

On the 240 deciding new-W items, per reading:
- **lenient** (of record): an atom written more than once within one sentence's line is kept once;
- **strict**: every copy is kept.

The measures:
- `P_only`: items exact with P only; `S_only`: items exact with S only.
- **Exact one-sided McNemar:** p = P(X ≥ P_only), X ~ Bin(P_only + S_only, ½). α = 0.05.
- **Harm rule** (stage 3's): on the deciding sentences, count the pairs where S is exact and P is not (right→wrong), and the reverse.
  "Harmful" if right→wrong > wrong→right.

**"Split enters 1.0"** if and only if, under **both** readings:
- p < 0.05;
- P_only > S_only;
- not harmful.

**In every other case, the split stays out of version 1.0**, which remains one call per sentence. That includes:
- the readings disagree;
- P is not significant;
- P is significant but harmful under either reading.

If the split stays out, the coordinator tells the user that "Teilsätze" do not enter 1.0, and why.

**Cost** is reported, not gated. For the 1.7B the split needed 1.86 times S's calls: 5,060 (4,346 pieces plus 714 unsplit sentences) against 2,722 (RESULTS_qread3s4 lines 169–170). If the split enters, the user
is told the call factor measured here.

## 7. Baselines (named before data)

1. **Trivial, at verdict level** (`results/G1_constant_baseline.json`, sha256 eef7d2356a0e6179913f2d8a6a52d87c838733806571d3dc1b148c826a2d2fb4,
   committed in 3783d7ed; gold only, no answer read):
   - **Constant verdict**, the best single spoken gold verdict, chosen after seeing all gold: **1 of 240**. Each of the 240 distinct gold
     verdicts fits only its own world, because the verdict names the world's statements.
   - **Empty reading**: a reader that reads nothing, then clingo on no facts: **0 of 240**.
   - S and the chosen arm must each have more right verdicts than both, under both readings.
   - **Both baselines are nearly vacuous here**, and that is said in advance. They guard only against a broken pipeline.
2. **The informative comparator is S**, the control in the same run.
3. **Whole text in one call (4B arm A).** It is cited from stage 3, 341 of 478 on stage 3's texts, and not re-run. It is descriptive only,
   because the items differ.

## 8. Reported, deciding nothing

Everything `score_s4.py` reports:
- cells and E2 per arm (bars ⌈0.85 n⌉);
- falsifiers 2 and 3;
- by class, by rule, per-sentence rates;
- the replay P.W3 against stage 3's stored 4B S answers;
- the repeat R;
- cost.

Also: right verdicts per arm.

## 9. Host, slot, cost

**Host.** The RTX 3070 host, as in stages 3 and 4, in a slot booked by the coordinator. W5 step 2 is running now; every GPU booking goes
through the coordinator. Nothing else on the host is changed.

**Cost (Schätzung):**
- Stage 4's 1.7B run took 77.8 min for its calls (10:30:58–11:48:44Z).
- In stage 3 the 4B's S calls took 0.78 s against the 1.7B's 0.43 s, a factor of 1.81 (RESULTS_qread3s3 line 165, vi-mcp 4076bf50).
- So the 4B main run should take about 2.4 h, plus the pilot and server start: about **3 h of slot time**.
- The pilot's per-call times give the projection sent to the coordinator before the main run, as in stage 3.

**Scoring.** On the work host, CPU, seconds (Schätzung from the validation run):

```
OMP_NUM_THREADS=4 PYTHONPATH=<venv with clingo>/lib/python3.12/site-packages \
  /usr/bin/python3.12 -B research/reader_chain/g1_score.py <data root> <G1 run dir> 4b <out dir>
```

The coordinator scores first. The author scores after the coordinator's go. Both outputs must be byte-identical.

## 10. Bounds

- One run, one quantisation (Q8_0), temperature 0.
- One writer family for the new W texts; the splitter's rules were developed on that writer's style.
- Numbered sentences only.
- The audit is Claude's.
- The kollektiv domain only (READER_CHAIN.md §0, hypothesis).
