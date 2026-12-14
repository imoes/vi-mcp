# kit41 C6R, a second kit40 control for seed 44 — the run-to-run yardstick for C6 (FROZEN)

**Status. Frozen on 04.12.2026** with the coordinator's OK (their check at 08:58Z by date -u), from DRAFT_PREREG_kit41_c6r
(vi-mcp-sr 14fb0692, sha256 48bef0c0…) **unchanged except this header**.
- At the freeze no C6 answer existed: vi-ft-kits origin/main was at 689e433 (C6 s44 and s45 trained, s46 training), with no
  kit41-c6 smoke, C4 or full result directory. No C6R adapter or answer exists.
- The pinned file shas are in `PREREG_kit41_c6r.sha256`.

**Approval.** The user chose option (b), a second kit40 control, for ONE seed (s44). The coordinator relayed this on 04.12.2026.

## Why

C6 compares its three adapters with the kit40 adapters of the same seeds (PREREG_kit41_c6). Its prereg recorded, as "an
observation, not a decision", whether the retrained sft stage equals the control's.

**It does not.** The sft adapter bytes differ from the control's in both finished seeds (vi-ft-kits 2830bd7, 2235fde):

| Seed | control sft (kit40) | C6 sft |
|---|---|---|
| 44 | a958cf43… | e039ba2c… |
| 45 | 36ae5ef2… | c88a1cb2… |

The same seed, data, recipe and GPU therefore do not reproduce the same adapter. So a C6-vs-control difference contains two parts:
- the effect of the 750 counterfactual rows;
- the run-to-run variation of retraining.

The frozen C6 rule cannot separate the two. C6R measures the second part once, at seed 44, by retraining the **unchanged** kit40
recipe and comparing it with the kit40 control exactly as C6 is compared.

**A named observation, descriptive only** (the sft training logs, before any C6 answer):
- The logged training losses of control and C6 sft (identical data) differ from the 5th logged value on (s44) and from the 3rd (s45).
- Their final train_loss values are 1.3–1.7 % apart, about as far apart as kit40's three seeds.
- Training loss says nothing about answers. That is why C6R measures answers.

**Seen before this draft, from existing kit40 answers (the scorer smoke below):**
- Scoring the kit40 control of seed 46 against the kit40 control of seed 44 with C6's per-seed H1 rule gives "reverse" (0 vs 12
  discordant, p 0.00049).
- So a different *seed* alone already crosses the per-seed threshold. Whether a retrain with the *same* seed does is what C6R
  measures.

## What is trained

- **Kit.** kit40's kit35, unchanged: every file sha as in kit40's training kit (table below), including `training_runtime.py`
  34e18797… (the control's runtime, not C6's) and `split/logic.train.jsonl` 863f6970… (5,372 rows).
- **Recipe.** kit40's runner `run_kit40.py` (4ec1054e…), unchanged, run through the wrapper `run_kit41_c6r.py`:
  - `--fp32 --lora-rank 64 --epochs 2 --lr 2e-4 --seed 44`: a preflight, then sft, then logic.
  - The wrapper only sets the adapter name `r2s44`, allows seed 44 only and has no known adapter sha. It keeps kit40's file shas.
- **Where.** The RTX 3060, the same GPU and venv as the kit40 control and C6. The kit is a fresh directory `kit35_r2`, because the
  runner refuses a kit whose `out_s44` already exists.
- **Expected audit, as a hard stop.**
  - sft: rows 11,264, examples 11,264, optimizer_steps 22,528, rejected {}.
  - logic: rows 5,372, examples 5,372, optimizer_steps 10,744, masked_prefix_turns 0, rejected {}.
  - These are the control's values (PREREG_kit41_c6_KIT, audit check 3). On any other value: stop, report, no answers.
- **Observation, not a decision.** The sft and logic adapter shas of r2s44 are compared with the control's (a958cf43…, dfca4c27…)
  and with C6's sft (e039ba2c…), and reported as equal or not equal.

## What is answered

The same two passes as the control and C6, with the same scripts and item files:
- **C4 forced-block answers.** `phil_answers_k38.py` (f329607b…) on `eval_c4.jsonl` (ecf4892c…), 160 items.
- **kit40 full answers.** `run_kit41_c6r.py answers --mode full`, i.e. `phil_answers_k40.py full` (25c7b29e…) on
  `eval_kit40.jsonl` (4dedd298…), 320 items.
- A smoke test (`run_kit41_c6r.py smoke`) comes first and must print SMOKE PASS.
- **The family M stays sealed.** C6R answers no M item, and its kit holds none.

## Scorer and comparisons (no new scorer)

All comparisons use the frozen C6 scorer `score_c6.py` (dc1df025…), unchanged, with one seed given. It scores per seed whatever
pair it is handed, with "C6" as the first adapter and "control" as the second, and decides over seeds only when all three are
given.

| Name | Call (seed 44 only) | Role |
|---|---|---|
| Y1, run-to-run | `44=R_C4,CTRL_C4,R_FULL,CTRL_FULL` (retrain vs kit40 control) | **the yardstick** |
| Y2, C6 vs second control | `44=C6_C4,R_C4,C6_FULL,R_FULL` (C6 s44 vs retrain) | descriptive |
| C6 s44 (frozen) | part of the frozen C6 run: `44=C6_C4,CTRL_C4,C6_FULL,CTRL_FULL` | unchanged |

- R_C4 / R_FULL are r2s44's answers. CTRL_* are the kit40 control's existing answers (C4 88106e6e…, full ef187344…).
- Each call runs twice in separate processes, and the outputs must be byte-identical. The coordinator recounts.
- With one seed, the no-harm Holm correction runs over 2 tests (L, H), not 6. That is how the frozen scorer handles one seed, and
  it is reported as such.

## How C6R enters the C6 reading — a bound, not a rule change

**The frozen C6 rule over three seeds decides C6 and is not changed.** C6R adds one pre-stated sentence for seed 44, printed beside
C6's seed-44 result. It is chosen by Y1's H1 per-seed verdict:

| Y1 H1 (retrain vs control, seed 44) | Sentence added to C6's seed-44 result |
|---|---|
| "holds" or "reverse" | "At seed 44 a retrain alone crosses the per-seed H1 threshold; C6's seed-44 H1 label is not separable from retraining." |
| "no effect" or "not decided" | "At seed 44 one retrain did not cross the per-seed H1 threshold (b, c given)." |

The same is done for no-harm. If Y1 shows harm on L or H (control-only > retrain-only, Holm p < 0.05 over Y1's two tests), C6's
seed-44 no-harm result gets the sentence "At seed 44 a retrain alone shows harm on R."

**Descriptive, with no pre-stated reading beyond the numbers:**
- Y1's discordant counts (b, c) on the 80 mut items, the 80 gold items, L-mut, H-mut, and kit40 arm 1 and arm 2 on L and H, each
  beside C6 s44's counts;
- Y2's H1 verdict and counts, i.e. whether C6 s44 also follows more than the second control;
- the adapter-sha observation above.

**What C6R cannot say.**
- One retrain at one seed is one draw from the run-to-run distribution. It gives no variance and no interval.
- It is not transferred to seeds 45 and 46. Their C6 results get no C6R sentence.
- A "no effect" for Y1 does not show that retraining is harmless in general.

## Queue and time

- **Slot:** on the RTX 3060 after C6's answer passes and before C7. The queue becomes C6 → **C6R** → C7 → C9 → C10. C6R changes
  no frozen rule of C7, C9 or C10.
- **Time (an estimate):** about 10.4 h.
  - kit40 s44 measured 2 h 08 min for sft and 5 h 25 min for logic on this GPU, so about 7.5 h.
  - 160 C4 items at about 12–18 s, so about 0.5–0.8 h.
  - 320 full items at about 21–25 s, so about 1.9–2.2 h.
- **Scoring order.** C6 is scored by its frozen rule as soon as its answers exist; it does not wait for C6R. The C6R sentence and the
  descriptive comparison are added when C6R's answers exist. A C6 report written before that states "C6R pending".

## Smoke (done before this draft; no C6 or C6R answer involved)

The frozen scorer was run with one seed on the kit40 control's own answers, each twice in separate processes, with exit 0 and
empty stderr. The outputs are byte-identical:
- **self** (`44=CTRL,CTRL`), sha256 3c5960f1…: 0 discordant everywhere; H1 "not decided";
- **cross** (`44=` control s46 against control s44), sha256 7d394041…: H1 "reverse" (0 vs 12); no-harm H descriptive 24 vs 3. This
  exercises the non-zero path. Its numbers are kit40 numbers already in RESULTS_kit40_c4, and they are quoted under "Why".

`test_run_kit41_c6r.py` (8ccf74be…) tests the wrapper without a GPU, with kit40's stand-ins:
- seed 44 trains with kit40's exact recipe, in both stages;
- seed 45 is refused;
- a kit with another stage B is refused;
- a changed `run_kit40.py` is refused;
- the adapter names s44, c6s44 and run35 are refused for answers, and r2s44 is accepted;
- the smoke passes;
- no bytecode is written.

Result: ALL OK on 04.12.2026.

## Pinned inputs

| File | sha256 |
|---|---|
| `research/philosophy/kit41/c6r/run_kit41_c6r.py` | 33f48fe6… |
| `research/philosophy/kit41/c6r/test_run_kit41_c6r.py` | 8ccf74be… |
| `research/philosophy/kit41/c6/score_c6.py` | dc1df025… |
| `research/philosophy/kit40/run_kit40.py` | 4ec1054e… |
| `research/philosophy/kit40/phil_answers_k40.py` | 25c7b29e… |
| `research/philosophy/kit38/phil_answers_k38.py` | f329607b… |
| `research/philosophy/kit40/c4/score_c4.py` | 17a19aa0… |
| `research/philosophy/kit40/score_k40.py` | 4573f6cc… |
| `research/philosophy/kit40/c4/eval_c4.jsonl` | ecf4892c… |
| `eval_kit40.jsonl` | 4dedd298… |
| kit35 `train.py` | d5acfc3b… |
| kit35 `training_runtime.py` (kit40's, not C6's) | 34e18797… |
| kit35 `run.json` | 6e5c2ae9… |
| kit35 `split/train.jsonl` | da1da2af… |
| kit35 `split/logic.train.jsonl` (kit40's, 5,372 rows) | 863f6970… |
| kit35 `split/test.jsonl`, `split/logic.test.jsonl`, `BUILD31.json`, `requirements-train.txt` | f4c938d7…, 9eeca37f…, b945547d…, 07acd08d… |
| kit40 control answers, seed 44 | C4 88106e6e…, full ef187344… |

The full shas go into `PREREG_kit41_c6r.sha256` at the freeze. The kit sent to the 3060 passes `check_kit_clean.py` before the push.
