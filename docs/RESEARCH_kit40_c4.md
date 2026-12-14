# kit40 C4, research step: why is a dropped author not followed? — sources, one measurement, one proposal with a gate

Written after RESULTS_kit40_c4 (626b0ede) and the coordinator's recount of its additions. Nothing here is registered. Every
number comes from a named script or source. What is not tested is called a hypothesis.

## The observation (RESULTS_kit40_c4, post hoc)

- A forced block with a **changed** atom (polarity flip, author swap) is followed in 305 of 320 pooled mut answers.
- A forced block with a **removed** author atom is followed in 6 of 80. The model keeps the world's verdict in 47 (stay), and
  gives another verdict in 27.
- In two s44 traces the duty step fills the author slot anyway: "s1: author s1 → no duty" (kit40c4:L:mut:153) and an author the
  block does not contain (kit40c4:L:mut:43).
- This rests on 8 worlds and one atom type. It is in-sample.

## One measurement: the training data never shows a statement without an author

`c4/posthoc/count_absent_slots.py` (895612b1…), run twice, output 44fc19f1… both times. Input: the kit35 stage-B training file
the kit40 adapters were trained on (`logic.train.jsonl`, sha256 863f6970…).

| Judge rows (Facts + Duty check) | subjects | without an `author` atom | without a `closed` atom |
|---|---|---|---|
| 1,990 | 9,858 | **0** | 1,512 (in 1,012 rows) |

- The kit40 eval items are the same: over all 320 items, 0 of 618 subject mentions lack an author atom (same script).
- So a statement without an author is **outside everything the adapters saw**. A statement without `closed` is common in
  training: the value check line "closed no" is trained 1,512 times.

## Sources (read for this note)

1. **Lanham et al. 2023, "Measuring Faithfulness in Chain-of-Thought Reasoning", arXiv 2307.13702.**
   - They test whether the answer depends on the reasoning by intervening on it, for example by adding mistakes and truncating it.
     C4 is that kind of intervention on the Facts block.
   - Their interventions replace or cut content. They do not separate a **changed** step from a **missing** one, so they say
     nothing about the split C4 found.
2. **Fu et al. 2025, "AbsenceBench: Language Models Can't Tell What's Missing", arXiv 2506.11440.**
   - Venue: the arXiv abstract page names none. The venue comes from the NeurIPS 2025 proceedings page, which lists the paper as
     "Absence Bench: Language Models Can't See What's Missing" in the Datasets and Benchmarks Track (note the different title):
     https://proceedings.neurips.cc/paper_files/paper/2025/hash/36b31e1bb8ecd4f4081686448e9eff2d-Abstract-Datasets_and_Benchmarks_Track.html.
     A fetch agent read that page (HTTP 200) for this note. Its venue line reads verbatim: "Advances in Neural Information
     Processing Systems 38 Main Conference (NeurIPS 2025) Datasets and Benchmarks Track DOI: 10.52202/085713-1277". The authors
     are the same six, and its abstract has the same 69.6 % F1 sentence.
   - Abstract: "even state-of-the-art models like Claude-3.7-Sonnet achieve only 69.6% F1-score with a modest average context
     length of 5K tokens."
   - Abstract, their explanation: "Transformer attention mechanisms cannot easily attend to “gaps” in documents since these
     absences don’t correspond to any specific keys that can be attended to." §5 calls this a hypothesis.
   - §4.2 "Marking omissions with placeholders": an explicit "<missing line>" marker raises F1, for example Claude-3.7-Sonnet
     66.9 → 83.3 and Llama-4-Maverick 40.2 → 62.1 (Table 5). The paper gives two different average gains, 41.9 % in §4.2 and
     35.7 % in the introduction. A bare underscore placeholder helps less.
   - Read from the arXiv HTML v1 up to about 40 % of the page, by a fetch agent working for the author of this note. Later sections
     were not read verbatim.
   - **Not recounted:** the coordinator confirmed the abstract's 69.6 % on the arXiv abstract page. The §4.2 / Table 5 numbers and
     the two average gains rest on this note's reading only.
3. **Xie et al. 2023/2024, "Adaptive Chameleon or Stubborn Sloth", arXiv 2305.13300 (ICLR 2024).**
   - Models accept coherent counter-evidence, but show "a strong confirmation bias" when the evidence also contains content that
     agrees with their memory.
   - The analogy is hypothetical. A forced block with one atom removed is mostly consistent with the prompt, and the prompt still
     states the removed author.
4. **Liu, Hsueh, Hsieh & Chen 2002, "Tests for equivalence or non-inferiority for paired binary data", Statistics in Medicine
   21(2):231–245, doi 10.1002/sim.1012.**
   - It gives Wald and RMLE tests for equivalence on paired binary outcomes.
   - Read from the abstract only, via its indexed records; the full text was not read. Its example: a symmetric margin of 0.15
     needs about 120 pairs.
   - Relevance: C4's McNemar design can say "holds" or "reverse", never "L and H are equal". "Equal" needs an equivalence test
     with a margin and a sample size fixed beforehand. C4's 40 worlds are below that example's size.

## Two explanations, and what separates them

- **Coverage (hypothesis A).** The trace has no trained form for a statement without an author. The model fills the slot from the
  prompt (stay) or from another atom (other). A missing atom that training does cover would then be followed.
- **Absence in general (hypothesis B, AbsenceBench).** A missing atom is hard to notice in any slot, trained or not.

| Mutation on worlds C4 did not use | A predicts | B predicts |
|---|---|---|
| swap:author (changed) | follow high | follow high |
| drop:author (absent, never trained) | follow low | follow low |
| drop:closed (absent, trained 1,512×) | **follow high** | **follow low** |

drop:closed separates A from B. swap:author against drop:author checks out of sample whether C4's in-sample split holds at all.

## Proposal: candidate C9, "absent vs changed slot" (needs the user's approval)

**Items.**
- 40 kit40 H worlds **not** used by C4, 10 per family, sampled with a fixed seed from the worlds that hold a `closed` atom. Of the
  120 unused H worlds, 59 hold one: F1 14, F2 11, F3 15, F4 19 (`count_absent_slots.py`).
- The L rendering only. C4 found no L/H difference it could decide, and rendering is not the question.
- Four forced-block items per world:
  - gold (the baseline);
  - drop:author;
  - drop:closed;
  - swap:author.
- The builder asserts that each mutation changes the seed solver's verdict and keeps the subject set, as in C4. A world where
  one kind has no such candidate is replaced by the next sampled world, and the replacements are counted and named.
- The family M stays sealed and is not touched.

**Answers.** The same forced-prefix script and five adapters as C4. That is 160 items per adapter, the same count as C4.

**Primary test (H9).**
- follow(drop:closed) > follow(drop:author), paired by world.
- Per adapter: exact McNemar with ≥ 10 discordant worlds; otherwise "not decided".
- Over adapters: C4's rule, so "holds" means ≥ 4 of 5.

**Secondary test.** follow(swap:author) > follow(drop:author), the same rule. This is the out-of-sample check of C4's split.

**Gate (stated before any answer).**
- **G1, the secondary test does not hold:** C4's split was in-sample and does not replicate. Stop; nothing is built.
- **G2, the secondary test holds and H9 holds:** coverage (A) is supported. The next candidate is a training change:
  - stage-B rows with statements that have no author;
  - an explicit trace line for that case, for example "s1: no author → no confirm duty". That line is a placeholder in
    AbsenceBench's sense (§4.2).
  - It would get its own prereg, with this C9 item set as its test.
- **G3, the secondary test holds and H9 does not:** absence in general (B). A single author line would not fix it. A placeholder
  for every missing slot is a larger format change and goes back to the user before any design.
- Anything "not decided": report it and stop. No fourth test is added afterwards.

**Process.** As for C4:
- the prereg is frozen before any answer, with a blind item check by an independent agent;
- the scorer is run twice and the coordinator recounts;
- no 3060 TASK without the coordinator's OK. The queue order C8 → C6 → C7 stands, so C9 would come after C7.

## Not proposed

- No equivalence re-test of C4's L-vs-H question. With the observed discordance it needs many more worlds than C4 had (Liu et al.
  2002's example: about 120 pairs for a margin of 0.15). It answers a question no later candidate depends on.

## Post hoc note, 03.12.2026: the trained count step disagrees with the seed when the author is missing (untested hypothesis)

Found while building C6 (PREREG_kit41_c6_AMENDMENT1). It was not looked for, and nothing below was tested on model answers.

- **The seed.** kollektiv 1.2.0 (`git archive v0.66.0`, `clingo_object/philosophy_kollektiv.py:12`):
  `counts(S, P, O) <= line(S, P, O, I) & author(S, A) & (I != A)`. An evidence line counts only if its statement **has** an author.
- **The trained count step.** The recovered code that wrote kit35's Count block (`research/philosophy/recovered_1_2_0/
  tool_result_kit8_60_86.txt`, line 11) is `ok = authors.get(s) != i`. It writes "counted" whenever the line's instance is not the
  author, so also when there is **no** author.
- In training the two never disagree, because no trained statement lacks an author (the measurement above: 0 of 9,858).
- On a drop:author block they do disagree: the seed counts none of the statement's lines, while the trained step counts them all.
  trace120 therefore refuses to write such answers (6 of the 7 drop:author C6 rows; diag_build_c6.py, vi-mcp-sr cfd4506f).
- **Hypothesis, sharper than A above.** A model that follows the trained format faithfully writes "counted" for those lines. Its
  totals then differ from the solver's, so its verdict cannot follow the forced block. That would explain drop:author's 6 of 80
  follows without any "absence" effect.
  - The hypothesis says the trace format has a **wrong** rule for the case, not only that it lacks a form for it.
  - It is checkable on the existing C4 answers without new data: in the 80 drop:author mut answers, do the Count lines say
    "counted" for the authorless statement's lines? Not done.
- **Consequence for C9.** G2's proposed trace line ("s1: no author → …") would replace exactly this step. drop:closed, C9's
  contrast, does not touch the count step: `closed` enters only through `absent_pos`/`absent_neg` (philosophy_kollektiv.py:17–18), i.e. the value step. So C9's H9 compares a wrongly trained count step with
  a correctly trained value step. That favours A, and it is a confound to state if C9 is approved.

### Checked on the existing C4 answers (03.12.2026, descriptive, before the C9 freeze)

`c4/posthoc/diag_authorless_steps.py` (561c3beb…) was run twice with byte-identical output fc6014ec…, stderr empty. It reads the 80
drop:author mut answers (8 worlds × L/H × 5 adapters) with no solver.
- **Two kinds of world.**
  - In 6 of the 8 worlds the authorless statement has lines in the forced block ("lines", 60 answers). There the dropped author
    changes the count.
  - In 2 worlds (153 and 156) it has none ("no lines", 20 answers). There only the duty step changes.
- **Count step, "lines" worlds.** In 58 of 60 answers every line of the authorless statement is written "counted", and its totals
  equal the trained rule, not the seed. In the other 2, no line is counted and the totals equal the seed.
  So the trained count rule is what the model writes. That is now an observation in these answers, no longer only a reading of the
  code. Whether it **causes** the missed follows is not shown: 4 of the 58 answers still follow, because the wrong count does not
  always change the verdict.
- **Duty step, all 80 answers.** Every answer writes an author line for the authorless statement. It never writes one without an
  author:
  - the dropped author, which now appears only in the prompt: 47;
  - another name: 18;
  - another instance of the block: 12;
  - the statement itself ("author s1"): 3.
- **The 47 "dropped author" answers are exactly the 47 "stay" answers** (RESULTS_kit40_c4: stay 47 of 80). Every stay answer
  restores the prompt's author in the duty step, and no answer that restores it does anything else.
- **What this changes for C9.** A drop:author block breaks up to **two** trained steps:
  - the count step, which is mis-trained for an authorless statement with lines;
  - the duty step, which has no trained form for a missing author, so the model takes the author from the prompt.
  A drop:closed block touches one step, the value step, through `absent_pos`/`absent_neg`. That step has a trained form for
  absence ("closed no", 1,512 times).
- This is descriptive and post hoc, on 8 worlds of one sample. It is not a test.
