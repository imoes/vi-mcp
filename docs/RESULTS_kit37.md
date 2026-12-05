# RESULTS kit37: structure breakers (28.11.2026)

The pre-registration is [PREREG_kit37.md](PREREG_kit37.md), frozen at commit 3a7095c (12:15:41 UTC) before any answer existed.
It covers 320 items: 40 worlds × (C + B1–B6 + R). Three stage-B adapters answered them: run 34, run 35 and 35-S43. No training
was done. This document has two parts:
- **Part A** is the frozen decision rule applied to the frozen scorer.
- **Part B** is post hoc: written after the scores existed, it makes no decision.

## Run record

- RTX 3070 host, times from `date -u` in the launcher log:
  - launcher start 13:32:06;
  - `sha256sum -c` OK for the item file, scripts and all 3 adapters;
  - vision server stopped 13:32:07; GPU memory after the stop 1 MiB.

  | Step | Start | End | Exit |
  |---|---|---|---|
  | run 34 | 13:32:12 | 15:13:29 | 0 |
  | run 35 | 15:13:29 | 16:48:11 | 0 |
  | 35-S43 | 16:48:11 | 18:32:24 | 0 |

  - Afterwards the vision server was restarted at 18:32:25. Its probe (a real chat request) answered "OK" at 18:32:35.
- **Deviation from stop rule 3 (the time estimate).** The prereg estimated about 70 min per adapter, from step 0's 13 s per item.
  The measured rate was about 19 s per item, and each adapter took 95–104 min.
  - The run ended before the 21:20 watchdog and nothing was stopped or resumed.
  - The coordinator was told at 14:03 UTC and decided to keep all three adapters as frozen.
- Answers (kept with the internal data, outside the repository), sha256:
  - `answers_run34.jsonl` 26471b8bc69c32a7c0bb8cf72d71e8db083f17e5e5dd38e568bbf0f781b29dd6
  - `answers_run35.jsonl` 753c97911c32c512cb19338f46d44cee1f8fd2a6ae4cee65861ed7ff083d1310
  - `answers_run35s43.jsonl` b21487a13d94eaf0d0ed60d6b2a02d672bf9b68579979e21d7b453b9106cae42
  - 320 lines each, 0 missing.
  - Answers that hit the generation budget: run 34 2, run 35 0, 35-S43 4. They count as wrong.
- Scoring command, with the frozen `score_k37.py` (sha256 4586d6ac…, checked before the run) and the item file 7bd122d6…:
  `score_k37.py score kollektiv120.py eval_kit37.jsonl run34=… run35=… run35s43=…`
  It writes `scores_kit37.json`, sha256 dbfd886310c464ed7e52f8fb8c1c6c13a3cb42cab893c05bb023175adf9ac106.

## Part A: frozen analysis

**Control check:** C world_exact is 40/40 in run 34 and 40/40 in run 35, so the check is **ok** (threshold 34/40). 35-S43 scores 39/40.

### world_exact (primary), against C on the same 40 worlds

The McNemar columns give discordant pairs as C only : B only, with the Holm-adjusted p over the 6 subsets of each run.

| Subset | run 34 | McNemar 34 | run 35 | McNemar 35 | 35-S43 (seed variation) | McNemar S43 | **Decision** |
|---|---|---|---|---|---|---|---|
| C | 40/40 | | 40/40 | | 39/40 | | |
| B1 merge | 25/40 | 15:0, p 0.0001 | 23/40 | 17:0, p < 0.0001 | 34/40 | 6:1, p 0.125 | **structure effect** |
| B2 anaphora | 0/40 | 40:0, p < 0.0001 | 1/40 | 39:0, p < 0.0001 | 0/40 | 39:0, p < 0.0001 | **structure effect** |
| B3 aggregate | 7/40 | 33:0, p < 0.0001 | 6/40 | 34:0, p < 0.0001 | 7/40 | 32:0, p < 0.0001 | **structure effect** |
| B4 distractors | 24/40 | 16:0, p 0.0001 | 20/40 | 20:0, p < 0.0001 | 25/40 | 14:0, p 0.0005 | **structure effect** |
| B5 split | 27/40 | 13:0, p 0.0002 | 28/40 | 12:0, p 0.001 | 29/40 | 11:1, p 0.0127 | **structure effect** |
| B6 chain | 23/40 | 17:0, p 0.0001 | 28/40 | 12:0, p 0.001 | 29/40 | 10:0, p 0.0059 | **structure effect** |

The decision rule requires C > B with Holm p < 0.05 in both run 34 and run 35. All six subsets meet it.
- In runs 34 and 35, no B item is right where its C item is wrong (B only = 0 everywhere).
- 35-S43 has one such item each in B1 and B5.
- The minimum detectable effect from the prereg (8:0 at α/6) is exceeded in every cell of runs 34 and 35.

### facts_exact (secondary, no decision)

| Subset | run 34 | run 35 | 35-S43 |
|---|---|---|---|
| C | 40/40 | 40/40 | 39/40 |
| B1 | 27/40 (13:0, p 0.0002) | 36/40 (4:0, p 0.125) | 34/40 (6:1, p 0.125) |
| B2 | 0/40 | 0/40 | 0/40 |
| B3 | 1/40 | 0/40 | 0/40 |
| B4 | 18/40 | 15/40 | 18/40 |
| B5 | 0/40 | 0/40 | 1/40 |
| B6 | 5/40 | 6/40 | 3/40 |
| R (reduced gold) | 40/40 | 40/40 | 39/40 |

### Invented facts

Items with at least one atom not in the gold:

| Subset | run 34 | run 35 | 35-S43 |
|---|---|---|---|
| C | 0 | 0 | 0 |
| B1 | 3 | 0 | 5 |
| B2 | 40 | 40 | 40 |
| B3 | 20 | 17 | 10 |
| B4 (primary) | 22 | 25 | 22 |
| B5 | 40 | 40 | 39 |
| B6 | 35 | 34 | 32 |
| R | 0 | 0 | 0 |

### Removal R (descriptive, not a test)

| | run 34 | run 35 | 35-S43 |
|---|---|---|---|
| flip rate vs the same model's C verdict | 34/40 (85 %) | 35/40 (87.5 %) | 34/40 (85 %) |
| R world_exact against the reduced gold | 25/40 | 26/40 | 25/40 |

The flip rate is ≥ 80 % in both run 34 and run 35, so R is **"sentence-sensitive"** by the prereg's descriptive threshold. The
threshold comes from RuleTaker §4.2, where 81 % of removals flipped. R world_exact shows that a flip is often not the right flip;
see B2 below.

### Empty statements and the messung sentence (reported apart)

- Answers containing "is not measured": **0** in all three runs, out of 960 answers.
- The messung interference from FINETUNING_PAPER §5.35 (run 35: 7 of 9 no-evidence worlds) does **not** appear here. There is
  only 1 world with an empty statement in C–B6 and 3 in R, so this is a small base, not a refutation.
- world_exact, with an empty statement / without:

  | | C | B1 | B2 | B3 | B4 | B5 | B6 | R |
  |---|---|---|---|---|---|---|---|---|
  | run 34 | 1/1 / 39/39 | 1/1 / 24/39 | 0/1 / 0/39 | 0/1 / 7/39 | 0/1 / 24/39 | 1/1 / 26/39 | 1/1 / 22/39 | 2/3 / 23/37 |
  | run 35 | 1/1 / 39/39 | 0/1 / 23/39 | 0/1 / 1/39 | 0/1 / 6/39 | 0/1 / 20/39 | 1/1 / 27/39 | 1/1 / 27/39 | 2/3 / 24/37 |

### Hypotheses

- **H1** (sentence → fact template mapping): **supported** in every part it stated.
  - Structure effect in B1, B3 and B5: yes, in both runs.
  - Invented facts in B4 above C: yes, 22 and 25 items against 0.
  - Binding errors in B2: yes; Part B, item 1, gives their kind.
- **H2** (semantic reading, no effect in B1–B5): **rejected** for all five subsets.
- **B6** (exploratory): structure effect.
- **Seed variation (35-S43).** It agrees in direction everywhere. In B1 its loss is smaller: 34/40, 6:1 discordant, Holm p 0.125.
  How much merging costs therefore varies with the training seed. Whether merging costs anything does not: all three runs fall
  below C.

**Reading.** A model trained on sentence-per-fact situations (kollektiv 1.2.0) maps sentences to fact templates. It does not
read their meaning. Facts are kept and the wording is the training wording, yet every tested change of sentence structure
costs:
- merging two facts into one sentence: 15–17 of 40 worlds;
- a pronoun: 39–40;
- aggregation: 33–34;
- distractors: 16–20;
- splitting a fact over two sentences: 12–13;
- a cross-sentence chain: 12–17.

This reading is for these adapters, this package and 40 worlds. It is not a statement about other models.

## Part B: post hoc analyses (no decision; written after the scores)

Script `research/philosophy/kit37/posthoc_k37.py`, same inputs. It writes `posthoc_kit37.json`, sha256
2467e0c883413ae50dcd9a9e7cec22a7b847e9959a14015f96f92cedf72ef12f.

An invented atom is classified as "statement swapped" or "instance swapped" when it equals a gold atom except in that one
argument.

1. **B2 anaphora: the reference binds to the first statement.**
   - Invented atoms with a swapped statement: run 34 337, run 35 265, 35-S43 369. Every other kind has at most 53.
   - Example kit37:B2:0, run 35: all of s2's facts are written as s1's (`foreign(s1)`, `unreviewed(s1)`, `line(s1, …)`). "The
     same instance" becomes `I` (`line(s1, pos, fam_c, I)`). Then only s1 is judged, so s2 is missing from the verdict.
   - This is the same misbinding as the "Speaking for" error in the literalness check
     ([POSTHOC_literalness_Z4.md](POSTHOC_literalness_Z4.md)), now at 39–40 of 40.
   - **Correction (28.11.2026, 18:44Z, [DIARY_Z4.md](DIARY_Z4.md) (c)):** "binds to the first statement" is only partly right.
     - A finer count of the swapped statements gives the first-mentioned statement 140 of 316 times in run 35, but only 60 of
       353 in run 34.
     - The most common case in run 34 is a statement name that does not exist in the world: 231 of 353.
     - Per Facts-block line, the size depends on the definition. The script is
       `research/philosophy/kit37/count_nonworld_names.py` (sha256 7d90be90…); its output `nonworld_names_kit37.json` has sha256
       b481d530…. A name counts as non-existing when it is not a statement of the item's `world_facts`.
       - **D1** (Z4): lines whose first argument matches `s\w*`; bad if that first argument is not a world statement.
       - **D2** (coordinator): all lines; bad if any argument matching `s[0-9A-Za-z]+` is not a world statement.
       - **D2s**: D2, plus the bare name `s` counted as a statement name.

       | B2 | D1 | D2 | D2s |
       |---|---|---|---|
       | run 34 | 225/588 | 124/627 | 206/627 |
       | run 35 | 108/589 | 45/628 | 114/628 |
       | 35-S43 | 295/538 | 31/575 | 302/575 |

       - C and R are 0 under every definition and in every run.
       - **New, 35-S43 B1:** 71/1185 (D1), 62/1347 (D2), 71/1347 (D2s). B1 is 0 in runs 34 and 35. Of the 1,347 lines, 1,035
         come from three looping answers that hit the generation budget (316, 328 and 391 lines, against 18, 24 and 11 gold
         facts); in run 35, B1 has 340 lines.
       - The bare name `s` (e.g. `source(s, pos, …)`) accounts for most of the gap between D2 and D2s. The direction is the same
         under every definition.
       - An earlier inline count gave 298/541 for 35-S43. The script excludes three malformed lines from D1 (`closed(s)ulative)`,
         `author(s x, x)`, `closed(s closed)`) and gives 295/538.
     - The example above is a run 35 item and fits that run's dominant pattern.
2. **The Facts block is not the bottleneck of the verdict.** world_exact and facts_exact separate in both directions:
   - B5: the verdict is right with wrong facts in 27, 28 and 28 worlds. For example, `line(s2, pos, w)` with a missing origin
     still leads to the right count.
   - B6: the same, in 18, 22 and 26 worlds.
   - R: the facts are exactly the reduced gold but the verdict is wrong in 15, 14 and 14 worlds.
   - **Hypothesis:** the trace reads parts of the prompt again rather than only its own Facts block. The atom rule therefore
     under-counts verdict accuracy in B5/B6 and over-counts it in R.
   - This does not change Part A, which decides on world_exact.
3. **R: a removed author returns.** Of the R items with exact facts and a wrong verdict, the removed fact was:

   | | author | foreign | source | line |
   |---|---|---|---|---|
   | run 34 | 11 | 3 | 1 | 0 |
   | run 35 | 11 | 2 | 1 | 0 |
   | 35-S43 | 10 | 3 | 0 | 1 |

   - Removed author facts in total: 11 per run. In runs 34 and 35 none of them gives a right verdict.
   - Example kit37:R:7, run 35: `author(s3, z)` is removed and is absent from the Facts block. Yet the trace writes
     "s3: author z → z must not confirm s3" and the duty "z must not confirm s3".
   - **Hypothesis:** in the training worlds every statement has an author, and the trace fills one in. A world with no author
     would test this.
   - By contrast, removals of `source`, `line`, `verified`, `unreviewed` and `closed` give the right reduced verdict in 25 of 26
     (run 34; the one miss is a `source` removal).
   - 6, 5 and 6 of the wrong R items give exactly the C verdict: the removal has no effect at all.

## Limits

- One author family wrote the generator, the measures and this reading. The blind checks (18/20, fixed, then 20/20) and a
  recount by the coordinator are the independent parts. The recount has not been done yet.
- Runs 34 and 35 differ in kit and seed. 35-S43 separates seed from kit for run 35 only.
- New words in B3–B6 cannot be fully separated from the structure. The wording of the other sentences is held fixed.
- Inherited from kollektiv 1.2.0 and present in every subset: the `verified` sentence says "supports" even for a source that
  speaks against.
- 40 worlds per subset. The effects here lie far above the minimum detectable effect; smaller effects in other conditions would
  not be seen.
- Part B is post hoc. Its classifications (statement or instance swapped) and the two hypotheses need a pre-registered test
  before they count.
