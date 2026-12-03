# Result of gate d1, VI logic path (PLAN_VI_LOGIC_PATH §d)

Run 03.12.2026 with `scripts/logic_gate.py` at commit 9d23f350. The expectations were fixed in that commit before the first run.
The data is local and pinned, and is never in this repository: Z13-2 test_items b643311c…, test_search_cands c0915837…, both pins OK.
The templates are 18bf5d1a…. Only counts and hashes are reported here.

## d1, the one criterion: PASS

- 490 rows.
- The ported parser's reply file has sha256 `9b87d15d6e60ee8c0047de27ececdc7e76068b9001b1d553aec188a8b1782da0`. This is byte for byte the
  same as parser M's `test_M.jsonl` (RESULT_Z3F_Z13 §1).
- So the port reproduces parser M: 490/490 exact, 0 wrong goals.

## End to end (descriptive): expectation NOT MET as written

**The end-to-end expectation is NOT MET as written: 486 answered = reference, 4 returned as `both`, 0 wrong.**
The expectation (490, fixed in the gate script before the run; RESULT_Z13_2P.md:24, DIARY_Z13_2.md:108) and the scorer stay unchanged.

| outcome | n |
|---|---|
| answered, equal to the reference (answer and coverage) | 486 |
| `both` (named state, no value) | 4 |
| wrong | 0 |

**Post hoc** (computed after the run, descriptive; it changes neither the expectation nor the scorer):
- All 4 are contradictory pages:
  - 2 × `agree`: "the guest's own page and a node table name different nodes";
  - 2 × `node_os`: "a host running the image is placed on two nodes".
- In all 4 the raw run state is `answered` and the raw value equals the reference.
- The package returns the named `both`, the intended four-valued answer for contradicted pages (PLAN_Z13_IN_VI §4, since 0.75.0).
- The research scorer (z13_2_solve.score) counted the raw value.

**Hypothesis, unmeasured:** arm O fetched pages by mention from a production copy's texts, while this gate starts from all pages of the
frozen knowledge base, because it has no page texts and a new production copy needs the user's OK. O's narrower page set may not have
seen some of these contradictions.
