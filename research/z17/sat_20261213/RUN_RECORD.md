# Z17 dev check, run record of 2026-12-13 (the Saturday plan, rerun on Sunday)

All times from `date -u`. Raw outputs stay outside the repository; their SHA-256 sums are in `tune_SHA256SUMS`.

## Events

| Time (UTC) | Event |
|---|---|
| 09:20:40 | Own server reading via /props and /slots: a named deviation from Z17_STAGE2 §11, `../deviation_2026-12-13_server_reading.md`, commit b7d40fae |
| 09:21:30 | First start failed: the run script was not executable (rc 126). No request was sent. |
| 09:21:37 | tune_v2 halted before item 1: the reader server's probe returned a null logprob (NaN-logit fault) |
| 09:21:37–09:31:36 | Reader server fault, without any service action: null at 09:21:37 (runner), 09:22:07–09:22:09 (3 manual probes), 09:22:33 and 09:23:33; ok 09:24:34–09:26:34 (3 probes, a gap too short for the 5-clean rule); null again 09:27:35–09:31:36 (5 probes) |
| 09:32:37–09:36:38 | 5 clean probes in a row |
| 09:36:47 | tune_v2 resumed; it halted at 09:39:48 on a null logprob (16 ok probes before) |
| 09:39:48–10:13:26 | Reader server fault, 34 null probes in a row |
| 10:13:31–10:13:42 | **Service restart of the reader server** by the coordinator, approved by the user |
| 10:14:26–10:18:28 | 5 clean probes in a row, all after the restart |
| 10:18:28 | tune resumed (tune_v2, then tune_v3, tune_v3e, tune_judge); no fault until the end at 11:03:01 |

Probe log: `probe_log_reader.txt`. The runner also probes both servers before and after every item. An item's rows reach `results.jsonl`
only when the probe behind it is clean; otherwise they go to `quarantine.jsonl` and a resumed run does the item again. tune_v2 has 4
quarantined rows, from the item in flight at 09:39:48; all other tune runs have none.

Named limit: reader requests carry no logprobs outside pass C, so a fault that starts and ends inside one item would not be seen.
That is why the coordinator required a restart before the gate.

## Selection (Amendment 3, d001–d050)

- Reader: `select_reader.json`. Closed-exact G and T texts over both languages: v2 147, v3 166, v3e 180. **Chosen: v3e.**
- Judge v2p threshold: `select_judge.json`. **de tau 2.12685** (30 of 50 planted errors found, 1 of 50 G texts flagged).
  **en tau 0.0094** (40 of 50 found, 1 of 50 G texts flagged). The neighbours for 0 to 5 flagged texts are in the file.

These outputs, the losing variants included, are committed before the gate runs (PREREG_Z17 §9).

## After the gate (added 2026-12-13, date -u 12:54:28Z)

- Gate reading 1: `z17_gate.py` exit code 3, no-go, recounted by the coordinator (ledger and output in commit ec8c0296). Failures by
  class: `../GATE1_FAILURES.md` (de841f8b).
- abc: pass A ran 12:10:15–12:51:52Z (784 rows, 102 clean probes, 0 quarantined). Pass B was stopped by the STOP rule before its
  first item (TERM 12:51:58Z, 0 rows; at most its pre-item health probe was sent). Pass C did not run. Sums: `abc_SHA256SUMS` (76b66d59).
- A vs 06.12. (`compare_A_vs_dev_v3*.txt`): reader outputs differ everywhere, as expected after the prompt change v2 → v3e. The
  auxiliary model's arms differ under the same build, model file and prompt: s0 same 0/50 de, 2/50 en; s5 same 26/50 de, 13/50 en.
  Open question: why the auxiliary server does not reproduce at temperature 0 (hypothesis: the MTP draft setting changed on 07.12.;
  not tested).
- Input differences against 06.12. are explained by Amendment 3 (commit 2ca2de20, 2026-12-07T14:23:44Z, after dev_v3 started
  2026-12-06T20:51:12Z):
  - 6 German G texts (d004, d029, d031, d037, d043, d050) are now passive, with neuter or feminine subjects (PREREG_Z17.md:423–425);
  - the N texts change through that passive and through "only planted errors that are errors" (PREREG_Z17.md:432);
  - S0/S5 arm inputs are identical; only their reader inputs differ, because the arm text differs.

## Final verdict for this prereg (added 2026-12-13, decision received after date -u 16:08:05Z)

- The user declined the fix path (200 fresh C1-style texts). **Gate reading 1 stays no-go as counted (exit code 3), and that is final
  for PREREG_Z17 with its Amendments 1–3.** The sealed test set stays closed. The second gate reading is not used.
- A new attempt needs a new prereg. None is drafted.

## Repeat comparison from existing data (added 2026-12-13, date -u 16:11:35Z; descriptive, no new requests)

Pass B has 0 rows and pass C did not run, so A against B and A against C cannot be counted as planned (Z17_STAGE2 §8). The nearest
existing repeat is a named substitute, **not pass B**: the tune runs of the same morning on the same items d001–d050, the same reader
prompt v3e and judge v2p, the same builds, model files and server processes (same `media_marker` in `meta_start.json` of all five runs),
about 1.5 h before A. Only the parts both runs have are compared: reader g/t (tune_v3e) and judge jg/jn (tune_judge). The judge's
threshold tau is applied after the request (scripts/z17_run.py:291), so it does not change what is sent. Judge rows hold one verdict and one score per sentence (scripts/z17_run.py:283–286).

Counted with `scripts/z17_compare.py` (exact strings, only rows with the same input text; outputs `compare_A_vs_tune_v3e.json`,
`compare_A_vs_tune_judge.json`):

| Output | de same | en same |
|---|---|---|
| reader raw output, G | 43/50 | 49/50 |
| reader raw output, T | 31/50 | 31/50 |
| judge verdicts, jg | 48/50 | 49/50 |
| judge verdicts, jn | 47/50 | 42/50 |

- The reader's exact-closed count moves little: tune_v3e g 46 and 47 of 50, t 43 and 44 of 50 (de, en); A g 44 and 47 of 50, t 43 and 43 of 50 (de, en). Of the 46 reader rows that
  differ, 32 are exact in both runs, 5 are exact only in tune, 2 only in A, 7 in neither.
- The judge's scores (computed from the top logprobs of each sentence's reply, scripts/z17_run.py:286) are identical in 0 of 200 rows, also where the verdicts are the same. Its yes/no verdict strings and its draft counts are mostly the same (same draft counts: jg 48 and 49 of 50, jn 44 and 41 of 50, de, en).
- So neither server reproduces its own output at temperature 0 within one process and one setting. A difference between A and 06.12.
  therefore cannot be put down to the MTP draft setting from these data.
- **A against C (logprobs on every scored call): no data exists.** No run of 13.12. on d001–d050 used `--logprobs`. Not counted.
- Named limits: one repeat pair, 1.5 h apart, with other load on the servers unknown. No significance claims.
- Checksum note (coordinator's recount, 2026-12-13): `tune_SHA256SUMS` lists `runs.log` at its tune-time hash. runs.log grew
  afterwards (pass A), so `sha256sum -c tune_SHA256SUMS` reports FAILED for that one line only. `abc_SHA256SUMS` covers the later
  state of runs.log and passes. All other files in both lists pass.
- Recounted by the coordinator with an independent script (date -u 16:12:33Z): every number of this section matches.
