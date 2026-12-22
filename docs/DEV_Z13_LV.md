# DEV Z13-LV: canonical sentences and a gloss check against near-miss wrong goals (development only, never a gate)

Approved by the coordinator on 04.12.2026 (checks 17:22–17:27Z date -u), after the Z13-4 GATE FAIL (RESULT_Z13_4). Z13-4's 600
items are **spent development material**: nothing measured here is a gate, and no number here may be read as a result about fresh
phrasing. Whether a confirmatory test follows (a factorial Z13-5 or a separate Z13-6 with fresh questions containing near-miss kinds
1, 2, 5 and 8) is decided by the coordinator after these dev numbers.

## Why

In Z13-4, 55 of arm L's 87 wrong goals came from three near-miss kinds that differ from a type by one word of meaning (RESULT_Z13_4
§2): running guests → count_guests (15 of 20), guests that *have* a unit → absent_unit (18 of 20), a list of containers →
count_containers (20 of 20). The stage-A prompt describes each type in one positive line.

## Arms (scripts/z13_lv_dev.py; the same model as arm L: the 35B on `<shared endpoint>/qwen35b`)

| arm | goal step | check |
|---|---|---|
| LVa | one of 7 fixed English sentences (slots from the offer) or "none of these", under a GBNF grammar; mapped mechanically to the atom; type check over all kb pages and ≤ 3 rounds as in arm L | none |
| LVb | arm L's recorded final atom (arm_L.jsonl, no new goal call) | yes |
| LV | as LVa | yes |

- The **check**: one call with the question and the goal's canonical sentence in English and German. The grammar allows only `same` |
  `different`. The goal is kept only on `same`; `different` or anything else gives `goal(none)`.
- Every call: temperature 0, thinking off, no max_tokens / n_predict, one request in flight, the /slots rule of the Z13-4 runner
  (wait while a slot is busy, poll 2 s, at most 900 s, recorded before and after).
- The sentences, both system prompts and the check grammar are in the script (`SENT`, `SYSTEM_GOAL`, `SYSTEM_CHECK`, `CHECK_GBNF`);
  their joint sha256 is written into every meta line (`sentences_sha256`).
- Scoring: the pinned Z13-4 score script (scripts/z13_4_score.py, sha f7f787f9…), each LV file passed as `--L`. Its verdict field is
  ignored here; wrong goals, coverage, the per-class split and first-round classes are read as dev numbers.

## Sources and what they do and do not support

- Shin et al. 2021 (EMNLP; arXiv 2104.08768, Table 2): with a grammar, generating a canonical English utterance beat generating the
  meaning representation (GPT-3, 200 examples, Calendar: 0.82 against 0.68). Caveats: "*" marks a smaller random test subset; for
  fine-tuned BART the gap is much smaller (constrained 0.85 against 0.77).
- Stengel-Eskin & Van Durme 2023 (EMNLP; arXiv 2303.16857, Table 1, 100 low-confidence examples, human annotators): accepting only
  the parses whose gloss users accepted ("Chosen") lowered risk from 0.67 to 0.54 at coverage 0.68. The lower 0.41 is "Re-parsed",
  where the rejected inputs are parsed again; that is not what LVb does. **Correction:** an earlier message of this strand cited 0.41
  for the gloss check; that was wrong.
- Lee et al. 2024 (TrustSQL, arXiv 2403.15879; spot-checked by this strand): a prompt with labelled infeasible examples scored
  −190.2 to −265.3 at penalty 10, so negative examples in the prompt alone are not tried here.
- No source measures a check of this kind reaching ≤ 1 % risk.

## Limits (named before any call)

- **Self-verification:** the checker is the same model as the parser, unlike the human check in the source. It may share the
  parser's blind spot.
- Development on spent items: the sentences were written knowing the three failing near-miss kinds. Any effect here can be fitted to
  this set; only fresh questions can confirm it.
- One draw per arm; the 35B's nondeterminism at temperature 0 under shared load is unmeasured.
- The English sentences are the only form the goal step can write; German questions are restated in English.

## Checks done before any model call (04.12.2026, no network)

- `--selftest` over the 600 items: 3,089 sentences rendered from every type and slot combination the offer allows. The GBNF text
  (expanded to a regex) accepts every one (0 disagreements). Every sentence parses back to exactly its goal (0 failures). All 600 gold
  atoms render and parse back (0 failures); 95 gold atoms name an entity the offer does not list (the image-name gap of part 4), the
  same offer as arm L by construction.
- `--dry` (a fake model: the first sentence the grammar allows; the check always says `same`) over all three arms; the score script
  reads all three files. LVb under the always-`same` fake reproduces arm L exactly (87 wrong, 231 exact, 282 abstain), so the
  pass-through path is neutral. A `different` or malformed check reply gives `goal(none)` (unit check).
- The GBNF syntax is first parsed by the server at the first real call. A grammar the server refuses makes the round run without it
  (`grammar` false); that is recorded per round and counted.

## Run (only in a window the coordinator gives, after B12 ends)

Order LVb, LVa, LV, each into a new file under `~/Dev/data/z13-lv/` (internal; never committed). Calls, estimated: LVb about 318
(one per non-none L goal), LVa 600–1,800, LV LVa plus one per non-none goal.
