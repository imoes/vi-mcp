# Result of gate d1, VI logic path (PLAN_VI_LOGIC_PATH §d)

Run 03.12.2026 with `scripts/logic_gate.py` at commit 9d23f350. The expectations were fixed in that commit before the first run.
The data is local and pinned, and is never in this repository: Z13-2 test_items b643311c…, test_search_cands c0915837…, both pins OK.
The templates are 18bf5d1a…. Only counts and hashes are reported here.

## d1, the one criterion: PASS

- 490 rows.
- The ported parser's reply file has sha256 `9b87d15d6e60ee8c0047de27ececdc7e76068b9001b1d553aec188a8b1782da0`. This is byte for byte the
  same as parser M's `test_M.jsonl` (RESULT_Z3F_Z13 §1).
- So the port reproduces parser M: 490/490 exact, 0 wrong goals.

## End to end (descriptive): 486 right, 4 `both`, 0 wrong — the expected 490 is not reached, and why

Expectation, fixed before the run: 490 right. Source: RESULT_Z13_2P.md:24 and DIARY_Z13_2.md:108.

| outcome | n |
|---|---|
| right (answer and coverage equal to the reference) | 486 |
| `both` (named state, no value) | 4 |
| wrong | 0 |

What the 4 are (counts by type and reason; computed after the run, descriptive):
- 2 × `agree`: raw state `answered`; the research's raw answer equals the reference. The package names them `both` with the reason
  "the guest's own page and a node table name different nodes".
- 2 × `node_os`: raw state `answered`; the raw answer equals the reference. The package names them `both` with the reason
  "a host running the image is placed on two nodes".

Reading:
- The research's score() counts an answered run whose answer matches as right, even when the pages contradict each other.
- The package, by PLAN_Z13_IN_VI §4 since 0.75.0, never returns a value from contradicted pages. It names the state `both`.
- So the gap of 4 comes from that deliberate named-state rule, not from wrong answers. No answer of the path disagrees with a reference.

Named difference of this run (written in the gate script before the run):
- Arm O fetched pages by mention from a production copy's page texts.
- This gate has no page texts, because a new production copy needs the user's OK. It starts from all pages of the frozen knowledge base.
- Hypothesis, not tested: with O's narrower page set, some of the 4 contradictions may not be seen.
