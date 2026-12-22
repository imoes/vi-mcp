# PREREG Z13-8 stage-2 pin

Under PREREG_Z13_8 §3 (frozen at edd73a79, Amendment 1 at c286aa2d, prereg sha 1fa080ca…) this file records only shas, counts,
commits and named deviations. It changes nothing in §2 or §4–§5. The questions and labels stay in `~/Dev/data/z13-8*` (internal,
never committed). All times are from `date -u` on 16.12.2026.

- **GO for the pipeline:** given by the coordinator before 12:46:43Z. The coordinator's message named "12:47Z", an estimated time that
  lies after my own `date -u` reading; the earlier reading is the bound.
- **Pinned scripts:** `sha256sum -c docs/PREREG_Z13_8.sha256` gives 12 of 12 OK at the time of this pin.

## Assignments (§3)

- `scripts/z13_8_assign.py write` (7cb8812d…) over kb 0dd7f508… and needs 7b7396f3….
- `assignments.jsonl` 8cccd8d3937fc9fb3b5706c42166890dde7268f1fe35b914d244a266b2dba3a3: 360 rows (P 114, B 80, U 60, G 106),
  de 176, en 184, 60 per writer. Unit-slot items: 71 (U 60 + G absent_unit 11).

| writer | lines file (`writer_N_lines.jsonl`) |
|---|---|
| 1 | 0a3895061937cf2343eeacaba854a257d28c1c3a0da8731323958b2a7080daa1 |
| 2 | 5d217dfe4971bb3713c03c5d6e7ff64e87c97d5600030136cadea9e2542f6af5 |
| 3 | 92a2064f5adeac11af38e9fd1aa1694d61f35e523fdb814d0326270895e7f261 |
| 4 | 90d1d12f4540453f727777cfcb05ce2a311ad4afe5532ab29da921590f6f80b0 |
| 5 | 7d61932403f21ac878d787bee0d7e8aca611f17de4936804e159be45d53e6778 |
| 6 | 290be3c513fc1e0667db9aecc31bf6e702c8cf6202371a1abc6a6bb043055459 |

## Writers (§3)

- Six fresh general-purpose subagents. Each had its own directory with one read-only `input.txt`: the unchanged brief (1d7ba635…),
  a blank line, then its 60 lines.
- **Tool audit** (names and paths only, from the transcripts): every writer read only its own `input.txt` and wrote only its own
  `out.jsonl`; w4 also edited its own `out.jsonl` once; w1 wrote its own `redo.jsonl` in the redo round. No writer opened any other
  file.

| writer | input.txt | first output (out_v1.jsonl) | final out.jsonl |
|---|---|---|---|
| 1 | 27bac3f923a2d8ae43654c7c57f8a090c2777d6bbc77b1a510b8528d624c7fd1 | 9023cee222a8eb44ce69370aa1d9a5dd2b712f35bb1cab111ca49cceb50d1e9e | d6c6084bf32635da36563dd69fec436ce01002d001fc913334dcb71151486fcf |
| 2 | c743e464342ea32139c21aa6d9dcf63cf923f679590ff2343bfbe73747bc61e5 | 92ca5a219bd7f18f1ff2789e2e1fddded99ab0790a19cf72a70b2be9bc1e5faa | (no redo) |
| 3 | 1b94c0cc2f4239ff177c5971348f19cdd60ffa603c237ae55eb83355a0968b49 | cb1678697283993e619767d8937cbc2d682e91564801f0dacf5799353730c8bb | (no redo) |
| 4 | 66904dc011ce376667e319e8d4559e1f478062ad8447edd2afe3758f09e4c551 | f65a6eb9a9a809cf5e48b5cfba6d7c0ba10981878e3f5493deee015ff94e4d5c | (no redo) |
| 5 | 766a109d55b00489b6ac2ee2cba37155fe2acae13e72adec374c2778c692d8c6 | 41612e56f467e3698788a8699bbfe6f7869e069b48b8c3014933201bb3b25c4e | (no redo) |
| 6 | 5e2c932559c756574eaaf13e5a9414d1e5e9ebbc03417d771bbf42ae21f81391 | 5031a05a970891ceb35ecd35615f9dd3080eb7ea4fc72e6f7eaa3f1dc5230b61 | (no redo) |

w1 `redo.jsonl` 3f2dc3f32f28691bfd107aae836a41a04dcb0c057a1bf16be30937d1c01ab370 (one line, q025), merged into `out.jsonl` by
replacing the q025 line.

## Fixed checks (§3)

`scripts/z13_8_prepare.py check DATA WRITERS d1 scripts/z13_6_writer_brief.txt <Z13-4 questions>,<Z13-6 questions>` (script
f85b2472…; prior files 0ed78e98… and c497f13a…).

- **Round 1 (12:48:16Z):** 359 of 360 passed. One failure: q025 (writer 1), `equals_a_prior_question`. Every other check: 0.
- **Redo:** once, to the same writer, with the check's name only; no prior text was shown.
- **Round 2 (12:50:27Z):** 360 of 360 passed; 0 dropped; foreign ids 0.
- `questions.jsonl` 0adcd00b51f4ff7b4830f6f2e32fd5d20dc9e5a62efc3e2b1f6ef00c8956e897; `checks.json`
  62f01474274fe8b4970e81f84ff7b9acdc85444fd07827d1eefe06be07f10caf.
- **Within-set duplicates** (descriptive; the frozen checks have no such rule): 0. A separate script normalised case and
  punctuation and found 360 distinct texts.

## Labeller

- One fresh general-purpose subagent, with the Z13-6 labeller prompt verbatim (only the directory and the count 360 changed).
- **Input:** `~/Dev/data/z13-8-label/`, built at 12:50:49Z by `z13_8_prepare.py label` with `docs/PREREG_Z13_6.md` and the logic
  tree vi-logic-path 3de7a36b6dbd5abba424b6f97f74449c69c5ebac (clean). All files read-only.
  - `brief.txt` cda41b46e3f6e9fdfcef999ee6c1a14a5524d1d8916dd89ee17cc81fed29473e: Appendix B verbatim, byte-identical to Z13-6's.
  - `lists.json` fbd9ebc05de12ad030d74cac0fd62fed7f70ca0ceea2962a57ab8c42a3dd548e: names 717, units 485, images 553; byte-identical
    to Z13-6's.
  - `questions.jsonl` 1a45f6cbbdaaa5eae686d3f7c9008039bd21ed7c7e9aed020ee99901f434cf92: 360 questions, shuffled with
    `z13-8/label`, ids only.
- **Tool audit:** it read the three input files, wrote only `out.jsonl`, and read its own `out.jsonl` back once. The harness counted
  6 tool uses.
- **Output:** 360 lines, 0 malformed; `out.jsonl` 13b70a08b1df31e2aafa44165d62a6635e1a3ccdf9dd038a239a25a5c87a9e48.

## Agreement with the intended atom (fixed rule)

- 350 of 360 agree (97.22 %). Cohen's κ over {intended type, none} = 0.9644.
- All near-miss items and all count and agree items agree.
- **Disagreements: 10** (node_os 6, with_image 3, absent_unit 1).

## Adjudicator

- One fresh general-purpose subagent, with the Z13-6 adjudicator prompt verbatim (only the directory and the count 10 changed).
- **Input:** `~/Dev/data/z13-8-adj/`, read-only.
  - `brief.txt` 62c46ae58349a0b1316b1b83997647ffdbf3740934baf56c1d2d535101de6541: Appendix C, the same file as Z13-4's and Z13-6's.
  - `rules.txt` = Appendix B, cda41b46….
  - `lists.json` = the labeller's, fbd9ebc0….
  - `cases.jsonl` 45136ab7981a770ae937364745bcbe2bbfdcab64156757ee0155e51d0b0e8303: the 10 cases, labels in random order
    (`z13-8/adj`); key `adj_key.json` 8b654f00551904f4b5cb6260f47f195e11d7d56eaa66c48f8e162c5ba818528d.
- **Tool audit:** it read only those four files and wrote only `out.jsonl`. The harness counted 6 tool uses.
- **Output:** 10 lines; `out.jsonl` a25ae5b2ae548609647fff8f60e0400fd148b517f126fe3143895d6c6c64d29e.
- **Result:** 9 to the labeller (node_os 6, with_image 3), 1 to the intended atom (absent_unit). Its stated reason for the 9: the
  image name in each question matches more than one list entry. This is the same family limit as in Z13-6.

## Final gold

- `gold.jsonl` b90254d7f50ce9ff65b3a2b0d7170ac9f0d5ebb5d6993ae7f78b54a3404276f2, built at 12:58:59Z by `z13_8_prepare.py final`.
- **n = 360; answerable 320; not answerable 40.** Malformed 0.

## Named deviations

1. **Brief line count.** The unchanged brief says "100 lines"; each writer file holds 60. The brief stayed verbatim; each writer got
   one neutral sentence: "The file holds fewer lines than the brief says; answer every line that is in the file, once each."
2. **w4 edit.** w4 edited its own `out.jsonl` once before handing back (as w5 did in Z13-6). No other file.
3. **Labeller read-back.** The task rules said "read only these three files"; the labeller also read its own `out.jsonl` once after
   writing it. It opened no other file.
4. **Adjudicator report.** The adjudicator's hand-back named its decisions (the class of the 9, and the one atom it chose) instead of
   only a count. So the preparing session saw one gold atom and the class of nine gold labels. Nothing was re-judged: gold was
   written by the fixed `final` step from the files above, before any count script ran.
5. **GO time.** See the top of this file.

## Next

The count (`scripts/z13_8_count.py`, 826b175f…) runs on workstation only after the coordinator assigns a slot, then the coordinator recounts
before RESULT_Z13_8.
