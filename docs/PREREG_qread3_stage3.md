# qread3, stage 3: do small untrained readers reach the bar when they read one sentence or a short window at a time? — pre-registration (FROZEN)

**Frozen 2026-12-12 (time in the freeze commit, from `date -u`), before any text of this stage was written and before any reader call.**
Pins: `PREREG_qread3_stage3.sha256`. The coordinator checked the draft (4729ea01, sha256 f646727c…) at 12:14:45Z and accepted the design, with two
points for this version (§ Measures: the W cells' n; § Cost: slots). The coordinator checks this frozen version before any text is written.

What ran before the freeze, and nothing else:
- the world generator, once, into a scratch directory (§ Material, dry run);
- the tests, on synthetic texts, synthetic answers and a mock server (§ Programs).

No writer saw a world of this stage, and no reader was asked.

**The user's decision:** "3a" on the decision sheet of 12.12, between 08:27Z and 11:58Z (not measured), relayed by the coordinator. 3a reads:
"[the reading session] preregisters per-sentence or window reads with voting, so small models keep up."

## Question

Stage 2 (RESULTS_qread3s2, vi-mcp-sr e066f8a2, frozen prereg dcbceff7) gave untrained Qwen3-1.7B and Qwen3-4B (Q8_0) the whole text in one call.

| Reader | T L10 + L20 | W L10 + L20 | T L40 | W L40 |
|---|---|---|---|---|
| Qwen3-1.7B | 109/160 (partly) | 60/159 | 0/80 | 0/80 |
| Qwen3-4B | 144/160 (reads) | 133/159 (below 136) | 32/80 | 32/80 |

In the same run, 3,054 of 3,154 one-fact sentences in 4B's T L40 answers were exact (96.8 %).

**Question:** does reading in shorter units bring the small readers to stage 2's bar, and if so, is the gain from the shorter input, from voting
over several readings, or from both?

## What was looked at before this design (spent data, stated so that it is not mistaken for evidence)

All of the following comes from stage 2's outputs. They are already scored, and the author has read them. They motivate the design and decide
nothing.

**1. The compounding estimate (RESULTS_qread3s2).** Suppose sentence errors were independent, at 4B's T L40 rate. Then 0.968^39.4 × 80 ≈ 22.5
exact items are expected. 32 were observed, so the errors cluster somewhat in some items.

To reach ⌈0.85 × 80⌉ = 68 at L40 with independent errors, a T item of about 39 one-fact sentences needs a per-sentence rate of
0.85^(1/39) ≈ 0.9958.

**2. Per-sentence exactness by the sentence's position in the item** (quarters of the item, `posfx.py` (committed with the stage 3 programs as `qread3s3/posfx_s2.py`) on `d4_*/{T,W}.1.jsonl`,
2026-12-12 ~12:02Z, post hoc, not pinned):

| Reader, block | L10, first quarter | L20, first quarter | L40, first quarter | L40, quarters 1 / 2 / 3 / 4 |
|---|---|---|---|---|
| 1.7B T | 229/234 (97.9 %) | 411/427 (96.3 %) | 615/816 (75.4 %) | 75.4 / 85.2 / 88.5 / 91.8 % |
| 1.7B W | 135/159 (84.9 %) | 212/241 (88.0 %) | 268/391 (68.5 %) | 68.5 / 58.6 / 61.2 / 59.5 % |
| 4B T | 232/234 (99.1 %) | 427/427 (100 %) | 802/816 (98.3 %) | 98.3 / 94.5 / 96.4 / 98.2 % |
| 4B W | 158/159 (99.4 %) | 239/241 (99.2 %) | 379/391 (96.9 %) | 96.9 / 92.9 / 84.6 / 87.6 % |

- **The same early sentences are read worse when the whole text is longer.** 1.7B reads the first quarter of T at 97.9 % in L10 but at 75.4 % in L40.
  The errors do not simply pile up at the end.
- **This fits an input-length effect, not only a position effect.** It is the reason for one call per sentence (arm S).
- **A wrong line rarely holds another sentence's facts:** in 4B T L40, 14 of 100 wrong lines do. So line shifts are a minor share.
- **Hypothesis, not a result:** the table cannot separate the input length from the number of lines the reader must write. Arm S removes both, and
  arm V keeps three lines.

## What was read before this design

A subagent read the papers on 2026-12-12 from the arXiv PDFs (`pdftotext`); titles and authors come from the abstract pages. Every id resolved to
the expected paper. Details and numbers are in § Literature at the end. In short:

- **Input length alone lowers accuracy** (Levy et al. 2402.14848: 0.92 → 0.68 from 250 to 3,000 tokens, even when the padding repeats relevant
  text; smallest model Mixtral 8x7B). This supports S and V over A.
- **No paper compares sentence-level with whole-document extraction for the same LLM of 8B or less, scored against gold.** That gap is a finding.
  Two papers argue against chunks that are too small:
  - Colakoglu et al. 2502.18179: exact-match F1 0.591 for small chunks against 0.650 for medium ones;
  - Sbodio et al. 2609.17291: no numbers.
  Their reason is lost context. Here a sentence needs no context by construction (§ Arms), so that reason does not apply. It does bound what S says
  about other text.
- **Voting helps only where the right reading is already the most common one:**
  - Chen et al. 2403.02419: more calls hurt on "hard" queries.
  - Brown et al. 2407.21787: Llama-3-8B MATH coverage 98.4 %, majority vote 41.4 %.
  So coverage, agreement and flips are reported next to every vote.
- **A vote over prompt variants at temperature 0 gains little, and it can lose:**
  - Arora et al. 2210.02441, GPT-J-6B, three prompts with different examples: CB 23.8 → 17.9 and WSC 46.2 → 38.5. The errors of the prompt variants
    overlap with Jaccard 42.2, where independent errors would give 0.25.
  - Wang et al. 2203.11171, Table 7, LaMDA-137B GSM8K: 40 example orders give 17.1 → 19.2, against 27.7 for sampling.
  So C may well show no gain. That is why C is a control and not a candidate.
- **Example order is a real source of diversity, strongest in small models** (Lu et al. 2104.08786: SST-2 standard deviation 10.8 points at 1.5B,
  0.6 at 175B).
- **Voting per element** (per mention, per step) is the established form for set-valued outputs:
  - Xie et al. 2310.10035, decomposed prompt: voting per question beat voting on whole runs on 3 of 4 datasets, but voting hurt on 2 of 4 against
    no vote;
  - Li et al. 2402.05120: voting at each step.
  So the vote here is per sentence, not per item.
- **None of these papers tests a model of 1.7B or 4B voting on structured output.**

## Material

**New worlds (a new seeded draw), not stage 2's texts.** Stage 2's 240 worlds are spent for this question, for three reasons:
1. The hypothesis and the arm choice came from the small readers' outputs on exactly those texts (§ spent data above). A test on them would test the
   design on the data that suggested it.
2. Arm A on those texts is already known (stage 2's D4), so it would not be run blind. A rerun would only check determinism.
3. A new draw is cheap. T is written by code. W took 18 minutes for 240 worlds in stage 2 (`write_w.log`, 18:47:39Z–19:05:32Z).

Stage 2's texts may serve for smoke tests of the new programs (no scoring, nothing reported as a result).

- **Worlds:** `s2_common.draw` with a new seed (**51212**), the same three rungs (L10 8–12 facts, L20 18–22, L40 36–44) and 80 worlds per rung.
  - Excluded: any world whose facts equal an item of V, T, M, N, P or one of stage 2's 240 worlds. N is read only for this exclusion.
  - The gold path is `philosophy_train.verdict`, as in stage 2.
  - The ids are `s3:<rung>:<n>`, renamed before anything is rendered. T's sentence order and W's fact order are seeded by the world id
    (`s2_common`), so they are new too.
  - **Dry run before the freeze** (`make_worlds_s3.py` into a scratch directory, 2026-12-12):
    - 240 worlds; 0 excluded, 0 repeated, 0 failed verdicts; 240 stage 2 worlds in the exclusion set;
    - facts per world L10 8–12, L20 18–22, L40 36–44; statements L10 2–3, L20 3–4, L40 5–7;
    - T sentences L10 834, L20 1,592, L40 3,149;
    - sha256: worlds c98b1ce685ce72e3…, texts_T 857c83aade5b7616…, prompts 7ebe6828600b5db5….
    No model saw them. **The frozen run must reproduce these three sha256**, and the tests check the seeded redraw.
- **Writers:**
  - **T:** code, one fact per sentence, the package's first `render` phrasing. Unchanged from stage 2.
  - **W:** OpenAI `gpt-6.1-sol` through the Codex CLI 0.169.0 (`codex --version` read 2026-12-12 12:03:56Z). It uses stage 2's exact command,
    prompt, code check and at most three attempts.
  - **No K.** The writer-family question is not asked here.
  - **The user's Codex decision of 10.12 carries over** (coordinator, 12.12, 12:14:45Z). Its scope was synthetic qread3 test worlds sent to the Codex
    CLI; stage 3 is the same data class, with the same isolated command and the same model. The user chose 3a knowing this follow-up. The
    isolation flags stay, and the run record takes the CLI version, the model and the command.
- **Audit:** W's texts are checked by a Claude subagent with stage 2's `AUDIT_PROMPT` (each subagent in its own empty directory). Exclusions and the
  20 % measurability rule are as in stage 2.
- **Data to the 3060** go only through vi-ft-kits (TASK/STATUS), as in stage 2. That covers synthetic worlds and model-written texts of them, nothing
  else.

## Readers and server

- Qwen3-1.7B and Qwen3-4B, the Q8_0 GGUFs pinned in stage 2:
  - revision 90862c4b…, sha256 061b54da…;
  - revision bc640142…, sha256 8c2f07f2….
- Each reader runs in its own container from stage 2's image (`server-cuda-b12973`, image id aeea46f3…), with all layers on the GPU, `--jinja` and
  stage 2's flags (1.7B: `-c 24576 -np 4`; 4B: `-c 12288 -np 2`).
- Build, model id and slot count are read from the server before the run, then pinned in the run command and checked at the start and end of every
  block.
- **The request is stage 2's, unchanged:** temperature 0, seed 0, thinking off, `cache_prompt` false, the GBNF grammar for the call's number of lines,
  one request at a time, and no token cap.
- **The prompt head is stage 2's:** the system text with the SEVERAL sentence, and the same five Claude-written examples. Only arm C changes the
  order of the examples.
- **No Qwen4 arm.** The question is about the small readers, and the W texts are checked by code and by the audit. A Qwen4 reference read of the new
  texts (480 calls, a night or weekend window with the coordinator's slot) would only add a second check of whether the texts can be read. It is not
  proposed. If the coordinator wants it, it decides nothing.

## Arms

Every arm reads the same 480 texts per reader (T and W, all rungs; a W world the audit failed is read and reported apart). The sentence boundaries
are the text's own numbering, so no splitter is involved.

| Arm | Unit per call | Calls per item of n sentences | Readings per sentence | Vote |
|---|---|---|---|---|
| **A** single (stage 2's baseline) | the whole text, `[1]`–`[n]` | 1 | 1 | none |
| **S** sentence | one sentence, as `[1]` | n | 1 | none |
| **V** window + vote | three sentences: i, i+1, i+2 (mod n, cyclic), renumbered `[1]`–`[3]` | n | 3 (once at each position 1, 2, 3) | per sentence |
| **C** control: order + vote | one sentence, as `[1]`, with the five examples in order o0, o1 or o2 | 3n (o0 is S's call, reused) | 3 | per sentence |

- **Cyclic windows give every sentence exactly three readings,** one at each position, so no sentence is read fewer times at the edges. The facts of
  each sentence carry their own identifiers verbatim (stage 2's code check), so a sentence needs no context from its neighbours.
- **The orders o1 and o2** are two seeded permutations of the five example pairs (seed 51213), distinct from o0 and from each other. o0 is stage 2's
  order.
- **The vote:**
  - A reading is a line's atom multiset, normalised as in `score_s2.per_line`.
  - The vote takes the reading that at least two of the three share.
  - If all three differ, it takes V's position-2 reading (context on both sides), or C's o0 reading, which is S's.
- **The vote chooses one whole reading.** It never forms a union or an intersection of facts, so a voted line cannot contain a fact that no single call
  wrote.
- **Assembly:** code joins the chosen lines into one answer, "Facts:", the lines `[1]`–`[n]` in the text's order, then a "Statements:" line.
  - The Statements line is the sorted statements of the chosen facts. The scorer does not read it: exactness is the atom multiset, and the verdict
    is the solver on the facts.
  - The assembled answer is scored by stage 2's `item()` path, unchanged.
- **Repeat check:** 40 seeded A calls are sent again at the end of each reader's run. At temperature 0, with one request at a time, they should be
  byte-identical. A difference is reported and decides nothing.

### What the arms separate

| Comparison | What differs | What it measures |
|---|---|---|
| S vs A | input length and lines to write, 1 instead of n | the input-length hypothesis (§ spent data) |
| C vs S | three readings and a vote vs one; the unit is the same | **the vote's own effect** (the control against "the vote only masks errors") |
| V vs C | where the three readings come from: window position and neighbours vs example order | whether a short context adds anything beyond voting |
| V vs A, C vs A | the whole package | whether it reaches the bar |

## Measures and bars

**Exact item** and **right verdict** as in stages 1 and 2 (stage 2's `item()`).

### Bars per reader and arm (stage 2's ⌈0.85 n⌉, reused where it fits)

| Cell | n | Bar "reads" | "Fails" | Source of the bar |
|---|---|---|---|---|
| T L10 + L20 | 160 | ≥ 136 | < 80 | stage 2 D4, unchanged |
| W L10 + L20 (deciding worlds) | n_deciding ≤ 160 | ≥ ⌈0.85 n_deciding⌉ | < 0.50 n_deciding | stage 2 D1 |
| T L40 | 80 | ≥ 68 | < 40 | stage 2 D2 |
| W L40 (deciding worlds) | n_deciding ≤ 80 | ≥ ⌈0.85 n_deciding⌉ | < 0.50 n_deciding | stage 2 D2 |

Between "reads" and "fails" a cell is "partly".

**The W cells' n (the coordinator's point 1):**
- n_deciding is the number of the cell's W worlds that passed the code check and the audit. The bar is ⌈0.85 n_deciding⌉, never a fixed number.
- **"Not measurable"** if more than 20 % of the 80 worlds of one of the cell's rungs are excluded (stage 2's rule). This is checked first.
- **"Undetermined"** if n_deciding < 40. The bar is not lowered.
- Excluded worlds are still read and reported apart.

**A reader "reads with arm X"** if all four cells of X read. If every cell that does not read is undetermined or not measurable, the arm's E2 is
"undetermined". Otherwise it is "does not read".

### Decision E1, per reader: does an arm help?

- The test: S, V and C each against A, exact McNemar on the same items (all deciding items, T and W, all rungs, about 479). Holm at 0.05 over the
  three comparisons within a reader.
- **"X helps"** if the adjusted p < 0.05 and X has more exact items than A. **"X hurts"** in the other direction. Otherwise "no difference shown".

### Decision E2, per reader: does a small reader reach the bar?

| Result | Meaning | Next step |
|---|---|---|
| **4B reads with some arm** (all four cells) | the stage 2 gap for 4B was the reading unit, not the model | F22's distance sentence is rewritten; what follows (e.g. a trained 0.6B reader per sentence) is the user's decision |
| Some arm helps, but no arm reads | shorter units help, but not enough | report the per-sentence rate each arm reached against the needed ≈ 0.996; no new run without a new prereg |
| No arm helps | the input-length hypothesis is refuted for these readers | reported as a limit; the length collapse is not about the unit |

The same classes are given for 1.7B. E2 for 4B is the main result, because 4B already passed T L10 + L20 in stage 2.

### E3, the vote and the window (reported, deciding nothing)

- **C vs S:** "the vote helps" if McNemar p < 0.05 with C above S.
- **V vs C:** "the window adds beyond the vote" if p < 0.05 with V above C.
- Below 10 discordant pairs: "undetermined", and no claim is made.

### Against the vote only masking errors (reported for V and C, per reader, rung and block)

1. **Each reading alone.** Three single-reading answers are assembled from one reading per sentence: o0 (= S), o1 and o2 for C; positions 1, 2 and 3
   for V. Each is scored like an arm. The vote is compared with its own members, not only with A.
2. **Coverage.** The sentences where at least one of the three readings is right. This is the vote's ceiling; a voted rate above it would be a bug,
   and the scorer refuses it.
3. **Unanimous wrong.** All three readings are the same wrong line, so the error is systematic and no vote can fix it (Brown et al. 2407.21787).
4. **Agreement.** The share of sentences whose three readings are all equal, and the share where exactly two agree.
5. **Flips against S, per sentence.** Wrong in S and right after the vote; right in S and wrong after the vote (Chen et al. 2403.02419: voting can
   lock in a wrong majority). Both counts are reported. A vote that flips more right sentences to wrong than the reverse, pooled over all deciding
   sentences of a reader, is called harmful, whatever its item count.
6. **Vote wrong while a member is right.** Counted.
7. **Rescued by the fallback.** All three readings differ and the fallback reading (V position 2, C o0) is right. Counted apart, because there the
   vote is right with two members wrong.
8. **A voted sentence right while no member is right** cannot happen by the rule. The scorer refuses it as a bug (exit 7), as it does more
   voted-right sentences than covered ones.
9. **Facts left out and facts too many**, as in stage 2.
10. **Per-sentence exactness by position quarter in A**, as in the spent table, now on fresh texts (Liu et al. 2307.03172 for position effects).
   Reported, deciding nothing.

## Predictions (author's, before any data; estimates)

- **4B:**
  - S helps: 75 %.
  - 4B reads with S: 30 %; with V: 35 %; with C: 35 %.
  - Basis: at L10, 4B reads 827 of 833 T sentences (99.3 %) and 471 of 479 W sentences (98.3 %) in one call (spent data). Per-sentence calls
    would need about 99.6 % to pass L40.
- **1.7B:**
  - some arm helps: 70 %.
  - 1.7B reads with some arm: 10 %.
  - Basis: even at L10, 1.7B reads only 819 of 833 T sentences (98.3 %) and 422 of 479 W sentences (88.1 %) in one call (spent data).
- **The vote:**
  - C vs S for 4B: "the vote helps" 20 %, "the vote hurts" (more right-to-wrong than wrong-to-right flips) 15 %.
  - Basis: the errors of prompt variants are strongly correlated (Arora et al.: Jaccard 42.2 against 0.25), and a three-prompt vote lost on 4 of 9
    tasks for GPT-J-6B.
  - V vs C "undetermined": 60 %.

**Falsifiers:**
- If S does not help 4B at T L40, the input-length reading of the spent table is wrong for this reader.
- If C helps but V does not beat C, a window's context adds nothing beyond the vote.

## Cost

**Calls per reader.** T has 5,575 sentences in the dry draw. W is estimated from stage 2's 2,767; the new W texts will differ a little. The real
counts come from `make_calls_s3.py` and go into the run record.

| Arm | Calls | Prompt per call (tokens, estimate) | Output per call (tokens, estimate) |
|---|---|---|---|
| A | 480 (+ 40 repeats) | about 2,250 (stage 2 mean) | 130–500 |
| S | ≈ 8,350 | about 1,950 (the head plus one sentence) | about 15 |
| V | ≈ 8,350 | about 2,000 | about 45 |
| C | ≈ 16,700 more (o1 and o2; o0 is S) | about 1,950 | about 15 |
| **Total** | **≈ 33,900 per reader, ≈ 67,800 for both** | | |

**Wall time (estimate):**
- Measured in stage 2, whole-text calls:
  - 1.7B: 480 calls in 1,064 s (2.2 s per call);
  - 4B: 480 calls in 2,026 s (4.2 s per call).
- A linear fit of wall time on prompt and output tokens (R² 0.99 and 0.997) puts a one-sentence call at about 0.3 s for 1.7B and 0.6–1.0 s for 4B.
  These are extrapolated outside the fitted range.
- The prompt head (five examples) is processed again for every call, because `cache_prompt` stays false as in stages 1 and 2. That costs time,
  but it keeps the request identical across arms.

| Arm | 1.7B | 4B |
|---|---|---|
| A | 0.3 h | 0.6 h |
| S | 0.7 h | 1.4–2.3 h |
| V | 0.8 h | 1.6–2.6 h |
| C | 1.4 h | 2.8–4.6 h |
| **Total** | **≈ 3.2 h** | **≈ 6.4–10.1 h** |

- **The pilot measures the real per-call time first.** It has stage 1's four training situations, then 10 S calls on stage 2's spent T texts and
  10 V calls on its spent W texts. Nothing of it is scored.
- **If a reader's projection exceeds 12 h on one card,** its run is split into two slots by arm: A, S and V first, then C1, C2 and R. No arm is
  dropped.
- **Hosts (the coordinator's point 2):**
  - plan on the RTX 3070 first: 4B, then 1.7B, in slots from the coordinator, smoke tests included;
  - the RTX 3060 (through vi-ft-kits) only after its peer reports again; it is not counted on.
- **The Qwen4 server is not used.**
- **Writing W:** about 20 minutes of Codex CLI (240 calls). **The audit:** Claude subagents, about 240 texts.

## Programs (pinned at the freeze; all CPU, no model call)

All in `research/philosophy/qread3s3/` unless named otherwise.

| Program | What it does |
|---|---|
| `s3_common.py` | the seed, the blocks, the cyclic windows, the orders o1/o2, the vote, the assembly, Holm |
| `make_worlds_s3.py` | draws the 240 worlds (seed 51212) with the exclusions, renders T, writes the writer prompts |
| `qread3s2/write_w_s2.py` | writes W, reused unchanged (stage 2's command and checks) |
| `qread3s2/texts_s2.py` | the audit batches and the reading of the audit replies, reused unchanged |
| `make_calls_s3.py` | writes one call file for both readers: 31 blocks (A, S, V, C1, C2 per writer and rung, then R) and the pilot, each block in a fixed shuffled order |
| `run_s3.py` | a thin wrapper around stage 1's runner (`run_qread3`, unchanged): the request, pins, probes and void rules are stage 2's |
| `score_s3.py` | the votes and the assembly, stage 2's `item()` for every item, E1–E3, the cells, the masking counts, the position quarters, the repeat check, the cost per arm |
| `posfx_s2.py` | the post-hoc position count on stage 2's spent outputs (§ spent data); not part of the run |

- **Blocks per arm, writer and rung** keep a void attempt small: it restarts one block (at most about 3,150 calls), not a whole arm.
- **Every block of a run is needed except R:** a needed block with no attempt left ends the run (exit 4).
- **Scorer fix:** stage 2's scorer read a missing file as empty, without a warning (RESULTS_qread3s2, Limits). `score_s3.py` refuses any missing
  input (exit 5):
  - worlds, texts, audit, call file, run directory;
  - `failed_W.jsonl`, unless `texts_W.jsonl` holds every world;
  - a W world that is neither written nor failed;
  - a W text without an audit verdict.
  It also refuses a complete block that lacks one of its calls (exit 6).
- **An arm whose blocks lack a complete attempt is "not measured"** and named. C also needs S, because o0 is S's call.
- **Tests:** `test_s3.py`, 57 checks, all passed before the freeze (2026-12-12). Among them:
  - the seeded redraw of all 240 worlds; no world repeats V, T, M, N, P or a stage 2 world;
  - the windows for n = 3–44 (every sentence three times, once at each position);
  - o0 is stage 2's order, and o1 and o2 are distinct permutations;
  - the vote, including all three differing; the assembly as the scorer's atom reader sees it; Holm; the cell labels with n < 40 and "not
    measurable";
  - the call file: counts per arm, heads, user messages, grammars, line counts, unique ids, V's coverage of positions, determinism;
  - the runner against a mock server: refusals, pilot, the request (grammar, no cap, thinking off, temperature 0, no prompt cache), o1's head on
    C1, a void block and its restart;
  - the scorer on synthetic runs:
    - a perfect reader: every arm reads;
    - a noisy reader: the vote outvotes a wrong position, C rescues S's errors, and a unanimous wrong line is counted;
    - every refusal above, and a forged vote refused (exit 7).

## Run

**Order:**
1. The coordinator checks this frozen version.
2. `make_worlds_s3.py`. Its output must equal the dry run's sha256 (worlds c98b1ce6…, texts_T 857c83aa…, prompts 7ebe6828…).
3. W is written: `write_w_s2.py` on the new worlds and prompts, up to 4 calls at a time, with the CLI version, model and command recorded.
4. The audit runs: `texts_s2.py audit-batches`, Claude subagents in their own empty directories, then `texts_s2.py audit-read`. `audit.jsonl` is
   copied into the texts directory that the scorer reads.
5. `make_calls_s3.py` writes the calls.
6. The run record takes the sha256 of every text, the audit and the call file.
7. A 3070 slot from the coordinator.
8. Pilot.
9. The readers run (`run_s3.py`).
10. Scoring. The coordinator scores independently first, as in stage 2.

**Rules from stage 2, unchanged:** void attempts, at most three attempts per block, a void block stops the run, and the coordinator's go before a
restart.

## What stage 3 cannot show

- **Text without numbered sentences.** S and V use the text's own numbering. A real reader would need a sentence splitter, whose errors are not
  measured here.
- **Facts that need a neighbouring sentence.** The format puts every identifier into its own sentence. Pronouns or ellipsis across sentences would
  break S.
- **Sampling-based self-consistency.** All readings are at temperature 0. Diversity comes from example order (C) and window position (V), not from
  sampling. A sampled vote is a different arm, not tested.
- **Trained 0.6B readers.** They are not run. Whether a 0.6B reader trained per sentence would read is the question this stage prepares, not one it
  answers.
- **One run per reader, one Q8_0 quantization, one writer per family.** The reader's examples stay Claude-written.

## Literature

A subagent read these papers on 2026-12-12, from the arXiv PDF text (`curl … | pdftotext`, nothing saved), with titles and authors from the
abstract pages. It gives no number from memory. One exception is unverified: the venue of 2210.02441 (ICLR 2023, from memory). Nothing else failed
to load.

**Voting and self-consistency**

| arXiv | Paper | Read | Smallest model | What it shows that matters here | What it does not show |
|---|---|---|---|---|---|
| 2203.11171 | Wang, Wei, Schuurmans et al., Self-Consistency (ICLR 2023) | §2–3, Tables 2, 3, 7, 11 | UL2-20B | UL2-20B GSM8K 4.1 → 7.3 with 40 sampled paths. Gains of 3–6 points at 20B against 9–23 at 137B and above. No gain where the model has no competence (Letter 0.0 → 0.0). Table 7 (LaMDA-137B, GSM8K): 40 example orders at greedy decoding 17.1 → 19.2, sampling 27.7. | below 20B; structured output; three votes |
| 2311.17311 | Chen, Aksitov, Alon et al., Universal Self-Consistency (arXiv 2023) | results tables | PaLM 2-L, gpt-3.5-turbo | With exactly comparable outputs, exact voting equals selection by an LLM (GSM8K gpt-3.5: 78.5 against 77.8). The gain drops at 16 samples. | small models; extraction |
| 2210.02441 | Arora, Narayan, Chen et al., Ask Me Anything (arXiv v3) | §3, §4, Table 4 | 125M | The errors of prompts that differ only in their examples overlap with Jaccard 42.2 (0.25 if independent). GPT-J-6B, majority of three prompts against the average prompt: CB 23.8 → 17.9, WSC 46.2 → 38.5, RTE 53.5 → 53.1, COPA 80.0 → 81.0. | order-only variation; per-element votes; structured output |
| 2403.02419 | L. Chen, Davis, Hanin et al., Are More LLM Calls All You Need? (arXiv 2024) | abstract, §3–5, figures | GPT-3.5 only | Vote accuracy is not monotone. More calls help where the right answer is the most probable one and hurt where it is not. | small models; numbers beyond the figures |
| 2402.05120 | J. Li, Zhang, Yu et al., More Agents Is All You Need (TMLR 2024) | results, Table 6 | Llama2-13B-Chat | GSM8K 0.35 → 0.59 with a majority over up to 40 samples. The relative gain is largest at 13B (69 %). Voting at each step reduces error accumulation. | below 13B; temperature 0; three votes |
| 2407.21787 | Brown, Juravsky, Ehrlich et al., Large Language Monkeys (arXiv 2024) | coverage and selection results | Pythia-70M | Llama-3-8B-Instruct, MATH: coverage 82.9 % → 98.4 % (100 → 10,000 samples), majority vote 40.5 % → 41.4 %. A right reading in the minority is not recovered. | extraction; temperature 0 |
| 2310.10035 | Xie, Li, Zhang et al., Empirical Study of Zero-Shot NER with ChatGPT (EMNLP 2023) | Table 2 | gpt-3.5-turbo (Llama2-13B without voting) | Two-stage vote per mention, five samples at T 0.7. Plain prompt: +0.3 to +1.0 F1, ACE05 −0.08. Decomposed prompt: the vote per question beats the vote on whole runs on 3 of 4 datasets, but is below no vote on 2 of 4 (PPF, ACE05). | voting by small models; temperature and voting are confounded |

**Example order**

| arXiv | Paper | Read | Models | What it shows | What it does not show |
|---|---|---|---|---|---|
| 2104.08786 | Lu, Bartolo, Moore et al., Fantastically Ordered Prompts (ACL 2022) | Table 2 and text | GPT-2 0.1B to GPT-3 175B | All 24 orders of four examples swing classification from near state of the art to chance, at every size. SST-2 standard deviation: 10.8 points at 1.5B, 0.6 at 175B. A good order does not carry over between models (Spearman 0.05). | generation; voting over orders |

**Input length, position, and chunks**

| Source | Paper | Read | Models | What it shows | What it does not show |
|---|---|---|---|---|---|
| 2402.14848 | Levy, Jacoby, Goldberg, Same Task, More Tokens (ACL 2024) | results | Mixtral 8x7B and larger | Accuracy 0.92 → 0.68 from 250 to 3,000 tokens of input. The drop holds even when the padding repeats the relevant paragraphs. | small models; extraction |
| 2307.03172 | N. F. Liu, K. Lin, Hewitt et al., Lost in the Middle (TACL 2023) | results | Llama-2-7B and larger | U-shaped accuracy over position (GPT-3.5 more than 20 points). Llama-2-7B shows only a recency bias. | dense extraction |
| 2502.18179 | Colakoglu et al. (EMNLP 2025) | results | GPT-3.5, GPT-4o, LLaMA3-70B | Exact-match F1: small chunks (≤ 1,024 tokens) 0.591, medium 0.650. Too-small chunks lose context. **Against S** in general text. | sentence-sized units; small models |
| 2310.11085 | Ozyurt et al., REPLM | DocRED results | GPT-JT-6B, Llama-3.1-8B | The sentence-trained REBEL scores 27.52 F1 sentence by sentence against 26.17 on the whole document. Document-level REPLM: 35.09 (6B) and 55.50 (8B). | an untrained reader of the same model in both settings |
| 2609.17291 | Sbodio et al. | text | granite-3.3-8b | Claims paragraph level "generally" beats sentence level, with no numbers. **Against S**, weakly. | numbers |
| 2404.16130, 2503.17952 | Edge et al. (GraphRAG); Singh et al. (SLIDE) | results | gpt-4-turbo; Llama-3.1-70B | Smaller chunks yield more extracted entities (GraphRAG: about twice as many at 600 tokens as at 2,400). Counts only, not scored against gold. | accuracy |

- **No paper found compares sentence-level with whole-document extraction, scored against gold, for the same LLM of 8B or less.**
- **No paper tests a vote at temperature 0 over example orders in a model of 1.7B or 4B.** Stage 3's arms C and V are therefore not
  predicted by the literature. The predictions above are the author's estimates.
