# PREREG Z1 fresh7: a trained second reader, asked where the program is stuck, on 800 new questions (08.12.2026)

Frozen by commit and PREREG_Z1_fresh7.sha256 before any question is drawn. Mandate: the user's "ja" to "training on the 3070, then the test on 800 new questions" (relayed by the coordinator, 08.12.2026 after 12:41 UTC).

**The gate of PREREG_Z1_planb.md names N = S1** (recounted by the coordinator; gate.json acfae0a6…). A1 fails one safety bar: it invents 7 of 42 unstated facts, 4 are allowed (the others hold: 1 of 200 known facts replaced wrongly, 3 of 52
wrong paragraphs; 929 of 1,200 right, 926 needed). S1 has 920 right, exactly the bar, and loses none.
**N met its bar with nothing to spare:** the choice between S1 and the untrained S (914) rests on six questions of spent sets.

## 1. Question
Does N beat today's reader on questions nobody has looked at? Does it reach Z1's goal, 80 %?

| line | what | role |
|---|---|---|
| L | today: R3r + base, primary-first, levers L1s+Bw+C+D | reference |
| **N = S1** | L, and where the derivation stops at a missing fact, the trained extractive reader is asked for it (its own no-answer threshold) | **decides against L; the goal is checked on it** |
| S | the same with the untrained reader | further line |
| A1 | trained, asked at every hop, replacing a listed value only at the margin τ | further line; it cannot become N |
| each line + b | the bridge rule where there is still no answer | reported; it does not count for Z1 (the coordinator's recommendation, to which the user did not object) |

## 2. Questions
fresh7: 800 2Wiki DEV questions, 200 per type, disjoint by id from every set used (development 400, fresh, fresh2 to fresh6). `fresh7.py draw`, seed "q1-fresh7-2026-12-08", after the freeze. Nobody reads them before the scoring.

## 3. Run
- **List reads:** R3r and base read the gold paragraphs with q1_read_v2.py (sha256 5c6e9c6d…) on the RTX 3070 host, z1_slot_7.sh: image id, adapter, base-model snapshot and input hashes pinned. Hard end 18:45 UTC on 08.12.2026; if they
  are not done, they resume later, unchanged.
- **Asking:** CPU, ask_pipeline.py; untrained reader deberta-v3-base-squad2 at revision 958684b5, trained reader model.safetensors b2b44a9b…, τ = 11.826 (tau.json c20238e2…).
- `fresh7.py score` with N and the goal line as named here. One run. At least 95 % of the questions must be read by both list readers, else UNDETERMINED.

## 4. Outcome, N against L (the first line that applies)
| condition | outcome |
|---|---|
| N not better than L, exact one-sided McNemar, α 0.05 | FAIL: N is dropped |
| of the questions where N gives an answer and L gives none, fewer than half are right | GUESS: better, but it guesses; not used |
| otherwise | PASS: N becomes Z1's research configuration |

- **Goal Z1:** reached if N has at least 640 of 800 right. Reported whatever the outcome above.
- For every line: right, wrong, no answer; gained and lost against L; by type; the right share of the new answers. A second table without SAFE's noisy questions, which cannot reach the goal.

## 5. Prediction (estimate)
| line | spent, 1,200 | expected on fresh7 | chance of 640 of 800 |
|---|---|---|---|
| L | 74.1 % | 73–75 % | – |
| S | 76.2 % | 75–77 % | – |
| **S1 = N** | 76.7 % (+31 −0; 30 of 37 new answers right) | **75–77.5 %** | about 1 in 40 |
| A1 | 77.4 % (+48 −8) | 75–78 % | about 1 in 12, does not count |

PASS about 95 %: S1 has lost no answer on 1,200 spent questions. N was chosen on them, so fresh7 may come out lower.

## 6. Limits
- The bridge idea came from fresh6, the levers from fresh5; N was chosen on fresh4 to fresh6. One training seed.
- All of Z1 gets only the matching paragraphs.
- N uses a second model beside the 0.6B one; the user has allowed that for Z1 (08.12.2026, relayed).

Checked before the freeze: `fresh7.py check` reproduces every stored prediction of fresh3 to fresh6, 0 differences; `draw` with fresh6's seed reproduces fresh6; test_fresh7.py and test_planb_gate.py pass.
