# qread3 stage 2: Qwen4 run record

Prereg: `docs/PREREG_qread3_stage2.md`, frozen (dcbceff7). Texts, audit, call files and D4: `docs/RECORD_qread3s2_texts.md`. All times are UTC,
from `date -u` or the programs' own time stamps. This record has no answer content. Until the coordinator has recounted, the author reads only the
runner's status lines, record kinds, file names and the watch logs.

## Before the start
- 14:18Z: the plan went to the coordinator: pins, pre-start check, an estimated wall time and "no change since the texts record". The coordinator
  accepted it at 14:18:43Z and confirmed UNTIL 2026-12-12T06:30:00Z.
- **Wall-time estimate:** about 1 h 50 min, range 1.5–2.5 h. It was a fit to stage 1's block times: M had 320 calls, 1,237 sentences and took
  23 min 43 s; P had 600 calls, 5,660 sentences and took 65 min 23 s. The fit gives about 3.0 s per call and 0.38 s per sentence. Stage 2 has 724
  calls and 11,461 sentences. The prereg's 3–6 h stayed the bound.
- **16:01:27Z checks:**
  - `sha256sum -c PREREG_qread3_stage2.sha256`: 31 OK, 0 not OK.
  - Data `SHA256SUMS`: 28 OK, 0 not OK.
  - `calls/calls_qwen4.jsonl` = 1c15d4ae895356e4b56b9b010efae62b2c5561298807e64120147de1e84f0de8.
  - `/health` ok.
- **16:01:34Z `/props`:** model `qwen4-35b-a3b`, build `b12977-1579b0254`, 4 slots, n_ctx 262144.
- **Unpinned input:** `model_path` `/models/qwen4/Qwen4-35B-A3B-Q8_0-00001-of-00003.gguf`. This is the path inside the server's container;
  `/props` gives no size. No sha256 of the GGUF was taken, by the coordinator's decision: it is not a prereg pin, and reading it would mean
  about 20 GB on the production host. **This is a limit.** The reader is identified by alias, build and slot count only, as in stage 1.
- **16:01:39–16:04:41Z, `probe4_qread3.py`:**
  - Slots 0–2 answered both requests: null log probabilities 0, finish stop, prose draft 92–104 with 53–64 accepted.
  - **Slot 3 timed out twice** (60 s each, 16:03:40Z and 16:04:40Z).
  - `/slots` showed busy [1,3] from 16:01:39Z to 16:04:51Z.
  - The runner's own probe was OK.
  - Host at 16:04:51Z: 124G total, 39G available, load 1.51.
  - Log `prestart/probe4_20261211.log`, sha256 37dba3b666f84483fd95555be5c67093ab84c82f2ca098be34ee9f8deeb5fb36.
- **Coordinator condition 1, verbatim:** "slot 3 held by an unknown client at the pre-start (16:01–16:05Z), two probe timeouts; run started on 3
  answering slots". `/slots` does not name clients, so who held it is not known.
- **16:05:13Z:** the coordinator's go, with five conditions: name slot 3; re-probe once it is free; a stop rule; UNTIL with systemd-run limits;
  report the start, and at the end the shas, unread.
- **Re-probe** (condition 2; gates nothing): slot 3 was seen free at 16:06:33Z. `probe4` ran 16:06:55Z–16:07:27Z, beside the run, one request
  at a time. CLEAN: all 4 slots answered, null 0, prose draft 100–110 with 52–65 accepted. Log `prestart/probe4_20261211_reprobe.log`, sha256
  2826e731677ca764b66959cde3492982c6dbb316874039857ac302521c2d45b3.

## Run
- **Pilot:** 16:05:55Z–16:06:31Z, attempt 1 complete, exit 0.
- **Main:** started 16:06:36Z, detached.
  - Limits: `systemd-run --user --scope`, MemoryMax=6G, MemorySwapMax=0, OMP_NUM_THREADS=4.
  - UNTIL 2026-12-12T06:30:00Z; blocks W, T, K.
- **Fault watch:** `watch_draft.py` (amendment 1 § 2) on the runner's process.
- **Slot log:** once a minute, read-only (`watch/slots_log.sh`).
- **Stop rule** (condition 3): 3 request timeouts in a row, or a watch fault, means pause, keep the data, report, and no restart without the go.
  The runner itself is stricter: its first void attempt ends the run.

## End
Every block was complete on its first attempt; there was no void attempt. Status lines from `main.out`:

| block | attempt 1 complete | answers |
|---|---|---|
| W | 16:47:56Z | 240 |
| T | 17:46:53Z | 240 |
| K | 18:37:41Z | 240 |

- **"done" at 18:37:41Z.** The runner prints it only on the exit-0 path. The exit code itself was not captured (systemd scope, as in stage 1).
  Wall time of main: 2 h 31 min, above the estimate and below the prereg's 3–6 h.
- **Record kinds** (structure only): each of W.1, T.1 and K.1 has start 1, answer 240 and an end with ok true; pilot.1 has 4 answers, end ok.
- **Fault watch:** 15 routine probes, 16:06:52Z to about 18:28Z, then "runner gone" at 18:37:45Z.
  - No null log probabilities, no confirmation probe, no SIGTERM.
  - Drafted 74–112 per probe; 909 of 1,542 accepted (58.9 %; stage 1: 60.6 %).
  - At least one probe drafted under 100, under the watch's line of 100, so it could not have shown the sign.
- **Slot log:** 151 readings, 16:06:45Z to 18:36:50Z.
- **The stop rule was not triggered.** Nothing was restarted.

**Files (sha256), unread by the author** (data directory `qread3s2/`, outside the repository):

| file | sha256 |
|---|---|
| `run_qwen4/pilot.1.jsonl` | 267bd12d4804678e4404308667453ec294a4b9c5e0f202e8815af4d2146f88b9 |
| `run_qwen4/W.1.jsonl` | 2f7f219bdf46e845eac16fcafcfce26de969f9d830c6e091c956466dc32f7d76 |
| `run_qwen4/T.1.jsonl` | b2bdaea1dd508f42eba89bbafd80b92897af7a02b511c84c758e570398975377 |
| `run_qwen4/K.1.jsonl` | 694a7345c7a51e69d504f7546a236504c54e2497afec4afafbca4f20d3686785 |
| `run_qwen4/main.out` | 04bfd337b2e92a37e99b4b686cb814e31a406b7e4509de6a7c540168d8358319 |
| `run_qwen4/pilot.out` | 997ef5d3510a9a26bb728c9fa6cb6d3efd340ca7cfdbd7a9c8882bcd15ea0994 |
| `watch/watch_draft.log` | 3ac15c25324d861fc1a125104b4969b07bf361ca36d6f78d8e46006766a82c98 |
| `watch/slots.log` | 445994c32abfe8de8373dda5d8d34bafd35a3dab030ea1e51f95351496da3b69 |

Sent to the coordinator at 18:38Z. Next, by the prereg: the coordinator recounts. Only then does the author score with `score_s2.py`, twice and
byte-identical, D1–D4 together with the D4 runs, and read.
