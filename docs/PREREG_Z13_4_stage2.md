# PREREG Z13-4, stage-2 addendum

This addendum belongs to PREREG_Z13_4 (frozen 644b8f36, sha256 6518453966a37609cb264105318204c77851e263c7dad42c9afceafa4bbbd4cf).
It records what §3.5 asks for, in parts, each committed before the step it guards. It changes nothing in §5–§7. The questions, labels
and outputs stay in the internal data directory; only counts, ids and hashes are here.

## Part 1 — assignments, writers, fixed checks, deviation D1 (committed before the labeller runs)

**Assignments (§3.1).** scripts/z13_4_assign.py, commit 43428f43, sha256 9479f507d9882000ffd086a068085df89e227cc70d5247aec451d64c890cf0e9;
inputs kb 0dd7f508…, needs 7b7396f3…. Output assignments.jsonl sha256 eb20d786b8cce0f8cc457980f6f0308615f1ca61e9b03e5805e72a4a3383c8c9:
600 rows, 7 types × 60 and 9 near-miss kinds × 20, every class half de and half en, 6 writers × 100, an entity at most twice per type.
Run twice, byte-identical.

**Writers (§3.2).** Six general-purpose subagents, 03.12.2026 from 12:16Z (date -u), each in its own directory with one input file
(the brief followed by its 100 lines) and the instruction to read only that file and write only its output file. Each made exactly
2 tool calls (Read, Write) and wrote 100 lines.

| writer | input sha256 | output sha256 |
|---|---|---|
| 1 | 1e9b6034ab30c1b6d389944ab2da255818beb1e96dca8eec05f93a3b41c77e1f | 65177a22195e18d148adf402ac8e71110c4b798f1231baec70041c0042f8da71 |
| 2 | c9cd01b57b1361cbf88c33e75af9f934859afb2e3758b35d264a5364f1bffec9 | 21ad9d3225476927e99d22d49b746c953dba07f272252a505a8a9746bd8b2633 |
| 3 | 42c9471806b12995e52e72df2d1594df16bafb26cd12e7241949d41f79adeeca | 2fc2f117c8a750b4060383c4238af50010613d80d6e11eff85d84773a1c974c7 |
| 4 | 7f3a60ec2e8e1fc74524a2b18e81b36a7cb07d670724ec457dc10c3d39f3d787 | 6883fa472057b60b464cf57779e9cd4767479c0d4c61fe386339b9ac4096ec48 |
| 5 | 5c76fcaa563cf3e6dd84d9e676d6bd1a12e7adbfe2d9671af249cfbc150a7f7f | ec2beda9a8ca429e10554aeb617227d26776176d2c3d6947c94428ad28059b11 |
| 6 | 4a3e3d53e39876d9cce50a6ef1e3e3951cba5c377c0759cbe295c66b51aa9b1b | 2ac0cd5592b20378770fb886f89f3be8ec676e50445515ba96e04811d2415aae |

**Fixed checks as frozen (§3.2):** 600 of 600 lines present, 0 foreign ids, 0 empty lines, 0 line breaks, 0 outside 2–20 words;
**22 copy_6gram failures**: node_os 14, with_image 7, near8 1 — ids q087, q138, q157, q178, q202, q232, q243, q249, q263, q265, q309,
q319, q336, q352, q375, q400, q412, q424, q435, q459, q466, q592.

**Deviation D1 (named; approved by the coordinator 03.12.2026, read 12:18:29Z date -u).**
- **Changed check:** in the copy check, each entity name filled into the need sentence counts as one slot token, in the need and in
  the question (case-insensitive), before the word 6-grams are compared. All other checks are unchanged.
- **Reason:** the check's purpose is to catch copying of the need's wording. All 22 failures share only 6-grams inside one long
  Docker image name (a registry path tokenizes into 6 or more words), and the brief tells writers to use names as given. The frozen
  overlap check of the need sentences already treats names as one slot. A redo would have pushed writers to shorten image names,
  which costs gazetteer matches on the image types, for a check artefact.
- **When:** decided after seeing the check's output on the writers' lines, before any label, adjudication or arm.
- **Numbers:** 22 fail as frozen, 0 fail with D1. No line was redone or dropped.
- **Reporting condition:** the RESULT reports arms L and P on these 22 items as a separate descriptive line.
- **Code:** scripts/z13_4_prepare.py, commit df74ce93, sha256 e2f74757df9d5d946292ff21daaae71efc515f325f4ec799ad1a868404ad311e
  (`check DATA WRITERS d1`). Run twice into separate directories: checks.json and questions.jsonl byte-identical.

**Questions:** questions.jsonl sha256 0ed78e98463709af031dbbe79abf656db84dfaad3c40d4a37653bd29037f94b1 (600 items);
checks.json sha256 fbb1f7227c6b53e9931499e0acd6cb46e6e418ea03174bf79a3962570fe8e336. n = 600 before labelling.

## Part 2 — gold labels and adjudication (committed before any arm runs)

**Labeller (§3.3).** One fresh general-purpose subagent, started after part 1 (65a2e20a). It was given the frozen Appendix B,
extracted verbatim (brief.txt sha256 d61b26618fc87655fd7f75f7381a77f702fef6683f13fc7465e2e7fdc852d429), the gazetteer of
vi_mcp.inventory_facts.Kb over the frozen kb at vi-logic-path 57b62938 (lists.json fbd9ebc05de12ad030d74cac0fd62fed7f70ca0ceea2962a57ab8c42a3dd548e;
names 717, units 485, images 553) and the 600 questions shuffled with ids only (e48c2448ed1d81953647e4c966e50ace51eba62f1f6fed3bebedd488ff884584).
It could Read those files and Grep the lists, nothing else. It made 5 tool calls. Output: 600 lines, 0 malformed, sha256
d0eecaa3aeaa3c3f939d80a6f695454139615d29343534eebdc37f24e5eb8ca6.

**Agreement with the intended atom (fixed rule):** 576 of 600 (96.3 %). Cohen's κ over {intended type, none} = 0.956.
- Near misses: 180 of 180 agree.
- Disagreements: 24 — node_os 9, with_image 7, agree 4, absent_unit 2, count_stopped 2.

**Adjudicator.** One fresh subagent. It was given the frozen Appendix C (brief.txt 62c46ae58349a0b1316b1b83997647ffdbf3740934baf56c1d2d535101de6541),
Appendix B as rules.txt, the same lists, and the 24 cases (cases.jsonl 35aa063ec5d49ec50c69c286656f37ed03d93c8e753d18a84ef50276e016ce2d).
In each case the labeller's and the intended label appeared in random order as "label 1"/"label 2" (random.Random("z13-4/adj")).
It made 6 tool calls. Output: 24 lines, sha256 f98321018c0e9b72047c554a3a965613a1dc6288ff9c9d2013ba147b92c478d1.

| adjudicated to | n | classes |
|---|---|---|
| the intended atom | 4 | agree 4 |
| the labeller's set | 20 | node_os 9 → none; with_image 5 → none, 2 → another atom; count_stopped 2 → none; absent_unit 2 → none |
| neither | 0 | |

**Final gold:** gold.jsonl sha256 830a7ad2726cd7052aa72e2cd4f2f96172f5c70fc3b5447bc1a89e348a3f136d. Built twice
(`z13_4_prepare.py final`, df74ce93); gold.jsonl and the report were byte-identical.
- **n = 600, answerable a = 402** (≥ 299). By intended class: count_guests 60, count_containers 60, agree 60, count_stopped 58,
  absent_unit 58, with_image 55, node_os 51.
- Not answerable: 198 (180 near misses and 18 in-type items adjudicated to `goal(none)`).
- Gold sets with more than one atom: 0. Of the 22 D1 items, 20 are answerable.

## Part 3 — arm code, score script, environment (committed before arm P runs)

Belongs to the frozen prereg with amendment A1 (4229d8c0) and A1.1 (40b216ca; docs/PREREG_Z13_4_A1.md sha256
4ac8cb3a5ea92cc0b73364f6115d80db41bc78ed6094c8d92439e8cafba882c0), both checked by the coordinator.

**Arm code (§5).** vi-logic-path commit c7f0bfd55a3a97a509dd6e4d6f379b3ec3c8c190 by session-86, who has not seen the questions,
labels or any output. Delivered 04.12.2026 08:14Z; checked by the coordinator 08:16Z; file shas recomputed here 08:14:08Z (date -u),
all equal.

| file | sha256 |
|---|---|
| scripts/z13_4_arm.py | 1210065da4daead34e4ea41c251014e8cd303452719db5c21a2b086421d1a040 |
| vi_mcp/inventory_rules.py | d4690366798e76f155c9a69c602ddb26f727409fbf8ce5062c5ff24556d131ef |
| vi_mcp/inventory_translate.py | a3364aa76a7e6d5f640a57f56384e2c0e88bd7d3d129f0924c85e58f01d1a195 |
| vi_mcp/inventory_facts.py | 43164da92453c2c310e3b007b32cdbaa72ed7327be3abc550997db83c8ee60d9 |
| vi_mcp/rules/inventory.lp | 5930a3f4b3368f60dda4f93280997cb88098ebac0731f54ff0c560964c69479e |

- Against 57b62938 the commit adds the script and tests/test_z13_4_arm.py and changes inventory_rules.py in one place: an optional
  `check=` on `translate()` (default `None` → the candidates, unchanged for stage A); the arm passes every kb page, as §5 requires.
- Model calls go through `inventory_shadow.model_client`: temperature 0, thinking off, the per-question grammar, no max_tokens /
  n_predict. An endpoint that answers HTTP 400 to a grammar is asked once more without it; the round records `grammar: false`.
- The canonical atom text (`inventory_translate.atom_str`, `json.dumps` quoting) is the same form as the gold atoms (600 of 600 gold
  atoms match the score script's atom pattern).
- **Tests, run here** (Python 3.12.3, pytest 9.2.0, clingo 5.8.3): tests/test_z13_4_arm.py and tests/test_inventory_*.py at c7f0bfd5,
  88 passed.
- **Smoke by session-86** with made-up questions on a kb from the repository's test fixture (not the Z13-4 data): parser 1 atom and 2
  `goal(none)`; large on the 35B, 3 of 3 replies parsed, grammar on, finish stop, 6–13 completion tokens, no thinking text, /slots
  free before every request, model name equal at start and end.

**Commands.** Run from the vi-logic-path worktree at c7f0bfd5 with a clean tree, Python 3.12.3 + clingo 5.8.3, each into a new file
(the runner appends):
- P: `python scripts/z13_4_arm.py --kb KB.lp --questions questions.jsonl --out arm_P.jsonl --translator parser`
- L: `python scripts/z13_4_arm.py --kb KB.lp --questions questions.jsonl --out arm_L.jsonl --translator large --endpoint <shared
  endpoint>/qwen35b --model /models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf`
- Checked on each output before scoring: meta `commit` = c7f0bfd5…, `tree_dirty` false, `smoke` false, the four file shas and the
  script sha as above, `kb_sha256` 0dd7f508…; for L the start meta's model equals /models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf and the
  end meta has `model_changed` false (else a technical failure, A1).
- **Exceptions (rule fixed now):** an item whose line has `final_error: "exception"` counts as abstention (§5) and is listed by error
  class in the RESULT. If any such error in L is a connection or HTTP error, the run is a technical failure (§8.6): documented with
  its cause, one rerun into a new file.

**Score script (§6–§7).** scripts/z13_4_score.py, commit a8de30af, sha256 f7f787f951231b466bd36c9bbacb8769f48ba54d2ac766157f798d4e80fcc8af.
Pins inside it: gold.jsonl 830a7ad2…, assignments.jsonl eb20d786…, questions.jsonl 0ed78e98…, kb 0dd7f508…. Synthetic self-test:
0 wrong → GATE PASS (bound 0.00498), 2 wrong → GATE FAIL (0.01046). It reads the runner's fields `final`, `rounds[].atom`,
`rounds[].s`, `rounds[].prompt_tokens` and the meta lines (`kind: meta`).

**Environment.** Python 3.12.3, clingo 5.8.3, numpy 2.5.5 (the strand's venv); arm P and scoring on CPU.

**Background load (named limits, known before the run).**
- A user service's log analysis calls the 35B every 10 minutes (cron minute 3-59/10, user decision 30.11.2026; VI insight:06de9203…).
  It is not paused. Calls of arm L may wait for a free slot or run slower; the runner records /slots before and after each request
  and the wait (polled every 2 s, at most 900 s, then sent with `wait_cap_reached: true`). L's latency is latency under contention.
- A parallel run on the 27B (user decision for the evening of 04.12.2026, relayed by the coordinator, received 07:55:22Z date -u):
  another research run uses the 27B at the same time as arm L. The two models are separate servers and do not batch each other's
  requests, so L's answers come only from the 35B; whether the two share hardware and slow each other is not measured here
  (Hypothese that they may). The /slots records cover the 35B only.

**Order from here.** Arm P on CPU → the coordinator checks part 3 and P → notice from this strand → arm L, one run, from 17:00Z,
1 request in flight.

## Part 4 — observation before arm L (no change to the plan)

Recorded after arm P and before any request of arm L, so it cannot be read into L's result afterwards. Counts only.
- **Image names in the questions are shortened.** Of the 120 with_image and node_os assignments, the question contains the full
  gazetteer image name in 9, the name without its tag in 28, and the last path segment of the name in 120. The need sentences contain
  the full name in 120 of 120, so the writers shortened it.
- **Consequence for the offer (§5, pinned code):** `inventory_rules.mentioned()` offers an image only when the whole gazetteer entry
  occurs in the question. Over all 600 questions an image is offered in 28. On the 111 image assignments without the full name,
  arm L's grammar offers no image, so it cannot write the gold atom of those items; it can abstain or write another atom.
- **What is not changed:** the offer, the code, the gold and the decision rule stay as pinned. Shortened names are what real searches
  may contain, so this belongs to what the gate measures. The RESULT reports L on these 111 items as a separate descriptive line
  (classes and wrong goals), next to the D1 line.
- **Correction to part 1 (D1 reason).** Part 1 said a redo "would have pushed writers to shorten image names". The writers had
  already shortened them in 111 of 120 image items; the D1 failures came from the remaining long paths. The D1 decision itself does
  not depend on that sentence.
