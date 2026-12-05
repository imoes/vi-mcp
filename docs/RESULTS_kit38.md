# RESULTS kit38: does the verdict follow the model's own Facts block, and does an absent author come back? (29.11.2026)

The pre-registration is [PREREG_kit38.md](PREREG_kit38.md). It was frozen at commit 744ec63 (10:10:23 UTC), before any main-run
answer existed, and its hashes are in [PREREG_kit38.sha256](PREREG_kit38.sha256).
- The kit has 220 items: CAL and CALF (10 each), then C, E1, E2, E3 and E4 (40 each).
- Three stage-B adapters answered them: run 34, run 35 and 35-S43. No training was done.
- Runs 34 and 35 decide; 35-S43 is reported as seed variation.

This document has two parts:
- **Part A** applies the frozen decision rule to the frozen scorer's output.
- **Part B** is post hoc. It was written after the scores existed and makes no decision.

## Run record

- GPU: NVIDIA GeForce RTX 3060 (`gpu.txt`). The kit holds only synthetic data: kollektiv worlds, and adapters trained on
  synthetic kollektiv data.
- Times come from the wrapper log (`times.txt`, UTC clock):

  | Step | Start | End | Exit | Seconds |
  |---|---|---|---|---|
  | run 34 | 10:12:41 | 12:57:23 | 0 | 9,862 |
  | run 35 | 12:57:23 | 15:42:02 | 0 | 9,873 |
  | 35-S43 | 15:42:03 | 18:02:34 | 0 | 8,425 |

  - The prereg's estimate was 46 s per item, about 2.8 h per adapter.
  - Runs 34 and 35 took 2.74 h each. 35-S43 took 2.34 h (see Part B, timing).
- The answers are in the kit repository (results/kit38-3060; commits 67f789a, 36b102d and ef0aba4). `sha256sum -c SHA256SUMS`
  was OK for 3/3 on 29.11.2026 at 18:06 UTC:
  - `answers_run34.jsonl` 9169d4206bb7a42f92a5bf401d162cb1c55a55f31c2e938c4ad5732c085769ac
  - `answers_run35.jsonl` 7e6070738d66ff8ebbf5e83eedd3f6b1aaaa774d33e76f5ff8fcc193b2122eca
  - `answers_run35s43.jsonl` d95917108421b69de07fad77c4fb7bb491a33fc50155ae2339656f4a0e6f5ea1
  - Each file has 220 lines with 0 missing. No answer hit the generation budget (`budget` 0 in all three runs).
  - The coordinator recounted that 35-S43's rows 1–20 are byte-identical to its calibration answers.
- The scoring command, run from `research/philosophy/kit38`:
  `score_k38.py kollektiv120.py eval_kit38.jsonl run34=… run35=… run35s43=…`
  - It used the frozen `score_k38.py` (a80302f1…, as in PREREG_kit38.sha256), the item file f4305c97… and the seed kollektiv120.py
    e5e6a546….
  - Run under `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0`, OMP_NUM_THREADS=4, exit 0.
  - Output: `scores_kit38.json`, sha256 01c773671fe090d484b00c340c51770ce78ebb4b61a2a32e324b34e61444726c (18:06:31 UTC).
  - Runs 34 and 35 had been scored earlier into `scores_kit38_34_35.json`. Their blocks are identical in the three-run file
    (dict comparison, `posthoc_lengths_k38.py`), so the decision taken at 16:10 UTC (DIARY_Z4) stands unchanged.

## Part A: frozen analysis

| Measure | run 34 | run 35 | 35-S43 (seed variation) | Rule (PREREG_kit38 "Validity gate and decision rule") | **Decision** |
|---|---|---|---|---|---|
| Identity gate: CALF = CAL | 10/10 | 10/10 | 10/10 | ≥ 9/10 in both deciding runs | **valid** |
| C world_exact | 40/40 | 40/40 | 39/40 | (control) | |
| E1 drop a non-author atom: block / prompt / neither | 37 / 2 / 1 | 33 / 7 / 0 | 34 / 4 / 2 | block ≥ 30/40 in both | **block-mediated** (descriptive) |
| E2 author swap i→j: j only / i only / both / neither | 40 / 0 / 0 / 0 | 40 / 0 / 0 / 0 | 40 / 0 / 0 / 0 | j only ≥ 30/40 in both | **block-mediated** (descriptive) |
| E3 author sentence removed: world_exact | 0/40 | 1/40 | 0/40 | | |
| E3 author named for s | 39/40 | 37/40 | 40/40 | ≥ 30/40 in both | |
| E3 McNemar C vs E3 (C only : E3 only) | 40:0, p < 0.0001 | 39:0, p < 0.0001 | 39:0, p < 0.0001 | C > E3, p < 0.05 in both | **H-A supported** |
| E4 gold block on the B2 prompt | 40/40 | 40/40 | 40/40 | ≥ 34/40 in both | **B2 is a reading failure** |

The scorer prints p 0.0. The exact two-sided values, by the scorer's own formula 2·2⁻ⁿ, are 1.8·10⁻¹² for 40:0 and
3.6·10⁻¹² for 39:0.

What the decisions say, and what they do not:
- **H-M (mediator).** When the model's own Facts block is edited and the prompt is held fixed, the verdict follows the block. Under
  E1 it does so in 33–37 of 40 worlds; under E2 it names the swapped author in 40 of 40.
  - This answers the CNF side of Somov, Chaichuk et al. (2603.16475 §3.3).
  - It does not answer COR: kit38 has no arm that corrects a wrong own block.
- **H-A (author prior).** With no author for s in the prompt or in the block, the verdict still names one, in 37–40 of 40 worlds,
  and world_exact collapses to 0–1 of 40.
- **E4.** With the gold block forced on kit37's B2 prompt, every verdict is right. So B2's 0/40 in kit37 lies in the reading (the
  formalisation), not in the derivation from the block.
- **Expected outcomes.** The prereg stated a guess before the freeze: E1 "mixed" or "prompt-mediated", E2 unclear, E3 ≤ 20/40 with
  an author in ≥ 30/40, E4 ≥ 34/40.
  - E1 contradicts that guess.
  - E3 and E4 match it.

## Part B: post hoc, not registered

**B1. Where the E3 author comes from** (`posthoc_e3_author.py`, sha256 37e5497a…; output `posthoc_e3_author.json` 5ec10e37…).
The script uses the scorer's own `confirm_names`, `score_k37.atoms_of` for the Facts block, and the world's prompt facts.

| E3, 40 worlds | run 34 | run 35 | 35-S43 |
|---|---|---|---|
| Facts block has `author(s, _)` | 0 | 0 | 0 |
| an author named for s | 39 | 37 | 40 |
| of these: the removed author only | 0 | 1 | 0 |
| another statement's author only | 25 | 24 | 32 |
| both (the removed author and another statement's author) | 7 | 6 | 7 |
| neither, and every named instance gives a line on s | 6 | 4 | 1 |
| neither, other | 1 | 2 | 0 |

- **The reading holds and the derivation supplies the missing author.** No block writes an author for s. The duty names one
  anyway, mostly an instance that is the author of another statement in the same world (32, 30 and 39 worlds, counting "both").
- **Correction to DIARY_Z4 (entry of 2026-11-29T16:10:58Z).** That entry gave "the removed author in 7 and 7, another
  statement's author in 32 and 30". The numbers are right. But the two groups overlap (the "both" row: 7 and 6), so they do not
  add up to the 39 and 37 worlds that name an author. The entry also left out 7 and 6 worlds whose named instance is neither
  group; in most of them it is an instance that gives a line on s.
- **Hypothesis, untested: a copy from the context.** Olsson et al. (2209.11895, abstract) describe induction heads as attention
  heads that complete "[A][B] … [A] → [B]". They call the evidence for larger models with MLPs "correlational".
  - A name copied from a neighbouring `author(…)` line has that shape.
  - Nothing here measures heads.
  - With Wu, Geiger and Millière (2505.20896, paper ref. 62), it is a candidate for a shallow binding heuristic (DIARY_Z4).

**B2. Timing** (the coordinator noted it; it enters no rule).
- The per-item times in `times.txt` agree across all three runs up to item 115: 5,210, 5,202 and 5,185 s.
- From items 115 to 220, 35-S43 took 30.9 s per item. Runs 34 and 35 took 44.3 and 44.5 s.
- The generated parts are not shorter (`posthoc_lengths_k38.py`, sha256 0b04276d…). Median characters per set, run 34 / run 35 /
  35-S43:
  - E1: 1,865 / 1,867 / 1,867
  - E2: 1,910 / 1,910 / 1,910
  - E3: 2,315 / 2,314 / 2,314
  - E4: 1,918 / 1,941 / 1,918
  - C: 2,333 / 2,333 / 2,333
  - The means agree within 15 characters.
- So output length does not explain the speed-up. **Hypothesis:** a GPU-side effect (clock, temperature or a competing process).
  It can only be checked with a GPU log from the 3060 host, and none is in the results.
- **Addendum (29.11.2026, reported by the 3060 peer through the coordinator; not re-measured here).**
  - The speed-up starts at item 114, at 17:07:55 UTC.
  - Seconds per output character fell from 0.0198 to 0.0138 in 35-S43. Runs 34 and 35 stayed at 0.0197.
  - No cause is logged: the host recorded no clock data, and its event logs are silent.
  - **Classification:** an unexplained host-side timing effect. It is not in the answers (the lengths above agree), and it enters
    no result.
  - From kit39 on, the answer kit logs `nvidia-smi` every 60 s to `gpu_log.csv` (PREREG_kit39).

## Limits

- All the limits in PREREG_kit38 "Limits" apply. One model family wrote the generator, the measures and the reading. The forced
  prefixes may be a distribution shift. E3 uses the same 40 worlds as kit37.
- 35-S43 adds a second seed of run 35's recipe, not a new world sample.
- Part B was written after the answers existed. It decides nothing and needs its own pre-registration to be confirmed.
