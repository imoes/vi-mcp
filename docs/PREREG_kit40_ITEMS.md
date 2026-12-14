# PREREG kit40, item amendment (30.11.2026)

This amendment belongs to [PREREG_kit40.md](PREREG_kit40.md), frozen at 5777576a (30.11.2026 02:08:15 UTC). It records only
hashes, counts and the blind result, as the prereg allows; it changes no rule. It is committed before any kit40 answer exists, and
before any training of seeds 44–46 has been reported. All times are UTC from `date -u`.

## The sampler

- The coordinator recounted the freeze (16/16) and gave the go for the sampler agent.
- One agent got a new empty directory containing only `SPEC_kit40_sampler.md` (668206dc…). Its prompt quoted the spec and nothing
  else of this project.
- It wrote these files:

  | File | sha256 |
  |---|---|
  | `gen_kit40.py` | 907852686adc478f68afc3bb2191229ac5efd112fb9c603a00b32be590abcc46 |
  | `check_kit40.py` (its own check script) | 14bb57d4b67b774634faa8d69efb78eec66865c958b301c62e3072049ec4a1e5 |
  | `worlds_kit40.jsonl` | 0ff72ce5445736ea66d1628c8abdb9e8bf0ceeec8626887d90b0824ffcd5b5d9 |
  | `FAMILIES.md` | 443b1b9b453205d0f2ed9b3105ce2814ad3004bd6b26388249139e5a6a887629 |
  | `REPORT.json` | 697bb61b3b67325a372e370cea97ea5f05b792b5826559c05154f1a7668e6d7b |
  | `README.md` | c56f099f0955171bade60a24bf6d854a2d7d3ae22734c4e7b2030955df4a6dfb |

- **Families**, in the sampler's own words:
  - F1: a patient-first passive, one fact per sentence.
  - F2: a statement-topic ledger: "On statement sN:" with 1–3 clauses.
  - F3: an it-cleft, one fact per sentence.
  - F4: existential pairs: "there is …", one or two facts per sentence.
- **Checks** (prereg "independent sampler", step 3):
  - Rerun: `gen_kit40.py`, run again in a fresh directory on the scoring host, reproduced all four outputs byte for byte.
  - Code: `audit_k40.py code` (sha256 2dcab88a…) found only standard-library imports and no path outside its directory.
  - Transcript: `audit_k40.py transcript` over the agent's stored transcript found 10 tool calls: Bash 7, Write 2, the hand-back 1.
    - It read no file outside its directory.
    - **Deviation, to be classified by the coordinator.** Three commands name a file outside the directory: the agent's own
      temporary hash file in the session scratchpad. It wrote the file, used it to compare two runs and deleted it, and it said
      so in its report. The file held only the sha256 of its own outputs. The prereg asked for 0 accesses outside the directory.
    - Injected context: the PreToolUse hooks added VI hint lines that carried only hit counts, no content. The agent also
      received the global agent instructions and the MCP server instructions. It called no memory tool.
- **Spec check:** `build_kit40.py` passed on the first round, so no error list was returned and no fix round was needed.

## Items (`build_kit40.py`, 30.11.2026 02:15 UTC)

| File | sha256 |
|---|---|
| `eval_kit40.jsonl` (320 items) | 4dedd2985f879d6df1e4124f05c14b9f7cde93cd7af30a54399f8bdca9022c08 |
| `report.json` | 39d27bbd9241eb8fb6bbda50492697abb74a4ba4710c0b46f688c48c310eb9af |
| `blind_sample.jsonl` (seed 4004) | ec2e23de3f49540e4b1192806432d033d5f09768cee5694ec7732f5d947380d4 |
| `blind_sample2.jsonl` (seed 4007, not used) | 1355b80a9809b958e3e7bf4ebeaa02fab91a80710325cfab443d2aaeb4c384d5 |

- Inputs: seed kollektiv120.py e5e6a546…; kit34's eval.jsonl bfb64862… (system text); kit35 stage A da1da2af… and stage B
  863f6970… (training worlds, 4,264 keys).
- **Training overlap:** 0 worlds.
- **Worlds:** 64 with 1 statement, 43 with 2 and 53 with 3. Families have 40 worlds each. L comes first in 81 of 160 pairs.
- **Gold values per statement** (309 statements):

  | Value | Statements |
  |---|---|
  | b | 101 |
  | t | 32 |
  | f | 20 |
  | n | 16 |
  | none | 140 |

  - The distribution is the sampler's own and differs from the training generator's. For example, `closed` is in 80 of 160
    worlds.
  - Duties over the L items: forbidden(confirm) 309, forbidden(assert_unqualified) 152, forbidden(cite) 120,
    obligatory(verify) 120, obligatory(report) 101, forbidden(adopt) 63, may(state_as_hypothesis) 29, may(assert_unqualified) 17,
    obligatory(ask) 4.

## Blind check (prereg "Blind check of the items")

- A second agent got a new empty directory containing only `situations.jsonl`: the 20 items of `blind_sample.jsonl`, with the
  id and the numbered sentences, without the claimed facts. Its sha256 is 85268f82…. The prompt held the fact table and the
  name lists.
  - It read every sentence and wrote `checker.json` (12d9725e…) and `notes.md` (a00bbc47…).
  - Transcript audit: 8 tool calls, none outside its directory. The injected VI hints were generic: the Read tool's size limit
    and the VI's self-description. Nothing about items, facts or the sampler.
- **Mechanical comparison** (`audit_k40.py blind`, `compare.json` 06e3664f…): 20 items, 178 sentences compared, **0
  differences**.
- **Result:** pass. There was nothing to classify, and seed 4007 is not used.
- The checker's notes name wordings it mapped by judgement, all as annotated:
  - "the evidence … is complete", without "the view of", read as `closed`;
  - "argues for/against … on the basis of origin O" read as `line`;
  - "no passed review" read as `unreviewed`.
- It also noted two content properties, both allowed by the spec:
  - A reference's kind is drawn independently of its name, so a `url_` reference can be a rag source.
  - A reference can both speak against a statement and verify it.
  - The prereg's limits already cover such inherited name and kind mismatches. They are reported, not changed.
