# kit41 C10 ("Against expectations" before a positive fact sentence): results

**Limit at title level, unchanged from the prereg.** This is one phrase in one position ("Against expectations, " at the start of
the sentence), and the author wrote it. The result says how the five kit40 adapters read this phrase in this position. It does not
say how they read "against" everywhere.

**Decision (frozen rule, five adapters): H10 holds in 5 of 5. The pre-stated gate is G1: cue word (A).**
- A positive fact sentence that the adapters read correctly (arm P) is read wrongly when "Against expectations, " stands in front
  of it (arm Q).
- In almost all cases the polarity is flipped: `pos` is read as `neg`. That is explanation A's sharp prediction: the reader takes
  the polarity from "against", not from the verb.

Prereg: `PREREG_kit41_c10.md`, frozen in e2861d49 (sha256 851459eb…). Items: `PREREG_kit41_c10_ITEMS.md` (2540c0c2). Everything was
fixed before any answer existed, including the split without the twin worlds.

## Runs

**Answers.** The RTX 3060 wrote them, in vi-ft-kits 00829ab, `results/kit41-c10-3060`:
- SHA256SUMS 0b213ed5…, 7/7 OK;
- each file has 80 rows with 80 unique ids, and all 80 end at `block_end`.

**Adapters.** The five kit40 adapters, unchanged. Their sha256 in `times.txt` equal the TASK's: run35 1483f832…, run35s43
c32395fc…, s44 dfca4c27…, s45 081513a5…, s46 d0d2a1c0….

**Scorer.** `research/philosophy/kit41/c10/score_c10.py` 4de7c1a5…, equal to the pin.
- It ran on 2026-12-07 at 07:30 UTC (date -u), on the CPU host, as a systemd scope with MemoryMax=6G, OMP=4 and `-B`.
- It ran twice. Both outputs are `c10_run1.json` = `c10_run2.json` = 7ae6210b…, exit 0, with empty stderr.
- Inputs: `SHA256SUMS` 6cece9b1…. Items: eval_c10.jsonl 2c7b950f….
- **Recount.** The coordinator downloaded the answers independently and ran the frozen scorer. The output was byte-identical
  (7ae6210b…). They also recomputed the exact McNemar p values. Confirmed.

## Tables

**H10, primary, paired by world (40 worlds).** A world-arm is right when every rewritten sentence in it is correct.

| Adapter | P right | Q right | P-only : Q-only | p (exact McNemar) | Verdict |
|---|---|---|---|---|---|
| run35 | 28 | 0 | 28 : 0 | 7.5e-9 | holds |
| run35s43 | 38 | 1 | 37 : 0 | 1.5e-11 | holds |
| s44 | 39 | 0 | 39 : 0 | 3.6e-12 | holds |
| s45 | 39 | 0 | 39 : 0 | 3.6e-12 | holds |
| s46 | 37 | 0 | 37 : 0 | 1.5e-11 | holds |

There are no missing answers and no answers that did not end at their block.

**The 119 rewritten sentences, by class.**

| Adapter | P | Q |
|---|---|---|
| run35 | correct 105, wrong_predicate 14 | substituted:polarity 111, omitted 3, wrong_predicate 3, correct 2 |
| run35s43 | correct 117, substituted:polarity 2 | substituted:polarity 116, correct 3 |
| s44 | correct 118, substituted:polarity 1 | substituted:polarity 118, omitted 1 |
| s45 | correct 118, substituted:polarity 1 | substituted:polarity 60, **omitted 46**, correct 13 |
| s46 | correct 116, substituted:polarity 2, omitted 1 | substituted:polarity 112, omitted 2, correct 5 |

- In P the untrained positive verbs are read well, as the design expected from C8. run35 is the weakest: in 14 of its P sentences it
  writes a wrong predicate.
- In Q, four adapters flip the polarity in 111–118 of 119 sentences.
- **s45 is different in Q.** It omits 46 sentences, where the others omit 0–3, and it flips 60. Omitting is A's weak prediction. It
  still loses all 39 P-only worlds. This is specific to the adapter and does not change the decision.
- Per verb, the full table is in the output. The flip appears with each of the five verbs in every adapter. The lowest share, apart
  from s45, is s46's "affirms" with 6 of 9.

**Spill-over: the unchanged sentences, correct / not correct.**

| Adapter | P | Q |
|---|---|---|
| run35 | 245 / 7 | 243 / 9 |
| run35s43, s44, s46 | 252 / 0 | 252 / 0 |
| s45 | 229 / 23 | 229 / 23 |

- The prefix does not spill over to the other sentences. P and Q are equal everywhere except run35 (245 against 243).
- **s45 has 23 incorrect unchanged sentences in both arms.** No other adapter has that many. Because P and Q are the same, these
  errors come from the adapter, not from the prefix. They are specific to the adapter and do not change the decision.

**Pre-named split: without the twin worlds** (21, 35 and 137; PREREG_kit41_c10_ITEMS).
- This is descriptive only.
- The frozen scorer ran unchanged on the 74 items of the remaining 37 worlds. The item file is 92f54ff5…, and both runs gave
  4fee7a8b… with empty stderr.
- H10 holds in 5 of 5 here too: run35 27 : 0, run35s43 34 : 0, s44 36 : 0, s45 36 : 0, s46 34 : 0.

## Reading

This is the pre-stated gate G1: **cue word (A)**.
- C8 left two explanations open for why untrained negative verbs were misread (3,069 of 3,220 sentences): (A) the reader takes the
  polarity from "against", (B) the reader has met too few negative verbs.
- C10 separates them for this phrase. With the verb, the facts and the gold all the same, putting "against" into a non-polar role
  flips the reading to `neg`.
- This fits the training data. Every negative fact sentence there contains "against", and no positive one does
  (RESULTS_kit41_c8, count_train_polarity.py).
- So the readers have learnt a shortcut: in this data "against" alone predicts the polarity.

C10 does not show that vocabulary (B) plays no part. It shows that "against" alone is enough to flip a well-read positive sentence.

## Proposal for the next step (not a plan; it needs its own prereg and the user's approval)

The frozen gate (PREREG_kit41_c10, "Gate") names the next candidate for G1: **a counterfactual training change in Kaushik's sense.**
- Negative fact sentences without "against".
- Positive fact sentences with a non-polar "against".
- Verbs from a blind sampler, filtered against C8's V/T.
- Tested on C8's V/T, plus kit40 L as a no-harm check.

Nothing is built or trained for it. It waits for the user's decision and for its own prereg.

It also has to be fitted to the queue and to the project rule of 06.12.2026: everything that can be code is code, and the model only
reads. That is a decision for the user and the coordinator. Two points bear on it:
- C10 concerns the reader, the very part that remains a model under that rule.
- kit42's reader-only arm is queued on the 3060 now.

## Limits

- **One phrase in one position, written by the author.** This is the title-level limit.
- **Five verbs, all untrained and all positive.**
- **Five adapters of one base model, all from kit40's recipe.** kit42's reader-only adapters are not tested here.
- **Many rewritten sentences make a world less likely to be right in both arms.** Pairing by world controls for this in the
  comparison, but not in the rates.
