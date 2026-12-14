# qread3 stage 5, step (a): does a trained Qwen3-0.6B reader, one sentence per call, read the other family's text? — pre-registration (FROZEN)

**FROZEN 2026-12-13 (time in the freeze commit, from `date -u`), before any training text was written, before any Qwen4 call, before any
training run and before any reader call.** Pins: `PREREG_qread3_stage5.sha256` (this file, every program the run, the kit and the scorer
import, `run_tests.sh`, and the dry draw's files). The training digest is not a file hash; it is recorded under § Freeze below.

History:
- Draft 1, vi-mcp-sr 32d69b2b. The coordinator checked it.
- Draft 2, 65ed614c, with F1–F7.
- The programs and the completed draft 2, 111b3d0e. The coordinator checked them and asked for G1 and G2.
- G1 and G2, de47d4f1 (draft sha256 `f860215f…`).
- The coordinator confirmed the freeze after rerunning the tests themselves through `run_tests.sh` (12:45:11Z–12:47:04Z by their
  `date -u`): exit 0, "ALL 106 PASSED", output sha256 `7523aaae…`, byte-identical to mine.

The text below is draft 2 unchanged except for this header and § Freeze. "Draft 2" in it means this frozen text. D1–D7 are settled.

What ran before the freeze, and nothing else:
- `make_worlds_s5.py train`, into scratch directories (§ Programs, dry draw);
- the tests, on synthetic text, synthetic answers, a mock server and a fake trl.

Nothing was sent to the LLM server, no GPU was used, and the W5 draw (seed 51216) was never made.

**Why this stage.** The user's decision "5b" (relayed by the coordinator before 09:19:44Z on 2026-12-13): "a mechanical clause split, tested on
Qwen3-1.7B. The 0.6B trained reader (a) comes only if (b) falls short." Stage 4 (RESULTS_qread3s4, vi-mcp-sr 3b29ff53) fell short.
- Its frozen decision table names the next step: "by the user's 5b, (a) comes next, with its own prereg".
- The coordinator, 2026-12-13 after 11:57Z: "drafting its prereg needs no further word — go ahead with research + draft; nothing runs before my
  check. Data: synthetic/spent only (framework release once frozen). GPU slots through me; the 3070 is about to be booked for Z18, so plan the
  3060 or a later 3070 window."

## Decisions this draft needs (for the coordinator, and through the coordinator for the user)

Each has a recommendation. The draft is written as if every recommendation is accepted. A different answer changes the named sections only.

**The coordinator's answers to draft 1 (2026-12-13, after 12:10Z):**
- **D1: decided by the user, an exception.** The user's words, relayed by the coordinator, given on 2026-12-13 before 12:20:45Z (the coordinator's `date -u`): "ja, 1 war der
  0,6B-Leser, direkt auf Qwen" ("yes, 1 was the 0.6B reader, directly on Qwen"). So the reader is trained directly on Qwen3-0.6B, an
  exception from "small model first" as for Z1 on 10.12.2026. Recorded as VI insight 42b2827a (the coordinator's; it replaces 99d36108, whose time was a
  peer's estimate).
- **D2:** yes in principle. The LLM server is booked for another goal until 18:00Z today. Research load runs only at weekends and in the
  standing night window (weekdays 16:00–07:00Z).
  - Order: freeze first, then the Qwen4 writing, in a window the coordinator books once the programs are tested.
  - A rate smoke of at most 50 worlds may open that window.
- **D3:** yes.
- **D4:** covered by the user's decision of 10.12.2026 (VI insight 91a77e05). Keep the isolation flags, and record the command, the CLI
  version and the model.
- **D5:** the 3060 for training (all sources are synthetic). The coordinator pushes the kit to the kit channel after a name scan. Answers run
  on the 3060 or in a later 3070 window, decided when the smoke rate exists.
- **D6:** yes.
- **D7:** yes, with F7 (the seeded sample below).
- **Fixes F1–F7** to draft 1 are made in draft 2: the decision table is complete (F1); "falsified" is the mechanism's word alone (F2); the leak
  rule (F3); the smoke run (F4); the reference for Lee & Kim (F5); B0 and B1 on the dev set and their prompt (F6); the seeded audit sample (F7).
- **Found while writing the programs; changed in draft 2 and accepted in principle by the coordinator:**
  - the source T is removed (Training text);
  - the share rule is read cumulatively (Training text);
  - draft 1's sentence on the revision is corrected (Reader and training);
  - the wrapper `train_s5.py` is added (Reader and training);
  - the runner's health probe for adapter blocks is now a determinism probe (Answers);
  - the Qwen4 writing parameters are stated (Training text).

| # | Decision | Recommendation | Why |
|---|---|---|---|
| D1 | Does the standing rule "small model first" (user 19.11.2026: training hypotheses first on the from-scratch small model with 10 seeds, then Qwen) apply here? | **An exception, as for Z1 on 10.12.2026.** | The question is about Qwen3-0.6B by name (5b). The from-scratch model cannot read free English sentences by another model family; the hypothesis has no form there. The Z1 exception (VI insight c5385847) had the same reason. |
| D2 | Who writes the training text? | **Qwen4-35B-A3B on the LLM server, at night or at the weekend, through stage 2's writer prompt**, plus the spent Claude texts of stage 2 (K, 240 worlds). (Draft 1 also had code-rendered one-fact sentences, T; removed in draft 2, see Training text.) | The decisive test text is by OpenAI's `gpt-6.1-sol`. A reader trained on that writer's text could learn its style; the test would then not show reading of "the other family's text". Qwen4 is a third family relative to the test writer, local, and synthetic. The LLM server is production on weekdays, so its use needs the coordinator's slot. |
| D3 | Also train once on the spent `gpt-6.1-sol` texts (stages 2–4, 720 worlds)? | **Yes, as a second arm that decides its own row** (arm Tw below). | It separates "the reader cannot learn this" from "the reader does not transfer across writers". The coordinator allowed spent data. |
| D4 | The fresh test draw by `gpt-6.1-sol` through the Codex CLI | **Covered by the user's Codex decision of 10.12.2026** for synthetic qread3 test worlds, as in stages 3 and 4. The coordinator confirms or asks. | Same command, model and kind of world. |
| D5 | Hosts | **Training on the RTX 3060** (peer, through the kit channel). **Answers with llama.cpp and the LoRA adapter** on the 3060, or in a later 3070 window. | The 3070 is booked for Z18. Training rows are short (one sentence), so a run should take well under kit40's 7.5 h (estimate below; measured by a smoke run first). |
| D6 | How many training runs? | **Five for Tq (seeds 44–48), three for Tw (44–46).** | The literature asks for 5–10 paired seeds before an effect of 1–2 points is trusted (Lee & Kim 2026, App. A; Bui et al. 2503.07329 §4.2), and kit42 measured 55 against 105 of 160 for the same kit and seed. Tq decides, so it gets more runs. |
| D7 | Audit of the training text | **Qwen4 audits every training text with stage 2's audit prompt; a failed world is dropped. Claude audits a random 200 of the kept worlds, and the miss rate is reported.** | A sentence that states more than its label teaches the reader to leave facts out: deleting one gold triple per training example cut recall from 92.97 to 73.87 (Rogulsky et al. 2410.08393, Table 4). The code check cannot see an extra fact that uses only the sentence's own names. A model audit may only remove rows, never add or change them (the project rule "language-model verdicts only tighten"). |

## Question

Stage 3 and stage 4 found that untrained Qwen3-1.7B reads one-fact sentences of either writer at 99.7 % (stage 4: 347/348). It reads
`gpt-6.1-sol`'s sentences with two facts at 83.5 % and three facts at 61.8 % (stage 4, arm S, fully split classes), and a mechanical clause split
lifts that to 92.8 % and 82.9 %, not to the needed ≈ 0.98–0.99 per sentence. Untrained Qwen3-4B reads the same kind of sentences at ≥ 98.3 %
(stage 3).

**Question:** if Qwen3-0.6B is trained to read one sentence per call, on sentences by writers other than the test writer, does it reach the W bars
on fresh `gpt-6.1-sol` text?

**Hypothesis (stated so that it can fail):** the small readers' gap on W is a gap in what they have seen, not in their size. Trained on varied
multi-fact sentences from other writers, a 0.6B reader reads a new writer's sentences per sentence at about the rate 4B reaches untrained.

**What would falsify it:** a trained reader that reads one-fact sentences well and still misses the second and third fact of the test writer's
sentences at stage 4's rates (below 95 % on two-fact sentences), in every training run.

## Material

### Worlds

- `s2_common.worlds` with new seeds:
  - **training worlds**: seed 51217, as many worlds per rung as the writer budget allows (target 1,000 per rung, 3,000 in all; see Cost);
  - **dev worlds** (a check during training, never for selection on the test): seed 51218, 40 per rung, written by the training writer;
  - **test worlds**: seed 51216, 80 per rung, 240 in all, as in stages 2–4.
- Excluded from every new draw: any world whose facts equal an item of V, T, M, N, P, a world of stages 2–4, or a world of another new draw.
- Test worlds are drawn and written **after** the training data are frozen by sha256, so no training row can depend on a test text.

### Test texts (decide)

- **W5**: the 240 test worlds written by `gpt-6.1-sol` through the Codex CLI with stage 2's `write_w_s2.py` unchanged (command, prompt, code check,
  at most three attempts), then stage 2's blind Claude audit with its exclusion and 20 % measurability rules.

### Training text

Units are pairs (one sentence → its gold line). The gold line is the writer's own per-sentence fact list, which stage 2's code check ties to the
world: every fact exactly once, one to three facts per sentence, every name of a fact in its sentence and no other name.

| Source | Writer | Worlds | Use |
|---|---|---|---|
| Q | Qwen4-35B-A3B, stage 2's writer prompt unchanged | about 3,000 new (seed 51217) | arm Tq, arm Tw |
| Q3 | Qwen4-35B-A3B, the same prompt with one added line asking for two or three facts in most sentences | about 1,000 of the same worlds, written a second time | arm Tq, arm Tw (over-samples multi-fact sentences) |
| K | Claude (stage 2's spent K texts) | 240 | arm Tq, arm Tw |
| Wspent | `gpt-6.1-sol` (spent W texts of stages 2, 3 and 4) | 720 | **arm Tw only** |

**Removed in draft 2: the code-rendered one-fact source T** (draft 1: "capped at 20 % of the rows"). The share rule below allows at most
12.8 % one-fact rows, so the 20 % cap could never bind. The spent texts are already above that: K has 27.1 % one-fact sentences, stage 2's W
15.3 %, stage 3's 14.7 % and stage 4's 12.8 % (counted 2026-12-13 on the audited texts). That leaves T no room, so T would be a source in
name only. The one-fact rows come from the writers. AutoQA found templates alone far below paraphrased text (below).

- **Training text passes the code check and Qwen4's audit (D7).**
- **Claude's check of the Qwen4 audit (F7).**
  - The sample is drawn by `build_kit_s5.py sample` with seed **51219** from the Q worlds that passed the code check, **before any audit
    verdict exists**. The sample list and its sha256 go into the run record before the Qwen4 audit starts.
  - Claude audits all 200 blind with stage 2's audit prompt, as in stages 2–4.
  - **Reported:** Claude's fails among the worlds Qwen4 kept (the miss rate), and among those Qwen4 failed (the agreement).
  - Worlds Claude fails are **not** removed after the fact, because the sample would then no longer measure the miss rate.
- **Share of multi-fact sentences.** On stage 4's W the sentences were 13 % one-fact, 68 % two-fact and 20 % three-fact (348 / 1,842 / 532 of
  2,722). In each arm the training rows after deduplication must have:
  - at least the test's share of sentences with two or three facts (2,374 of 2,722 = 87.2 %);
  - and at least the test's share of three-fact sentences (532 of 2,722 = 19.5 %).

  The rule is cumulative, so more three-fact sentences never hurt. Draft 1 read "at least these shares of two- and three-fact sentences"
  as two separate floors. Those could not be met by writing more Q3, because more three-fact sentences lower the two-fact share.
  `build_kit_s5.py` refuses a kit that misses either floor. Q3 is written from the top of its seeded order until both hold.
  RelationPrompt trained on one-fact sentences only and reached recall 3.51 on multi-fact test sentences (2203.09101, Table 3).
- **Qwen4 writing parameters.**
  - Writer calls: thinking off, no token cap, and the sampling that Qwen's model card recommends without thinking (temperature 0.7,
    top-p 0.8, top-k 20, min-p 0). The seed is drawn per world and attempt, so an attempt after a failed one is a new draw.
  - The seed makes the draws varied, not reproducible. With parallel requests the server batches them, and the outputs are not
    byte-reproducible from the seed. The training data are fixed by their sha256 once written, not by the seed.
  - Audit calls: temperature 0, seed 0. An unreadable audit answer is asked once more, sampled with seed 1. Two unreadable answers make
    the world "unreadable", and it is dropped like a fail.
- **Deduplication:** identical sentence strings with identical gold lines are kept once. A sentence string with two different gold lines in the
  data is removed and counted.
- **No test text exists when the training data are frozen.** After the test draw, a code check finds every W5 sentence whose string (after
  collapsing white space) equals a sentence of either arm's training rows.
  - Expected: 0.
  - **If one or more are found, the W5 worlds that contain such a sentence are excluded from the deciding set of both arms and every
    baseline, and counted.** E1 and E2 are decided on the rest. The rung's "not measurable" rule then counts these exclusions together with
    the audit's.
  - The same decisions with these worlds included are reported beside them.
  - This rule is fixed now, before any count exists.

## Reader and training

- **Base:** Qwen/Qwen3-0.6B at revision `c1899de289a04d12100db370d81485cdf75e47ca`: `model.safetensors` sha256 `f47f71177f32bcd1…`,
  `tokenizer.json` sha256 `aeb13307a71acd8f…` (full values in the pin list at the freeze).
  - Draft 1 said this revision was "pinned for kit40 and kit42". That was wrong: the kit40 and kit42 records carry no revision.
  - The revision is documented in two places:
    - the 3060 peer's status log in the kit channel (`STATUS.md`, entry 2026-11-17 08:06 UTC, run 23: the download of this revision);
    - Z18's `model_record.txt` (sha256 46fb0b70…) of 2026-12-13, from the shared bench cache.
  - The TASK checks the 3060's local snapshot against these values before training. If they differ, the peer downloads exactly this
    revision.
- **Prompt (training and test alike):** the system text of stages 1–4 with the SEVERAL sentence, **without the five examples**. User turn:
  `Situation:\n[1] <sentence>\n<question>`, exactly stage 3's S call minus the examples. Thinking off.
- **Target:** `Facts:\n[1] <gold atoms separated by "; ">\n\nStatements: <the statements of those atoms>`, the language of stage 3's one-line
  grammar. The atom order is the writer's.
- **Training:** LoRA through the vi-mcp kit's `train.py` and `training_runtime.py` (token audit, preflight), on all linear modules, rank 64,
  α 128 (α = 2r, Biderman et al. 2405.09673, best practices), learning rate 2e-4, 3 epochs, cosine schedule, 10 % warm-up. Seeds as in D6, each
  a separate run of the same kit.
  - fp32 and batch size 1, as in kit42 on the 3060.
  - The runtime itself sets neither a schedule, nor a warm-up, nor a save per epoch. A wrapper, `train_s5.py`, runs `training_runtime.main`
    with the recipe from the kit's `run.json` and sets exactly four trainer options by wrapping `trl.SFTConfig`: cosine schedule, 10 %
    warm-up, a save per epoch, and the output directory per run.
  - It changes no runtime file. The options the trainer actually received are written to `out/<run>/s5_args*.json` from inside the
    config's construction. The preflight on the 3060's stack (torch 2.7.1+cu128, trl 1.18.0, peft 0.21.3, transformers 5.23.0) therefore
    shows them before any step.
  - It refuses a seed outside the kit's list, the smoke seed without `--smoke`, a changed `split/train.jsonl`, and a second run into the
    same output.
- **Which epoch is answered: chosen on the dev set by generation, never by loss and never by the test.** After each epoch the adapter is
  saved. Each of the three is converted and reads the dev set (seed 51218, the training writer's own held-out text) with the same call as the
  test. The epoch with the most exact dev items is the run's adapter; a tie takes the later epoch. Reason: Qwen3-0.6B trained with a LoRA
  recipe that worked for a 0.8B model wrote unparseable output for 57.4 % of a benchmark "despite smooth validation convergence"
  (Celikik et al. 2610.10827, §6, Table 6).
- **Risk named before any data:** the rule of thumb lr·α/√r ≈ 2e-4 · 128 / 8 = 3.2e-3 lies above the ≈ 5e-4 that Lee & Kim found safe
  ("Auditing PEFT Claims", IJCNLP-AACL 2026 short papers, pp. 474–494, ACL Anthology 2026.aacl-short.32,
  https://aclanthology.org/2026.aacl-short.32.pdf, App. A). Their threshold was calibrated on BERT-base only.
- **"Collapsed" (F6).** A run is "collapsed" if its chosen adapter's per-sentence exact rate on the dev set is below B1's on the same dev set.
  - B0 and B1 also answer the dev set (`make_calls_s5.py`), once, with **stage 3's o0 head** (system text, SEVERAL sentence and the five
    examples).
  - The trained runs answer with the **short prompt** (no examples).
  - The two prompts differ by design: each reader gets the prompt it is best known with. The comparison is named as such.
  - A collapsed run is reported and still counted as a run. It is not replaced.
- **The smoke run (F4).**
  - It uses seed **99**, not one of 44–48, trains the Tq kit for 200 steps, and **is not a run** of any arm.
  - It may measure only:
    - throughput (tokens per second, time per step);
    - the token audit (`--tokenizer-only`) and the preflight;
    - after its 200 steps: parse validity and exactness on the **dev set only**.
  - **Any recipe change after the smoke** (learning rate, epochs, rank, α, schedule, rows) is a written amendment, frozen by sha256 before the
    first training run. Its reason may only be the smoke's own numbers.
  - No model reads a W5 sentence before all eight adapters are chosen. So no recipe choice can be informed by W5.
- **Why several runs and a run-level rule:** in kit42, the same kit trained twice with the same seed gave 55 and 105 of 160 on a blind set
  (RESULTS_kit42, the spread section); an item test then compares two adapters, not two recipes.

**Answers:** llama.cpp server image `server-cuda-b12973` (as stages 2–4), the base converted to GGUF Q8_0 and each adapter converted with
llama.cpp's LoRA converter, served with `--lora`. Temperature 0, seed 0, thinking off, `cache_prompt` false, stage 3's one-line grammar, one
request at a time, no token cap. The pins (build, model sha256, adapter sha256, slot count) are checked at every block's start and end, as in
stages 2–4.
- **Adapter pin.** The runner hashes the GGUF adapter file. The server's `/lora-adapters` must list exactly that file at scale 1, or no
  active adapter for B0 and B1.
- **Health probe.** B0 and B1 get stages 2–4's "Say only: OK" probe. A trained reader need not answer "OK", so an adapter block gets a
  determinism probe instead: `/health` says ok, and the block's first call, sent again every 25 calls and at the end, gives the same bytes
  as the first time in this attempt.
- **No W5 before the choice.** A W5 block (and F) is refused unless the epoch choice names an adapter for all eight runs and this adapter
  is one of them (F: Tq44's only).

## Arms (on the same 240 W5 texts, one call per sentence)

| Arm | Reader | Prompt |
|---|---|---|
| **Tq44 … Tq48** | Qwen3-0.6B + LoRA trained on Q, Q3, K | short (no examples) |
| **Tw44, Tw45, Tw46** | Qwen3-0.6B + LoRA trained on Q, Q3, K and Wspent | short |
| B0 | untrained Qwen3-0.6B | stage 3's o0 head (with the five examples) |
| B1 | untrained Qwen3-1.7B | stage 3's o0 head |

B0 and B1 are stage 3's S arm on the new texts. B1 is the reader stage 4 failed with.

**One extra pass without the grammar** (reported, decides nothing): Tq44's adapter on all W5 sentences without the grammar. It counts parse
failures and compares exactness with the grammar pass. A grammar can push a model towards shorter output (Geng et al. 2305.13971, §5); here
that would show as fewer facts with the grammar than without it.

## Measures, bars and decisions

**Exact item** and **right verdict** as in stages 1–4 (`score_s2.item`), lenient (stage 4's duplicate rule) as the reading of record, strict
alongside. Deciding items: the W5 worlds that pass the code check and the audit.

| Cell | Bar "reads" | "Fails" |
|---|---|---|
| W5 L10 + L20 | ≥ ⌈0.85 n⌉ | < 0.50 n |
| W5 L40 | ≥ ⌈0.85 n⌉ | < 0.50 n |

"Not measurable" (more than 20 % of a rung excluded) and "undetermined" (n < 40) as in stages 3 and 4.

### E1, per run: does training beat the untrained 1.7B?

Each of the eight trained runs against B1: exact McNemar on all deciding items, two-sided. Holm over the eight. "Better" if p_holm < 0.05 and the
run has more exact items.

### E2, decides: does an arm read W5?

- **A run reads** if both its W5 cells reach their bars.
- **Cannot be decided:** if either W5 cell is "not measurable" or "undetermined", no run's E2 can be decided. The cells' n depends on the texts,
  not on the reader, so this holds for every run and arm at once.
- Otherwise, per arm, k = the number of its runs that read (Tq of 5, Tw of 3):
  - **reads**: every run reads (Tq 5 of 5, Tw 3 of 3);
  - **reads in most runs**: Tq 3–4 of 5, Tw 2 of 3;
  - **reads in few runs**: Tq 1–2 of 5, Tw 1 of 3;
  - **does not read**: no run reads.
- Only "reads" is "reads". The other labels are named as they are.
- **E1 for the arm:** "every run better" if every run of the arm is "better" than B1, else "not every run better".

### Decision table (per arm; the row of Tq decides the stage's question, the row of Tw is reported beside it)

The five E2 labels times the two E1 labels give ten combinations. Each has exactly one row (F1). `test_s5.py` proves that every row is
reachable and that the table maps every combination to one row.

| # | E2 for the arm | E1 for the arm | Reading | Next step |
|---|---|---|---|---|
| 1 | reads | every run better | **a trained 0.6B reader reads the other family's text, one sentence per call** | the user's decision: (a) is the reader for Z4's reading step |
| 2 | reads | not every run better | the trained reader reads, but is not shown better than the untrained 1.7B in every run. Report B1's own E2 on W5: if B1 reads as well, "the gap did not reproduce on this draw" | the user's decision |
| 3 | reads in most runs | every run better | the recipe reaches the bar in most runs and beats 1.7B in every run | report the spread; the user decides between choosing a run on the dev set, averaging adapters, more data, or 1.7B as base; no new run without a prereg |
| 4 | reads in most runs | not every run better | the recipe reaches the bar in most runs, but not every run beats 1.7B | as row 3 |
| 5 | reads in few runs | every run better | training beats 1.7B in every run; the bar is reached only in few runs | as row 3 |
| 6 | reads in few runs | not every run better | the bar is reachable, the recipe is unreliable | as row 3 |
| 7 | does not read | every run better | **training helps, but not enough** | report the per-sentence rate per run against ≈ 0.981 / ≈ 0.992; the user decides |
| 8 | does not read | not every run better | **no transfer:** training on other writers does not carry over to this writer | report per class; the user decides |
| 9 | cannot be decided | every run better | training beats 1.7B; whether it reaches the bar cannot be decided on this draw | report the rates; the user decides between a new draw and stopping; no new run without a prereg |
| 10 | cannot be decided | not every run better | neither a gain over 1.7B in every run nor the bar can be shown on this draw | as row 9 |

**Tq against Tw** (reported, decides nothing): per seed, exact McNemar. If Tw reads and Tq does not, the gap is the writer, not the reader's
capacity; that is named in the report.

### The falsifier (mechanism, fixed before any call; the word "falsified" is used for this alone)

On W5's two-fact sentences: if **every** Tq run is below 95 % exact while its one-fact sentences are at or above 99 %, the hypothesis is
**falsified** for this recipe.

**Precedence (F2):** the falsifier is checked in every case, whatever the table row.
- If it holds, the verdict's **first line** says "falsified (mechanism)".
- The table row's reading follows on the next line, unchanged.
- The two do not replace each other. The row answers "does the arm reach the bar", the falsifier answers "is the gap the multi-fact sentence
  after training".

### Reported, deciding nothing

- Per run and arm: sentences exact by number of facts and rung; facts left out and too many; duplicates.
- Stage 4's splitter classes on W5 (fully split, partly split, not split), to compare with stage 4's numbers.
- The dev set per run (the training writer's own held-out text).
- The spread between the runs of an arm (min, median, max per cell).
- Per-sentence rate per run against the needs ≈ 0.981 (W L10 + L20) and ≈ 0.992 (W L40).
- The verdict with the solver (`evaluate`) per item, as stage 3 reported for 4B.

## Predictions (author's, before any data; estimates)

- Tq: every run better than B1 (E1): 70 %.
- Tq reads (5 of 5): 15 %. Reads in most runs: 20 %. Reads in few runs: 20 %. Does not read: 45 %.
- Tw reads (3 of 3): 35 %.
- Tq on two-fact W5 sentences ≥ 97 % in at least three runs: 40 %.
- Basis:
  - kit40's 0.6B readers failed free wordings they had not seen (F14, C8). Here the training is per sentence and multi-fact, which none of the
    earlier kits did.
  - Untrained 4B is at ≥ 98 % per sentence, so the task is within reach of a small model.
  - In the literature, one LLM's text transferred to another LLM's text without loss (SynthIE: 91.41 micro-F1 on the other LLM's text,
    2303.04132, Table 3), but no source reaches 0.98 per sentence at under 1B on a held-out writer.

## Cost (estimates; measured by a smoke run before the TASK)

| Step | Estimate |
|---|---|
| Qwen4 writes 4,000 texts (Q and Q3) | about 11 s per world at 4 parallel requests (stage 2 measured Qwen4 as a reader only; this number is a guess) → about 3 h, at night or at the weekend |
| Training rows | about 45,000 sentences before deduplication (11.3 sentences per world) |
| One training run | short rows (about 450 tokens with the short prompt); at 2 epochs about 40 M tokens. The 3060's throughput for kit40 is the only measured anchor; a smoke run of 200 steps gives the real rate before the TASK |
| Eight runs | the number comes from the smoke run; the framework release allows ≤ 12 h on the 3060 per TASK, so the runs may be split into several TASKs |
| Qwen4 audit of the training text | one audit call per world, about 4,000 calls, at night or at the weekend |
| Epoch choice | 8 runs × 3 epochs on the dev set (about 1,360 sentences): about 33,000 short calls |
| Answers | 8 adapters + B0 + B1 on about 2,720 sentences each, plus the pass without grammar: about 30,000 calls at about 0.3–0.4 s → about 3 h |
| W5 writing and audit | about 20 minutes of Codex CLI, four Claude subagents |

## Programs (written and tested before the freeze; all CPU unless named)

All in `research/philosophy/qread3s5/`, sha256 as tested (the freeze list repeats them):

| Program | sha256 (prefix) | What it does |
|---|---|---|
| `s5_common.py` | `92d4338d2ff7f160` | seeds, draws, the Q3 prompt line, the short and o0 heads, the training row and target, the share rule, the decision table, the falsifier |
| `make_worlds_s5.py` | `71a90866b780f763` | `train`: the training (51217) and dev (51218) draws with the exclusions, prompts Q, Q3 (seeded order), D. `test`: the W5 draw (51216); refused unless the training draw's digest is the frozen one |
| `write_q_s5.py` | `a243c184ddaafb65` | Qwen4 writer and auditor client: stage 2's parser, code check and audit prompt; thinking off; no token cap; resumable; at most three attempts; server pin at start and end; stops at the window's end. The Q audit is refused until Claude's sample exists |
| `build_kit_s5.py` | `8a6d33ef5d05d177` | `sample` (Claude's 200, seed 51219, refused once any Q audit verdict exists); `audit-report` (miss rate, agreement); `build`: rows of Q, Q3, K (and Wspent for Tw), deduplication, the share rule, the two kits with `run.json`, the runtime files copied unchanged, and `train_s5.py` |
| `train_s5.py` | `a82e8b41e31f9ccf` | the kit's training entry point (above); it changes no runtime file |
| `make_calls_s5.py` | `3e644703753f3acd` | `dev`: blocks D.<rung> in both prompts. `test`: blocks W.<rung> in both prompts, and F (no grammar) in the short prompt |
| `run_s5.py` | `f5d165f8b55669cc` | stage 1's runner as `run_s4.py`, with the adapter pin, the two health probes and the W5 guard |
| `score_s5.py` | `63b4d5616dccaa24` | `choose`: the epoch per run on the dev set, "collapsed". `score`: the leak rule, E1 with Holm, E2 per run and arm, the decision table, the falsifier and its precedence, both readings and their reversals, every reported table |
| `test_s5.py` | `7eefca28aa8954e4` | 106 checks: the dry draw and its exclusions; the test draw's code path with a stand-in seed (51216 is never drawn); rows, deduplication and shares on hand cases; all ten table rows reached by synthetic runs, the table exhaustive; the falsifier; the sample order and report; the writer and auditor against a mock server; the kit end to end on synthetic Q; calls; the runner's pins, probes and W5 guard; choose and score end to end (leak, reversals, determinism); the wrapper's options reaching the trainer arguments (fake trl); every refusal |

**Dry draw** (`make_worlds_s5.py train` into a scratch directory, 2026-12-13 12:33:29Z–12:33:41Z, exit 0; the same bytes as a first draw at
12:27:06Z):
- 1,000 training worlds per rung and 40 dev worlds per rung; none excluded, repeated or failed in the verdict; 1,238 old keys excluded.
- sha256 of the outputs:
  - `worlds_train` `63e04a3fd0cc2d7d…`
  - `worlds_dev` `bd84921c1bf6b823…`
  - `prompts_Q` `52993534309aef31…`
  - `prompts_Q3` `bbfbf43c4707bd32…`
  - `prompts_D` `4dec8489f6132802…`
- The training digest is `7fe90c72b5c90421a31b0cad25b24aa40618f13066e8519017927994efe8cff8`. The W5 draw is refused unless this digest
  is given (the frozen record).

**Tests:** `test_s5.py` on the dry draw, 2026-12-13 12:38:24Z–12:40:18Z, "ALL 106 PASSED" (output sha256 `7523aaaeb1ee10a8…`).
- Run again through `qread3s5/run_tests.sh` (sha256 `b1e2336e8e67fe09…`) at 12:42:43Z–12:44:37Z: the same output bytes.
- The exact command, from `research/philosophy/`, with `<DATA>` for the data directory and `<VENV_SITE>` for the vi-mcp venv's
  site-packages:

```
systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<VENV_SITE> \
  /usr/bin/python3.12 -B qread3s5/test_s5.py <DATA>/kit41/c7_score/in/kollektiv120.py <DATA>/kit41/items/eval_c8_V.jsonl \
  <DATA>/kit41/items/eval_c8_T.jsonl <DATA>/kit41/items/eval_c8_M.jsonl <DATA>/kit42/task/kit42/eval_kit42_N.jsonl <DATA>/qread3/in/i5_P.jsonl \
  <DATA>/qread3s2/texts <DATA>/qread3s2/audit_batches/audit.jsonl <DATA>/qread3s3/texts <DATA>/qread3s4/texts <DATA>/qread3/calls_qread3.jsonl \
  <DATA>/kit42/build2 <DATA>/qread3s5/dry2
```
- The arguments are the package, the evaluation sets V, T, M, N and P, stage 2's texts and audit, stage 3's and stage 4's texts, stage 1's
  call file, the kit runtime and the dry draw. The programs check each input against its pin.
The kit build ran on synthetic Q and Q3 (T sentences joined into two and three facts) with the real spent K and W texts. The sources it
counted (sentences by one / two / three facts):

| Source | One fact | Two facts | Three facts |
|---|---|---|---|
| K | 835 | 1,988 | 255 |
| Wspent | 1,170 | 5,573 | 1,465 |

These are the spent texts as they will enter. The kit refuses Q text whose multi-fact shares, together with K's, fall below the test's.

## Freeze

`PREREG_qread3_stage5.sha256` has two kinds of lines.

**Repository lines.** This file, every repository file the stage 5 programs load, and `run_tests.sh`. The list was found by importing all
nine programs and taking each loaded module whose file lies in the repository, so no imported module is missing. Check them from the
repository root:

```
grep -v '^[0-9a-f]*  <DATA>/' docs/PREREG_qread3_stage5.sha256 | sha256sum -c
```

**Data lines.** The dry draw's files, written as `<DATA>/qread3s5/dry2/…`, and its `SHA256SUMS`. The training draw is deterministic: the
real training draw must give these bytes. Check them with the data directory put in:

```
grep '  <DATA>/' docs/PREREG_qread3_stage5.sha256 | sed "s#<DATA>#$DATA#" | sha256sum -c
```

**Training digest** `7fe90c72b5c90421a31b0cad25b24aa40618f13066e8519017927994efe8cff8`. It is not a file hash.
- It is the sha256 over the two `SHA256SUMS` lines of `worlds_dev.jsonl` and `worlds_train.jsonl`, in that order
  (`make_worlds_s5.train_shas_digest`).
- `make_worlds_s5.py test` refuses the W5 draw unless it is given this digest and the training directory reproduces it.

## What stage 5 cannot show

- **Only one test writer.** W5 is by `gpt-6.1-sol`, the writer of stages 2–4. Text by a further family or by people is not read.
- **Only numbered sentences in the closed vocabulary**, as in all qread3 stages.
- **One recipe.** A recipe that does not read does not show that no recipe reads.
- **The splitter is not combined with the trained reader.** If Tq does not read, splitting in front of it is a further step with its own prereg.

## Literature

**How it was read.** A research subagent (Claude Opus 5.5) downloaded the arXiv and ACL PDFs on 2026-12-13 and read them as `pdftotext`
text. Its report is in the data directory (`qread3a/research_agent/REPORT.md`). I checked these numbers in the extracted texts:
- AutoQA Table 5 (49.3) and Table 6 (27.9 / 55.6 / 61.6);
- Celikik et al. Table 6 (1,710 of 2,977);
- RelationPrompt Table 3 (3.51);
- Rogulsky et al. Table 4 (92.97 → 73.87);
- Summers & Dinneen Table 1;
- SynthIE Table 3;
- Lee & Kim's "Only 2 of 15" and "≥ 10 paired seeds".

**Writer shift.**
- **One LLM's text transfers to another LLM's text; human text is harder.** SynthIE trained Flan-T5-base on text by code-davinci-002. It reached
  91.41 micro-F1 on text by text-davinci-003 and 48.05 on Wikipedia text (2303.04132, Table 3). The authors trace the gap to text whose content
  is absent from the labels (§3.5).
- **A 0.8B extractor kept its concepts on text by GPT-5.5** (F1 92.58 → 93.50), but lost 24.7 points of exact-span F1 to a mismatch in
  annotation convention (Celikik et al. 2610.10827, Table 12). Here every writer uses the same prompt and the same fact vocabulary, so
  the convention is fixed by construction.
- **Templates alone do not reach free wording.** Overnight logical-form exact match:
  - 27.9 from synthetic templates only;
  - 55.6 with filtered paraphrases;
  - 61.6 with human data;
  - 49.3 without the paraphrase filter, against 67.4 with it.

  (AutoQA 2010.04806, Tables 5–6.) This is why the training text is written by models, not rendered from templates, and why the writer's text is filtered (D7).
- **No source tests a held-out LLM writer with and without a mix of training writers.** Here the mix is fixed, not tested.

**Multi-fact sentences.**
- Trained on one-fact synthetic sentences, an extractor reached recall 3.51 on multi-fact test sentences (RelationPrompt 2203.09101, Table 3).
- Unlabelled facts in training text cut recall by 19.1 points at almost unchanged precision (Rogulsky et al. 2410.08393, Table 4).
- LoRA-tuned 13B extractors still lose recall on dense sentences: 51.75 overall, 29.62 with five or more triples (Ding et al. 2404.09593,
  Table 3).
- No source ablates the share of multi-fact sentences. Here it is fixed at no less than the test's.

**Run-to-run variance.**
- **GPU kernel nondeterminism alone gives almost the whole spread.** Accuracy SD 0.22 for cuDNN only, against 0.26 for all sources (Summers &
  Dinneen 2103.04514, Table 1; ResNet-14 on CIFAR-10, not a language model). Deterministic kernels would make one run repeatable, not the
  recipe stable, which fits kit42's finding.
- **A recipe change can cut the spread:** in Mosbach et al. (2006.04884, Table 1), SD over 25 seeds fell from 4.5 / 3.9 / 25.6 to 2.7 / 0.8 / 1.8
  with bias-corrected Adam, a small learning rate and longer training.
- **Paired seeds needed:** about 10 for effects of 1–2 points. Only 2 of 15 published PEFT gains survived such a test (Lee & Kim, "Auditing
  PEFT Claims", IJCNLP-AACL 2026 short, pp. 474–494, ACL Anthology 2026.aacl-short.32, App. A).
- **Seeds disagree item by item:** per-item agreement between seeds was 70–98 % (Bui et al. 2503.07329, Table 1).

**LoRA and the 0.6B model.**
- LoRA at rank 256 matched full fine-tuning on code; rank 64 came close on math, a smaller shift. The paper recommends all modules, α = 2r and
  about ten times full fine-tuning's learning rate (Biderman et al. 2405.09673, §4).
- **Qwen3-0.6B, trained with a LoRA recipe that worked for Qwen3.5-0.8B, wrote unparseable output for 1,710 of 2,977 items "despite smooth
  validation convergence"** (Celikik et al. 2610.10827, §6, Table 6). Hence the epoch choice by generation on the dev set.

**Grammar-constrained decoding.**
- For fine-tuned extractors the gain is 2–3 F1 (GenIE 2112.08340, Table 2).
- Constrained beam search prefers the empty output unless length-normalised (Geng et al. 2305.13971, §5).
- Here decoding is greedy, not beam search. The pass without the grammar checks for a bias towards fewer facts.

**No precedent.** No source reports ≥ 0.98 exact per sentence at under 1B on text by a held-out writer. The bar here has no precedent at this
size.
