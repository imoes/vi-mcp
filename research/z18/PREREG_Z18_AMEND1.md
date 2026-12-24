# PREREG Z18, Amendment 1: rerun of the out-of-memory rows at batch 1; the base revision record (13.12.2026)

Status: FROZEN after the coordinator's check (approved with two text additions, both made: §1 refuting observation, §4 runaway
wording). Written 2026-12-13 from 16:43Z (date -u), frozen before slot 2 ended and before any scoring. Nobody has read a model output text: the only facts used below are the coordinator's counts of the fields `oom` and
`end` and the row positions (coordinator message, count at 16:38:52Z), and the code.

## 1. Why

**Finding 1: out-of-memory rows at batch 1, possibly a cascade (hypothesis).**
- Coordinator count of `oom=true` rows (each `end=runaway`): R0.6 s1, s2, s3: 64 each; R1.7 s1: 16; R1.7 s2, s3: 0. Sum 208.
- In fol_R0.6_s1 the 64 rows are lines 24,257–24,320: exactly one reader batch of 64, every row marked as failed at batch 1.
- The prereg (§5, revision 2) says: "An out-of-memory error at batch size 1 is also runaway (flagged oom); larger batches are split
  and retried." The intent is that an item which alone does not fit in memory is runaway.
- In `z18_infer.py:119-125` the halving recursion runs inside the `except torch.cuda.OutOfMemoryError` block. While the handler
  runs, the live exception holds its traceback, and the traceback holds the frames of the failed `generate` call with their tensors
  (the key/value cache among them). `torch.cuda.empty_cache()` cannot free memory that is still referenced. So every sub-batch, down
  to size 1, may run out of memory too, also for short items. If so, these rows are not "out of memory at batch size 1" in the
  prereg's sense. They would bias against the arm that has them (R0.6), because an item with any failed line is wrong.
- A plausible trigger (hypothesis): generation runs until every row of a batch has stopped, so one row that never writes a newline
  or EOS keeps the whole batch growing towards max_length 40,960, until memory runs out. The reader items are sorted by prompt
  length, so such a batch holds the longest sentences.
- The mechanism (exception-frame cascade plus a never-stopping row) is a **hypothesis**. The rerun tests it. Supporting
  observation: most rerun rows end with `eos` or `newline`. Refuting observation: most rerun rows run out of memory again or run
  away at batch 1; then the cascade explanation is weakened and the original classification was largely right. The report gives
  the rerun's end classes and says which of the two was observed, either way.

**Finding 2: base revision not written.**
- `base_revision` is null in all six reader meta files; the adapters' `adapter_config.json` has `"revision": null`. The code reads
  `model.config._commit_hash`, which transformers 5.23.0 left unset here.
- The model was loaded by its hub id (`Qwen/Qwen3-1.7B`, `Qwen/Qwen3-0.6B`; `base_model_name_or_path` in each adapter_config), not
  from a local path. It was loaded offline (`HF_HUB_OFFLINE=1`) from the cache mounted at `/root/.cache/huggingface`
  (`z18_slot.sh:43`, `-v $HF:/root/.cache/huggingface`, with HF = `$HOME/z18/hf` as started). The image sets no `HF_HOME`
  (`docker image inspect`: Env has only PATH, NVIDIA_*, LD_LIBRARY_PATH, PYTORCH_VERSION), so the default path is the mount.
- Proof of the weights, read on the GPU host at 16:40:51Z (date -u):
  - `hub/models--Qwen--Qwen3-1.7B`: `refs/main` = 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e, the only snapshot. sha256: model-00001
    169ad53ec313c3a34b06c0809216e4fc072cce444a5d4ff2b59690d064130ed5, model-00002
    912becff8d60672aa8628ef08c05898d9adf17c2ad4ae3caf99b065622fdeff9, config.json
    1ddb5b89ebc90dcb417a45c213d818577e65976454d29385c8f6140771d95197.
  - `hub/models--Qwen--Qwen3-0.6B`: `refs/main` = c1899de289a04d12100db370d81485cdf75e47ca, the only snapshot. sha256:
    model.safetensors f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b, config.json
    660db3b73d788119c04535e48cf9be5f55bc3100841a718637ae695b442f27dd.
  - All equal `model_record.txt` of the smoke step (sha256 46fb0b700fa0a86efa256aa489459d41d88ee1113b3db921700252f740f79663).
- **Named deviation:** the revision was not written by the code. It is proven by the cache state: one snapshot per model, refs/main
  on the pinned revision, file hashes read after slot 1 equal to the record written at the smoke step. No fetch was possible during
  the slots (`--network none`, `HF_HUB_OFFLINE=1`, `z18_slot.sh:42`).

## 2. What is added (code, frozen with this amendment)

- `z18_rerun.py`: imports the frozen `z18_infer.py` unchanged.
  - `prepare ORIG PREPARED`: copies a file without its `oom=true` rows and lists the removed keys.
  - `infer MODE BASE ADAPTER OUT ITEMS...`: sets `z18_infer.BATCH[MODE] = 1` and calls `z18_infer.main`. The frozen code skips every
    key already in OUT (`z18_infer.py:80-82, 131`), so with a prepared OUT it generates exactly the removed keys.
  - `finalize ORIG PREPARED FINAL`: FINAL = the prepared rows plus, for every oom key the rerun did not reach, the original oom row
    (marked `not_rerun`). It refuses a key set that differs from ORIG's. It prints counts only, never row text.
- `z18_rerun.sh`: the GPU host driver. Same image pin, `--network none`, `HF_HUB_OFFLINE=1`, allocator setting as `z18_slot.sh`;
  one fresh container per file; originals in `out/` are never written (work in `rerun/`, results in `rerun/final/`).
- `test_z18_rerun.py`: 8 tests (prepare, finalize with full and partial rerun, refusals, the batch setting of `infer`). With the
  frozen `test_z18.py`: 67 passed (Python 3.12.3, pytest 9.2.0).
- Batch splits in `z18_infer.py` are not counted (no log line, no meta field). Only rows that failed at batch 1 are observable
  (`oom=true`). Recorded as an operational note; the frozen code is not changed.

## 3. The rerun

- **When:** directly after slot 2 has ended, in the 3070 slot the coordinator booked: 2 h, HARD_END = end of slot 2 + 2 h. Estimate (Schätzung): model load about 30 s per
  file; a row that ends normally takes seconds; a row that never stops runs to max_length 40,960 tokens, which may take 10–20 min
  for 0.6B at batch 1, or until memory runs out for 1.7B. The number of such rows is unknown before the rerun, so the slot length
  is the coordinator's choice; the rule below makes any length valid.
- **Which rows:** exactly the `oom=true` rows of every main output: fol_R0.6_s1–s3 (64 each), fol_R1.7_s1 (16), and every
  label_E1.7 file of slot 2 that has `oom=true` rows. Files without such rows are copied unchanged into `rerun/final/`.
- **How:** per file a fresh process (container) at batch size 1, with the same base model, the same adapter and the same items as
  in the slot. Greedy, thinking off, bf16, max_length 40,960, no max_new_tokens: the frozen generation settings.
- **Pins:** `expected_z18_rerun.sha256` on the GPU host, built after slot 2 and checked by the coordinator before the start:
  z18_rerun.py, z18_infer.py, the six item files, the nine adapters, and every original output file (from SHA256SUMS_slot1 and the
  slot-2 sha lines).
- **Time limit:** a GPU step ends at the slot's HARD_END. Rows written until then are kept (`z18_infer` flushes after every batch,
  here after every row). `finalize` runs for every file in any case and puts the original oom row back for every key not reached.

## 4. Decision rule (fixed now, before any scoring)

- **Primary:** the frozen `z18_score.py` on `rerun/final/` (the original files with the rerun rows in place of the oom rows).
  In the primary scoring, a row that runs out of memory again in the fresh batch-1 process stays **runaway** (flagged oom), and a
  row that runs to max_length is **runaway**. So the prereg's rule "an out-of-memory error at batch size 1 is runaway" holds
  verbatim for the rerun, now with a fresh process. A key not reached before HARD_END keeps its original oom row (runaway). A file
  whose prepare step failed is scored as it was.
- **Secondary:** the same scorer on the original files as they are (`out/`).
- Both are reported, with the rerun's end classes per file (eos, newline, runaway, oom_again, not_rerun) counted by `finalize`.
  If the two scorings give a different outcome for any hypothesis (PASS, FALSIFIED, UNDETERMINED, NO TEST), or for the 0.6B clause,
  the report says so, next to both numbers.
- **Limit named in advance:** a rerun row is decoded at batch 1, the other rows in batches. §11 already names that batched bf16
  decoding can differ in rare tokens from unbatched decoding. This applies to the rerun rows.
- The coordinator counts first (sums, line counts, end classes, then the scorer on a copy); then I recount. Nobody reads row texts
  before the coordinator's GO.

## 5. Unchanged

All hypotheses, bars, arms, seeds, the scorer, the gates and the slot-1 and slot-2 procedures. Slot 2 runs to its end as frozen.
