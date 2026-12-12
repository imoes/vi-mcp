# qread3 stage 1, window 2: run record

Window from amendment 1 (`PREREG_qread3_AMEND1.md`, ace6894d): 2026-12-10T16:00Z to 2026-12-11T06:30Z. All times are UTC, from `date -u` or the programs' own
time stamps. This record has no answer content: until the coordinator has recounted, the author reads only the runner's status lines, the
file names and the watch logs.

## Before the start
- 16:00:25Z: `sha256sum -c` on `PREREG_qread3.sha256` and `PREREG_qread3_AMEND1.sha256` OK; the call list OK. Host: 55G available, load 3.15.
- 16:00:31–16:00:56Z: `probe4_qread3.py`, 8 of 8 answered, no null log probabilities. Prose probe: draft 110–118, accepted 60–61. The runner's
  probe OK. Log `prestart/probe4_20261210.log` (with the data).
- Slots: only one busy at 16:00:25Z, none at 16:01:02Z.
- Stage C of the VI uses the same server since 15:33Z (the coordinator, from the VI's own journal). Its expected load is about two calls a day.
- 16:01Z: the coordinator's "go", after re-running both pin checks (19 of 19 OK).

## Run
- Pilot: 16:01:31Z to 16:01:51Z, attempt 1 complete, exit 0. The server accepts the new grammar.
- Main: started at 16:02:00Z, detached, with a memory cap of 6G, no swap and 4 threads. UNTIL is 2026-12-11T06:30:00Z. The status lines go to
  `main.out` (with the data).
- Fault watch (`watch_draft.py`, amendment 1 § 2): started at 16:02Z on the runner's process and logs to `watch/watch_draft.log`. Its
  first probe at 16:02:16Z: draft 112, accepted 71, no null log probabilities.

## Slot log (for the attribution of stage-C calls, asked by the coordinator)
- A read-only `/slots` reading once a minute while the runner lives, to `watch/slots.log` as "UTC id:busy …" (`watch/slots_log.sh` with
  `watch/slots_once.py`).
- **First attempt failed.** Started at 16:02:59Z, it wrote one line with the time and no slot field: the Python parser written inline in the shell
  script was malformed by its quoting. The author stopped that logger by its process numbers. **`slots.log` was then emptied** and the logger started
  again with a separate parser script. The log starts with the reading of 16:03:15Z (0:0 1:1 2:0 3:0). The failed line is therefore not in the
  log; this paragraph is its record. Afterwards one logger process was left, and it was checked.
- `/slots` does not say which client holds a slot. The attribution to stage C is done afterwards, from the VI's journal times (the coordinator).

## End
**Every block was complete on its first attempt; there was no void attempt.** The status lines from `main.out`:

| block | attempt 1 complete |
|---|---|
| M | 16:25:43Z |
| C | 16:40:12Z |
| R | 16:44:55Z |
| P | 17:50:18Z |
| F | 18:12:52Z |

- "done" at 18:12:52Z, at least 12 hours before the runner's limit. The runner's exit code was not captured: the background wait watched only its process.
  The runner prints "done" only on the path that ends with exit 0.
- **Fault watch:** 13 probes, 16:02:16Z to 18:04:59Z. None had null log probabilities, none had an error, none triggered a confirmation, and none stopped the run.
  Drafted tokens per probe ranged from 90 to 112. In all, 803 of 1,324 drafted tokens were accepted (60.6 %). One probe drafted 90, under the
  watch's line of 100, so that probe could not have shown the sign. The watcher ended at 18:12:54Z ("runner gone").
- **Slot log:** 130 readings, 16:03:15Z to 18:12:18Z, none unreadable. The counts include the runner's own slot while it was asking:
  - 0 busy: 1 reading;
  - 1 busy: 56;
  - 2 busy: 46;
  - 3 busy: 21;
  - 4 busy: 6.

  The logger ended by 18:13:26Z.

**Files (sha256), unread by the author:**

| file | sha256 |
|---|---|
| `run/pilot.1.jsonl` | 599c410230bba1bd8ec1909c6fcc60fdaf6d984e63a8de2b4c5e1b8981d112e2 |
| `run/M.1.jsonl` | 04bc9ad1abd5e9cea822de876d7b14680b56c732fc191776be691520fc65ccd2 |
| `run/C.1.jsonl` | cb1efc9a206433b76911683b57e014aaf8eeafa87c23c0da2244a4a562328f8b |
| `run/R.1.jsonl` | cb3967584fec71332e835b48110f8ff7b56e1e8d58848e03334eb24552200350 |
| `run/P.1.jsonl` | bd4c934be1a708276640ef307356de71035272627b49390e3a81390e0370f19b |
| `run/F.1.jsonl` | 8ab0c33998bf54d8c66c316c474be8736a84d93b14b2dde1f06b8e526971ac25 |
| `main.out` | e9a6acc15ae2bbccf10eef8f7d6e31cff9c29fa1439ff304f99532a2c82bc073 |
| `watch/watch_draft.log` | 36da704bc92a1852fc022b7d53916c0a651f10bea1c429b117595f63d01e9418 |
| `watch/slots.log` | e2801ad64a005a7e45be4dd783cf62166501208e6efb67764ebdf67a4113bcb4 |

Next, by the prereg: the coordinator recounts; only then does the author score (twice, identical) and read.
