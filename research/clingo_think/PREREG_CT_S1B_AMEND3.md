# PREREG CT S1 part B — Amendment 3: the OOM halving of Amendment 1 must free the failed batch first

Status: FROZEN when its sha256 is in PREREG_CT_S1B_AMEND3.sha256 and committed. User decision 27.11.2026, relayed verbatim by the
coordinator: "fixen und auf der 3070 wieder starten. Die sessions soll das pytorch problem lösen und vorher recherchieren." Then for
the 3060, verbatim: "Fix nachziehen und G_s2 neu starten" (kit push approved). Written 27.11.2026 (date -u) during part B.
Scored runs that existed when it was written: GR_s0 and GR_s1 (3070), and GR_s2 try 2 (3060). All three have oom_splits [].
Reason: a technical defect in the Amendment 1 code. It is not a change of design, data, arms, tests or analysis.

## Defect (evidence)
- Amendment 1 lets s1b.py gen_batch split a batch in halves when generate() raises torch.OutOfMemoryError. The retry ran inside
  the `except` clause.
- The live exception references the frames of the failed generate(), so their tensors stay allocated during the retry. PyTorch
  FAQ, "My out of memory exception handler can't allocate memory":
  https://docs.pytorch.org/docs/main/notes/faq.html (recover outside the except clause).
- Measured: RTX 3070, run G_s0, 27.11.2026, eval of testD7 after testI and testD5 were complete. queue.log: "end G:0 exit=1" at
  11:06:10 UTC. In runs/G_s0.out the batch was halved 16 → 8 → 4 → 2 → 1, with four nested "During handling of the above
  exception". Every OOM message reports 7.27–7.37 GiB allocated by PyTorch, while the failed request shrank from 250 to 24 MiB. A
  single item failed for want of memory that the failed batches still held. Training had finished (625 steps); the eval died.
- Reproduced without a GPU by test_s1b_oom.py, which runs the real gen_batch, cut out of s1b.py, against a fake model whose
  generate() keeps a large object in its frame.
  - Frozen code: up to 3 such objects of failed calls are alive during later calls (FAILED).
  - Fixed code: 0 (PASS).
  - Same outputs, same order, same splits [16, 8, 4, 4, 8, 4, 4].

## Research before the change (primary sources, read 27.11.2026)
- PyTorch FAQ, "My out of memory exception handler can't allocate memory" (https://docs.pytorch.org/docs/main/notes/faq.html):
  "the python exception object holds a reference to the stack frame where the error was raised", "Which prevents the original
  tensor objects from being freed", "The solution is to move your OOM recovery code outside of the `except` clause". Its example
  sets `oom = True` in the except clause and runs the recovery under `if oom:` after it. This is the pattern adopted here.
- Python language reference, 8.4 "The try statement"
  (https://docs.python.org/3/reference/compound_stmts.html#the-try-statement): a bound exception is cleared at the end of the except
  clause, "because with the traceback attached to them, they form a reference cycle with the stack frame, keeping all locals in that
  frame alive until the next garbage collection occurs." Hence `gc.collect()` after the clause: a cycle may outlive the clause until
  the collector runs. Data model 3.2.13 (https://docs.python.org/3/reference/datamodel.html): traceback objects are the
  `__traceback__` of a caught exception, and `frame.clear()` "clears all references to local variables held by the frame".
- PyTorch CUDA semantics, memory management (https://docs.pytorch.org/docs/main/notes/cuda.html): the caching allocator keeps freed
  blocks; `empty_cache()` "releases all unused cached memory", but "the occupied GPU memory by tensors will not be freed".
  empty_cache alone therefore cannot help while the failed batch's tensors are still referenced, which is the frozen code's case.
  `expandable_segments` is an experimental allocator option. On Windows the 3060's runs log "expandable_segments not supported on
  this platform" (job.out, 26.11); nothing here depends on it.
- Hugging Face accelerate, utils/memory.py `find_executable_batch_size`
  (https://github.com/huggingface/accelerate/blob/main/src/accelerate/utils/memory.py): on an OOM it calls
  `clear_device_cache(garbage_collection=True)` (gc.collect() + empty_cache()) and reduces the batch size. It does this inside the
  except clause, but the retry runs in the next loop iteration, after the clause. Same cleanup steps; the retry is outside.
- transformers generate(): no source found that asks for a synchronize or an explicit delete of past_key_values before a retry.
  The KV cache is created inside generate() (default dynamic cache), so after the exception is gone it is unreferenced.
  Searched 27.11.2026: GitHub issues huggingface/transformers #31717 ("how to remove kv cache?") and #25499, and the transformers
  kv_cache docs (https://github.com/huggingface/transformers/blob/main/docs/source/en/kv_cache.md). A maintainer there: generate
  clears the cache itself when a new one is needed. Not added: torch.cuda.synchronize() (no source recommends it for recovery);
  frame.clear() (not needed once no reference remains).

## Change (s1b.py gen_batch only)
- The except clause only sets a flag.
- After it: `del x; gc.collect(); torch.cuda.empty_cache()`, then the same split as in Amendment 1, counted the same way in
  `oom_splits`.
- A batch of 1 that still does not fit raises torch.OutOfMemoryError: a technical failure, as before.
- Without an OOM the code path is unchanged, so a run with oom_splits [] gives the same result under both versions.
  GR_s0, GR_s1 and GR_s2 try 2 therefore stay valid and are not rerun.

## Check before any rerun (fixed now, before it runs)
gpu_check_amend3.py runs the real eval of one s1b.py version on the RTX 3070: arm G, G_s0's adapter, 16 items per test file,
CUDA memory capped with torch.cuda.set_per_process_memory_fraction(0.5), so that batches of 16 run out of memory. It logs
memory_allocated at the entry of every generate() call. The output is not scored and enters no table.
- Pass for the fixed code: at least one OOM happened, the eval finished, and every later call started within 0.05 GiB of the
  first call's level.
- The frozen code runs the same check, for the record. It is expected to grow or die.
- If the check is inconclusive (no OOM at 0.5), it is repeated once at 0.4.
- If the fixed code does not pass, no rerun starts, and the coordinator and the user are told.

## Runs affected
- A run whose eval died of OOM under the frozen code is a technical failure. It is rerun from scratch with the fixed code and
  named (frozen rule). That is G_s0 on the 3070, plus any later run that dies the same way before the fix is deployed.
- A run that finishes under the frozen code with oom_splits [] is valid.
- A run that finishes under the frozen code with oom_splits not empty is also valid: its halving did work, and the output does not
  depend on how memory was freed. It is named in the result.

## Deployment
- 3070 today:
  - Today's queue (D:1, the last job, on the frozen code) is not interrupted.
  - When it has ended, s1b.py and code.sha256 are replaced in the job directory and the GPU check runs.
  - If it passes, run_ct_s1b_3070.sh reruns G:0 from scratch (it removes the unfinished runs/G_s0 itself and names it). It uses
    the same slot rule: START_BY 21:00 UTC, worst case G 9,000 s, deadline 20:55 UTC.
  - If G:0 does not start by the slot rule, the guard reruns it on 28.11 from 06:00 UTC on the fixed code.
- 3060 (user decision "Fix nachziehen und G_s2 neu starten"):
  - The kit's s1b.py and code.sha256 (plus this amendment) are pushed to the exchange repo and verified by hash on the remote.
  - The peer then stops the runner and restarts it. G_s2 (started 12:25:35 UTC on the frozen code) is dropped, whatever state it
    has reached, even if its result was already pushed. It is never scored and is rerun from scratch on the fixed code, named.
    This is fixed here before any G_s2 count is known. D_s2 follows.
  - The 3060 restart does not wait for the 3070 GPU check (user decision). If the check fails for the fixed code, the coordinator
    stops the 3060 too.
  - GR_s2 try 2 stays scored: oom_splits [], and the path is unchanged without an OOM. Both GPUs then run identical code
    (Amendment 2).
- Scored 3070 runs already finished on the frozen code, all with oom_splits [] and valid: GR_s0, GR_s1, G_s1, D_s0.
