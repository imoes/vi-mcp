# PREREG CT Z12 lever 1b, stage 1: more varied wordings from Qwen4 for what still fails

**Status: FROZEN** by PREREG_CT_Z12_L1B.sha256 and CODE_Z12_L1B.sha256, before any sentence of the test or the new pool exists and before any
training. The user approved stage 1 with Gemma as test author ("ja zu allem", coordinator's window, about 2026-12-08 09:14Z). **Stage 2 is not
released.** The coordinator checks this commit before any data. The draft is this file's history (last 6f12ba25).

**In short**
- **What it could win:** the claim "generalises to independently written wordings", which A2 denied (RESULT_Z12_L1_A2.md). Z12 is met either way.
- **Stage 1:** one seed of two arms. Its pass would only release the question of stage 2; the claim needs all three seeds.

## Changes from the approved draft

| change | why |
|---|---|
| **The control GR-Pr draws uniformly over the old sentences**, not evenly over frames. GR-P+ uses the same draws and replaces half of them with new sentences | Evenly over the old pool's three frames, two single sentences would get two thirds of the draws, as in CT-S2. CT-S2's GR misreads 118–200 of 228 inverse links where GR-P misreads 1–16 (RESULT_Z12_L1B_BALANCE.md). So the drafted control would probably have been worse than GR-P, and GR-P+ would have won for the wrong reason. The change makes the test harder for GR-P+ |
| Retraining alone (GR-Pr against GR-P, seed 0) is reported next to the verdict | it shows how far two trainings differ without new wordings |
| Frozen before the headroom gate, not after | the coordinator's order |
| The "perm" condition is not run; A2's test file is added to the evaluation (not evidence, +0.7 h) | "perm" answers no question here; §4 promised A2 as a regression guard |

## 1. Question

Do wordings in frames the model has not been trained on lower GR-P's failure rate on further unseen wordings, beyond what a redraw from the old
pool does? For and against: the draft's §1 and RESEARCH_Z12_L1B_2026-12-07.md.

## 2. Slots (frozen rule, applied to A2)

**plain, join, inv, neg and target.** Filter, union and question keep GR-P's training sentences.

## 3. The new pool (training only; z12_l1b_pool.py)

Code gives the frames, prompts, filters, check and draw. Qwen4 writes sentences and formalises each in a fresh call. **clingo decides.**

- **Prompt:** the reading line, the gold clauses and one of 12 frames (FRAMES in the code); no seed sentence. Two calls of 10 sentences per frame.
  Sampling as in lever 1 (Amendment 1), thinking off, no token cap, one request in flight.
- **Filters, in this order:** placeholders and syntax; every word outside the placeholders is plain English letters; not a duplicate of a training,
  A2 or test sentence; no held-out word of families 3–4; no content bigram of families 3–4, of A2's scored wordings or of the new test's
  wordings of the slot.
- **Check:** equivalent to the gold on 20 fact sets (z12_pool.equivalent, unchanged); a target formalisation must be recursive.
- **Caps:** at most 5 sentences per frame (the first five); at most a quarter of a slot's new sentences use the noun "link".
- **Minimum:** 30 sentences from at least 8 frames per slot; otherwise the coordinator decides before any training.
- **Server:** the model, build and speculative settings (/v1/models, /props, /slots) and a probe (a one-word reply without a null logprob) are read at
  the start, every 50 calls and at the end. A change or a failed probe stops the run. The container arguments are read before and after.
- **Window:** 16:00–07:00Z. On 08.12. this run goes first; strand 57 starts after its end.

## 4. The test (z12_l1b_test.py)

**Author: Gemma 4 26B-A4B**, independent of Qwen4 and Claude. It sees the reading line and the clingo rule of one slot, nothing else.
- **Pin:** gemma-4-26B-A4B-it-UD-Q4_K_M.gguf, sha256 b8707e57f676d8dd1b80f623b45200cc92e6966b0e95275e606f412095a49fde; llama.cpp build 11434 (5e03bdd87),
  image sha256 c6fd6053d3b6…; arguments in run_z12_l1b_author_3070.sh. Sampling: the model card's temperature 1.0, top_p 0.95, top_k 64; min_p 0;
  thinking off, no token cap. Loading is untested; if it fails, the lever waits for a new decision.
- **Rounds:** 40 sentences per slot; slots with fewer than 20 usable ones get a second and a third round. The first 20 usable, in its order, are kept.
- **Filters:** A2's (z12_l1_a2.filter_slot), the plain-letters filter, and no sentence A2 already had.
- **Checker:** a fresh Claude agent formalises each sentence without seeing its slot or gold; clingo compares. So the test holds only sentences Claude
  understands. All dropped sentences are stored and counted by reason.
- **Too few:** a slot with 10–19 usable wordings stays with those; below 10 it leaves the lever. Fewer than three slots: the lever stops.

**Items:** each wording in 10 fresh depth-7 items. It words the target or one link relation; every other sentence is of families 0–2. With 20 wordings
per slot that is 1,000 items. The **wording** is the unit of analysis.

A2's 80 wordings and families 3–4 are spent: a gain there is not evidence.

## 5. Arms (z12_l1b_data.py)

Lever 1's 12,000 GR rows, row order, seed 0 and 750 steps. Only the sentences of the slots differ.

| arm | a sentence of the slots |
|---|---|
| **GR-Pr** (control) | drawn again, uniformly over the slot's old sentences, as in lever 1 |
| **GR-P+** | GR-Pr's sentence; with probability 1/2 replaced by a new one (a frame uniformly, then a sentence of that frame) |
| GR-P | not trained again; lever 1's three adapters, for the gate and as a reference |

## 6. Gate, hypothesis and falsifier (z12_l1b_analyze.py)

1. **Headroom gate**, before any Qwen4 call: the three GR-P adapters on the test. If first-try failure is below 5 % in 2 of 3 seeds, the lever stops. If
   more than half of a slot's written sentences were dropped, that stop is reported as "test too easy, or nothing left".
2. **Stage 1 passes iff** GR-P+ beats GR-Pr at the first try (sign-flip over wordings, 100,000 draws, two-sided p < 0.05) **and** has at least a third fewer
   failures. Otherwise the lever ends. Simulated (z12_l1b_planning.py): it passes in 4 % with no effect, and in 43 / 72 / 98 % if 1/3, 1/2 or 3/4 of
   the wordings are repaired.
3. **What a miss means:** "no large effect shown", not "variety does not help".
4. **What a pass means:** these two adapters differ. L1B-H1 itself also needs seeds 1 and 2 in the same direction (stage 2).
5. **Retraining alone:** if GR-Pr and GR-P differ in failures by at least as much as GR-P+ and GR-Pr, a pass is reported as "not larger than
   retraining alone". This does not change the rule in 2.
6. **Guards:** testT7 first try ≥ 0.95; C1 on testD7F4 and testD7 at most 0.02 below GR-P seed 0. A broken guard is reported as harm.

First try, not C1, is primary: the repair loop is not shown to help (lever 1, A2). Every repair round is stored this time.

**Reading:** outputs go to the coordinator unread with their sha256; the coordinator reads the gate and recounts stage 1 before it is read here.

## 7. Order and cost (Schätzung)

| step | where | time |
|---|---|---|
| the coordinator checks this commit | – | – |
| test written, checked, hash sent | RTX 3070 | 1 h |
| headroom gate, 3 adapters | RTX 3070 | 1.7 h |
| new pool, from 16:00Z | Qwen4 | 1.5 h |
| data hash sent; two trainings, 1.4 h each | RTX 3070 | 2.8 h |
| two evaluations: 1,000 + 4 × 600 items, about 2 s each | RTX 3070 | 3.8 h |

## 8. Limits

- Qwen4 writes and formalises, so its misreadings can pass clingo (lever 1's self-confirmation risk).
- The author of the frame list (this session) knows which A2 wordings fail. Gemma sees neither those nor the pool.
- GR-P+ differs from GR-Pr in the number of sentences as well as in their frames.
- A gain would show that variety helps at 0.6B on this generator's items, not that the model reads English rules in general.
