# PREREG kit40, addendum 2 (30.11.2026): run.json between seeds

This addendum belongs to [PREREG_kit40.md](PREREG_kit40.md) (5777576a). It changes no rule, no recipe setting, no item and no
script. No kit40 answer exists. All times are UTC.

**Classification: deviation, restores identical start state, no information inflow.**

## What happened

- After each trained stage, the kit's `training_runtime.py` (sha256 34e18797…) writes lineage into the kit's own `run.json`:
  - `trained_<stage>`, `parent_<stage>` and `preparation_<stage>_sha256` (lines 459–461 for SFT stages, line 535 for GRPO);
  - `write_report` (line 48) opens the file in text mode, so on Windows it is saved with CRLF.
- After seed 44's sft stage, `run.json` therefore no longer had its frozen sha256 6e5c2ae9….
- `run_kit40.py train` checks `run.json` against `KIT_FILES` before every seed. So seed 45 would have stopped with a hash mismatch
  before any training. The 3060 peer found this, and the coordinator reported it on 30.11.2026.

## What is done (the coordinator's decision)

After seed 44 and again before seed 46, the 3060 does the following:
1. It copies the modified file to `results/kit40-train-sN/run_after_sN.json` and records its sha256.
2. It restores `run.json` with `git checkout` and verifies sha256 6e5c2ae9….
3. Only then does it start the next seed with the unchanged runner.

The frozen runner is not changed during kit40.

## Why "restores identical start state, no information inflow"

- **The trainer reads three things from `run.json`:**
  - `base_model` (lines 337–344);
  - `incubator` (line 437, into the report only);
  - `philosophy` (line 150, GRPO only, not used by kit40).
- **The lineage keys are written but never read** by training (lines 459–461 are the only uses of `trained_`, `parent_` and
  `preparation_*_sha256`). Their only effect is the hash mismatch in the runner.
- Seed 44's logic stage ran with the lineage-extended `run.json`. Every earlier run did the same, because the same code writes the
  lineage after its sft stage, and that includes run 35 and 35-S43. All five adapters therefore trained under the same
  conditions.
- **Restoring the frozen file gives seeds 45 and 46 the same start state as seed 44.** Nothing from seed 44's training reaches
  them:
  - the lineage keys are not read;
  - seed 44's adapter directory is renamed to `out_s44` before the next seed starts.

## Run 35 and 35-S43

- **Run 35 and 35-S43** were each trained once in their own kit directory:
  - run 35 on a rented RTX 3070;
  - 35-S43 on the rebuilt kit on our own RTX 3070 (PREREG_kit35_S43).
  - No second seed ran in the same directory, and no runner checked `run.json` before a stage. So the mismatch could not arise
    then.
  - Their `run.json` was presumably rewritten in the same way, by the same `training_runtime.py`. That is a hypothesis: neither
    run's post-training `run.json` is kept in the records on the scoring host.
- **The check is new in kit40** (`run_kit40.py`, `KIT_FILES`).

## Fix for kits after kit40 (not applied to kit40)

Each seed gets its own working copy of the kit. The runner creates `work_sN/` from the frozen files, checks the hashes there once,
and trains in it. The lineage then stays with the adapter it describes, and the frozen kit directory is never written.

A smaller alternative, if copying the 40 MB split per seed is unwanted:
- check `run.json` only before a seed's first stage;
- keep a pristine copy;
- after each seed, move the written `run.json` into the results and restore the copy.
