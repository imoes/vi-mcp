# A teacher's token probabilities for a small model that writes logic: night distillation

*Working paper. Version 4, 2026-12-08. It is kept current: each teacher night and each student result goes in once it has been recounted (§9).
Step-by-step guide: `DISTILLATION_SKILL.md` (not in the public repository). Companions: [FINETUNING_PAPER.md](FINETUNING_PAPER.md),
[LLM_FROM_SCRATCH_PAPER.md](LLM_FROM_SCRATCH_PAPER.md) (branch llm-from-scratch), [DIVISION_OF_LABOUR_PAPER.md](DIVISION_OF_LABOUR_PAPER.md).*

*Marks: **measured** = our own measurement; **recounted** = counted again by a second session; **B** = read in the cited source; **H** =
hypothesis. Every number's file is in §8.*

## Summary

**The plan as designed cannot work, and we found out before training a student.** The teacher does not know our notation. A student that followed it
as planned, perfectly, would write almost no training text right: 0 % of the translations and programs, 0.3 % of the derivations (§3.7).
No student has been trained, so this paper makes no claim about distillation in general. It reports the teacher half and this check.

- **Stored so far:** Qwen3-4B has read 54.2 million tokens of our training text and stored its 256 most likely next tokens at
  14,330,837 positions. That is 182,123 of 245,000 records (74 %). No stored row fails the validity check.
- **Nearly half of the records are repeats**, a mistake in our record list. Counted as distinct texts, 117,616 of 135,000 are done (87 %).
- **The repeats test the GPU for free:** 64,506 of 64,507 repeated computations are bit-identical. One is not (§3.6).
- **256 tokens are enough here:** they hold 99.2 % of the teacher's probability on average.
- **A small vocabulary is not obviously enough:** 5.4 % of the probability, and 34 % at the 95th percentile, falls on tokens our training
  text never uses. This decides how a very small student must be built, and it is untested.
- **The practical obstacle is sharing a GPU.** Eleven of twelve teacher runs were stopped because the teacher slowed the models served
  beside it. The twelfth ran for seven hours, until one of those models began to output NaN. The cause is open (§3.5).

## 1 Question

Does a small model learn to translate text into logic programs better if it sees, at every token, how likely a larger model finds each next
token, instead of only which token comes next?

The students are to be small enough to train at home: a model from scratch and Qwen3-0.6B. A logic solver checks what they write, so the
outcome can be counted without a judge model. The recipe follows Apertus-v1.1 (B, §5): the teacher's top 256 tokens, and a loss of 90 %
KL divergence and 10 % cross-entropy.

## 2 Method

### 2.1 Teacher and student must share the tokenizer

A teacher probability belongs to a token number. If the numbers mean different tokens in the student, training runs without an error and learns
nonsense. So the condition is that both tokenizer files are byte-identical.

- **Qwen3 0.6B, 4B, 8B and 14B share one file** (sha256 aeb13307…; measured).
- **Newer, stronger models do not qualify.** Qwen3.5-35B-A3B numbers 248,320 tokens against 151,936, and only 281 of Qwen3's 151,643 base
  tokens keep their number (measured). Qwen4-35B-A3B also has 248,320. Such a model can teach only through text that a program has checked (§6).

### 2.2 What the teacher does

- **Teacher:** Qwen3-4B, revision 1cfa9a72…, in bf16. The 8B was the first choice; while loading it took the host's free memory from 39.7 to
  14.8 GiB, and the memory guard stopped it.
- **Text:** 245,000 training records in eight files named by sha256, 72.9 million tokens: 201,000 translation records and 44,000 from the clingo
  reasoning experiments. No evaluation data.
- **Correction, 2026-12-08: only 135,000 of the 245,000 records are distinct.** The files were built for separate arms of earlier experiments and
  overlap (one is another with a fifth of its rows replaced; two contain two others). We had not checked this.
- **Order:** shuffled with a fixed seed, so a finished prefix is a fair sample of the whole.
- **Stored per target token:** the 256 most likely token numbers with probabilities, the remaining mass, and the mass on tokens outside the
  2,117 that occur in our text.
- **Frozen** before the first stored value (commit 3d1b80f2), with four named amendments since (§3.4).

### 2.3 What the student will learn from

    loss = 0.9 · KL(teacher ‖ student) + 0.1 · cross-entropy

The 256 stored tokens are 256 classes, and all others together are one more class that carries the remaining mass. The probabilities are never
rescaled to sum to one: that would tell the student that everything else is impossible. The code passes its self-test; no model was trained
with it.

### 2.4 The comparison (a draft, not frozen; overtaken by §3.7)

- **Two arms** from the same start, with the same records, steps and seeds: cross-entropy only, and the loss above. Ten seeds each.
- **Measure:** items of a new blind set answered exactly, or correctly declined. Test: McNemar per seed, then one exact test over the seeds.
- **Distillation fails** if its gain is below the smallest difference the test can detect, or it is ahead in fewer than 6 of 10 seeds, or its
  wrong answers rise by more than 2 percentage points.

**A risk for the from-scratch student.** On this very translation text, a 5 M model trained from scratch by plain learning wrote 0 of 1,000 test items
exactly, in three seeds (DIVISION_OF_LABOUR_PAPER.md §2.13). Another, trained on the reasoning records, kept 1–12 of 100 held-out derivations
valid (§2.11.2 there). If both arms stay near zero, the comparison says nothing. Qwen3-0.6B is therefore the better first student. It also keeps
the full vocabulary, so the open question of §3.3 does not arise for it. This is a proposal; the user decides.

**A departure from the draft:** it wanted the blind set frozen before the first teacher value was stored. That did not happen; the blind set does
not exist yet. The teacher reads only the named training files, so it cannot have seen the set. But whoever writes it can now know the teacher's
statistics. The set has to be frozen before any student is trained.

## 3 Measurements so far

### 3.1 Is the teacher's arithmetic good enough?

The GPU computes in bf16, about 16 times faster than in fp32 (about 2,080 against 125–130 tokens per second). We compare it with an exact fp32
calculation on the CPU.

| measure | limit | confirmation, 1,080 positions | start of the pass, 1,619 positions |
|---|---|---|---|
| KL divergence from fp32, 95th percentile | ≤ 0.005 nats | 0.0020 | 0.0015 |
| summed probability difference in the top 256, 95th percentile | ≤ 0.10 | 0.052 | 0.045 |
| same most likely token | ≥ 95 % | 98.1 % | 99.1 % |

**The limits replaced an earlier criterion that bf16 had failed.** The earlier one weighed all 256 tokens equally, including those with almost
no probability. The new limits were chosen after seeing one record. That record does not count; both columns come from others.

### 3.2 What is stored

| | records | target positions | tokens read |
|---|---|---|---|
| until 2026-12-07 (11 runs) | 17,691 | 1,392,419 | 5,274,777 |
| night of 2026-12-07 (1 run) | 164,432 | 12,938,418 | 48,917,740 |
| **together** | **182,123** | **14,330,837** | **54,192,517** |

Every row passes the check for NaN, total mass, order, flat rows and impossible token numbers. The largest error of a row's total mass is 0.0004.
A second session recounted files, positions and bad rows with its own program; the tokens read are summed from the run reports. The check finds
broken numbers; it cannot find values that are wrong but plausible. §3.6 can, for the texts that were read twice.

### 3.3 What the stored rows say

| over 14,330,837 positions | mean | 95th percentile |
|---|---|---|
| probability of the most likely token | 83.9 % | – |
| probability outside the top 256 | 0.78 % | 5.7 % |
| probability on tokens our training text never uses | 5.4 % | 34 % |

- **Top 256 suffices by a rule fixed before the probe:** it would have been replaced by sampled tokens above a mean of 2 % or a 95th
  percentile of 10 % outside.
- **The last row is a design problem for a student with a trimmed vocabulary.** Keeping only the 2,117 tokens of our text makes a from-scratch
  student much smaller, but the teacher often prefers a token that student cannot write. The options are the full vocabulary or one class
  "other".
- The teacher is already sure of most tokens. **H:** the gain, if any, comes from the minority of positions where it is not.

### 3.4 Running beside other models: speed, stops and amendments

The GPU also serves two chat models. The teacher reads about 2,000 tokens per second at night and 1,050–1,250 by day.

| when (UTC) | runs | records | ended by |
|---|---|---|---|
| 2026-12-05, 20:36–21:24 | 4 | 7,040 | the other models' first word took more than twice as long as on an idle host, four times |
| 2026-12-06, 09:13–09:45 | 3 | 2,387 | the same, after 6, 3.5 and 1 minutes; the coordinating session then halted it |
| 2026-12-07, 00:00–00:51 | 4 | 8,264 | the same, four times |
| 2026-12-07, 17:00 to 12-08, 00:07 | 1 | 164,432 | NaN in one of the other models (§3.5) |

**A limit taken from an idle host cannot be kept by a job on the same GPU.** The user therefore switched the waiting-time limit off in booked
night windows. In the long night the median wait for the first word rose from 0.07 to 0.28–0.54 s on one model and from 0.06 to
0.12–0.15 s on the other; the longest single waits were 12 s and 38 s.

The four amendments change when the teacher stops, never what it stores: A1, night windows; A2, no waiting-time limit in them; A3, two added stops
(bad teacher rows, and a served model with NaN); A4, a threshold of an existing guard adapted to a changed server setting.

### 3.5 The NaN incident of 2026-12-08: cause open

At 00:07:34Z the probe that A3 had added found that one of the two served models, a 35B model, returned only "////////////" and no valid
log-probabilities. The teacher stopped itself, as designed. The last healthy probe was one minute earlier, after 427 in a row.

- **Our rows look clean:** the 211 files written after that last healthy probe hold 16,931 positions, none bad, with the same statistics as the
  5,000 files before.
- **It came and went for hours with the teacher off** (off since 00:07:39Z): signs at least until 04:52Z, a suspect stretch at 07:35Z, and an hour
  in between without any. The server was then restarted.
- **Load alone does not explain it.** At 22Z the same server, with the teacher running, was slower (median 7.5 tokens per second, against
  about 12–15 at the fault) and stayed healthy.
- **It is older than the teacher:** that server had shown the same fault on 2026-11-09 and 2026-12-03, before any teacher run.

So the teacher is not needed for the fault. Whether it makes the fault more likely is open.

### 3.6 Does the GPU compute the same thing twice?

Because of the repeats, the teacher computed 64,507 texts again, minutes or hours apart. **64,506 results are bit-identical. One is not.**

- The two results (2026-12-07, 19:22:34Z and 21:14:21Z) agree exactly for the first 65 of 100 positions and differ at all of the last 35. That is how
  a single wrong value spreads in a model that reads from left to right. The most likely token is the same everywhere, and its
  probability differs by at most 0.019, about the size of bf16 rounding (§3.1). Which of the two is wrong is unknown.
- **For the students it does not matter.** It is one text, and the difference is small.
- **For the incident of §3.5 it may matter (H):** it is a first sign that this GPU can compute wrongly without any error message, in another program
  than the one that showed NaN. One event does not show a common cause.
- Of the 211 files written around the incident, 144 have a repeat elsewhere, and all 144 are bit-identical to it.

A second session recounted this with its own program. (Version 2 said 33 of 35: it had compared the probabilities only, not the token numbers.)

### 3.7 Does the teacher know the right answer? No

A second session suggested this check. Its reading was fixed and committed before counting (docs/PRESTATED_GOLD_CHECK.md, e2d0e26a).

**The argument.** A student that fits `0.9 · KL + 0.1 · cross-entropy` perfectly gives each token 0.9 times the teacher's probability, plus 0.1 for the right
token. So its favourite is wrong wherever the teacher prefers another token by more than 1/9. An output counts only if all of it is right. The
**ceiling** is the share of training texts without any such position. For plain learning it is 100 %. Below 50 % was fixed as "pointless as
planned".

| over 117,616 distinct texts | translation | program | derivation |
|---|---|---|---|
| texts | 90,554 | 10,843 | 16,219 |
| **ceiling of the planned loss** | **0.0 %** | **0.0 %** | **0.3 %** |
| the same without the first token | 0.0 % | 0.0 % | 10.3 % |
| teacher's favourite is right, tokens that carry the answer | 70.2 % | 90.3 % | 86.5 % |
| teacher's favourite is right, notation | 72.2 % | 77.0 % | 56.8 % |
| teacher's favourite is right, first token | 0.0 % | 0.0 % | 8.6 % |

- **Pointless as planned, in all three families.** The better the student learns this loss, the more it copies the teacher's wrong guesses.
- **The cause is the set-up.** Qwen3-4B read our texts as plain text, without an instruction or an example, so it cannot know that an answer in our
  notation follows. But leaving out the first token does not help, so a few words of instruction may not be enough.
- **It is not ignorant:** its favourite is right at 70–90 % of the tokens that carry the answer, so the second rule, below 50 %, does not apply. An output of
  about 70 to 135 tokens needs all of them.
- **A smaller weight is no easy way out.** At 0.6 the ceilings are 0.0, 0.2 and 20 %. At 0.5 and below they are 100 % by construction, whatever the teacher
  says. That does not show that such a teacher helps.
- **This is the optimum of the loss on the training texts,** not what a short training reaches. A student may gain on the way there; we have no
  reason to expect it.

**What would have to change (H):** a teacher that has first been trained on the task. Minitron's "teacher correction" is such a step (§5). Any new teacher
should pass this check on a sample of some hundred texts before it reads everything. Ours took eight hours of GPU time to learn what a hundred
texts would have shown. Why we do not propose to do this now: `PROPOSAL_TRAINED_TEACHER.md` (not in the public repository).

**What this refutes and what it does not.** It refutes this loss with a teacher that never learned the task and read the text without an instruction. It does
not refute distillation, nor this loss with a teacher that knows the task. The stored rows stay as data, for example for §3.6, but they are no basis for claims about
our task.

A second session recounted this with its own program and reads it the same way. It finds 0.23 % instead of 0.27 % for the derivations, because it also
bounds a right token outside the top 256 by the smallest stored probability.

## 4 What is not there yet

0. **A plan that can work** (§3.7). The points below assume one.
1. **Any student.** Neither arm of §2.4 has run.
2. **The blind set** and the frozen registration of the comparison.
3. **The remaining 62,877 records**, of which 39,509 repeat a finished text. About 2.7 hours at the night's speed, or 1 hour without the repeats
   (estimates).
4. **The vocabulary decision** of §3.3.
5. **A check of the bf16 arithmetic late in a run.** Both checks of §3.1 were made before it.

## 5 Related work (B)

| source | what it says | how far read |
|---|---|---|
| Apertus-v1.1, arXiv 2605.29128v2 | Students of 0.5B, 1.5B and 4B from an 8B teacher; top 256 tokens, 90 % KL and 10 % cross-entropy, 1.7 trillion tokens. It does not state the direction of its KL | in full |
| Gemma 2, arXiv 2408.00118 | A 2B model after 500 billion tokens: 60.3 without and 67.7 with distillation from a 7B, averaged over three benchmarks (Table 6) | the sections on distillation |
| Gemma 3, arXiv 2503.19786 | Samples 256 tokens by their probability instead of taking the top 256; in short training a smaller teacher was better (§5.4, curves only) | the sections on distillation |
| Sparse Logit Sampling, arXiv 2503.16870 | Storing only the top tokens is biased. The top 3 to 25 were worse than no teacher (loss 3.04–2.82 against 2.81), the top 100 and 300 better (2.77, 2.76; Table 1) | the method and Table 1 |
| Minitron, arXiv 2408.11796 | Fine-tunes the teacher on the distillation text first ("teacher correction") | the method and Table 1 |
| Qwen3, arXiv 2505.09388 | Its small models were themselves distilled: first on teacher answers, then on-policy from a 32B or 235B model (§4.5) | the section on distillation |
| GKD, arXiv 2306.13649 | On-policy distillation, on the student's own texts, beats fixed texts | abstract and introduction |
| MiniLLM, arXiv 2306.08543 | Reverse KL, so that the student does not overrate what the teacher finds unlikely | abstract and introduction, skimmed |

- **Why top 256 and not sampled:** it is the recipe we follow, and little mass lies outside (§3.3). The remaining mass as its own class is our
  way to limit the bias; **H**, not tested.
- **Why not on-policy:** it needs the teacher during training, and it is the likelier winner by GKD and Qwen3. Ours is the cheaper first step: the
  teacher reads once, and every student can reuse it.
- **All these runs are far larger than ours** (billions of tokens and more, against 73 million). None shows what to expect at our size.

## 6 Neighbouring experiments in this project

These use a large model as a teacher in other ways. None is evidence for §1.

| experiment | what the teacher gives | state |
|---|---|---|
| Reading with an 8B teacher (goal Z1) | a better reader, used directly at answer time | **failed:** 290 of 400 questions, 72.5 %, 80 % required; route closed on 2026-12-08 |
| Rule search with a teacher (goal Z2) | sample programs before the search | **failed:** 26 and 27 of 40 tasks, 35 required; goal stopped on 2026-12-08. *Corrected 31.12.2026:* the user reopened Z2 on 2026-12-10; on 2026-12-31 its old goal was not met and the user changed the goal to coverage, so it is open; it was pursued by another route, sound prunes without a teacher (DIVISION_OF_LABOUR_PAPER §2.16). *Corrected 02.01.2027:* no longer open. Without a teacher, Z2 is met under the changed goal, exactly at the bar (35 of 40 fresh blind tasks solved); the old goal stays not met (DIVISION_OF_LABOUR_PAPER §2.16) |
| Solver-checked wordings (goal Z12) | many wordings of the training problems, kept only if the solver confirms them | **met its criterion:** 598, 589 and 582 of 600 deep problems in three seeds, against 358, 354 and 318 with few wordings. On 80 newly written wordings it falls to 71–77 %. More text plus checking, not probabilities |
| Feedback to the memory's hint router | grades of how useful each shown hint was; the router learns them by KL | registered twice. The offline test proved unusable before any data (its estimator covered 167 of 200, 180 required); the online test is registered, not started |

So far the only measured gain came from text that a program had checked. A fair later test would put both kinds of teaching side by side.

## 7 Limits

- One teacher, one GPU type, one kind of text: narrow, synthetic, 2,117 different tokens. Statistics such as §3.3 will differ on ordinary prose.
- Where the teacher is wrong, the student learns the error (§3.7). Unlike in the text route, no solver checks a probability.
- The fp32 comparison covers 2,699 positions of 14 million.
- The repeats give some texts more weight. Both arms would share this, but the registration has to say whether students train on distinct texts.
- The students' text is the text of earlier experiments, so a gain may not carry over to other text.

## 8 Where each number comes from

Branch night-distill; "store" is the local data store, files named by sha256.

| numbers | source |
|---|---|
| teacher, text, order, what is stored, 8B load, switch rule, amendments, runs until 2026-12-07 | research/night_distillation/FROZEN_TEACHER.md (3d1b80f2; amendments e818d893, b99a7e84, 382db093, 335bf637 and 9402c2a6) |
| fp32 speed, the earlier criterion, the limits | research/night_distillation/NUMERICS_CRITERION.md (6c3dab12) |
| confirmation, 1,080 positions | FROZEN_TEACHER.md; store: probe run 2026-12-05T17:09Z, check.json |
| start of the pass, 1,619 positions | store: check.json, 2a91fd4d… |
| 72.9 million tokens, 2,117 tokens, tokenizer comparison | store: stage-0 notes of 2026-12-05; the 4B's file in FROZEN_TEACHER.md |
| §3.2, §3.3 | store: validate_20261208.json, 861ca91e…; twelve run summaries, the last a812f59d…; list of all 182,123 files, SHA256SUMS c383591a… |
| §3.4 waiting times, §3.5 | store: latency.log and health.log of the run of 2026-12-07T17:00Z; the model server's log, read 2026-12-08T09:16Z (not kept in the store); earlier faults from the project's incident notes |
| distinct texts, repeats, §3.6 | research/night_distillation/record_duplicates.py, run 2026-12-08T09:53Z on the store |
| §3.7 | store: gold_check_20261208.json, b4f0f8a1…; research/night_distillation/gold_check.py (e2d0e26a) |
| student loss | research/night_distillation/student_loss.py (33631b12) |
| Z1 | RESULT_Z1_levers.md, branch z1-levers, 4149bce0 |
| Z2 | RESULT_Z2_HY.md and RESULT_Z2_TR.md, branch sr-binder, 32b8ce4f; Z2_CLOSED.md, 3a222a1b |
| Z12 | RESULT_Z12_L1.md, branch clingo-think, 32267ce9; the 80 wordings: RESULT_Z12_L1_A2.md |
| router | PREREG_FEEDBACK_DISTILLATION.md acf73948, RESULT_DISTILLATION_ESTIMATOR_FIXTURE.md ca48f64e, PREREG_DISTILLED_ROUTER_AB.md 53d94c78, branch distill-ab |

## 9 Changes

- **2027-01-02:** §6, the Z2 row: "so it is open" no longer holds. Z2 is met under the goal changed on 2026-12-31, exactly at the bar,
  by a route without a teacher; the old goal stays not met (DIVISION_OF_LABOUR_PAPER §2.16; RESULT_Z2_L3_FRESH, branch
  sr-z2-w2n-hard, 6c8365eb). The teacher result is unchanged.
- **2026-12-31:** §6, the Z2 row: "goal stopped on 2026-12-08" was no longer the whole state. The user reopened Z2 on 2026-12-10; on
  2026-12-31 its old goal was not met and the user changed the goal to coverage, so it is open (DIVISION_OF_LABOUR_PAPER §2.16; Z2_CLOSING, branch sr-z2-w2n-hard, 60dde9f7). The teacher result is unchanged.
- **2026-12-08, version 4:** §3.7 recounted; what it refutes and what it does not. The limit of the Z12 result added (§6).
- **2026-12-08, version 3:** §3.7, the check that ends the plan as designed. §3.6 recounted and corrected (35 differing positions, not 33).
- **2026-12-08, version 2:** the counts of §3.2 are recounted. New: only 135,000 of 245,000 records are distinct (a mistake of ours); §3.6; the risk for
  the from-scratch student (§2.4).
- **2026-12-08, version 1:** first version. Teacher at 182,123 of 245,000 records; no student.
