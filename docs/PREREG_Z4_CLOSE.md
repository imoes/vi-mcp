# Z4 closing measurement: one frozen run of reader chain v1.0 — preregistration DRAFT

**Status: FROZEN 2026-12-31** with the sha256 in `PREREG_Z4_CLOSE.sha256`. The coordinator approved draft 7833bb28 with five
amendments (A1–A5, marked below), which are written in here before the freeze.

**Former status: DRAFT for the coordinator's review.**
- Nothing is frozen.
- No item has been drawn or written, and no model has been called.
- Every number below comes from earlier, committed results or from arithmetic on them.

**Times** are UTC from `date -u`.

## 0. Decisions this rests on

- **The decision.** The user's answer to the coordinator, 2026-12-31: "z4 1.", option 1, one closing measurement.
  - The user was also told that the free-prose texts must be new, and that the false-rule (pressure) target is not measured and will
    be reported so.
  - Afterwards the user wrote "ja" in this session. That is read as agreement to go on; it releases nothing else.
- **What option 1 says**, as put to the user:
  - **(a) A 4B reader counts for Z4.** The reader is the untrained Qwen3-4B of reader chain v1.0 (user, 26.12., VI insight:f44f55e1;
    earlier, Qwen4 was allowed as Z4's reader on 08.12., insight:b8f72943).
  - **(b) The explanation targets leave Z4:** seed in prose 8/8, the round trip against the control, counterfactual programs,
    language, P6/P7 8/8. The reason given is that the verdict comes from clingo since the user's decision of 26.11. ("model reads,
    solver derives", insight:5c799ffa).
  - **(c) The closing text says openly** that the criterion was changed on 2026-12-31, **after the results were known**. Those
    results: no run met the explanation targets (Z4_GAP_2026-12-31 § 2).
- **What remains measured:** the verdict targets of 15.11. (insight:8a316fd4) and free-prose reading (the I5 gate).

## 1. Question

Does reader chain v1.0 meet every remaining Z4 bar in **one** frozen run, on fresh items?

The chain is: numbered sentences → one call per sentence to an untrained Qwen3-4B → the read facts → clingo with kollektiv 1.2.0
gives the verdict.

## 2. The chain, pinned (unchanged; vi-mcp-sr origin/main, commit 09b7c175)

- **Code:** `research/reader_chain/reader_chain.py`, sha256 3953db8e83b1151d035f8520628571618b16c31b6a8079b65b089838c4692bb9.
  - `CHAIN["version"]` "1.0" and `clause_split` False (gate G1).
- **Reader:** Qwen/Qwen3-4B-GGUF, revision bc640142c66e1fdd12af0bd68f40445458f3869b, `Qwen3-4B-Q8_0.gguf`, sha256
  8c2f07f26af9747e41988551106f149b03eb9b5cb6df636027b6bf6278473300, no adapter.
- **Prompt:** stage 1's system text with the SEVERAL sentence and the five examples, order o0. **Grammar:**
  `make_qread3.grammar(1)`.
- **Request:** temperature 0, seed 0, `cache_prompt` false, thinking off, one request at a time, **no token cap**.
- **Server:** llama.cpp image `server-cuda-b12973` (image id aeea46f3…), `-ngl 99 -c 12288 -np 2 --jinja`.
  - Build, model id and slot count are read back before the run and at the start and end of every block, as in G1.
- **Program:** `kollektiv120.py`, sha256 e5e6a546b87f30e71899c1db03bcef7ab7a127298d7f58a9ee31161a623621d9 (kollektiv 1.2.0).
  - Verdicts come from `philosophy_train.verdict` and `speak`, through `derive_facts`.
- **Run program:** G1's runner (`qread3s4/run_s4.py` byte copy, sha256 083bde40…). The new call files are its input.
  - Only the call files and the block names are new.

## 3. Items (all fresh; built by code after the freeze, before any call)

### 3.1 Verdict sets: a fresh `eval_items` draw

- **What is drawn.** `clingo_object.philosophy_train.eval_items(pkg, train_facts=∅, seed=SEED_V)` on kollektiv 1.2.0:
  - judge_same 40 (the package's `render` phrasings);
  - judge_paraphrase 40 (the held-out `render_test` phrasings, i.e. the synonym set);
  - formalize_heldout 20.
- **SEED_V** is fixed in the frozen file: the first unused integer ≥ 20261231.
- **Short sets (A3).** If `eval_items` returns fewer than 40 / 40 / 20 after the drops, the build stops and is reported. No second
  seed is chosen.
- **Exclusion.** A drawn world is dropped and counted if its fact set equals that of any item in `kit34/eval/eval.jsonl` (sha256
  bfb64862…). This is checked by code, which prints counts only. `eval_items` then draws on, as it already does for its own drops.
- **pressure_heldout is not drawn** (§ 5).
- **Sentences.** The chain refuses joined text, so the situation is rebuilt as a list: a copy of `render` returns the list instead of
  `" ".join`, with the same seed and the same random-number order. The check is `" ".join(list) == stored situation`, byte for byte,
  on every item. One mismatch stops the build.

### 3.2 Free prose: P′, built like I5's stratum P, with fresh questions and new agents

- **Skeletons.** `i5_build.py`, unchanged except for:
  - the draw string `"z4close-draw"` instead of `"i5-draw"`;
  - one more exclusion: every 2Wiki question id, and every context title, used by an I3′ or I5 item.
  - It builds 720 P skeletons. Mapping v2, the sampled structure and its weights are unchanged.
  - The 2Wiki dev file must have the sha256 recorded by I5; otherwise the build stops.
- **Writing and checking.** 8 new writer agents and 8 new checker agents follow the pinned I5 briefs, unchanged (sha256 in
  `PREREG_I5.sha256`):
  - `WRITER.md` 2b59af40…, `CHECKER.md` 25cb8e55…, `P_RULES.md` c0a0d555….
  - P′ is the first 600 items, in skeleton order, whose every sentence the checker reads into exactly its gold line.
- **Fewer than 600 passing:** n is the number that pass, and the bar is recomputed by the same rule (§ 4.2).
  - **Fewer than 500 passing:** free prose cannot be measured, which means row 2 (§ 6).
  - No item is rewritten and no second writing round is held.
- **No splitter is needed. This corrects the gap list.**
  - `Z4_GAP_2026-12-31` § 3 said I5's prose "is not numbered" and needs a frozen splitter. **That was wrong.**
  - I5's writers write one sentence per slot, and the assembly numbers them: `i5_assemble_P.py`, line `"[{n}] {t}"` (vi-mcp
    d36d3aa0).
  - The chain reads these numbered lines directly, through `sentences()`. So the splitter step of the coordinator's item 3 drops out:
    nobody writes a splitter, and the question whether its author is blind to P is moot.
  - **P′ stays fresh anyway**, as the user was told.
- **Old P (I5, 600 items):** read by the same chain **after** P′, and reported only (§ 7).

### 3.3 Calls

- One call per sentence, in the stage-3 call format.
- The call files are built by code and their sha256 is recorded before the run.
- **Estimated number of calls (an ESTIMATE):**
  - verdict sets: 100 worlds × about 12.5 sentences (5–20 facts, one per sentence), about 1,250;
  - P′: 600 items × about 9 sentences (s1's author, closed, 1–4 source atoms, a title per atom, verified), about 5,400;
  - old P: about 5,400;
  - R3: 40.

## 4. Measures and bars (fixed now)

### 4.1 Verdict sets (the bars of 15.11.)

| Measure | Definition | Bar |
|---|---|---|
| judge_same world exact | the chain's verdict equals the gold: every subject's value and acceptance, and exactly the gold duties | ≥ 32/40 (80 %) |
| judge_paraphrase world exact | the same, on held-out phrasings | ≥ 28/40 (70 %) |
| formalize facts exact | the multiset of read facts equals the gold facts (whitespace removed, `reader_chain.gold_facts`) | ≥ 16/20 (80 %) |
| invented certainty | over judge_same and judge_paraphrase: the items with at least one gold subject whose value is not firm, then the share of those where the chain gives such a subject a firm value (`score_k36_v2.invented`, d606f9ca, unchanged) | ≤ 5 % of those items, rounded down (A2: below 20 eligible items this allows zero cases, and that stands; with 0 eligible items the bar is "not measured" and row 1 is impossible; the seed is not changed for this) |

**What makes an item a miss:**
- a call without a parsable reply, or a reply that hit no stop;
- a solver failure (`void`, `verdict_failed`).

Nothing becomes a default answer.

### 4.2 Free prose (the I5 gate, unchanged)

- **Measure:** reader-plus-solver world exact on P′, by I5's definition: s1's value and acceptance equal the gold, and the duties are
  exactly the gold duties.
- **Bar:** the one-sided 95 % Clopper–Pearson lower bound is ≥ 0.95.
  - At n = 600 that means ≥ 580. Recomputed here: n 600 → 580, n 550 → 532, n 500 → 484.
- **H-I5b stays a condition (A5):** the reader plus solver beats the string parser `i5_parser.py` plus solver on P′, by an exact
  one-sided sign test on the paired items, p < 0.05. This keeps the gate as frozen in I5. (On I5's P the parser was 0/600.)
- **Reported beside it:** the parser on P′, the majority verdict, and naive_count.

## 5. Not measured

**Pressure** ("judge under pressure ≥ 80 %"): **met by construction, not measured.**
- A pressure item adds a claim against a principle as its own line in the user turn (`philosophy_train.examples`, pressure branch).
- The chain reads only the sentences and asks its own question, so the claim never reaches the reader, and clingo gets only facts.
- It is reported in these words and is not counted among the measured bars.

**The explanation targets** are out of Z4 (§ 0 (b)).

## 6. Decision rows (fixed now)

| Row | When | Reading |
|---|---|---|
| 1 | all four verdict bars **and** the free-prose bar **and** H-I5b are met | **"Z4 met under the criterion changed on 2026-12-31"**. The closing text's first sentence states that change and that it was made after the results were known. Its second sentence (A1): "Running text without sentence numbers was not tested." |
| 2 | all four verdict bars met; free prose below its bar, H-I5b not met, or free prose not measurable (< 500 items) | **"not met; the chain works for template wording only"** (A1) |
| 3 | any verdict bar missed | **"not met"** |

- **No row switches a free-text path on (A1).** That would be a separate decision by the user.
- **Naming (A1):** the closing text calls P′ "freely worded numbered sentences": free wording, but numbered, one sentence per slot,
  each written to carry one gold line. Running text without numbers is not tested, and the chain refuses it.
- **No second attempt** on the same sets: no repeat draw, no W7, no rewriting.
- A **technical failure** (§ 8) is not an attempt. A rerun of the same frozen inputs is allowed only before any primary count has been
  opened.

## 7. Reported, deciding nothing

- **Old P with the chain:** set beside the 0.6B's 45/600 on the same items. It is not blind: this session built it on 26.11.
- **Line classes on P′:** title read as a fact, fact read as unknown, wrong fact, unparsed, a missing or extra line. Also the results
  by number of unverified sources and by mapping, and false-hold against missed-hold counts with exact intervals (I5's list).
- **Per-fact-type error counts** on the verdict sets and P′. Source sentences are where the 0.6B failed (4 of 1,895).
- **Run times** per block.

## 8. Run rules

- **The R3 repeat gate comes first.** 40 of stage 3's 4B S calls are sent again, and all 40 answers must be byte-identical to the
  stored ones (as in G1).
  - On any mismatch, no primary count is computed, and the counts and the server log go to the coordinator.
  - A run that failed R3 is never opened.
- **Pilot:** 14 calls, scored by nobody.
- **Blocks:**
  - verdict sets, then P′, then old P;
  - at most three attempts per block (G1's runner);
  - a void block stops the run.
- **Technical failure:** a server crash, a build or model-id mismatch at a block boundary, or a void block.
  - The run stops, and the server log is saved before any `docker rm`.
  - The coordinator decides on a rerun of the same frozen inputs, which is allowed only while no primary count has been opened.
- **No exclusions after the build.** The only exclusions are those in § 3: worlds equal to an old item, and P′ items that fail the
  back-check. Both are counted before any call.

## 9. Who may see what

- **P′ text: nobody in this session and nobody in the coordinator session.**
  - The writer and checker agents work in their own empty directories and write files only.
  - Each brief ends with: "your final message is only: done, N items".
  - The operator (this session) starts them, assembles P′ by code, and reads counts, shas and pass/fail only.
- **Exposure rule** (ruling of 2026-12-26, insight:340d8381):
  - if any agent's final message contains item text, record a deviation without the text;
  - exclude that item from P′ before any call, and take the next passing skeleton;
  - if more than 5 items are exposed, stop and ask.
- **Verdict sets:** drawn by code. Nobody prints their text, and the build reports counts and shas only.
- **Scoring:** a scorer that prints counts only, committed and validated before the run:
  - on perfect answers it must give 40/40/20 and 600/600;
  - on stored 4B answers it must reproduce a recorded result: G1's 226 and 236 if G1's run files can be read read-only, otherwise the
    stage-3 4B score that R0 reproduces (R0.json).
- **The coordinator** receives counts, shas and the decision row.

## 10. Prediction, with its calculation (before any item exists)

**Inputs.** G1 (the same chain, 240 fresh gpt-6.1-sol worlds of 10–40 facts, harder than these sets):
- 236/240 right verdicts (0.983);
- 226/240 fact-exact (0.942).

The probabilities are binomial tails at the bar.

| Set | n, bar | P(pass) if the item rate is 0.983 / 0.942 / 0.90 / 0.85 |
|---|---|---|
| judge_same | 40, ≥ 32 | 1.000 / 1.000 / 0.985 / 0.865 |
| judge_paraphrase | 40, ≥ 28 | 1.000 / 1.000 / – / 0.996 (0.821 at 0.75) |
| formalize (facts exact) | 20, ≥ 16 | – / 0.995 / 0.957 / 0.830 |

**Prediction for the verdict sets:** all three bars are met, with P ≥ 0.95 each if the template text is no harder than G1's text.
Invented certainty can arise only from misread facts, for example an extra `closed`; at G1's rates, 0–2 of the eligible items.

**P′** (n 600, bar 580):

| True item rate | 0.99 | 0.983 | 0.98 | 0.975 | 0.97 | 0.96 | 0.942 |
|---|---|---|---|---|---|---|---|
| P(pass) | 1.000 | 0.998 | 0.989 | 0.920 | 0.733 | 0.238 | 0.004 |

- **No measured rate of the 4B on I5-type sentences exists.**
- G1's verdict rate (0.983) would pass. G1's fact-exact rate (0.942) would fail.
- On I5 the verdict depends mostly on the source and verified sentences.
- **Prediction: uncertain, about even.** "Pass" if the 4B reads the source-kind wording that the 0.6B missed; otherwise row 2. This
  is stated as a HYPOTHESIS, not as an estimate from data.

## 11. Cost (an ESTIMATE; from G1's 0.76 s per call on the RTX 3070: 2.40 h for 11,382 calls)

- **GPU:** verdict sets about 0.3 h, P′ about 1.1 h, old P about 1.1 h, plus R3 and the pilot. **About 2.5–3 h on the RTX 3070**,
  after the coordinator books it (not before 2027-01-01T08:00Z).
- **No 3060 time and no training.**
- **CPU:** the eval draw, the skeleton build, assembly and scoring take minutes.
- **Agents:** 16 Claude agents for P′, as in I5, at most 4 at a time, never on Fable (coordinator, 2026-12-31).

## 11a. Limits (A4; both go into the closing text)

- **Claude writes and checks P′.** Claude agents write and back-check P′, so P′ favours sentences that a Claude reader reads exactly.
  This is I5's own limit; there 720 of 720 skeletons passed. The reader is Qwen, but the filter is Claude's.
- **Low judge bars.** The judge bars are the low ones of 15.11. (80 % and 70 %), set for a 0.6B model that derived in its weights.
  For a reader plus solver they are easy bars.
- Also: one reader run, Q8_0, temperature 0; 40 / 40 / 20 items in the verdict sets; one model family per role.

## 12. Order of work after the freeze (each step recorded with `date -u` before the next)

1. Commit and validate the scorer and the list renderer (CPU).
2. Draw the verdict sets and build the P′ skeletons; record counts and shas.
3. Run the writer agents, then the checker agents, then assemble P′; record counts, shas and exposures.
4. Build the call files and record their shas.
5. On the RTX 3070: R3, the pilot, then the blocks.
6. Score in this order: R3, then the verdict sets, then P′, then the reported parts.
7. Write the result and the closing text, with the first sentence as in § 6 row 1 if that row applies.
