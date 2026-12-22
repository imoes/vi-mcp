# PREREG CT Z12 lever 1: training on many verified wordings, with a seed-0 gate

Status: **FROZEN** when its sha256 is in PREREG_CT_Z12_L1.sha256 and committed, together with CODE_Z12_L1.sha256 (z12_pool.py,
z12_l1_data.py, test_z12_pool.py), before the first teacher call. Draft PREREG_CT_Z12_L1_DRAFT.md (sha a020fd28…, clingo-think
971ac442) checked by the coordinator 2026-12-04 08:58Z ("the design is fine"). Family 4 (§3) is part of this text.
- **Teacher:** /qwen27b, booked by the coordinator 2026-12-04 13:00–15:30Z (hard stop 15:30Z; otherwise the next free day window),
  one request in flight, thinking off, no token cap. Despite its alias "qwen3.8-27b", /v1/models reports 176,943,899,520 parameters
  (read 09:04:47Z, and by the coordinator 09:05:14Z): the 177B Qwen3.8 Flash Next (IQ4_XS, VI insight:e3474a73).
- **Second model family for verification:** none available on our hosts (/qwen35b is the same family). Clingo is the verifier of
  record; the self-confirmation risk stays named (§10).
- **Training code:** the runner and the gate script of the GPU part are frozen in CODE_Z12_L1_RUN.sha256 before the gate job. They
  only call the frozen S2 code (s2.py train / eval / audit) on the lever-1 data directory and apply §6. No rule here changes.
- **Data:** DATA_Z12_L1.sha256 (the data directory of z12_l1_data.py plus audit.json) is committed before the gate job.

**Changes from the checked draft (made before any teacher call, no data seen):**
- §4 is now exact (prompts, sampling, seeds, placeholder rule, stop list and lexicon as in z12_pool.py; equivalence as below).
- The placeholder rule requires the same set of placeholders as the family-0 sentence, each at least once. Family 0 itself uses
  {A} and {R} twice in the inverse sentence, so "as often as" would have rejected valid wordings.
- The generation prompt avoids every held-out word. A test found that the first prompt text contained "often", a word of family 4.
- Training wording is applied by replacing each S2 item's problem text inside its rows, so items, facts, gold programs,
  derivations, masks and reports stay byte-identical to S2. All 32,000 rows of train_D, train_G and train_GR contain their item's
  problem exactly once (checked 04.12.2026).

## 1. Question and goal

Goal Z12 (GOALS.md, row Z12, user decision 04.12.2026): C1 ≥ 0.80 on fresh family-D items **including phrasings unseen in
training**, C1 > the prose arm at equal training (exact McNemar), and ≥ 0.70 at depth 5–7.

Does training the program arm on many more wordings of each rule form, each wording kept only if the solver confirms its meaning,
let Qwen3-0.6B + LoRA read a phrasing family it has never seen?

Basis (exploratory, recounted 04.12.2026; RESEARCH_Z12_2026-12-04.md):
- In CT-S2 the program arms read the three trained wordings perfectly at depth 7 (testT7 600/600).
- They copied the held-out inverse wording ("Turning an {A} arrow around gives an {R} arrow.") without the argument swap in 204 of
  207 clauses in every GR seed.
- Without the inverse items, GR's first try scored 0.939 / 0.765 / 0.716.

## 2. What stays as in CT-S2 (PREREG_CT_S2.md, setting c2)

- The item generator (s2_data.py), its 12 entities, predicates, link forms, distractors and decoys, depth only in the facts; the
  10,000 training items (seed "ct-s2:s2:train") and the repair rows of GR. Only the English wording of rules, target and question
  changes (§4).
- The recipe: Qwen3-0.6B + LoRA, fp32, r 16 / α 32, lr 2e-4, one epoch, effective batch 16, activation checkpointing, Amendment 3
  OOM handling. Greedy decoding. Per-call budget = 2 × the longest gold target of the arm (targets are programs or derivations;
  they do not change with wording, so the budgets stay as in S2's audit.json unless the audit shows otherwise).
- Scoring: s2_score with Amendment 2 (G/GR semantic with differential testing on 20 fact sets; D trace-valid).
- C1 = GR's first try plus up to 2 repairs with the item's own report (S2 "info"). If lever 2 is frozen before this run, its vote
  is reported next to C1, descriptively.

## 3. Phrasing family 4 (new held-out family; frozen with this text)

Written 04.12.2026 before any paraphrase exists. Checked by script against s2_data.py on 04.12.2026: its words come from the reading
line ("step", "leads"), from function words of families 0–2, from "each" and "something" (which family 3 also uses), and from content
words none of families 0–3 uses (e.g. "wherever", "taking", "lands", "opposite", "direction", "trip", "begins"). "each" and
"something" are on the stop list of §4, so the lexicon filter does not drop every pool sentence that uses them.

| slot | family 4 |
|---|---|
| plain | Wherever {A} leads, {R} leads too. |
| join | Taking an {A} step and then a {B} step makes an {R} step from the first place to the last. |
| filter | An {A} step that lands on something {C} is an {R} step. |
| inv | Each {A} step, taken in the opposite direction, is an {R} step. |
| union | {R} leads wherever {A} leads and wherever {B} leads. |
| neg | An {A} step that does not land on something {C} is an {R} step. |
| target (reach) | An {T} trip begins with exactly one {L1} step and may go on with {L2} steps as often as wanted, also never; it goes from where it begins to where it stops. |
| question | Question: which {C} thing can {A} get to by an {T} trip? |

Before freezing, s2_data's own checks run on family 4: every sentence renders, clingo confirms uniqueness and depth, and a
hand check per slot confirms the intended clause. Family 3 stays as in S2.

## 4. The wording pool (training only; z12_pool.py)

**Slots.** The 8 slots are the six link forms, the target (reach) and the question.

**Generation.**
- Per slot, 6 calls with seeds sha256("ct-z12-l1:pool:<slot>:<call>")[:8]. Sampling: temperature 0.7, top_p 0.8, top_k 20 (the
  Qwen3 model card's non-thinking values).
- Each call shows the slot's family-0 sentence and its gold clause(s), filled with example names. It asks for 10 different
  sentences with the same meaning that keep the placeholders. The prompt text is in z12_pool.gen_prompt.
- Families 1–4 and the reading line are not shown.
- Lines are de-numbered and de-duplicated.

**Filters, in this order (each drop counted with its reason):**
1. Placeholders: the same set as the family-0 sentence, each at least once. No variables X / Y / Z, no ":-", no brackets. A
   question must start with "Question:" and end with "?".
2. The held-out lexicon: every content word of families 3 and 4 that does not occur in families 0–2 (31 words, listed in
   pool.json). Content words are lower-cased words outside the stop list in z12_pool.STOP, which includes "each" and "something".
3. A content-word bigram shared with any family-3 or family-4 sentence.

**Verification.**
- One more call per remaining sentence: greedy (temperature 0), with its own seed and a fresh context.
- The prompt shows the S2 reading line and the sentence filled with fixed names (A=p1, B=p2, C=q1, R=s50, T=s60, L1=s51, L2=s52;
  for the question A=e1). It asks only for the clingo rule(s).
- The sentence is kept only if the returned rules give the same extension of the head as the gold clauses on 20 random fact sets.
  - The fact sets are seeded by the slot and the code.
  - Given relations must not be redefined.
  - A clingo error or an empty reply rejects the sentence.

**Minimum.**
- Each slot needs ≥ 15 kept sentences.
- Otherwise that slot gets 6 more calls once, seed tag "ct-z12-l1:pool-regen".
- If it is still short, the slot keeps what it has, and the shortfall goes to the coordinator before training, who decides.

**Training wording (z12_l1_data.py).**
- For every S2 training item, each rule, target and question sentence is drawn again from the slot's families 0–2 plus its kept
  sentences. The seed is random.Random("ct-z12-l1:wording:<id>"), and the draw is uniform.
- The item's problem text is replaced inside its D, G and GR rows. Items, rows, epochs and compute are those of S2.

## 5. Arms and test files

- **GR-P:** GR's recipe on the pool-worded rows.
- **D-P:** D's recipe on the pool-worded rows. This is the prose arm at equal training.
- Seeds: 0 (gate), then 1 and 2.
- Test files, 600 items each, setting c2:

| file | depth | wording | role |
|---|---|---|---|
| testD7F4 | 7 | family 4 | **primary**: unseen phrasing (item seed "ct-z12-l1:testD7F4", setting c2, distribution main) |
| testD5F4 | 5 | family 4 | depth 5 for the Z12 depth condition (seed "ct-z12-l1:testD5F4") |
| testD7 | 7 | family 3 | S2's held-out file, unchanged (contains the 188 inverse-link items) |
| testT7 | 7 | families 0–2 | regression guard on trained wordings |
| testI | 1–3 | families 0–2 | learning guard |

## 6. Gate after seed 0 of GR-P (about 3 h; nothing else is trained before it)

The full run (§7) starts only if both conditions hold in GR-P seed 0:
- (a) C1 on testD7F4 ≥ 0.70 (420 / 600);
- (b) the inverse clause is written correctly in ≥ 50 % of the link-inverse clauses of testD7, counted by
  z12_failure_anatomy.py's rule.

Guards:
- testT7 below 0.95 or testI below 0.5 marks the run as damaged (reported, and the gate fails).
- If the gate fails, the lever stops and the falsifier (§8) is reported.

## 7. Full run and hypotheses (seeds 1–2 of GR-P, seeds 0–2 of D-P)

All hypotheses below hold only if seed 0 holds and seeds 1 and 2 point the same way. Holm applies over H1–H2.
- **L1-H1 (primary):** testD7F4, GR-P C1 > D-P trace-valid. Paired by item, exact two-sided McNemar.
- **L1-H2:** testD7, GR-P C1 > GR (CT-S2, same seed) C1. McNemar. This tests whether the pool helps on S2's own held-out family.
- **Z12 criterion, as the goal states it (reported, not Holm-adjusted):** all four conditions must hold:
  - C1 ≥ 0.80 on testD5F4 ∪ testD7F4 (1,200 items) in seed 0;
  - C1 ≥ 0.70 on each of testD5F4 and testD7F4;
  - L1-H1 holds;
  - seeds 1 and 2 reach ≥ 0.70.
- **Mechanism (descriptive):** correct inverse clauses on testD7 and testD7F4; z12_failure_anatomy counts on the new files;
  score per link form.

## 8. Falsifier (stated now)

The idea is refuted for 0.6B and 10,000 rows if either holds:
- GR-P seed 0 copies ≥ 50 % of the link-inverse clauses unswapped on testD7;
- GR-P seed 0 has C1 < 0.70 on testD7F4.

The reading would be that varied verified wordings at this size and budget do not teach unseen wordings of argument order. Model
size (lever 3) is then the remaining variable.

## 9. Compute and schedule

**RTX 3070 only, day window 06:00–21:30Z.** The vision server is stopped and restarted as the S2 runner does. Each job has its own
watchdog.

**Teacher.** 48 generation calls plus at most about 480 verification calls, plus a reserve for one regeneration: about 530–580
calls. Schätzung 1.5–2 h at the recorded 10.9–14.9 tok/s (VI insight:e3f2a485). Booked window: 13:00–15:30Z on 04.12.2026.

**GPU (Schätzung from measured S2 jobs, training plus evaluation of five files: GR 10,591 and 10,742 s; D 12,565 and 13,051 s).**
Five test files again, two of them new, so the time per job is about the same.

| step | jobs | time |
|---|---|---|
| gate | GR-P seed 0 | about 3 h |
| full run | GR-P seeds 1–2 | about 6 h |
| full run | D-P seeds 0–2 | about 10.5 h |
| **total** | | **about 20 GPU h** (two day windows after the gate) |

**Disk.** About 40 MB per adapter. The host's data disk had 32 GB free on 04.12.2026.

## 10. Limits and named risks

- The teacher writes and verifies with the same model. Equivalence is checked by clingo, but the verifying formalisation can share
  the teacher's misreading (a self-confirmation risk). No second model family is available on our hosts (§ Status), so clingo on the
  teacher's formalisation is the only check.
- The pool is written from family 0. Wordings that only make sense in context (like "around") may be under-represented. That is
  what the falsifier tests.
- Family 4 was written by the CT session, which knows family 3 and the S2 failures. This is a named risk of a lexicon tailored to
  the known failure. The filter keeps the pool apart from family 4, not family 4 apart from the author's knowledge.
- BabyLM (the Z1 strand's reading of the 2026 call, arXiv 2602.20092 §4.1, not verified here): text generated by a teacher counts
  against the data budget of a competition entry. This lever is not a competition entry; the note matters only if it ever becomes
  one.
- One GPU and one hardware line, as S2.
