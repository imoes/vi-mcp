# PREREG CT Z12 lever 1b, repair: the second and last try

**Status: FROZEN** by PREREG_CT_Z12_L1BR.sha256, before any sentence of its test or its new pool exists. The user approved one seed (coordinator's window,
08.12.2026 after 22:54Z); **seeds 1 and 2 are not released.** The coordinator checks this commit first. Z12 itself is met either way.

## 1. Why, and the question

Stage 1's model GR-P+ reads unseen wordings of five rule forms far better than its control, but lost one union sentence (RESULT_Z12_L1B_STAGE1.md). The probe: a
connector, "wherever", had become a sign of "chain", because the new wordings used it only there (RESULT_Z12_L1B_PROBE.md).

**Question:** does the gain stay, without harm, if every rule form gets new wordings and no connector points to one form only?

## 2. What changes against GR-P+ (z12_l1br.py)

1. **Filter and union get new wordings too:** same teacher, 12 frames, prompts, checks and caps as stage 1's pool. The question sentence stays out: it begins with
   "Question:" and cannot be mistaken for a rule.
2. **The filter's gap is closed, in every slot.** Word triples of families 3–4, function words included, are banned unless an old training sentence has
   them. This drops 4 of stage 1's 222 sentences, among them both join sentences with "wherever … leads".
3. **The connector rule, before training.** It compares the three pairs of forms that use the same kinds of names: plain/inverse, join/union, filter/negation.
   - A connector is a function word (list CLOSED). Words that state the rule itself are exempt (MEANING: "not", "or", "via", …).
   - A connector is **one-sided** if at least 2 % of a form's training sentences have it, more than ten times as many as in the paired form, and this was not
     so with the old sentences alone.
   - **Every new sentence with a one-sided connector word is dropped,** until there is none. New sentences in the same frames spread most connectors over both
     forms by themselves; this removes the rest.
   - Sequences of 2–3 connectors and placeholders are counted the same way at 5 % and not removed. All words are counted and reported.
   - **The run stops before training,** and the lever ends, if a form is left with fewer than 30 new sentences or 8 frames, or a pair with more than 10
     one-sided sequences.

**Where the limits come from:** stage 1's pool. Plain and inverse both had new wordings, the other pairs only one side each.

| stage 1's pool | one-sided connector words | one-sided sequences |
|---|---|---|
| plain / inverse (both new) | 1 | 3 |
| join / union (only join new) | 5, "wherever" among them | 15 |
| filter / negation (only negation new) | 12 | 14 |

The 2 % was set knowing that "wherever" has 2.4 %. A lower limit drops more sentences (plain/inverse: 13 at 1 %, 3 at 2 %), and join has only 35 left after the
filter in 2, with a minimum of 30.

## 3. Arms (seed 0, lever 1's 12,000 rows, 750 steps)

| arm | a rule sentence |
|---|---|
| **GR-Pr** (control) | stage 1's adapter, not trained again; old sentences only |
| **GR-P2** (the repair) | GR-Pr's sentence, with probability 1/2 replaced by a new one, in all seven slots |
| GR-P+, GR-P seed 0 | existing adapters, for reference |

## 4. Tests

- **testL1B** (stage 1's 1,000 items, five slots). *Headroom:* GR-P+ is at 4 failures, so against GR-P+ it can only show a loss. Against GR-Pr (114) it
  can show whether the gain is kept.
- **testL1BR, fresh:** filter and union, up to 20 wordings each with 10 items each, by stage 1's author (Gemma, Amendment 1's prompt), filters, rounds and
  checker. **No wording is chosen or dropped because of a connector.** If a slot gets fewer than 10 wordings, the lever stops.
- **Before any training** GR-Pr, GR-P+ and GR-P seed 0 run on testL1BR; the coordinator reads it. It changes no rule. It tells what the test can show:
  - If GR-P+ is no worse than GR-Pr there, stage 1's harm was local, and a pass shows "no harm", **not that the connector rule was needed.**
  - If GR-Pr fails on fewer than 20 of 400, the test can show harm but hardly a gain.
- The test is written before the pool, whose filter bans the test's content word pairs, as in stage 1.

## 5. The rule: gain and harm together

**GR-P2 passes iff all four hold**, at the first try unless stated:

1. **The gain is kept:** on testL1B GR-P2 beats GR-Pr by stage 1's rule (sign-flip over wordings p < 0.05, at least a third fewer failures).
2. **No slot is broken:** in none of the seven slots (testL1B and testL1BR) does GR-P2 fail on over 10 points more items than GR-Pr.
3. **At most 2 wordings are broken** of the 120 to 140. Broken: GR-Pr right in at least 8 of 10 items, GR-P2 in at most 2.
4. **The guards hold:** testT7 first try ≥ 0.95; C1 on testD7 and testD7F4 at most 0.02 below GR-P seed 0.

- **How strict 2 and 3 are:** among the four adapters trained on old sentences (12 ordered pairs, testL1B), 0 to 2 of 100 wordings are broken, and the 10-point
  margin is crossed in 2 of 60 slot comparisons. So 2 and 3 can fail by chance, rarely.
- **testD7F4 is spent for union.** There guard 4 only says that the known failure is gone. A pass rests on testL1BR for the rest.
- Reported, not decisive: testL1B against GR-P+, the probe's items, per-slot counts, which sentences the connector rule dropped.

## 6. What the result means, and what ends the lever

- **A pass:** this one adapter keeps the gain and shows no harm on these tests. It does not show that the connector rule caused it (wordings were added
  as well), and not that independently written wordings are read in general (A2). Seeds 1 and 2 are then the user's question.
- **Anything else ends lever 1b:** a failed condition, a stop by the connector rule, or too few test wordings. No third pool, no changed limit. The paper then
  says: varied wordings help where they are added; we found no version without harm.
- A technical failure (a changed or faulty server, a full card, a cut run) is no result: the step is repeated.

## 7. Order and cost (Schätzung)

| step | where | time |
|---|---|---|
| the coordinator checks this commit | – | – |
| testL1BR written and checked, hash sent | RTX 3070 | 0.5 h |
| three existing adapters on testL1BR, unread to the coordinator | RTX 3070 | 0.4 h |
| pool for filter and union, connector rule, data hash sent (the coordinator confirms) | Qwen4, 16:00–07:00Z, after qread2 | 0.4 h |
| GR-P2: training, evaluation, probe | RTX 3070 | 2.7 h |

Outputs go to the coordinator unread with their sha256; `z12_l1br.py verdict` runs here after its recount.

## 8. Limits

- One seed; one teacher that writes and formalises; a test author and checker as in stage 1 (the checker rejected nothing there).
- Two things change at once: new wordings for two forms, and the connector rule. The experiment is about the repair, not about which part repairs.
- The connector rule sees single words and short sequences, not sentence structure. The probe's effect needed two "wherever" parts in one clause.
- Pool sentences that misstate their rule (about 11 of stage 1's 222) stay in, as in stage 1.
