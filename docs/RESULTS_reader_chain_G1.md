# Reader chain, gate G1 — results: the clause split stays out of version 1.0

**Prereg:** `docs/PREREG_reader_chain_G1.md`, frozen at f6ea8c65 (sha256 bbce59c9…) and approved by the coordinator before any G1 answer
existed. The trivial baselines were committed before it (3783d7ed).

**Code:** `research/reader_chain/g1_score.py` 720fbf6b… (commit f237c521). It was validated on stage 4's spent 1.7B run, where it gave a
byte-identical score (8a1c4a02…).

**Scored:** 2026-12-26.
- The author scored first: G1.json d8153097…, score_s4.json 8a4d7543….
- The coordinator reran the frozen scorer from a clean worktree at f6ea8c65. The outputs are byte-identical.
- The coordinator also recounted the answers, the end rows and both binomials with its own code. Every number matches.

## Decision

**The clause split does not enter version 1.0.** Version 1.0 stays one sentence per call with untrained Qwen3-4B, then clingo
(`CHAIN["clause_split"]` stays `False`).

By the frozen rule the split would enter only if, under both readings:
- it is significantly better (exact one-sided McNemar, α 0.05);
- it has more items exact only with P than only with S;
- it is not harmful.

Under both readings it is worse and harmful:

| Reading | S exact | P exact | S only | P only | one-sided p (P better) | sentences right→wrong / wrong→right | harmful |
|---|---|---|---|---|---|---|---|
| lenient (of record) | 226 | 214 | 20 | 8 | 0.9937 | 24 / 9 | yes |
| strict | 226 | 202 | 31 | 7 | 0.99999 | 38 / 9 | yes |

- P is one call per piece of the frozen stage-4 splitter; S is one call per sentence. The items are 240 deciding items.
- The harm counts are pairs on the 2,722 deciding sentences.
- The two readings agree.
- **Right verdicts:** S 236, P 229 of 240. Both are far above the trivial baselines, which the prereg named as nearly vacuous in advance:
  constant verdict 1, empty reading 0.

## Gate R3 (before any primary count)

- 40 of stage 3's S calls were sent again, and 40 of 40 answers are byte-identical to the stored stage-3 4B answers. The gate passed.
- The repeat R of new S calls was also 40 of 40 identical.

## Run

- **Host:** the RTX 3070 host, in the coordinator's slot (2026-12-26 12:00:07Z–17:00:07Z).
  - Before the start: no other compute process.
  - Image id aeea46f3… and GGUF sha256 8c2f07f2…, both equal to the pins.
- **Server:** `server-cuda-b12973`, `-ngl 99 -c 12288 -np 2 --jinja`.
  - Read back before the run: build b12973-59b716523, model `qwen3-4b-q8_0`, 2 slots, n_ctx 6144 per slot.
  - These are the same values as stage 3's 4B run.
- **Pilot:** 14 of 14 answers with finish=stop, nothing scored.
- **Main:** 12:18:57Z–14:42:52Z (2.40 h).
  - All 11 blocks were complete at their first attempt, with no void attempt.
  - 11,382 of 11,382 answers have finish=stop, and all 11 end rows are ok.
- **Server log:** saved before the container was removed.
  - 95,293 lines, sha256 2cf0b3a0…
  - Stage 3's pattern (`error|oom|out of memory|fail`, minus "prompt cache") matches 0 lines.
  - GPU memory afterwards: 1 MiB.
- **Run files:** `results/G1_run_4b_SHA256SUMS`, 14 entries, sha256 e2069c99…; the end watcher's SLOT_END.json has sha256 5a24ce04….
- **Projection:**
  - The pilot projection, about 14:25Z, was too early by 18 min. The pilot's piece calls took 0.61 s, the run's 0.71 s. The run's sentence
    calls took 0.83 s; the projection had used stage 3's 0.78 s.
  - The addendum's estimate of about 2.4 h for the main run held.
- **Correction:** in my report to the coordinator I wrote that SHA256SUMS has "15 entries". It has 14: the 11 block files, the pilot file,
  `main.out` and `pilot.out`. No file is missing. The 15th name I counted was SHA256SUMS itself, which SLOT_END.json hashes.

## Reported, deciding nothing

**Cells** (stage 4's bars ⌈0.85 n⌉), lenient:

| Arm | W L10 + L20 (bar 136/160) | W L40 (bar 68/80) | Per sentence, all |
|---|---|---|---|
| **S** | **155** | **71** | **0.9949** (2,708/2,722) |
| P | 148 | 66 | 0.9893 (2,693/2,722) |

- **S reads both cells on a fresh draw by the other model family.** This repeats stage 3's 4B result (157/159 and 71/79) on new worlds.
- Strict changes only P: 141 and 61.

**Where P loses:**
- Facts left out are equal: 15 with P, 15 with S.
- Facts added are 30 with P against 12 with S (lenient).
- P also writes 14 duplicate atoms within a sentence's line; S writes none. Under the strict reading these cost P 12 more items.
- **Falsifier 2, reversed for the 4B:** on the 1,815 fully split sentences, P has 1,796 exact against S's 1,811 (lenient).
- Per splitter rule that fired (overlapping rows), S is ahead on four rules: R2 1,628 against 1,615 of 1,639, R5 369 against 361 of 370, R3 325 against 321, R6 329 against 328. R4 is equal (137/137), and on R1 P is ahead by one (74 against 73 of 75).

**Replay on stage 3's W texts** (decides nothing): the same picture. P 211 against S 228 of 238 items (lenient), discordant 4 against 21.

**Cost:**
- A split reader needs 1.86 times the calls of S: 5,060 against 2,722.
- Wall time per call: S 0.83 s, P piece 0.71 s.

**Stage 4's scorer labels:** score_s4.json carries the fixed texts of stage 4's scorer: "splitting makes 1.7B worse on W" and "(a) comes next".
- In this run the reader is the **4B**, not the 1.7B.
- The "(a)" step belongs to stage 4's plan.
- Neither text is a G1 conclusion.
- The scorer's own two-sided E1 is "hurts": p 0.036 lenient, 1.2e-4 strict. It is reported only; G1's frozen rule is the one-sided test above.

## What it changes

- **The clause split is reader-dependent.**
  - Before the 1.7B (stage 4): 109 against 71 of 240, discordant 48 against 10.
  - Before the 4B (G1): 214 against 226, discordant 8 against 20.
  - The same frozen splitter on the same 240 worlds helps the weaker reader and harms the stronger one.
- **Hypothesis, not tested:**
  - The 4B already reads whole sentences of this writer almost perfectly (0.995 per sentence).
  - The split adds pieces whose built wording ("which" → name, copied subject) carries less context. The 4B then supplies facts that are not
    there, which shows as more facts added and the same number left out.
  - This parallels Gunjal and Durrett [151]: atomic facts "may lack context to interpret correctly". They study claim decomposition for fact
    verification, not a reader, so this is a parallel only.
- **Version 1.0 is the plain chain A** that the user approved as version 1.0 ("ja, A als Version 1.0 weitergeben"). The user's original
  wording "Zerlegung in Teilsätze, dann ein Satz pro Aufruf mit Qwen3-4B" is answered: sentence splitting is the input format (numbered
  sentences), and clause splitting is measured and left out.

## Bounds

- One run, one quantisation (Q8_0), temperature 0.
- One writer family for the new W texts. The splitter rules were developed on that writer's style.
- Numbered sentences in the closed format the splitter's guards use.
- The audit is Claude's (stage 4: 240 of 240 passed).
- Only the kollektiv domain.
- It says nothing about a splitter written for the 4B, or about a trained reader.

## Reproduce

From the repository root at the commit that holds this file, with the vi-mcp venv's site-packages on `PYTHONPATH` (never `-I`), OMP 4,
MemoryMax 8G:

```
/usr/bin/python3.12 -B research/reader_chain/g1_score.py DATA DATA/reader_chain_g1/run_4b 4b OUT
```

- DATA is the data root with `kit42/b2in/kollektiv120.py`, `qread3s4/` and `qread3s3/`.
- Exit 0, about 10 s.
- Output: G1.json d8153097…, score_s4.json 8a4d7543….
