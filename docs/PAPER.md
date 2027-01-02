# Learning What to Put in Front of the Model: Measured Memory, Incubation and a Weighted Language for AI Agents

*vi-mcp technical report · draft, first written for 0.67.0 (15 November 2026); it covers releases up to 0.76.0, and of 0.81.0 the rule path (§5.10) · revised 26 December 2026*

**Abstract.** vi-mcp is a shared memory for many AI agents, served over the Model Context Protocol (MCP). It never trains the language
model it serves. Instead it learns, from the measured outcome of every action of every connected agent, *which context to put in front
of the model next* — which hints, rules and solutions, in which order. This report describes how that memory learns (labels from
outcomes, a logistic-regression router, randomized exploration and hold-back), how a memory *matures in an incubator* until measured
criteria say its data can fine-tune an AI, and **VIL**, a small, code-like language in which an AI asks the memory and the memory
answers. VIL has a readable symbol layer — speech acts, evidence markers and words of the form `kind:value` — and a meaning layer of
measured weights per word; memories exchange these weights, not prose and not model weights. Every design decision is grounded in an
explicit epistemic rule set (identity, non-contradiction, exhaustive cases with named unknowns, sufficient reason) and in measurements
taken on a production instance; where a claim is not measured we call it a hypothesis. We report what works (search MRR 0.73 hybrid vs
0.36–0.43 full text; LLM labels agree across prompt variants with
Cohen's κ 0.80; with **clingo-object** — answer set programming over the memory's own objects, written as an object-oriented language
in real Python — a language model answered 15 of 16 relational questions exactly, against 2 of 16 with searches alone (capped at 4 × 50 hits), which is not a
fair control: it shows the cost of the cap, not an advantage of inference, §5.6), what does not yet
(no human gold set; an early advantage of ranked over random hints, 6.9 ± 3.4 points in the week to 13.11, did not replicate,
22.–28.11 between −0.0 and +0.6 points; no effect of showing hints on the success of the same action is detected, the hold-back's estimand, §4.3) and what we found wrong in our own work along the way. Since 0.66.0
the report also covers **philosophies as seeds**: an AI's principles exist only as a checked clingo-object rule set, and prose is a
translation checked by a round trip through an independent model. The first philosophy, *kollektiv*, says how a member of an AI
collective holds a statement supported and what it must do; its version 1.3.0 counts **origins, not votes**, as an answer to fake news.
Fine-tuning a 0.6B model on such a seed taught it the seed's verdicts (held-out worlds not seen in training: 20 of 38 exact, against 0 of 38 for the base model)
but erased the language stage it was built on: catastrophic forgetting, which we found and are measuring a fix for. The question that would tie learned memory scores to
training utility (§1) is stated and pre-registered as a draft but not yet tested.

---

## 1 Introduction

Agents repeat mistakes. A coding or operations agent that failed yesterday because a host needs a key file, or because `pkill -f` kills
its own shell, will fail the same way tomorrow unless something in its context says otherwise. The usual answer — a bigger model, a
longer system prompt, fine-tuning — is either out of the operator's hands or too coarse. vi-mcp takes the narrow route: a memory that
every agent reports to before and after each action (`vi_before`, `vi_after`) and that, before the next action, offers at most four
lines of context chosen by a model that is retrained daily on the outcomes of all agents. In that sense vi-mcp is *a search for the best
prompt* — not one master prompt, but the few right lines for each situation (tool, host, error, project).

**The primary question, and its status.** The question that links the memory's learned scores to the incubator's goal is bounded:
*for the same token budget, does a model trained on the memory objects selected by the learned use scores score better on never-trained
probes of what agents later needed than models trained on control selections?* Its five parts, fixed in the Z7f pre-registration draft
(not yet frozen, not yet run):

| Part | Definition |
|---|---|
| Task (target) | the stored never-trained probes of pool objects that agents declared used, or opened after a search, after a cut-off T |
| Target model | a from-scratch decoder with the Qwen3-0.6B tokenizer, then Qwen3-0.6B with LoRA |
| Data unit | one knowledge object with its stored grounded training pairs (`data.qa`) |
| Selector | times shown before T × the declared-use rate (Z7c) |
| Budget | 500 × the median tokens of a pool object's pairs, identical for all arms |

Controls: equal-token random selection (over the pool and over the objects ever shown), two simple heuristics (exposure; importance,
then accesses), reversed scores, and a full-data reference where the pool is small enough; repeated seeds (10, then 3) and a retention
measure. "Training-data importance" is defined only relative to that target, model, procedure and budget. **This report does not answer
the question**: the experiment has not been run, and its first stage is underpowered at the current label volume (§4.8). Related work
on selecting and weighting training data — gradient-based selection for targeted instruction tuning (LESS [114]), learned data-mixture
weights (DoReMi [115]), controlled curation benchmarks (DataComp-LM [116]), data valuation by contribution to performance (Data Shapley
[117]) — and learned memory operations by outcome-driven reinforcement learning (Memory-R1 [118]) show how such a test is usually built;
none of them is replicated here.

The three questions below are the parts this primary question rests on.

Three component questions shaped the work reported here:

1. **How does a memory learn without training the language model?** (Section 4.)
2. **When is a memory good enough to teach an AI?** — the *incubator* (Section 6). The goal set by the system's owner: "a VI that comes
   out of the incubator fine-tunes an AI."
3. **In what language should AIs talk to the memory and to each other?** Prose is the default today and, we argue, inefficient and
   unmeasurable. VIL (Section 5) is our answer; its meaning lives in weights.

The system runs in production for an IT operations department (about 24,400 knowledge objects, five agent instances, a log-monitoring
pipeline issuing thousands of lookups a day). All numbers below come from that instance or from reproducible local tests, each with its
date and method.

## 2 Epistemic foundation

vi-mcp is built against a short rule set that its owner formulated as design and review rules. They are not philosophy here but the
classes of error that cause misuse in practice.

1. **Identity (A = A).** One thing, one name, one place: the same name in code, API and interface; one source of truth.
2. **Non-contradiction.** Never two views with contradictory state of the same object; impossible combinations excluded by type.
3. **Exhaustive cases.** Every case falls into exactly one *named* class; `unknown` is a named state, never silence. Nothing vanishes
   silently: what is removed leaves a tombstone, what is held back is counted with its reason. (Kleene's K3 is the reference for "no value is not false". The logic layer keeps three layers apart. Its six
   statuses (§5.5) classify an engine answer over answer sets. K3's third value u arises there for three reasons: *unknown* (nothing
   is said), *not derived* (the closed world denies it) and *undetermined* (answer sets disagree). *both* is Belnap's fourth value, not
   a K3 value. It is reachable only when no answer set exists and a re-solve with strong negation renamed shows `p` and `-p`
   together; if `p` and `-p` hold in different answer sets, the status is *undetermined*, never *both*. The values t, f, b, n of §5.7
   are a further layer: atoms that a seed program derives. Only the classification of cases is two-valued.)
4. **Sufficient reason (Leibniz).** Every displayed state has a reachable cause; every refusal names its reason; numbers carry unit,
   period and origin.
5. **Valid inference.** No causation from proximity, no self-confirmation, no incomplete disjunction.
6. **Intension vs. extension, parsimony.** Rule and instance are kept apart; two ways to the same result are a logic error. And: how
   would we notice that an assumption is wrong? If there is no observation point, a display or a test is missing.

Three operational rules follow and recur throughout the system: **every statement carries evidence or is called a hypothesis**;
**no instance rates itself** (there is no tool to set one's own grade, and a publisher's rating of its own content does not count);
**a language model's verdict may only tighten** (it can be deceived by the text it checks; only fixed rules reject for good).

These rules are not decoration. In this report's own development they caught concrete errors: an evaluation that let random tie order
pass as a measured effect (Section 5.4), a statistic that mixed "nothing known" with "search failed" (Section 4.6), a parameter whose
values were silently translated (Section 5.2).

## 3 Architecture

**Objects.** Everything is an object in one database (SQLite or PostgreSQL): experiences (one per reported action), insights, rules,
skills (problem → solution), searches, models, conversations. Each object has a kind, a text, a content field (code, tables and commands
stored unabridged — what is missing is a gap in memory), hashtags `kind:value` (`host:`, `tool:`, `thema:`, `fehler:` …), an owning
instance, a visibility (private · shared · internal) and, since 0.61.0, exactly one **index** (`global`, a project, or a special VI).

**The action loop.** A hook in the agent's client calls `vi_before(tool, args)`; the memory answers with at most four hints, a risk
warning if the router predicts failure, and logs what it offered with the offer probabilities. After the action `vi_after` reports the
outcome; the experience object records tool, arguments, outcome, the hints shown and the router version. The user's prompt is masked
and never stored.

**Sleep.** A background consolidation clusters experiences into insights and skills, rates work (the scorer), archives what is no longer
used (with a tombstone), trains models and runs the daily measurement (Section 4.5). Since 0.62.0 it also accounts for machines that are
not up around the clock: a sleep older than 24 h is caught up in the next quiet moment (no MCP request for 10 minutes, something new to
consolidate), and on a workstation the importance trigger waits for such a moment, so the language model does not run while someone works.

**Network.** Servers form networks without a master: each appends signed entries to its own logbook (Ed25519), a separate service
exchanges them, and the memory checks every foreign entry again — fixed rules, quarantine, a reviewer model, release. Open networks
receive only anonymised knowledge; company networks carry internal knowledge to members of one organisation. The same meaning on several
servers is one object with several holders (content hash), rated by every server's own measurements.

## 4 How the memory learns

### 4.1 Labels: five constructs, kept apart

Five kinds of signal reach the memory. They measure different things and must not stand in for each other:

| Construct | Source | Measures | Does not measure | Status (29.11.2026) |
|---|---|---|---|---|
| Infrastructure failure | error class of an action (provider HTTP 402/405, timeouts) | that a dependency was down | anything about hints | decided by the owner on 29.11.2026: excluded from the router labels, counted separately. In force since release 0.74.0 (01.12.2026) for the classes quota and method; `vi_stats` on 04.12.2026 08:39 UTC reports "infra-v1, on; excluded classes: quota, method". Every Z7 result of 4.8 up to the paired test was computed before that release and still includes them (4.8, 8) |
| Action success | `ok:yes/no` of the action | the action's outcome | which shown hint mattered: all hints of an action share one outcome | the router's label (4.2) |
| Declared use | `data.declared.used` (since 0.71.0) | which shown hints the agent says it followed or cited | helpfulness; it may reward position, familiarity or wording | the label of the hint tests (4.8); volume not yet reached |
| Retrieval relevance | language-model grades 0–3 per (search, hit), UMBRELA | whether a hit answers a query | use, training value | measured on a sample (4.7) |
| Training utility | probe score of a model trained on a selection, at equal budget | what a selection of data trains | importance in general | not yet measured; pre-registered as Z7f (§6) |

The router learns from action success (`scorer.label`). Its sources, in order: explicit feedback on the hint (`vi_feedback`,
`vi_confirm`, `vi_refute`), a bad conversation grade, the scorer's code stage (repeat, red test, user correction), the tool's
outcome.

*History:* until 0.71.0 a fourth source, implicit adoption, was part of this label. A distinctive command, path or option of a hint
appearing in a later successful action counted as use. It failed a placebo check (4.8) and has had weight 0 since 0.71.0; it is
recorded for measurement only.

### 4.2 The router

A logistic regression (scikit-learn, `class_weight='balanced'`) predicts the success of an action given its features (tool, triggers,
the hint, its age, content features). The regularisation strength C is chosen on the newest 20 % of the training part by weighted log
loss, then refitted on the whole training part; the newest observations form the holdout. *Measured:* 17,590 observations, holdout AUC
0.863–0.865 (13.11.2026). Platt calibration was tried and rejected: holdout log loss rose from 0.427 to 0.473 (12.11.2026). Since 0.62.0
every training also reports a reliability table: ten equal-width bins, with mean prediction, observed rate and count per bin. It also
reports the expected calibration error ECE = Σ n_b/N · |observed − predicted| (Guo et al. [1]; `learning.calibration`). The value moves
with each retraining: ECE 0.0755 earlier on 29.11.2026 and 0.0472 after the retraining of 16:02 UTC the same day (`vi_stats`,
section F). The balanced class weights shift the probabilities on purpose, and the table makes that visible.

*With outage labels.* Every router number in this paper (4.2, 4.8, Appendix A) comes from a router trained with model-provider failures
counted as failed actions. By the owner's decision of 01.12.2026, two such classes leave the training labels: `quota` (HTTP 402) and
`method` (HTTP 405), 32,858 of 105,300 training observations on the production copy of 01.12.2026. Release 0.74.0 (01.12.2026,
CHANGELOG) does this. *Correction:* an earlier version of this paragraph said the release was drafted, not yet out. Every router
number here was computed before that release, so all of them stand as "with outage labels".

*Correction (02.12.2026): the router's AUC is not hint skill.* A post-hoc check (4.8) reproduced the production router's holdout AUC
of 0.890 and found that it measures which instance acted. An indicator of the instance alone reaches 0.873, and within an instance
the AUC is 0.587. A holdout AUC of this router must therefore not be read as a measure of how well it ranks hints or situations.

*Current value* (`vi_stats` section F, read 04.12.2026 08:39 UTC, after release 0.74.0): AUC 0.649, ECE 0.1143. That the drop from
0.890 follows from the newest holdout no longer containing the outage period, not from a loss of skill, is a hypothesis. It is
consistent with the paired test in 4.8, where both routers were at chance on the outage-free data from 26.11 on. Whether the earlier
values (0.863, 13.11.2026) also reflect instance composition was not tested. The challenger trained after the provider-failure filter of 0.74.0 was rejected (log loss 0.1964 against the champion's 0.1679 on 12,682 independent actions; `vi_model`, read 03.12.2026 about 11:07 UTC).

A new model must beat the current *champion* on the same unseen observations or the champion stays. An index (a project) with enough
data (≥ 300 observations, ≥ 30 failures) trains its own model, used only if it beats a shared reference fitted without the index's
holdout by more than two standard errors. *Measured on a production copy (13.11.2026):* the largest project index lost (AUC 0.29) and
stays with the shared model — the gate did its job. The champion/challenger verdict is taken on the holdout (`learning.train`,
`compare_champion` on the newest observations). A holdout AUC reported after such a verdict is therefore selection-affected and not an
untouched final estimate. C is chosen on the most recent part of the training data, and the IPS choice on an inner validation (4.3).

### 4.3 Randomization: exploration and hold-back

Ranking hints by a model that learns from its own choices confounds the model's choice with the outcome. Two randomized experiments identify
two narrow causal contrasts, each named below with its estimand:

- **ε-exploration.** With probability ε = 0.1 the last of the four hint slots goes to a candidate drawn uniformly from further back.
  The offer probabilities are logged (`intuition.propensities`).
  - Logging policy: the ranked top four with that random last slot. Support: only the last slot is randomised. The first three
    places are certain (p = 1); the fourth regular hint has p = 1 − ε, each candidate further back ε/|rest|, and candidates outside
    that support have p = 0 and are not covered.
  - The contrast it identifies is a **policy contrast** (the ranked last slot vs a random one), not each hint's causal effect.
  - *Measured:* exploration minus ranked was −6.4 ± 3.7 points (12.11.2026) and −6.9 ± 3.4 points (13.11.2026, 7 days). **It did
    not replicate.** The daily measurements of 22.–28.11.2026 lie between −0.0 and +0.6 points, and the 7-day figure on 29.11 is
    +0.2 ± 0.5 (903 vs 7,774 actions, 8 strata; `vi_stats`). Why the early contrast did not replicate is not known.
  - *Daily measurements 30.11–03.12.2026* (`vi_stats` section P, read 04.12.2026 08:39 UTC; 7-day windows): +0.3 ± 0.4, +1.4 ± 1.8,
    +0.6 ± 2.5 and **+2.1 ± 0.5**. The last value lies more than two standard errors above 0. It is not read as a result:
    - it is one daily value after a five-fold change of the SE in one day;
    - in a replica on the rows of the 01.12 copy (`scripts/z7_exploration_se_check.py`), the Wald SE the metric uses equals a
      conversation-bootstrap SE in every 7-day window (e.g. 0.45/0.45, 2.10/2.03 points). So the variance formula does not explain the
      swing. The SE follows the number of units: about 8,700–9,800 units give 0.45–1.13, 2,448 units give 2.10;
    - whether +2.1 holds, and whether the outage classes are balanced between its arms, needs the rows of a newer copy. *Correction:*
      a first reading of ours, "an artefact", is withdrawn; that is not shown either way.
  - Since 0.62.0 the probabilities also enter training. A second router is fitted with each observation weighted by 1/p of its hint's
    logged offer probability, clipped at 10 (`learning.IPS_CLIP`); the target is the full-information policy over the logged support.
    Since 0.64.0 it replaces the uncorrected one only if it is better by more than two standard errors on an *inner chronological
    validation*; the final holdout stays untouched for that choice (`learning._off_policy`). The effective sample size
    (Σw)²/Σw² is not yet reported.
- **Hold-back** (0.61.0). On a random share of the actions that have hints, the hints are held back and the risk warning stays.
  - Estimand: the incremental effect of *showing the hints* on the success of the same action, under the current warning policy. It
    is not the effect of the memory as a whole.
  - Unit and assignment: the action, by an independent coin per action. The share was 0.05 and has been 0.2 since 16.11.
  - Analysis: Mantel–Haenszel within instance × tool × hold probability. The production metric takes its outcome from the router's
    label (`scorer.label`) and reads only experiences with an outcome tag (`ok:yes` or `ok:no`). So actions without an outcome never
    enter the analysis. *Counted on the copy of 01.12.2026 (30 days):* 244 of 3,334 held-back actions (7.3 %) and 781 of 13,989
    shown ones (5.6 %) have no outcome. That is unstratified: +1.7 points more often missing when the hints are held back. Stratified
    (production metric since 0.74.0, `vi_stats` 04.12.2026 08:39 UTC, 30 days, 32 strata): held back 251 of 3,572 and shown 800 of
    15,044 without an outcome, a difference of **+1.4 points [+0.5, +2.2]**.
    - *Where it sits (production copy of 04.12.2026, 30 days, read-only, deleted after the check):* not in the automated client
      (−0.2 [−0.7, +0.3]) but in the coding agent's shell actions. There, held back 215 of 943 (22.8 %) and shown 607 of 3,864
      (15.7 %) lack an outcome, +6.0 [+3.1, +8.9] (`scripts/z7_c0_missing.py`).
    - *Why (mechanism found the same day):* the outcomes are not missing but **unlinked**.
      - The client hook waits at most 3 s for `vi_before`. When the call is slower, the hook gets no `before_id`.
      - The action's `vi_after` is then stored as a separate experience without its before, and the server closes the open before an
        hour later as `ok:unknown` ("vi_after missing").
      - 185 of 192 held-back and 524 of 545 shown cases have such an unlinked `vi_after` of the same tool and arguments. It arrives a
        median 3,612 s before the close and carries no `before_id` in 98 % of cases.
      - A `vi_before` of ≥ 3,000 ms in the usage log lies next to 95–97 % of them, against 9–11 % of the linked actions (matched by
        time, descriptive).
    - *Relinked* (each `ok:unknown` takes the outcome of its unlinked `vi_after`, nearest in time; ambiguous in 50 cases):
      - held back 36 of 3,580 and shown 153 of 15,066 lack an outcome, a difference of **+0.05 [−0.31, +0.41]**;
      - the hold-back effect moves from +0.90 to +0.89 points (plain Mantel–Haenszel interval [−0.38, +2.17]), and on the coding agent
        from −0.41 to −0.15.
    - *Correction:* our first reading of the same day, that this hole could bias the coding agent's hold-back estimate by 6–7
      points, is not borne out. The outcomes exist, and relinking leaves the estimate where it was.
    - Not known: why held-back calls run into the timeout more often (24.3 % vs 16.8 % unlinked). A client-side diagnostic and a fix
      (the hook generates the `before_id` itself, so a timeout cannot break the link) are drafted for the next release. Neither is
      deployed.
  - Interference: not handled. Hints shown in one action can act on later actions of the same conversation and through the shared
    memory; a conversation-level assignment would be needed for that.

  A raw comparison cannot estimate this: hints appear on hard actions (raw lift −37 points, matched lift −1 point, 13.11.2026). The
  hold-back was not yet deployed at that measurement.

  *Measured since then (22.11.2026, production copy):* the comparison within instance and tool reported −3.9 ± 1.1 points. That was
  Simpson's paradox: the hold probability changed from 0.05 to 0.2 on 16.11, and the period's base rate drifted into the comparison.
  Stratified also by the hold probability (the randomisation's own parameter), the difference is −0.1 ± 1.1 points. Since 0.71.0 the
  production metric stratifies this way. On the copy of 23.11, over 30 days (4,757 shown vs 1,004 held-back actions, 14 strata), it is
  −0.0 ± 1.5 points, with simultaneous Wilson bounds of [−8.8, +10.9]. That was the earlier measurement. It is reproducible: content-free
  per-action rows of that copy were kept before its deletion (keyed hashes, no text; rows commit `c7c378da`, examiner artifact SHA256SUMS
  `1bbe930f…`, NUMBERS.md row 14). **An effect of showing the hints (the estimand above) is not detected.** Over 30 days to 29.11.2026 the difference is
  +0.4 points, with simultaneous 95 % bounds of [−4.0, +5.8] (12,697 shown vs 2,981 held-back actions, 25 strata). This value is
  recomputed over the whole window from content-free rows of the production copy of 01.12.2026, with the ok tag as the outcome.
  *Correction of the value printed before,* +0.5 [−4.1, +5.9] (12,698 vs 2,981; `vi_stats`, queried 29.11.2026 11:10 UTC): the
  metric then read a ranked cut of 50,000 outcome-tagged experiences, and the window held 53,627. The cut left the hold-back set almost
  whole, so the value moves by one rounding step and the conclusion is unchanged. Secondary, by the owner's decision of 01.12.2026,
  without the provider-outage classes `quota` and `method`: +1.4 points, [−7.4, +13.8] (4,951 vs 1,052). That is not evidence of an
  effect. The bounds do not support non-inferiority within a small margin: a 2-point margin at 80 % power would need about 24,000
  observations (the external review's illustration, round 1). Helpful and harmful effects that cancel are not excluded (Section 4.8).

  *Dated read (`vi_stats` section C, 04.12.2026 08:39 UTC, 30 days, production metric):* +0.9 points, simultaneous bounds [−3.7, +6.6]
  (14,172 shown vs 3,317 held back, 27 strata). Secondary, without quota and method: +1.4 [−6.2, +12.2] (6,426 vs 1,388).

  *Why this experiment cannot see a gain* (`docs/RESEARCH_Z7_HINT_EFFECT.md`, `scripts/z7_holdback_power.py` on the content-free rows
  of the 01.12 copy, 30 days to 01.12 12:37 UTC, 2,000 conversation-bootstrap resamples):
  - **Composition.** 79 % of the randomised actions (12,853 of 16,298) are the automated client's, whose held-back arm succeeded in
    15.5 %. Its failures were mostly provider outages (quota 1,648, method 281 of 2,086 failures in that arm), which no hint can repair.
    The coding agent's held-back arm succeeded in 97.1 % (618 actions).
  - **A ceiling (hypothesis).** Assume a hint acts only through a hint the agent declares used, and at most repairs the non-provider
    failures of those actions. The largest total effect is then about 0.4 points on the coding agent (used share 14/107 × 2.9 %
    failures), about 1.4 on the automated client (60/159 × 3.8 %), and about 1.2 pooled. A gain of 2 points is above it everywhere.
    A *harm* has no such ceiling.
  - **Power.** The analytic SE is 0.65 points and equals the conversation-bootstrap SE (design effect 0.99). At 80 % power the minimum
    detectable effect is:
    - 1.8 points with a plain Mantel–Haenszel interval, which needs about 13,600 actions for 2 points (15 days at the window's rate);
    - 4.9 points with the production rule (lower simultaneous Wilson bound > 0), which needs about 98,000 actions (108 days).
    For the ceiling effect on the coding agent, about 93,000 actions are needed (about 490 days).
  - The hold-back on action success is therefore a guardrail against harm, not an instrument for hint value. This is a design
    finding, not a test of the hints.

Warnings are predictive, but not shown to be effective. Actions after a warning succeeded 51 % of the time, without one 98 % (24 h,
13.11.2026, 390 warnings). The warning is never randomised (held-back actions keep it), so whether it helps is unknown. Its precision
of about 50 % is the configured operating point (`learning.WARN_PRECISION = 0.5`), not a fitted property (29.11.2026: 1,656 of 3,312
warned holdout actions failed, `vi_model`).

### 4.4 The LLM weight layer

A language model may propose changes to router weights ("weight-space programming"); they act only after an offline gate (paired log
loss on a holdout) and a randomized online test on 20 % of actions. On 13.11.2026 a proposal of six changes passed the offline
gate and entered the online test.
- The gate's rule: not worse by more than one standard error in paired log loss and in ranking utility (`weight_writer.offline`).
  That is a non-inferiority rule without a margin.
- The measured difference was −0.00006 ± 0.00011 (standard error) per observation on 3,645 holdout observations, 0.5 standard
  errors from zero. It is not an improvement.
- The online test found no effect: −0.1 ± 0.7 points (1,048 vs 4,013 actions; `vi_stats`, 29.11.2026). The layer is inactive.
- A pre-set margin, or a required improvement for a layer that loosens weights, is a proposed change.

This is the only path on which a language
model may *loosen* a weight; it never sees text from the network.

### 4.5 Fixed measurement

Once a day the memory answers a fixed question set: 150 knowledge objects sampled by stratum, two questions each, written by a language
model. *Measured:* hybrid search (bge-m3 embedding plus full text, reciprocal rank fusion, cross-encoder reranking) reaches MRR 0.735
(12.11.) and 0.732 (13.11.), Hit@5 0.84–0.85; full text alone 0.364 and 0.432. The evaluation targets are held out of every training export
(Section 6.3).

### 4.6 What a statistic hid

The usage statistics reported 26 % of searches without hits. A reading of the search log on production (13.11.2026, read only; 424 searches
since logging began) showed that all 111 empty searches came from the log-monitoring pipeline asking about hosts the memory had never
heard of (57 hosts, none present as a hashtag); agents' searches had no empty result. "Nothing known" is the right answer there, not a
failure. Since 0.62.0 an empty search says why — a word unknown to the memory (with "did you mean" from the same kind) or known words that
no object carries together — and the statistics count both separately. The earlier interpretation ("agents guess tags that do not exist")
was ours and was wrong; it is corrected here and in the memory.

### 4.7 Search at scale: four results, half a million objects

An agent sees four results, so **Hit@4** is the measure that matters. On a production copy (150 questions × 2 styles) hybrid search —
bge-m3 vectors, FTS5 full text, reciprocal rank fusion and a reranker — reached Hit@1 0.80 and **Hit@4 0.933**; full text alone 0.56. The
reranker takes 1.9 of 2.4 s per query. A scale test with 500,310 knowledge objects (the copy plus distractors from source pages without
evaluation targets; a proxy, not a picture of future data) kept Hit@4 at 0.930; caching the vector matrix and filtering visibility only on
the full-text hits cut the full-text step from 1,826 ms to 90 ms without changing one of 300 ranks.

Two experiments, two outcomes. Putting an object's content into its one vector **hurt** (Hit@4 0.963 → 0.843 on 5,000 objects; the gain
reported for chunked retrieval comes from chunks with their heading path, which we have not tested). Removing **stop words from the query, never from the index**
— the published Snowball lists for German and English, unchanged [73] — **helped** full text strongly: natural questions ANDed "wie",
"ich", "how", so the AND set was empty and the OR fallback ranked by weak words. On the held-out half of a split fixed before any run,
full-text Hit@4 for questions rose from 0.347 to 0.533 (16 improved, 2 worse, exact two-sided McNemar p = 0.0013; the split by target, seed 20261115, was fixed before any run, but there was no frozen prereg file); keyword queries did not change;
hybrid Hit@4 moved from 0.933 to 0.947, not significant (p = 0.22). No FTS5 tokenizer (porter, trigram, a Snowball German stem column)
beat unicode61; trigram hurt keyword queries and needs a 5.4 GB index at 500k objects.

**Questions about two hosts, in production since 26.11.2026 (goal Z6).** A question about a VM and the node it runs on needs two pages
in the top four. Release 0.72.0 places the page whose title names the question's host first. It adds the page of the first host that
page mentions (title anchor and one mention hop, §5.10). The switch `search_anchor` defaults to `auto`, which is on exactly when the
offline gate shipped with the release passed. That gate (PREREG_Z6_GATE, frozen 25.11.2026 18:07:45 UTC, run on a fresh production
copy of 22.11.2026; `vi_mcp/anchor.py`) gave:
- two-host development questions: both@4 14.41 → 84.62 % (826 questions; 581 won, 1 lost);
- the recall gate half (160 queries, page level): Hit@4 36.25 → 36.25 % and Hit@1 25.0 → 25.0 %, with no query won or lost;
- real agent searches: 6 of 188 got an anchor.

The held-out test of PREREG_Z6 gave 6.4 → 81.1 % on 846 questions (§5.10). 0.72.0 was released on 26.11.2026 at 09:09:06 UTC and
deployed at 09:11:14 UTC. The start-up log named the switch "auto → on" with the gate numbers. A probe that names a hypervisor node got
its page by the anchor; a control without a host name got "no host page named" (deploy record, 26.11.2026). Whether the anchor changes
agents' outcomes in production is not measured.

### 4.8 Which hint was used? Three labels and a placebo (goal Z7)

The router learns from action outcomes (4.1–4.2). The goal set on 22.11.2026 asks whether it can rank *hints*: a hint-label AUC ≥ 0.65
on a temporal holdout, on a label from a single labeller with both classes, together with a positive stratified hold-back lift. Every
test was pre-registered before it ran (`docs/PREREG_Z7_HINT_UTILITY.md`, `PREREG_Z7B_WITHIN_ACTION.md`, `PREREG_Z7C_DECLARED.md`;
diary `docs/Z7_DIARY.md`).

**The outcome has not given a valid hint-utility signal.** All hints shown before one action share that action's one outcome, so the
outcome gives no contrast between them within an action. Its average effect is about 0 (the randomised hold-back, 4.3). This router's
ranking utility on it is negative. That shows that this router failed, not that learning from outcomes is impossible: variation
across actions could still teach a ranking.

A hint-level model on pooled labels passed the AUC bar formally, but the pass was a **label-source artefact**: the labels came from three sources with different base
rates, and a predictor that knew only the source reached AUC 0.787.

**A within-action design and a failed label.** Comparing the shown hints of one action against each other removes the base rate: one
labeller, one moment, both classes. On the adoption label (4.1), a per-hint use rate ranked the used hint first with a pairwise accuracy
of 0.84 (0.82 for a pairwise logistic model; the live order 0.52, the production bandit 0.51; 299 actions, temporal holdout). We had
described that label as the agent's own report. It is not; it is the token-reuse heuristic (corrected the same day, Section 7). A
placebo check, pre-registered before it ran, applied the same rule to hints the random hold-back had withheld, which the agent never
saw:
- shown: 584 of 12,725 pairs adopted (4.59 %);
- held back: 149 of 2,567 (5.80 %);
- risk ratio 0.79, 95 % CI 0.62–1.03 (percentile bootstrap over 2,574 conversations, 2,000 resamples, pre-registered). The pairs
  cluster in conversations. An interval that treats them as independent is 0.66–0.94; it lies wholly below 1, so the held-back hints
  were "adopted" *more* often than the shown ones. Both intervals fail the pre-registered rule for a use signal (lower bound > 1).

The heuristic measures how common a hint's tokens are in the work that follows, not use. The 0.84 ranks token commonness. In the router
the heuristic labelled 607 of 27,508 shown pairs, 73 % of them on ten solution skills, and turned 19 failed actions into positives. On
the user's decision it now has weight 0.

**Declared use (0.71.0).** The agent now declares which shown hints it followed or cited: the hook asks after every hinted action for
`vi_feedback(before_id, used, wrong)`, and an automated client sends the same call after every finding. The declaration is stored apart
from the outcome (`used` is not "helped"; only an explicit `wrong` is negative). Ids that were not shown are ignored and counted. The
Z7c test repeats the within-action design on this label. It was frozen before any data with declared labels was opened. Version 0.71.0,
which brought the label, went live on 22.11.2026 at 13:40:27 UTC, and the first declaration arrived at 21:03:41 UTC that day
(`PREREG_Z7C_DECLARED.md`, lines 3 and 244). It adds:
- a kind-only baseline;
- a conversation-level bootstrap;
- a label-blind gate (≥ 100 labelled actions, ≥ 10 holdout conversations);
- a check on the pairs where the model contradicts the shown order.

Its literature, with predictions:
- position bias in implicit feedback (Joachims et al. [78]): use declarations behave like clicks, so the live order is a baseline;
- the U-shaped use of context (Liu et al. [80]): primacy, untested for four short hints;
- unfaithful self-explanations (Turpin et al. [81]): only 1 of 426 explanations named the bias that drove the answer, so the claim is
  limited to *declared* use;
- citation precision of 67.8–81.6 even for strong models (Gao et al. [82]): declared labels are noisy.

*First run (copy of 23.11.2026):* the gate was not passed — 13 labelled actions, 39 declarations, no hypothesis tested (reproducible from
the content-free rows of that copy: rows commit `c7c378da`, artifact SHA256SUMS `1bbe930f…`, NUMBERS.md row 25). Two causes:
- the hook on the analysis machine was a version older than 0.71.0, so no session was ever asked (fixed 23.11 14:25 UTC);
- an overload of the server made about 5,400 calls of that hook time out between 23.11 and 24.11 (fixed in 0.71.2, 24.11 14:32 UTC).

*Second run (copy of 25.11.2026):* the gate was not passed again — 33 labelled actions in 7 holdout conversations — although
declarations rose to 239 and every ask was answered (70 of 70). The label's shape holds it up, not the answer rate:
- only actions where some shown hints are declared used and others not give within-action pairs;
- since 0.71.2 the coding agent declares *none used* in 88 of 95 such actions (93 %), the automated client in 36 of 49 (73 %);
- the coding agent gets two or more hints before only 7 % of its actions, because a hint must share a host, program or error with it.

At the arrival rate of the last 27 h (20 mixed actions) the gate needs about four more days; that is an estimate. The hold-back lift
stayed null (30 days +0.3 ± 0.7 points, simultaneous bounds [−3.8, +5.1]). A declaration of "none used" is itself the most common
answer agents give about the hints, which agrees with the null lift.

*Dated read (`vi_stats` section C, 04.12.2026 08:39 UTC):*
- **Declarations.** 266 actions with declarations: none used 192, all 12, mixed 62. Per instance (none/all/mixed): automated client
  159 (99/4/56), coding agent 107 (93/8/6). By this count the 62 mixed actions are still below the gate of 100. The frozen script has
  not been run on a newer copy.
- **The language-model judge of hint use** agrees with the agents' own feedback on 470 of 621 pairs (76 %), and production treats it
  as "calibrated, full weight".
  - That agreement is not yet evidence of validity. The agents declare "none used" for 72 % of actions (192/266), so a judge that
    always answers "not used" would agree at a similar rate. That is a hypothesis: it needs the 2×2 table and a chance-corrected
    agreement.
  - In the 24 hours before the read, the judge answered "not used" for all 53 hints it judged.
  - The agreement of LLM judges with humans reported elsewhere (about 85 % on pairwise chat preferences, Zheng et al. [83]) is
    measured on another task and does not transfer.

*Power.* The gate of 100 labelled actions is a collection threshold, not a power calculation. A power addendum, dated 29.11.2026 16:08 UTC and committed
before any copy that passes the gate (PREREG_Z7C_DECLARED.md, section "Addendum … power", commit 69e37bd6), takes the same metric and
conversation bootstrap from the Z7e simulation (seed 28112026, 400 runs). With the gate's 100 labelled actions the holdout has about
30, which gives H2 a power of 0.62–0.72 for a gain of +0.20 and 0.22–0.31 for +0.10, so a failure at the gate is reported as "not
detected at this volume", not as no effect; H1's power is not simulated. A training-free test on 58 mixed actions (copy of 28.11.2026, pre-registered as Z7e) found no
ranker better than the logged order: the zero-shot cross-encoder −0.100 [−0.242, +0.041], the fixed rule −0.026 [−0.069, +0.006]
pairwise accuracy. At that size only a gain of about +0.20 was detectable (power 0.84–0.92).

**A jump that is probably not skill (prediction, not tested).** On 24.11.2026 the router's holdout AUC rose from 0.562 (23.11, about
47 k observations) to 0.995–0.999 (about 77–82 k), as the server's own model report stated. A jump of that size in a day is the "too good to be true" warning sign of leakage
(Kaufman et al. [79]). The analysis plan and its decision rules were written before any data of the jump was opened
(`docs/PLAN_Z7_ROUTER_AUC_JUMP.md`). The pre-jump baseline on the 23.11 copy (replica of the latest fit 0.655 vs 0.649 stored):
- the holdout is 51 % analyses of the automated client, which failed 93 % of the time while its log store was blocked, against 37 % in
  training;
- an indicator of the client alone separates the holdout at AUC 0.9485;
- within that client the model's AUC is 0.473, within the coding agent 0.722.

The written prediction was a **composition artefact**: the router learned that one client's analyses fail during an outage, not which
hint helps.

*Test (copy of 25.11.2026, frozen script).* The 0.997 state of 24.11 had already been overwritten. The latest fit (0.959) was
replicated (0.958).
- **By the frozen rules the result is "unexplained":** the composition rule required a pooled AUC of at least 0.99, and no feature
  set after the outcome was found.
- **Post hoc, labelled as such, the pattern is the predicted one.** 88 % of the holdout was that client, 99 % of it failures. The
  client indicator alone separated at 0.966, better than the model. Within the client the model's AUC was 0.481, within the coding
  agent 0.706.
- **Those failures were outages of the client's language-model provider** (HTTP 402 "insufficient prepaid credits" 2,549, HTTP 405
  1,503, timeouts and 503s about 200), not failed tasks (40).
- An AUC near 1 here measures which instance was acting while one of them was failing almost always. It is not hint or situation
  skill. *This corrects the earlier reading* "it measures whether a provider was reachable": the reading is narrowed by the paired
  test below.
- *Paired offline test* (pre-registered before the fit, `docs/PLAN_Z7_ROUTER_INFRA_PAIRED.md`; production copy of 01.12.2026). The
  test fits two routers that differ only in the label filter: U keeps the outage labels, F leaves quota and method out.
  - **Outage window** (24.11 00:00 – 25.11 12:00, training before it): U reaches AUC 0.963, and 0.944 with the outage rows removed
    from the scored window. U − (U without the outage rows) is +0.019 [0.007, 0.035], so the pre-registered rule "the AUC came from
    the outage rows" (≥ 0.10) is **not shown**.
  - The instance indicator alone reaches 0.971 / 0.943, and the within-instance AUC is 0.50 / 0.57. Outside the outage rows of that
    period the automated client failed in 87 % of its actions, the coding agent in 2 %. U beats F by +0.137 [0.106, 0.169] on the
    clean rows because it learned from the outage labels that the client fails.
  - **Newest outage-free data** (from 26.11, 96 conversations): U 0.538 [0.456, 0.679], F 0.516 [0.424, 0.688], difference +0.021
    [−0.019, +0.049]. The rule "outage labels inflate later discrimination" is **not shown**: both routers are at chance, and the
    instance indicator is at 0.527.
  - The owner decided on 01.12.2026 (post hoc) that quota and method leave the training labels (4.1). The results above predate the
    release that does this (0.74.0).
- **Post hoc, outside the plan: the production router's AUC 0.890 is instance identity** (production copy of 01.12.2026, run by the
  maintainer on 01.12.2026). Another session asked for it and wrote its prediction before the run. The router U is trained before
  24.11.2026 17:34:58 UTC on 84,106 observations. It is scored on the production holdout window (21,025 rows, 805 conversations,
  2,304 failures by the scorer label, 11.0 %), which matches the stored model object of that day.

  | scoring | AUC [95 % CI] | instance indicator alone | within instance |
  |---|---|---|---|
  | all rows | 0.890 [0.839, 0.936] | 0.873 | 0.587 |
  | without the provider-failure class `server` (HTTP 5xx; 20,038 rows) | 0.815 [0.744, 0.886] | 0.795 | 0.576 |
  | the coding agent only (18,370 rows, 481 failures, 96 conversations) | 0.559 [0.481, 0.672] | — | — |

  - The prediction's first part (AUC ≤ 0.65 without the `server` rows) failed. Its second part (the indicator alone is close to the
    pooled AUC) holds.
  - Against the raw outcome tag, 220 observations in the window go from "ok" to label 0, and none go the other way. So the raw tag
    counts 2,084 failures and the label 2,304 (2,084 + 220). All 987 `server` rows are label
    failures (2,304 − 1,317 without them); that they are also raw-tag failures holds if class `ok` equals the raw `ok` tag, which
    the counts match (18,941 = 18,721 + 220) but the file does not state. The rule behind
    the 220 is not broken down.
  - *This corrects the reading of every production router AUC in this paper (4.2, Appendix A):* across the checks of 25.11 and
    01.12.2026, the router's AUC measured which instance acted. It never measured the value of a hint. Within one instance it is near
    chance.

### 4.9 What sleep does for retrieval, and why it must not merge on embeddings (goal Z7)

Sleep (Section 3) is described as consolidation: it condenses experiences into insights and skills, archives what is unused and marks
near duplicates. The agent-memory literature names offline consolidation as underserved [87, §3.1], and a recent architecture
attributes most of its gain to deduplication and near-duplicate merging [88, §9.1]. We measured what this VI's sleep contributes to
retrieval, and whether the dedup step it does *not* take would help. The test was pre-registered before any arm was built
(`docs/PREREG_SLEEP_ABLATION.md`, branch sleep-ablation: frozen 2c25104; supplements 1–3 written before the data they concern;
results 29d344a).

**What the code does.** The ranking reads relevance, recency and importance, plus vector fusion, a reranker and the title anchor; it
reads no edge. Sleep never merges anything: it links semantically close objects and marks `duplicate:possible` at cosine ≥ 0.95, only
across instances, and leaves the decision to an instance. What sleep leaves that a search can see is (a) the objects it creates
(reports, template and reflection insights, solutions from episodes) and (b) the long-term archive of step 5 (experiences unused for
30 days, reports 90 days, knowledge 180 days).

**Design.** Knock-out arms on one production copy (26.11.2026), each its own copy, all searched with the same frozen clock and the same
cached query embeddings and reranker scores, so that arms differ only in the stored state:
- K1 removes every object sleep created.
- K2 restores what step 5 archived.
- K5 does both.
- D1 deduplicates: oldest first, each object absorbs objects of the same kind, visibility and index at cosine ≥ 0.95 (sleep's own
  duplicate threshold); absorbed objects leave every search.
- K4 is a negative control: it removes all semantic edges and duplicate marks, which the code says the ranking never reads.

Primary: Hit@4 at page level on the fixed question set (300 queries, Section 4.5), Holm over K1, K2, K5 and D1, exact McNemar.
Secondary: the two-host questions of goal Z6 (846 questions about a VM and its node, both pages in the top four, with the title anchor of release 0.72.0 on).

**Validity.** The negative control changed no top-10 list and no anchor plan in any set; 20 of 20 repeated queries were identical;
at most 0.5 % of rows were invalid in any arm.

| arm | change in the store | Hit@4 | two-host both@4 |
|---|---|---|---|
| K1 | 473 sleep products removed (0.15 % of 307,333 searchable objects) | 42.7 % → 42.7 % (128 of 300; 0 won, 0 lost) | 82.0 % → 82.0 % |
| K2 | empty: step 5 had never archived anything | identical to the base | identical |
| D1 | 7,709 of 25,186 embedded knowledge objects merged into 2,463 | 42.8 % → 38.8 % (128 → 116 of the 299 queries valid in both arms; 1 won, 13 lost; exact two-sided McNemar p = 0.0018, Holm over 4: 0.0073) | 82.0 % → 0.0 % (691 lost) |

**What sleep writes does not change retrieval.** Its own objects appear in a few result lists (8 of 300 recall lists, 28 two-host
lists) but did not move a single target into or out of the top four. Hypotheses H1 and H2 are not rejected — with not even one
discordant query, not merely "no effect detectable".

**Forgetting has never run.** All 20,675 archived objects came from other paths (replaced documentation pages, superseded knowledge);
none from step 5. The store's oldest object was 18 days old, while step 5 waits 30, 90 or 180 days, and all 168 recorded runs of step 5
archived nothing. Hypothesis H3 is therefore *not testable* on this store, which is not a "no effect" result. Sleep's forgetting can
first act on production on 08.12.2026.

**Embedding dedup is harmful here.** We had predicted no detectable change for D1, following [88]'s dedup-only row (Table 3: 76.8
against 78.4 for plain retrieval, overlapping intervals). [88] measures question-answering accuracy, not page Hit@4, so its row was only the
basis of our prediction, not an expected effect size. That prediction was wrong.
- Recall Hit@4 lost 4.0 points (Holm-rejected; MRR −0.028, 95 % CI −0.051 to −0.008).
- The two-host questions collapsed from 82.0 % to 0.0 %.
- Mechanism, checked on the copy before it was deleted: 156 of the 161 target pages of the two-host questions have the page of a
  *different* host at cosine ≥ 0.95 (median nearest 0.989, maximum 0.9985). The documentation pages of hosts share one template and
  differ in names and addresses, which the embedding barely sees, so dedup merges different entities.
- In every recall query D1 lost, the target page had left the top ten entirely.

This is the failure [88] reports for its aggressive merge arms ("merging … destroys the specific details", §9.2), reached here by plain
dedup on a store of templated pages. **This measurement is the basis of the rule: mark duplicates, never merge on embedding similarity
alone.** A merge needs an identity check beyond the embedding (same title or host, same source page, exact text) and its own
pre-registered gate.

**Errors and limits, named.**
- The first K2 design restored every archived object. The archive is also written by the documentation import and by superseding
  knowledge, so this would have undone more than forgetting; the design was corrected before any data (supplement 1).
- The first start stopped at a path error in the run script before anything was built (supplement 2).
- The first D1 build was stopped after 19 minutes. Every save scanned the whole full-text table, because `id` is an unindexed FTS5
  column. D1 was rebuilt without rewriting the unchanged full-text rows; a test checks that every row is unchanged (supplement 3).
- The size count of active vectors does not leave out merged objects, so D1's size row shows the base values. The merge shows in the
  searchable objects (307,319 → 299,765) and in the exact-duplicate extras (932 → 13).
- D1's candidates included 159 objects that had been merged before the run: 141 of its 7,709 merges hit objects that were already
  invisible.
- The final size count opened the source read-write after every arm had been built.
- K1 does not undo sleep's edits of existing objects (evidence counts, open conflicts, labels, training pairs, the self model).
- One snapshot of an 18-day-old store, documentation-heavy question sets. What sleep does for the hints before an action (`vi_before`)
  was not measured.

### 4.10 The memory on public long-term-memory benchmarks (vi-bench)

Sections 4.7–4.9 measure search on our own production copy. To place the memory among published systems we ran it, unchanged, as the
memory of an answering model on the two public benchmarks most memory systems report: LongMemEval-S [96] (500 questions, each with its own
multi-session chat history; we use the cleaned release) and LoCoMo [97] (10 long conversations, 1,986 questions). One VI index per benchmark unit
(a LongMemEval question, a LoCoMo conversation); objects are rounds (LongMemEval) or turns (LoCoMo), stored as `vi_learn` would store
them and dated with the session date; the answering model gets the memory's top 10 by the default hybrid search with reranker (4.7).
Reader: one open-weight model (qwen3.8; the server reports the weights file Qwen3.8-Flash-Next UD-IQ4_XS GGUF and llama.cpp build
b1-81ff0ca, read on 29.11.2026 — the build at the time of the first runs was not recorded), temperature 0, thinking off, no output cap, one run. The comparisons were frozen before any
scored run (pre-registration with sha256 and commit). The amendments that followed are of two kinds:
- Operational ones (1–5c, 8: retries, windows, slots, locks) and the judge pin (7, before any J-LoCoMo judgment) changed no arm, metric
  or comparison.
- Amendment 6 fixed analysis details the prereg had left open: how the paired bootstrap gives the p value for Holm. It came after the
  per-arm LoCoMo F1 levels (0.4916 and 0.4902) had been seen (27.11.2026 11:59 UTC), but before any paired difference, interval or p
  value for C3/C4 was computed.
So the comparisons are prospective, and the bootstrap p rule is a later-specified detail. LongMemEval is judged with
the official per-type prompts, verbatim, by Claude subagents instead of GPT-4o (a declared deviation; second pass on 211 items,
κ 0.926); LoCoMo with its official F1 code, copied verbatim. All tests in this section are two-sided, as each prereg fixed. Two
tests are one-sided by design: B9's non-inferiority test, which appears here only as "fails", and B6b's load test (Fisher), which was
not achieved (0 idle pairs) and counts as p = 1. The test families, their
sidedness and exclusions are listed in Appendix C; a primary test stands alone.

| | LongMemEval-S accuracy | LoCoMo F1, categories 1–4 |
|---|---|---|
| memory 0.71.2, top 10 | 0.852 [0.818, 0.880] (n 500) | 0.492 (n 1,540) |
| memory 0.72.0, top 10 | 0.852 (n 500) | 0.490 |
| full context, same reader | 0.867 [0.758, 0.931] (n 60, 10 per type) | 0.583 |

*Cost (post hoc, 29.11.2026).* The reader server counts prompt tokens itself. Fitted on 300 of its counts for B1-shaped prompts
(R² 0.91 and 0.98; out-of-sample median error 1.4–3.2 %), the memory's top 10 costs about 5,500 input tokens per LongMemEval-S
question and about 650 per LoCoMo question. The full context costs about 108,000 and 20,000, roughly 20× and 30×. These two values
are extrapolated beyond the calibration range; with the other benchmark's fit they move by 2–3 %. Wall time is not a fair cost
measure here: the prompt cache was on, and the server's load varied between runs. Storage and output tokens were not measured.
*Correction (30.11.2026).* B10 (below) later read the server's own counts on the same prompts: 5,515 and 649 tokens for the memory,
109,534 and 22,912 for the full context. LongMemEval-S is within 1 % of the estimate. The LoCoMo full-context estimate was 13 % low,
because it was extrapolated far beyond its calibration range, so on LoCoMo the full context costs about 35× the memory's input, not
30×. (These are means over all requests, with B10's six loop-guard requests, which carry no counts, as 0. Over the requests with
counts they are 5,548, 649, 109,534 and 22,936; the ratios do not change. Correction of 30.11.2026.) With the prompt cache on, 1,968
of 1,986 full-context LoCoMo requests reused the cached conversation prefix and took a median of 1.9 s, against 59 s for the 16
uncached requests with counts. An exploratory account from the same counts: on LoCoMo the full context sends 35× the memory's input
per question but, with the prefix cached, computes only 679 tokens per request (97 % reused), 1.05× the memory's 648, because B10
asked a conversation's questions in sequence. On LongMemEval-S every question brings its own history, nothing is reused, and the
full context computes 20× per question. The memory's write cost and the cache's server memory were not measured. A cost model that includes prompt caching finds that long-context inference still
pays a per-turn charge growing with context length, while a memory's read cost stays roughly fixed after its write phase [123]. On
small histories, full context also beats a Mem0-style memory by a wide margin [124]; our LoCoMo gap points the same way.

Four pre-stated comparisons, Holm-corrected: the version change has no detectable effect on either benchmark (exact McNemar p 1.000;
paired bootstrap −0.0014 F1, CI [−0.0067, +0.0041]); on LongMemEval-S the top 10 is not detectably worse than the full history
(0.917 vs 0.867 on the 60 shared questions, p 0.508 — n is small, a 5-point difference is inside the noise); **on LoCoMo the full
conversation beats the memory by 9.1 F1 points** (−0.0912, CI [−0.1093, −0.0735], Holm p < 8·10⁻⁴). LoCoMo's 1,540 items come from only
10 conversations, so we added a post hoc check clustered by conversation. Resampling the 10 conversations gives [−0.109, −0.072]. An exact
sign-flip test over the 2^10 sign patterns gives p 0.002, its smallest possible value, and the gap appears in all 10 conversations. With so
few clusters the clustered interval may still be too narrow [111]. Specification of both checks: the bootstrap statistic is the
item-weighted mean difference over all items of the drawn conversations (the item mean's estimand); the sign-flip statistic is the
signed sum of the per-conversation difference sums divided by N, and a conversation whose sum is 0 contributes nothing. The test
assumes that without an arm difference each conversation's sum is equally likely to have either sign (sign exchangeability under a
sharp null); the pairing of the arms on the same items makes that plausible, but nothing in the design guarantees it. [111] discusses
few-cluster inference in general; it does not validate this percentile bootstrap. The ten per-conversation means are stored with the
check (`judge/cluster_boot.json`). A pre-registered repetition (B10, 29./30.11.2026) answered both arms again from the complete store
under pinned conditions: one server build, the model files' sha256 and the stores' content recorded and unchanged across the run. It
reproduces the gap: −0.0941 [−0.1127, −0.0757], clustered [−0.1104, −0.0756], all 10 conversations negative (sign flip p 0.002). On
LongMemEval-S the 60 shared questions give 53 vs 54 (p 1.0), and the memory scores 0.842 [0.807, 0.871] on all 500. In B10 the
full-context LoCoMo arm reused the server's prompt cache in 1,968 of 1,986 requests. B1's cache state was not recorded, but its
wall times (median 2.2 s per request, 57 of 1,986 above 30 s, against 59 s for B10's uncached requests) suggest the same reuse, an
inference from timing; that arm's F1 moved by −0.0001 between the runs. B10's fresh top 10 equalled B8's on 1,948 of 1,986
LoCoMo items. In the 38 others, recall@10 and F1 were unchanged. Two repeated searches returned B10's list for all 38, and 28 of
them had already differed between B8's own searches of different depth; why B8's searches were not repeatable there is not
identified (exploratory). The largest gap is in multi-hop
questions (0.340 vs 0.510), where the memory's evidence recall@10 is lowest (0.454; single-hop 0.802). Split post hoc by what the memory
retrieved, the gap is retrieval, not reading: where the memory returned all gold evidence (991 questions) the reader scores 0.630 with
10 turns and 0.633 with the whole conversation; where it returned none (343), 0.156 against 0.510 — about 86 % of the gap. This is a
selection-based reading, not a causal test. A pre-registered follow-up tested the retrieval side directly. Returning each of the
top 10 turns together with its two neighbours (≤ 30 turns) raises evidence recall from 0.706 to 0.774, and at the same budget it
beats the plain top 30 on single-hop questions (+0.077, Holm p < 6·10⁻⁴). With the same reader this context raises F1 over
categories 1–4 from 0.488 to 0.523 (+0.035, CI [+0.022, +0.048], p < 2·10⁻⁴; clustered by conversation [+0.022, +0.048], sign-flip p 0.002), about ten times the re-run noise floor of §4.10.
That is roughly 38 % of the gap to the full conversation, a rough size because the two were measured at different times. The gain
is single-hop (+0.057; clustered by conversation [+0.036, +0.078], sign-flip p 0.004) and lies on the questions where the top 10 had found no gold turn (F1 0.148 → 0.271). Multi-hop does not
change detectably (+0.016, n.s.), so it needs another lever. The neighbours were chosen by recall on the same questions, so this
shows that the chosen context carries into the answer, not the effect of an independently chosen configuration. Why multi-hop
does not move fits what the benchmark and the multi-hop retrieval literature say. LoCoMo's multi-hop questions "require
synthesizing information from multiple different sessions" [97], and the evidence for a later hop often shares no words or
meaning with the question [102, 103]. A window around the first hits stays in their sessions. In our data (post hoc and
data-informed, not tested), 270 of 282 multi-hop questions have gold evidence in two or more sessions, and 56 % of the gold turns
that the neighbour context still misses lie in sessions without any top-10 hit. Where the neighbours turn a question without any gold turn into one with all of them, F1
rises about equally: +0.46 for single-hop (70 questions) and +0.45 for multi-hop (only 3). Counting every question whose evidence the
neighbours complete, this happens for 8 multi-hop questions against 79 single-hop ones, with gains of +0.19 and +0.40. An earlier
version attached +0.45 to the 8 and the 79; it was corrected on 29.11.2026 when the examiner artifact recomputed it. In LoCoMo's own retrieval baseline, more turns (top 5 to top 50) raise multi-hop F1 from 19.4 to 37.2 [97]. A follow-up
on our retrieval data (data-informed, since it was shaped after looking at the same conversations) separates two kinds of breadth
at an equal budget of about 26 turns. Taking the first 10 hits of a 50-candidate reranked pool instead of a 30-candidate one, each
with its neighbours, raises multi-hop evidence recall from 0.496 to 0.558 (+0.062, CI [+0.039, +0.087]; clustered [+0.047, +0.082]) and loses no category.
Capping hits at two per session adds nothing on top of that. The lever on LoCoMo is the larger candidate pool, not forced session
diversity. The pre-registered confirmation on LongMemEval-S (253 questions with two or more answer sessions, 844 searches) falsified
the session cap in the opposite direction. It lowers round recall (0.919 → 0.883 as retrieved; −0.042, CI [−0.063, −0.020], once both
arms are cut to the same number of rounds), and it also costs on single-session questions (−0.031). The larger pool changes nothing there (−0.004, n.s.), so the
LoCoMo lever does not transfer. Neighbour rounds help on both benchmarks (LongMemEval 0.889 → 0.919). Post hoc and descriptive: the
questions average 2.4 gold rounds in 2.5 sessions, and the cap dropped 44 gold rounds that the top 10 of the 50-candidate ranking already contained (corrected on 29.11.2026; an
earlier version said "the plain top 10", where the count would be 49),
because their sessions had used up their two places. That is the case in which MMR's authors already advised against
diversification: "In cases where relevant documents are few, or cases where very-high recall is necessary, pure relevance ranking
is very appropriate" [108]. A recent study finds the same on non-redundant pools: "diversification harms relevance, evidence
coverage and answer quality on clean pools" [109]. A session cap is a coarse diversifier, not one of the procedures studied there,
so the link is our interpretation. LongMemEval-S retrieval is also near its ceiling for this memory (top-10 session
recall 0.996), and the reranker reads only the first 2,000 characters of a round. We cannot separate these two as reasons why the
pool lever does not carry over. *Correction (04.12.2026).* An earlier version said here that we had found no published
per-category evaluation of neighbour expansion on LoCoMo, from a limited search (three web searches, four papers). A later reading
for B12 (below) found one. MemFit [134] reports token F1 per LoCoMo category (categories 1–4, top 10 verbatim turns) with and without
a ±1 window, and for ±2. Its numbers:
- ±1 against no window, 27B Gemma reader (its Table 7): four-category average F1 rises from 43.56 to 45.42, mostly in single-hop
  (59.63 → 63.88); multi-hop moves from 38.85 to 40.45.
- ±2 against ±1, 8B Qwen reader (its appendix Table 10): average F1 45.66 against 44.19 at 1.44× the input tokens. Single-hop rises
  (60.63 → 62.80), and multi-hop falls (40.22 → 38.52).
- Read in the full text, 03.12.2026.

Its pattern, gains in single-hop and none in multi-hop, agrees with ours. The mechanism itself is established: LlamaIndex's sentence-window retrieval
embeds single sentences and replaces each hit with a window of the sentences around it before generation [110]. A judge-based
score (the Mem0 prompt [98], 300 questions, descriptive) agrees in direction: 0.673 for the memory, 0.827 for the full conversation.

**Event return, and a wider window (B11, 01.–03.12.2026).** A brain-inspired proposal was to segment each session into events and
return a hit's whole event instead of its ±1 neighbours. The rule followed EM-LLM [136]: a unit starts an event when its change
from the previous unit (1 − cosine of the stored vectors) exceeds μ + σ of the previous 10, with events capped at 5 units.

*Retrieval test (pre-registered, B10's search).* It used 211 items whose gold evidence spans two or more units of one session (179
LoCoMo, 32 LongMemEval-S).
- Event return found all gold evidence in the top 10 for 0.417 of the items, against 0.322 for ±1. The difference is +0.095, CI
  [+0.052, +0.142]; cut to ±1's character budget it is +0.062 [+0.014, +0.109]. The gate passed.
- A post hoc control changed the reading. Random boundaries with exactly the same event sizes found all gold in 78–90 of the 211
  items (20 draws), and event return found 88. Where the block is cut mattered no more than chance.
- A plain ±2 window found 106.

*Reader stage (pre-registered by an amendment before any reader request).*
- Event return did not carry over to the answers: LoCoMo F1 for event return minus ±1 is +0.005, CI [−0.025, +0.034] (179 items).
  The gate failed.
- The ±2 window, added post hoc, gave +0.037 [+0.006, +0.068] at 1.50× ±1's prompt characters. This is MemFit's direction but 2.5×
  its +0.015. Reader, items and averaging differ: our items were selected for multi-unit gold, and we report the mean over items,
  not over categories.
- On LongMemEval-S the wider arms answered fewer of the 32 items correctly: ±1 25, event 23, ±2 22 (exact McNemar p 0.5 and 0.25).
  On 32 items this is no evidence either way.

So B11 gives event segmentation no support beyond "nearby turns help".

*B12 (pre-registered; run 04.12.2026).* The ±2 result was tested on items not used in B11's comparison. The pre-registration was
frozen on 03.12.2026, before any reader answer. The items are 1,361 LoCoMo questions and 150 LongMemEval-S questions; all of them
were used in earlier runs (B8, B10).
- Arms: ±1; fixed ±2; and ±2 gated by relevance after SCAR [135]. In the gated arm, a neighbour at distance 2 is kept only if its
  cosine to the question reaches γ times the hit's. γ is calibrated without labels to the midpoint of the two fixed arms' sizes
  (0.948 LoCoMo, 0.952 LongMemEval-S).
- A token gate at 2× ±1's prompt tokens.
- Tests in a fixed sequence on LoCoMo F1: ±2 over ±1, gated over ±1, and gated not worse than ±2 by more than 0.010.
- **Reader change, by amendments before any reader request.** The pre-registered reader was retired from service on the day of the
  run. B12 ran on Qwen4-35B-A3B (Q8_0) with MTP speculative decoding (one draft token), temperature 0, thinking off. All B12 numbers
  belong to that reader; next to B10/B11 they are descriptive only.

| test (LoCoMo F1, n 1,361, paired item bootstrap) | difference | 95 % CI | result |
|---|---|---|---|
| fixed ±2 − ±1 | +0.030 | [+0.015, +0.046] | holds |
| gated ±2 − ±1 | +0.023 | [+0.009, +0.037] | holds |
| gated ±2 − fixed ±2 (margin −0.010) | −0.007 | [−0.022, +0.007] | fails |

- F1: ±1 0.488, fixed ±2 0.519, gated ±2 0.511. Prompt tokens against ±1: fixed 1.49×, gated 1.24×; both pass the gate. The frozen
  rule therefore recommends fixed ±2. Adopting it in the memory is a separate decision.
- The gain shows in all four categories for fixed ±2 except category 3 (0.117 → 0.113, n 70). Category 1 rises from 0.309 to 0.336.
  Category 1 is multi-hop: LoCoMo's own evaluation code says so (repository of [97], task_eval/evaluation.py, commit 3eb6f2c), and
  96 % of its questions have evidence in two or more sessions. Categories 2–4 (temporal, open-domain, single-hop) are named there only
  as a set; we assign them from the questions. So our fixed ±2 raised multi-hop F1 where MemFit's ±2 lowered it [134]. Reader,
  units and scoring differ between the two studies, so this is a difference between setups, not a tested contradiction.
- Gold evidence (descriptive): all of an item's gold turns are among the returned units for 76.9 % of the LoCoMo items with ±1,
  82.3 % with fixed ±2 and 79.8 % with gated ±2. Fewer than 1 % of the turns that ±2 adds are gold (fixed 0.51 %, gated 0.61 %), so
  the reader gained while most of the added context was not evidence.
- LongMemEval-S (150 items, judged, descriptive): ±1 120, fixed ±2 123, gated ±2 122 correct; exact McNemar p 0.58 and 0.79. The two
  judge passes agree on all 90 doubly judged items.
- **Repeat floor.** ±1 sent again on 272 items changed 31.6 % of the answer strings at temperature 0 (earlier reader: 9.3 %), with an
  F1 difference of −0.011 (SD 0.142). The arms ran interleaved and the tests are item-paired, so this noise widens the intervals but
  is common to all arms. Prompt-cache reuse does not explain it (30.4 % change among requests without any reuse). llama.cpp's own
  server tests guarantee identical output only for sequential requests; for concurrent slots a test notes it "is not deterministic
  when using other slot than slot 0". Our server ran four shared slots under production load. Separating slots from speculative
  decoding needs its own run.
- **The repeat floor depends on load (B13, pre-registered, descriptive here).** The same 272 ±1 prompts, sent twice in B12's
  exact configuration one night later, changed 51.5 % of the answer strings [45.4, 57.6], against 31.6 % [26.1, 37.5] in B12. The
  server was busier (median latency 7.1 s per request, against 1.98 s), with two more clients on it. B13's other cells did not
  yield a test: one was invalid after the server's speculative decoding failed and returned corrupted text, and one was not run.
  So a repeat floor cannot be carried from one run to another; only paired, interleaved comparisons, as in B12, control for it.
- B11's post hoc ±2 gain (+0.037, another reader, multi-unit items) and B12's +0.030 agree in direction. Because both reader and
  items differ, we do not count this as a replication.

Next to published numbers these are hypotheses, not comparisons: every published row uses another reader and judge, and on LoCoMo "the
answer prompt, not the memory system, explains the score" [99]. The Mem0 paper's own runs (gpt-4o-mini reader and judge) also have the
full conversation ahead of every memory system (J 72.90 against 68.44 for its best) [98]; 99 of LoCoMo's 1,540 gold answers are wrong
[99]. The audit's "ceiling" of 93.57 % assumes no credit on those items. Under token F1 an answer can still earn partial or full credit
against a wrong gold answer, so this is not a hard cap. 44 of our 404 zero-F1 errors fall on them.

**Updates versus conflicts.** On 46 LongMemEval knowledge-update questions we built four conditions from the same haystack: a genuine
update (U, the later value is right), the evidence removed (N), two values on the same day without an order signal (C), and the same
value twice (S). Retrieval found the relevant sessions in all 184 instances, so differences are the reader's. Without instruction the
reader abstains when the evidence is gone (89 %) and never invents a conflict (S), but in C it reports both values only 30 % of the
time. One added sentence ("if it contains contradictory information and no later statement settles it, report both values") raises C to
93 % (exact McNemar, Holm p 1.1·10⁻⁸) — and costs genuine updates: U falls from 0.935 to 0.522, because 19 correctly updated answers
are now called conflicts. A conflict instruction in prose cannot tell "superseded" from "contradicted"; the memory has to mark which
statement is later. A pre-registered follow-up gave the reader explicit marks (superseded, current, conflicting) as a perfect
detector would set them, plus one sentence on their meaning. Genuine updates are then right in 97.8 % (45 of 46; with the prose
instruction 52.2 %, exact McNemar 21 : 0, Holm p 2.9·10⁻⁶). True conflicts are reported in 100 % (without instruction 32.6 %,
31 : 0, Holm p 3.7·10⁻⁹), and repeated facts are never called a conflict. The same marks are dangerous when they are wrong. On 20
items where a static attribute (a birthplace, a blood type) is stated with two values on two days, a date rule marks the later
value as superseding. The reader followed that wrong mark in 20 of 20 cases and named only the later value. With the prose
instruction it reported both values in 20 of 20. A pre-registered follow-up (B7A4, 29.11.2026) tested a weaker fallback for when the memory cannot prove supersession: a mark
"a later session gives a different value; whether it replaces this one is unknown", plus one sentence asking the reader to decide
from the content whether the thing can change. It restored the conflict report on the 20 static attributes (20 of 20, against 0 of
20 with the wrong supersede mark; exact McNemar 20 : 0, p 1.9·10⁻⁶), but it cost genuine updates. With only the weak mark the
reader hedged on 14 of 46 and was right on 31, against 45 with the supersede mark (0 : 14, Holm p 3.7·10⁻⁴; −30 points, CI
[−43, −17]) and 41 with no mark at all (Holm p 0.031). The frozen reading: the memory should mark "superseded" whenever it has
positive evidence, and use the weak mark only where it has none; the 30-point loss is what such evidence is worth on updates. The
marks are still set as an oracle would set them; how often a real detector can prove supersession is the next question. Language models carry a signal of whether a fact can change at all: in MuLan their confidence, representations and update
behaviour differ between mutable and immutable facts [122] (read in the abstract; measured on parametric knowledge, not on
context). That suggests deciding mutability once per attribute type in the memory, not per item in the reader; this is a hypothesis
for that next step.

The literature we read has the ingredients but not this measurement. Readers are "highly receptive to external evidence … given
that the external evidence is coherent and convincing" and "can be easily deceived" by it [104]. Our C2 facts are fictional and
personal, so the reader has no memory of its own to resist with, unlike the memorised facts behind the stubbornness in [104, 105].
For credibility labels, their precision is "a primary factor limiting" credibility-aware generation, and dropping low-credibility
documents is worse than keeping them labelled [106]. We found no study that gives the reader a wrong supersession or recency label
and counts how often it is followed. The search was limited: four papers, one of them read only up to §4.3. Our reading for the
memory's design is an interpretation, not tested: mark "superseded" only on positive evidence (correction words, an attribute that
can change), use a weaker "later, relation unknown" otherwise, keep both statements visible, and give the reason with the mark.

**Two measurement lessons.** First, the reader is **not deterministic at temperature 0**: where both versions retrieved the identical
turns and the prompts were byte-identical in length, 181 of 1,950 LoCoMo answers (9.3 %) still differ as strings. Version comparisons
on one run therefore measure version plus reader noise. A pre-registered repeat run measured that floor: the identical prompt sent
twice gives a different answer for 10.0 % [6.6, 14.9] of 200 LoCoMo questions and a different judge verdict for 2 % [0.6, 7.0] of 100
LongMemEval questions (whose wording changes for 41 %). Neither a second request of ours in flight nor switching the prompt cache off
changed the rate (exact McNemar p 1.0 and 0.50; the cache was in fact reused in only 1 of 1,200 requests, so the second test
compared cold with cold); descriptively, answers changed about a quarter as often when the shared inference
server was idle (3.4 % vs 8.9–17.5 % on LoCoMo), which fits batch-dependent arithmetic in the server [101] but is not a test. By the
rule fixed beforehand, the version difference on LoCoMo (−0.0014 F1) lies inside the noise floor of ±0.0034 and the 4 % discordance on
LongMemEval inside the flip interval: neither is distinguishable from the reader's own variation. A second pre-registered run forced the
cache case. Each of 200 LoCoMo prompts was sent cold, cold again, and once on the reused prompt state (only the last 4 tokens
recomputed, verified for all 200). The prediction that reuse adds variation was falsified, in the opposite direction. The reused
answer differs from the first cold one in 7.5 % against 12.5 % for the second cold one (discordant 3 : 13, Holm p 0.043). Sent right
after the cold request, it repeats it almost exactly (2 of 88 differ, against 12 of 88 for a fresh cold repeat), and F1 is unchanged.
Variation enters when a prompt is processed afresh, which fits batch-dependent kernels [101] and llama.cpp's own caveat that cached
and uncached logits are not bit-identical [107]. A cached re-run is therefore not an independent draw, and repeat-noise designs must
switch the cache off. We found no published measurement of this cache-hit agreement. The mechanism is a hypothesis: which server
slot a reused request read, and the batch composition at each prefill, are not visible to a client. Second,
**the store's history changes retrieval inside one index.** The full-text half of the hybrid search ranks by FTS5's bm25, whose
statistics cover the whole table [100], not the index searched. Our harness stored and queried LoCoMo conversation by conversation, so
the first conversation was searched against one tenth of the final store: a fresh search on the complete store returns the stored top
10 for 5 of 5 questions of the last-built conversation and 0 of 3 of the first, and is itself deterministic on repeat. The LongMemEval memory was built in the same order (one store, question by question). We first called its effect unchecked (a
hypothesis); it has since been checked. A fresh top 10 on the complete store equals the stored one for 354 of 422 questions (B9),
so it moved for 16 %. The follow-ups (neighbours, pool, session cap) searched the complete store, and there the plain top 10 scores
LoCoMo F1 0.488, against 0.492 on the growing store. B10 then re-ran both arms on the complete store: the memory
arm moved by −0.003 F1 from the first comparison, and the gap stays −0.094 (above). For the
benchmark numbers above this is a property of the procedure (the published LoCoMo results stay as measured); for the memory it means an
index-restricted search is not independent of what else is stored — benchmark harnesses should build the whole store before querying,
and a per-index full-text statistic is an open design question.

### 4.11 Template pages: identity in the embedding key, and a guard for any change to the vectors

**The problem.** Inventory pages of different hosts follow one template. The embedder places them at cosine 0.95–0.9985 to each other.
Merging objects at cos ≥ 0.95 in the sleep ablation dropped the two-host questions from 82 % to 0 % (4.9). We asked two questions:
- Does putting an object's identity hashtags (its own `host:` and `service:` values) into the text that forms its embedding key make
  the wrong host's page rank first less often?
- Which check must any change to the vectors pass?

The prereg was frozen on 01.12.2026 before any arm vector existed (vi-mcp `sep-guard` 475a2c7e). Amendment 1 (b6e20566) added a
fresh-vector arm before any search.

**Design.** One working copy of the production memory of 01.12.2026, code v0.74.1. The 14,862 embedded objects that carry a `host:` or
`service:` tag (of 109,637 vectors) get a different vector in each arm:
- **A:** the stored vectors;
- **B:** the object's own identity tags as a prefix of its text;
- **C (placebo):** the prefix of another object, assigned by a seeded derangement in which no object gets a prefix sharing a tag with
  its own;
- **F:** fresh vectors without a prefix.

Everything else is fixed: a frozen clock, a shared cache of query embeddings and reranker scores, and the same 1,146 questions.

**Measures.**
- **Lure set:** 816 two-host questions on 136 VMs.
- **Confusion:** the first result of the hybrid list that comes before the question's own page is another host's inventory page.
- **Gates:** G1, the relative confusion drop is at least 20 % and the CI upper bound is below 0; G2, both@4 on the two-host questions
  has a lower bound above −1 point; G3, Hit@4 on the recall set has a lower bound above −1 point.
- **CIs:** 95 % cluster bootstraps, 10,000 resamples.

The placebo follows Kuehlkamp et al. [131], who found that shuffled heading paths "buy nothing" over no prefix. The geometry is
reported apart from the ranking, after Yassa & Stark [133]: output separation and behavioural discrimination are different measures.

**Result: identity keys fail** (RESULT_SEP_GUARD, `sep-guard` 95ca3b27).

| Gate | A | B | B − A, 95 % CI | Verdict |
|---|---|---|---|---|
| G1 hybrid confusion (n 814 paired) | 5.90 % | 6.39 % | +0.49 points [−0.74, +1.84] | not met; the change goes the wrong way |
| G2 both@4 (n 844, 141 VMs) | 81.87 % | 81.52 % | −0.36 [−0.83, 0.00] | met |
| G3 Hit@4 on recall (n 299, 148 pages) | 42.47 % | 42.14 % | −0.33 [−1.01, 0.00] | not met by one question (B lost 1, won 0) |

- **B against F** (fresh vectors, no prefix): confusion +0.37 [−0.98, +1.72]. The prefix brings no reduction here either.
- **A against F:** +0.12 [−0.25, +0.49]. Fresh vectors alone change nothing.
- **Placebo C against A: +5.28 points [+3.19, +7.48]** (11.18 % against 5.90 %). A key with the wrong identity moves the wrong host's
  page to rank 1.
- **Geometry**, Ramsauer et al.'s separation Δ = 1 − max cos to another host's inventory page [132], median over the 136 lure pages:
  A 0.0094, F 0.0094, B 0.0224, C 0.0258.
  - Every prefix spreads the template pages apart.
  - The correct prefix does not improve rank 1, and a wrong one makes it worse.
- **Hypothesis, not tested:** 354 of the 590 inventory pages carry a `host:` tag that names another host mentioned on the page. B
  therefore gives part of the pages a partly foreign identity.
- **Validity:**
  - Invalid rows are at most 0.3 % per arm and set.
  - Arm A searched again at the end has an identical top 10 on 100 of 100 questions per set.
  - The source copy hashed the same before and after.

**The guard, applied to a real change.** The guard lines are L1 (lure confusion after − before ≤ +1 point), L2 (both@4 lower bound
> −1 point) and L3 (Hit@4 lower bound > −1 point). They are the check that any change to the vectors must pass. The placebo's
+5.3 points is far above L1.

Release 0.76.0 re-embeds an object whose current text differs from the text its vector was made from. Before, a vector was made only
once, so an updated object kept the vector of its first version. The guard ran this fix (commit 434ee189) on a fresh, approved working
copy on 01.12.2026, 19:20:47–19:32:42 UTC, with the unchanged v0.74.1 search before and after (`sep-guard` ae93e949):
- 2,668 vectors were re-embedded in 167 requests (median 0.307 s).
- Per-table content digests over sorted rows: of 52 tables and 6,303,539 rows, only the vector table changed.
- L1: 5.90 → 6.02 %, +0.12 [−0.25, +0.49] (n 814).
- L2: both@4 81.87 → 81.87 % (n 844). L3: Hit@4 42.47 → 42.47 % (n 299).
- **Guard pass.** It shows only that nothing got worse. Whether the current vectors answer better is not measured.

**In production.** 0.76.0 was released on 02.12.2026 (tag v0.76.0 → 32765500, code 434ee189). It was installed on the production host at
10:36:58 UTC, with health "ok" at 10:37:02 UTC, both services active and no journal errors (deploy script output, 02.12.2026). The first
pass at 10:38:22 UTC checked 25,000 vectors. Of these, 22,376 got only their text hash, 2,624 had a text change after their vector by
the change log, and those 2,624 were re-embedded at once (server journal, 02.12.2026). That this differs from the copy's 2,668 because
production changed after the copy is a hypothesis.

### 4.12 The search anchor in production (Z6)

Questions about one host often name it, and the page titled with that host is the answer. The anchor puts that page — and the pages of
the hosts it mentions, one hop — in front of the ranked list, admitted by the same filter and visibility as every candidate. It shipped
in 0.72.0 behind a switch whose default `auto` turns it on exactly when the release's pre-registered offline gate passed. *Measured
(gate, 25.11.2026, test half of the pre-registered set):* both@4 — the host page and the answer page among the first four — rose from
14.4 % to 84.6 %, while general recall did not move (Hit@4 36.3 % → 36.3 %, Hit@1 25.0 % → 25.0 %). The switch has been on since
26.11.2026. A seven-day watch with a decline rule fixed beforehand (nightly hybrid MRR below 0.351 or Hit@4 below 0.403) found no decline
on any night of 26.11.–03.12.2026: MRR 0.369–0.374, Hit@4 0.420–0.427 on the fixed question set (Section 4.5). Over the same seven
days a language-model judge (UMBRELA grades) found a relevant first hit in 36 % of 187 judged real searches. The share of "nothing
relevant in the top ten" rose from 24 % in the baseline week to 41 %. *Hypothesis, not tested:* the baseline week was unusually good
and the mix of searches shifted (tag searches dominate). The rise is not in the decline rule.

### 4.13 A reranker that answers differently under load (F3)

The cross-encoder reranker (bge-reranker-v2-m3 on llama.cpp's server) returned bit-identical scores for one fixed request (a question and
30 documents) when it ran alone. Under two concurrent load loops the order changed in 50 of 50 requests, and the top-ten set in 25 of
50, with score shifts up to 0.091 logits. A second item (F3b) changed order in 25 of 50 requests, at ranks 23–25 (vi-bench B10
follow-up, 01.–02.12.2026). Two remedies were tested:

- **A deterministic tie rule, not adopted.** Clusters of near-tied scores are kept in rank-fusion order. Its effect on F3 was not
  monotone in the tie width: a cluster boundary near a real score gap flips under load instead of the gap. At the width frozen in
  advance (twice the largest per-document shift) it changed nothing on F3b. The rule was frozen after F3b had been collected, and that
  deviation is named; F3b's raw top ten never changed, so F3b could not show a gain there.
- **One server slot, measured, not adopted.** llama.cpp packs the documents of concurrent requests into one batch, and its kernels are
  not batch-invariant (He et al., *Defeating Nondeterminism in LLM Inference*, Thinking Machines, 2025; llama.cpp states no bit-identical
  guarantee across batch sizes). With the production build and model on a test GPU, `--parallel 1` gave bit-identical scores under the
  same load on both items, while `--parallel 4` (production's setting) reproduced the shifts. It cost 4–7 % more time on short documents
  and about 2.8× on F3b's longer ones. *Hypothesis:* one slot processes the documents one after another. Production keeps four slots
  (the user's decision, 04.12.2026).

Consequence for every search A/B comparison in this paper: reranked top-ten lists near the cut can differ between runs without any change
of code or data, so such comparisons report the repeat-run variance.

### 4.14 Learned retrieval weights on generated searches (Z7R-S, stopped at DEV)

Z7 asks whether the memory can learn what to put first. Z7R-S tested one concrete form: a learned, centred correction of the bge-m3 query
vector, mixed into plain cosine ranking with a weight α. The estimand is agreement with a blinded second model on synthetic searches
from one generator, not relevance for real users:
- a teacher model (Qwen4-35B-A3B) wrote searches about memory objects;
- the encoder was bge-m3 (1,024 dimensions, mean pooling);
- a blinded rater (Qwen3.6-35B-A3B) graded the candidates.

The pre-registration was frozen on 16.12.2026 (sha256 90229dcd…, commit 03f24de0), with amendments 1 to 3a and 4. Its rule (line 53)
says: if the largest mean lower paired Hit@4 gain over cosine on DEV is below +0.02, α = 0 is locked and TEST is never generated.

**TRAIN.**
- 750 sources gave 686 accepted questions. The others were excluded for length (34) or for evidence not grounded in the source (30).
- Of 684 graded rows, 658 had an agreed pair of sets, and the first 500 were used.
- The fit had 1,817 positive–negative pairs. Its objective was 0.71198, against 3.46574 at zero, with gradient norm 1.0e-8.
- The learned direction was nonzero, so the study went on to DEV.

**DEV** (100 cases, 23.12.2026; pool 109,007 objects; [min, max] are the bounds over 10 unknown grades, all from one task the rater
answered invalid twice):

| α | Hit@4 [min, max] | mean lower paired gain vs α = 0 |
|---:|---|---:|
| 0 (cosine) | 0.86 – 0.87 | — |
| 0.0625 | 0.85 – 0.86 | −0.01 |
| 0.125 | 0.85 – 0.86 | −0.02 |
| 0.25 | 0.87 – 0.88 | 0.00 |
| 0.5 | 0.72 – 0.73 | −0.15 |

The largest mean lower gain is 0.00 < +0.02. So α = 0 is locked and TEST was not generated; at α = 0.5 the correction is clearly worse.
Cosine already ranked the source among the first four in 86–87 of the 100 cases, so at most 13–14 cases were left to win. The
coordinator recounted from the sealed inputs with its own kit, taking 26 file pins only from the receipt chain, and agreed in every
field.

Named deviations:
- DEV ran on 23.12.2026, 10:51–11:07 UTC, inside the inference host's weekday production hours. That was a direct user decision,
  frozen as amendment 4 before any DEV stage; the frozen code bytes are unchanged.
- The grader's first start failed before any rater request, and the second start graded all 100 tasks.
- A data-loss recovery on the analysis host on 21.12.2026 is named in the result.

*What it does not show:* equivalence with cosine (100 cases, one generator, one rater), or anything about field searches. Nothing was
activated. (Source: `research/z7r/RESULT_Z7RS.md` and `RESULT_Z7RS.json`, branch z7r-direction, commit 3f14847f.)

### 4.15 A frozen reorder adapter on questions written by another model family (hybrid follow-up V6, adapter chosen)

A separate follow-up worked on a masked copy of a company knowledge base: titles of at most 300 characters and bodies of at most 600, with
bge-m3 vectors. Its adapter is a frozen linear correction (weights W, b) of the question vector, which only reorders the cosine top 20.
- It was fitted in an exploratory step V3, on 1,205 training families with index questions written by Qwen4.
- The depth of 20 was chosen after the V3 results were known.
- Two held-out checks before V6 used Qwen4-written questions, the same model family that wrote the adapter's training questions. Their
  result files are not public, so their numbers are left out here.

V6 removes that one limit: Claude writes the questions.

**Design.** The pre-registration `CLAUDE_V6.md` was frozen on 25.12.2026 (commit 8d43bd19). Amendment 1 seals the question vectors
before ranking (ad0f5fc2). Amendment 2 aligns author answers by position instead of by a copied family ID (0bd11389). Both were made
before any question was sealed or any rank existed.
- **Pool and draw.** The pool is 11,012 fresh families (all earlier locks removed), and 12,512 objects are ranking candidates. 2,600
  families were drawn in SHA-256 order.
- **Authors.** Claude subagents (claude-sonnet-5-5) saw only the masked excerpts. Each wrote one question with a verbatim evidence span,
  or a skip with a reason.
- **Fixed rules.** A question has 4–25 words and at most 250 characters. Its evidence occurs verbatim and has at least 4 characters. It
  contains neither the evidence nor the family ID, shares no four-word sequence with the passage, and is no duplicate.
- **Seal.** The first 2,000 valid questions in draw order were sealed.
- **Primary measure.** Top 4, with an exact two-sided sign test on the discordant questions. The adapter is chosen if it has more wins
  than losses and p < 0.05. The planned power was 0.93 at n = 2,000.

**Counts.** Of 2,600 drawn, 2,000 were valid:
- 206 excluded for a copied four-word sequence;
- 65 skipped;
- 2 duplicates;
- 1 with evidence not verbatim;
- 326 not needed beyond the 2,000.
The encoder parity gate gave a minimum cosine of 1.0.

| on 2,000 questions | cosine | adapter |
|---|---:|---:|
| source in top 4 | 1,488 | 1,513 |
| source in top 1 (descriptive) | 1,084 | 1,131 |
| source in top 20 | 1,759 | 1,759 |
| MRR@20 (descriptive) | 0.6427 | 0.6600 |

Top 4: **64 wins, 39 losses, p = 0.0176, so the adapter is chosen**. The net gain is +1.25 points (25 questions). At top 1 the adapter has
113 wins and 66 losses, reported only.

Codex recounted independently with its own code. It rebuilt the selection, the seal counts and all 2,000 rank pairs from the sealed
vectors and the adapter weights, with 0 deviations. Encoder parity was checked from the report only.

*Post hoc, not pre-registered:* in 55 accepted questions, the family ID typed by the author did not match its batch (amendment 2).
Without them, n = 1,945, top 4 rises from 1,446 to 1,472, with 63 wins and 37 losses (p = 0.012).

Three deviations are named:
- One author ran shell commands against its own answer files.
- One author used helper subagents.
- After a counts-only dry run, the two remaining reserve batches of the draw went to new authors.

*Limits:* the questions are synthetic, by one model family, about the source passage. Only the source family counts as a hit, and the
four-word rule may make questions harder than real searches. The coordinator wrote the plan, supervised the authors and ran the
measurement; the recount guards the computation, not the questions. The adapter was not activated, and nothing in the product changed.

Z7R-S (4.14) and V6 differ in corpus, correction and label (a rater-graded set against the source passage), so neither result predicts
the other. (Sources: `research/hybrid_followup/CLAUDE_V6.md`, `AMEND_V6_1.md`, `AMEND_V6_2.md`, branch hybrid-followup, commit 0bd11389;
the result `research/hybrid_followup/RESULT_V6.md`, commit 42db2d4c, with the sealed `RESULT_V6.result.json` and
`RESULT_V6.seal_counts.json` beside it; recounted by the coordinator and by Codex.)

### 4.16 A label for each single hint: per-hint withholding (Z19 Phase 1, methods only — no data yet)

Z7 lacked a label that says whether showing *this* hint raises the chance that the action succeeds (4.8). Phase 0 tried to estimate it
from the logs of the existing design and ended with no decision:
- the doubly robust router arm had an effective sample size of 21;
- it was identifiable on only 1,120 of 4,354 test actions;
- only 7 of 870 labels could be formed for a single hint.

The cause is in the design. The whole-set hold-back (4.3) hides all hints of an action at once, so a policy that drops one hint has
probability 0.

Phase 1 gives every shown hint its own coin (pre-registration frozen at 2c69efa8; implementation c121796d, released in 0.86.0):
- **Coins.** On eligible actions that the whole-set hold-back (q = 0.2) did not hide, each hint is withheld independently with
  probability ρ = 0.25.
- **Exemption.** Hints that carry a rule of the user (`topic:requirement`) get no coin. They held 4.84 % of the shown slots in the
  pinned window.
- **Cost.** A non-exempt hint is not shown in 40 % of eligible actions, instead of 20 % before.
- **Label.** For each hint, the mean of its known-propensity inverse-probability scores of r(shown) − r(withheld), fitted on 60 % of
  conversations, with the stratum baseline cross-fitted.
- **Decision.** The AUTOC of the label's ranking on the other 40 %, with a one-sided 95 % half-sample bootstrap bound by conversation.
  The result is "yes" if that bound is above 0, the point estimate without the stratum baseline (m = 0) is also above 0, and all
  gates passed.
- **Size.** The decision is taken only at 41,100 coin pairs, about day 60 on the pinned volume of 254.4 eligible actions a day.
  Otherwise the result is "no decision (underpowered)".
- **Guardrails.** A daily monitor checks four gates: logging completeness, sample ratio, a one-sided harm confidence sequence, and
  technical errors.
- **Power.** Even at the target, Phase 1 can detect only large differences between hints: with a perfect ranking, a split of ±δ/2
  needs δ of about 6.6 points of success.
  A harm of about 4 points is caught by the target in 81 % of simulated runs.

As of 26.12.2026, 0.86.0 is deployed with withholding **off** (ρ = 0), so no Phase 1 action exists. Switching it on needs the user's
separate yes to the harm the run accepts. The full methods section, with every source, is `docs/PAPER_Z19_SECTION.md` (branch
z19-phase1, commit 7a536616, sha256 0c04f62b…, recounted by the coordinator).

<a id="vi-retrieval-studies"></a>

### 4.17 Programming a writable output layer and retrieving by question meaning

[Result counts and source checksums](RESULT_SELECTOR.md)

The per-query outputs behind §4.17–4.20 are kept in a local, gitignored experiment archive that also holds internal
inference data and is not published; [RESULT_SELECTOR.md](RESULT_SELECTOR.md) lists the aggregate counts and the SHA-256 of
every file used, so the counts can be checked against the archive but not replicated from the repository alone.

Can the VI supply an object through weights, and does that improve which object a language model chooses?
We separated selection from readout. These exploratory tests reuse synthetic German IT questions with one assigned
English title each. Success means choosing that title. No production feedback or free-form answer quality is measured.

**Changing the scores.** For eight visible titles we added 20 times the cosine with each title to its choice logit.
The query was either the unit BGE embedding q or the normalized 1,024-dimensional VI projection qW + b.
On 80 questions Qwen3-0.6B scored 24 unchanged, 27 with cosine and 30 with the VI projection.
Rotating the options by four places gave 24, 31 and 32. Qwen4-35B-A3B scored 73 in all three original conditions
through an external logit bias. On a further 64 questions the unchanged, fixed and learned adaptive interventions
scored 33, 33 and 32 for Qwen3 and 61, 60 and 60 for Qwen4. We found no consistent benefit.

**Writing values.** We attached a key matrix and a per-object, per-step one-hot token table to frozen Qwen3.
The selected row added 80 to the corresponding token logit at each step, including the end token.
Titles were absent from the prompt. With exact addresses, all 64 titles and all 64 revisions were reproduced.
Clearing each value produced immediate termination in all 64 cases. Keys remained as tombstones.
The dense tensors took 1,060,736 bytes for 1,592 bytes of title text. This demonstrates programmable copying.
A database lookup can return the same title directly. There is no evidence here of factual learning in the backbone.
With semantic addresses over all 64 objects, a generated German question per title gave 43 correct choices by cosine
and 40 with the VI projection. With the topic supplied, Qwen4 chose 8/64 from opaque labels alone, 43 with external
memory bias, 57 with four titles in context and 59 with eight. Prompt totals were 4,338, 4,338, 5,774 and 7,290
tokens respectively, excluding key generation.

**Which question describes the object?** Qwen4 saw groups of eight titles without the test queries.
We pooled both sets into 144 objects across 18 topics and removed the topic restriction at retrieval.
The five keys represent a detailed question, a symptom, a goal, an administrator formulation and an everyday phrase.

| Cosine scoring rule | Correct first | Correct within four |
|---|---:|---:|
| Detailed question | 70 | 108 |
| Normalized centroid of five unit keys | 63 | 99 |
| Maximum of five | 72 | 106 |
| Mean of the two largest scores | 71 | 108 |
| Fitted convex combination, post hoc | 77 | 114 |

The planned centroid comparison won 21 and lost 28 queries (two-sided exact sign flips of whole topics, p = 0.3705).
The output layer copied 144/144 selected titles, including all 81 retrieval errors.
The exploratory combination fitted regularized cross-entropy on 17 topics at a time, excluding the remaining topic
from both training questions and objects. We searched all 144 objects for the omitted questions.
Only the detailed and symptom keys received weight. A single unnormalized weighted key preserves this score by linearity.
The 11 wins and four losses (p = 0.1875) need independent replication. These tests assume independent topics.

On the reused 64-object subset, averaging three detailed questions raised first-place hits from 43 to 50
(p = 0.125) and top-four coverage from 61 to 63. With the topic supplied, all 64 targets then appeared among
four displayed titles, yet Qwen4 chose 56 correctly against 57 with one key. Four responses named hidden options.
Question length varied and semantic equivalence was unchecked. The next test will restrict valid choices to
visible candidates and examine whether a small selector can learn from model feedback.

### 4.18 Can a small network learn the final choice from Qwen4?

[Result counts and source checksums](RESULT_SELECTOR.md)

We fixed the four highest cosine matches to the detailed question from §4.17. The assigned title was present
for 108 of 144 queries. Qwen4-35B-A3B received the query and four titles in seeded random order, then in reverse.
A grammar allowed only A through D. The model had to choose even when the target was absent.
Each pass cost 13,005 prompt tokens. The choices agreed on 111/144 queries and 92/108 with the target present.
These are offline model votes on reused examples. They do not measure user satisfaction.

We scored each candidate with a shared 24 → 12 → 1 network (tanh, 313 parameters). For the five keys and the
title we computed cosine scores with both the original and VI-projected query, plus each score's difference
from the maximum across the four. The network received neither text nor option letters.
We standardized features on each training fold and minimized four-way cross-entropy with AdamW
(60 full-batch updates, learning rate 0.02, seed 26). The primary target mixed 75% assigned label with 25%
mean model vote. Each of 18 folds omitted one topic, including any training list containing a candidate from it.
We trained on 81–100 lists per fold with the target present and scored all eight held-out questions.
Repeating the fits without loading the omitted votes reproduced all predictions.

| Selection rule | Correct out of 144 |
|---|---:|
| First cosine match | 70 |
| Network with mixed targets | 70 |
| Network with assigned labels alone | 73 |
| Network with model votes alone | 69 |
| Linear score with assigned labels | 73 |
| Earlier fitted combination within the same four | 76 |
| Qwen4 reading the titles directly | 97 |
| Qwen4 with order reversed | 96 |

The planned mixed network corrected 14 errors and introduced 14 (two-sided topic sign flips, p = 1).
Direct Qwen4 selection corrected 31 and introduced four against cosine (exploratory p = 0.000275).
Its 97/108 conditional accuracy becomes 97/144 end to end. Of 47 errors, 36 originated in retrieval.
The model read text unavailable to the network. The observed advantage cannot be attributed to reading VI weights.
The same model family also wrote the retrieval keys. Reused topics, overlapping training folds and multiple
comparisons limit inference. A fresh test should measure candidate coverage, abstention and answer quality separately.

We passed the held-out addresses from the mixed network to the programmed Qwen3 output layer.
All 144 decoded sequences matched the selected titles exactly. Only 70 matched the requested objects.
The layer transmitted every selection error.

### 4.19 Which negative examples did the selector learn from?

[Result counts and source checksums](RESULT_SELECTOR.md)

Section 4.18 already contrasted four candidates. For score sᵢ the cross-entropy gradient is pᵢ − yᵢ.
Each zero-target competitor is pushed down. Mixing teacher votes into y can reward a mistaken choice.
We also dropped lists without the target, so the model never learned to decline. The preference exports
in §6.2 and the distractor and missing-evidence design in [the training guide](FINETUNING.md) address
different tasks. Here we trained only the selector.

**Sampling test.** On the same synthetic queries we rebuilt each training index after removing the held-out
topic, retaining all 136 remaining objects. Test lists stayed fixed at four global hits. The architecture,
optimizer and seed followed §4.18 with assigned labels alone. Natural lists containing the target supplied
100–108 training rows per fold. For the augmented condition we included every training query, inserting the
target alongside the three highest scoring non-targets. This also changes the population of training queries.

| Training lists | Right object /144 | Wrong object | Correct declines | Declines with target present |
|---|---:|---:|---:|---:|
| Natural, target present | 74 | 70 | 0 | 0 |
| Target plus three nearest alternatives | 57 | 87 | 0 | 0 |
| Target plus three random alternatives outside the nearest three | 67 | 77 | 0 | 0 |
| Target plus two nearest and one random | 57 | 87 | 0 | 0 |
| Natural, including misses, with a fifth fixed zero logit for decline | 60 | 46 | 12 | 26 |

The planned augmentation comparison gained six and lost 23 (topic sign flips, p = 0.0039).
Against random alternatives on the same queries it gained nine and lost 19 (p = 0.063).
Allowing decline yielded 72 correct actions versus 74 (p = 0.875). A missing assigned ID is only a proxy
for missing evidence. Other titles might also be valid.

**Explicit penalties.** Returning to the original §4.18 folds reproduced all assigned-label predictions.
Across 108 reachable questions, 23 of 216 votes selected a different ID on 19 questions.
In a post-hoc test each wrong training vote added half of softplus(s_wrong − s_target) to that row's loss.
Both models scored 73/144, with two gains and two losses. This is a pairwise ranking loss, distinct from DPO.
All tests reuse topics and a single seed. These results do not establish how language model fine-tuning would respond.

The design draws on [negative sampling in retrieval](https://arxiv.org/abs/2104.08051),
[false-negative filtering](https://arxiv.org/abs/2407.15831), [RAFT distractors](https://arxiv.org/abs/2403.10131)
and [unanswerable questions in SQuAD 2.0](https://arxiv.org/abs/1806.03822).

### 4.20 Predicting an object symbol with a tiny GPT

[Result counts and source checksums](RESULT_SELECTOR.md)

Can a model predict a stable address from another description of a known object? We randomly assigned
one atomic output symbol to each of the 144 objects of §4.17. Each symbol maps to a VIL topic filter.
We verified parser acceptance for all addresses. The experiment ends at ID prediction, before any database call.
This adapts the idea of [direct identifier prediction](https://arxiv.org/abs/2202.06991) to a closed vocabulary.
It does not test the execution of VIL programs or generalization to newly added objects.

Training used five generated German formulations per title (720 rows). No normalized training string matched
a test query. All 143 other IDs competed in the softmax. The 144 evaluation queries were already known to the
experimenters. The linear model minimized summed cross-entropy plus 0.05 times the squared Frobenius norm
of its bias-free weight matrix over frozen BGE embeddings.

We reused the tiny GPT blocks from the from-scratch study (branch llm-from-scratch, 777721fd, three layers,
width 64, four heads, RoPE). Each run predicted only the next object symbol at a final marker. Inputs were
either word tokens learned from scratch or one learned linear projection of a frozen 1,024-dimensional BGE
embedding followed by the marker. Of 1,584 test word occurrences, 378 were outside the training vocabulary.
We used AdamW at 0.002, batch 48, 30 epochs and seeds 0, 1 and 2, with no test-based checkpoint selection.

| Input and predictor | Training hits /720 | First /144 | Within four /144 |
|---|---:|---:|---:|
| Single detailed question, cosine | — | 70 | 108 |
| Five-question centroid, cosine | — | 63 | 99 |
| BGE to linear symbol scores | 717 | 68 | 106 |
| Words to tiny GPT | 720 each | 23, 15, 20 | 33, 29, 32 |
| BGE to tiny GPT | 720 each | 27, 27, 27 | 56, 62, 53 |

The planned linear comparison against the centroid gave p = 0.28125 by two-sided topic sign flips.
Shifting symbol bindings by one object reduced first-place hits to 0–2 per run. Reloading all seven checkpoints
and using the original GPT forward path reproduced the predictions. Perfect training accuracy did not transfer
to new phrasings. This small, balanced pilot provides no evidence for replacing cosine retrieval with a tiny GPT.
The usefulness of shared semantic symbols across objects remains open.

### 4.21 Composing an address from shared roles and learning a correction rule

[Experiment, predictions and controls](../research/role_lookup/README.md).
Following the rule search in EXAPTATION_PAPER §5.9, we enumerated small conjunctions and decision rules.
We supplied the vocabulary and the candidate operators. The task measures recombination within a synthetic
schema. Its scores cannot be compared directly to §4.20.

A catalog crossed eight resources, six operations and three environments. We held out 48 of 144 tuples
by index sum modulo three. Each remaining tuple supplied six German requests. The first pilot overused
a few decoys. In a post-hoc control we paired each request with a reversal, so that each tuple was equally
often requested and rejected. The tiny GPT used the blocks and optimizer schedule of §4.20, with either
one ID head or three role heads. Each role head competed only against values of the same role.

| Predictor | Exact hits across three new templates /144, seeds 0–2 | Extra correction pattern /48 |
|---|---|---|
| Single ID | 0, 0, 0 | 0, 0, 0 |
| Word counts with linear role heads | 61, 57, 62 | 3, 6, 8 |
| Tiny GPT with role heads | 122, 113, 100 | 0, 0, 0 |
| Handwritten correction parser | 144 | 48 |
| Induced rules requiring agreement | 144 | 0 (48 declines) |

Test IDs had no positive examples for the single head. All role GPTs solved both paired correction
templates perfectly, yet scored only 26, 17 and 4 of 48 on a reordered simple request. The additional
pattern dropped the conjunction before the negation. This broke every neural run.

A search over 16 conjunctions selected equality of resource, operation and environment and discarded
a nuisance bit. We verified all tuple pairs in memory and checked missing and duplicate records there.
Each of 144 complete VIL addresses returned exactly its assigned object in temporary SQLite.

For language interpretation, four of 26 candidate rules tied at zero training errors with one condition.
Their disagreement caused all 48 declines. Adding one training example of the troublesome pattern removed
one rule. The other three agreed correctly on all 48 held-out tuples. This post-hoc repair had seen the
pattern. On two further patterns using “stattdessen” the system declined all 96 requests. The simple
handwritten baseline already solved the original templates. No advantage on unrestricted prose is established.

### 4.22 From synthetic roles to recorded VI searches

[Code, exclusions, counts and checksums](../research/vi_roles/README.md).
We extracted roles automatically from existing tags and text on a read-only snapshot. Seven binary signals
captured entity, action, context, topic, first-line, numeric identifier and word coverage matches.
The action vocabulary was supplied by hand. We searched 29 policies (unchanged, single signals and pairs)
on the first 152 eligible searches, preferring fewer conditions on ties. The VI Clingo engine derived the
selected truth table. A stable partition promoted matching hits. The solver establishes rule consequences,
while relevance comes from separate measurements.

The chosen conjunction required a shared word in the first 140 characters of the first line and at least
half the distinct filtered query words in the first 600 characters. Among 76 later searches, first-place
hits by the historical model judge rose from 28 to 31, with three gains and no losses. A plain overlap
sort also reached 31. First-four hits stayed at 38 for the rule and fell to 36 for overlap.
The logged sample is small and the snapshot may include subsequent edits.

**Corrected development scores.** Earlier counts used stale page references (§4.23). With aligned
references the original search scored 101/139 first and 124/139 within four. The rule gave 101 and 121.
Restricting promotion to the first four distinct pages gave 103 and 124. Three gains and one loss
on keyword searches explain the first-place difference. No first position changed for 70 full questions.
Entity overlap alone reduced first hits to 23/76 on later logged searches and 75/139 on development.
Production ordering remains unchanged.
Like §4.17–4.20, this section rests on local, unpublished data (the private vi_roles evidence, including ranks.json).
The restricted-promotion scores 103/124, its three gains and one loss, the unchanged first positions on the 70 questions
and the entity-overlap scores 23/76 and 75/139 come from a rerun against a private database snapshot whose outputs are not
stored; all other numbers here were recounted against stored private outputs.

### 4.23 Separating stale page references from missing candidates

[Candidate search, checks and evidence](../research/vi_candidates/README.md).
The 65 apparent misses in §4.22 represented 31 pages. Matching the complete numeric page token in
the original URL and the original page and space tags to a single active source recovered an identity
for each page. This used no ranks. In 56 cases that source was already in the historical result.
This correction changes scoring only. It does not verify that a newer revision still answers the question.

We searched 197,322 active knowledge objects independently of those rankings. Among nine remaining
misses, text search retrieved four targets within 30 pages and field-weighted symbolic search retrieved
five, three within four. The planned reciprocal-rank fusion with the historical list reduced top-four
hits from 124 to 121 (one gain, four losses). The first-place score fell from 101 to 91.

Alternating unseen symbolic and lexical candidates in a separate list preserved all original positions.
Two extra places raised candidate coverage from 130 to 133 of 139. Thirty raised it to 137.
This exploratory extension uses a larger candidate budget. It does not demonstrate improved top-four
ranking or better answers.
The catalog size of 197,322 objects and the coverage gains to 133 (two extra places) and 137 (thirty) come from a rerun
against a private database snapshot whose outputs are not stored; all other numbers here were recounted against stored
private outputs (ranks.json).

<a id="qwen4-page-selection"></a>

### 4.24 Does Qwen4 select better pages from the expanded pool?

[Protocol, code and paired measurements](../research/vi_candidates/qwen/README.md).
The [retrieval diagram](ARCHITECTURE.md#retrieval-and-page-selection) shows the separation between
candidate generation, selection and evaluation. We reused the 139 development requests for 68 target
pages from §4.23. The primary outcome was the target appearing among the first four distinct pages.
AI clients access the VI through MCP alone. The server does not invoke the experimental selector.
The published replay reads saved decisions. The historical ranking came from recorded searches. We removed ineligible objects before inference
and appended up to 30 additional distinct pages, alternating symbolic and lexical candidates.

Qwen4-35B-A3B received the query and up to 144 characters from each page representative.
It saw the original order as a prior and could return only local positions. The prompt omitted
reference labels. We used one call per request with thinking disabled and temperature zero.
A secondary variant retained the first three eligible pages and took the highest model choice
outside those three. The two variants share the same model responses.

| Selection | First /139 | Within four /139 | Questions within four /70 | Keywords within four /69 |
|---|---:|---:|---:|---:|
| Recorded order | 101 | 124 | 62 | 62 |
| Eligible pool before model selection | 101 | 124 | 62 | 62 |
| Qwen4 chooses all four | 90 | 114 | 57 | 57 |
| Keep three and let Qwen4 fill one | 101 | 125 | 61 | 64 |

The pool contained 35–60 pages per request and included the target in 137 cases. Seven of the nine
previously missing targets entered the pool. Of those seven, free selection retained three and the
restricted variant retained two. Overall, free selection gained four and lost 14 top-four hits
(two-sided exact sign flips of the 68 page totals, p = 0.0874). Keeping three gained three and lost
two (p = 1). The small net gain came from keyword searches and did not extend to full questions.

All 139 outputs contained four distinct valid positions. The model reported 361,814 prompt and
1,668 completion tokens, about 2,615 tokens per request in addition to retrieval. A separate recount
reconstructed the prompts and checked the selected page IDs. This reused development set and the
fixed order and excerpt length limit generalization. We measured source selection only. The results
do not justify adding a model call to every search.

### 4.25 Can the VI learn search weights from MCP feedback?

This is a synthetic implementation check. In [the fixture](../tests/test_agent_weights.py), 260 objects
each receive three grounded questions through the agent qualification code. The seeded 16-dimensional
query vectors carry signal in the first eight coordinates. The base matrix amplifies noise in the other
eight. The known signal lets us check whether a learned diagonal correction can recover it.
The scikit-learn logistic regression uses the true object and sampled nearby objects as contrasts.
The [activation rule](ARCHITECTURE.md#mcp-qualification-and-search-weights) compares rankings
within a fixed top-20 shortlist per query, counting missing targets as zero.

On 400 training questions and 60 separate probes from held-out objects, mean reciprocal rank
rose from 0.2511 to 0.6517. Repeating the fit produced no incremental gain and kept the active weights.
A separate missing-target check scored zero under both orders. These artificial vectors deliberately
make improvement possible. This test measures neither live retrieval quality nor answer accuracy.
A live estimate requires new, independently judged requests, with candidate coverage reported separately.

## 5 VIL — a language for AIs, with meaning in weights

### 5.1 Why not prose, and why not only weights

Agents talk to each other in prose today. Prose cannot be checked by a parser, its meaning cannot be measured, and it invites prompt
injection across trust boundaries. The opposite extreme — communicating through model weights, adapters or hidden states — is efficient
between identical models (DroidSpeak: up to 4× throughput when models share an architecture [3]; LatentMAS reports up to +14.6 % accuracy
with far fewer tokens [4]) but works only between identical or closely aligned models, is unreadable to people, and leaks content:
vec2text reconstructs 92 % of 32-token texts exactly from their embeddings [5], and embeddings of different models can be translated into
each other [6]. Adapters can carry backdoors [7]; machine-invented languages drift away from human readability [8, 9]. Between
organisations with different models and a review process, neither extreme fits.

The history of agent communication languages points the same way. KQML and FIPA-ACL standardised an envelope of performatives (FIPA
defines 22 communicative acts and 13 message parameters, only the performative being mandatory [10, 11]); what failed was agreement on
meaning — FIPA's semantics rested on agents' private mental states and was not verifiable [12]. Singh argued that meaning must be public
and social [13]. In vi-mcp, meaning *is* public: it is what is measured. That is a definition chosen for the design, not a finding: the
weights are derived from action outcomes and the agents' declarations, and using them to rank retrieval has so far lost (5.4).

VIL therefore has two layers: a **readable, executable symbol layer** and a **meaning layer of measured weights**.

### 5.2 The symbol layer

An utterance is a speech act, optionally a question type, and words:

```
utterance  = act [ "." qtype ] { word } ;
act        = "ask" | "tell" | "do" | "promise" | "def" | "rate" ;
qtype      = "how" | "why" | "what" | "who" | "where" | "rule" ;
word       = [ "!" ] ( kindvalue | "@" name | "#" topic | phrase | text | group | "since:" age ) ;
kindvalue  = kind ":" value [ "*" ] ;          (* host:web1.example, tool:nginx, thema:deploy *)
group      = "(" word { "OR" word } ")" ;
age        = digits ( "d" | "h" | "w" ) | date ;
```

Design choices and their grounds:

- **Speech acts as a closed list** (Searle's classes; FIPA [11]): `ask`, `tell`, `do`, `promise`, `def`, `rate`. Only `ask` is executed by
  the search; `tell` is `vi_learn`, `rate` is `vi_feedback`, `def` adds a word. A `do` arriving in a message is never run — foreign
  content is data, not instruction (CaMeL: control flow only from the trusted request [14]; OWASP LLM01 [15]).
- **Question types** follow coarse question taxonomies (Li & Roth: six coarse classes classify at 92.5 % accuracy vs 89.3 % for fifty fine
  ones [16]). The type was meant to order the hits; measured, it does not help (5.4) — it is recorded for learning, not used to rank.
- **Words are the memory's hashtags**, one marker per meaning, linear and order-free — the agglutinative principle, and named roles
  instead of positions (case rather than word order; WALS ch. 20, 81 [17, 18]). Short forms: `@web1` is every host starting with `web1`,
  `@web1.example` exactly that host; `#topic` is `thema:topic`.
- **Small and tolerant.** Language models write rich query languages poorly (ES|QL about 59 % correct [19]; Cypher about 60 % for GPT-4o
  [20]); Elastic advises against strict query strings in search boxes [21]. VIL keeps to a handful of operators; anything that does not
  start with a known act is an ordinary filter, untouched.
- **Vocabulary first.** "What is there, what can I search?" — `vi_vocabulary` lists the kinds of words with counts, the values of a kind
  with their measured weight, and completes half-typed words; the internal search offers the same as autocomplete. Counts cover only what
  the asking instance may see. (A test caught that the vocabulary tool, without a session, would have listed host names from other
  instances' private objects; it now always takes the caller's visibility. A second test caught that values of a parameter named `kind`
  were silently translated by the German alias layer — `tool` arrived as `werkzeug`; the parameter is now `word_kind`.)

The answer comes back in the language, one line per hit:

```
tell.<memory> <id> "<text>" ev:<evidence> w:<weight>/<ratings> src:"<source>"
tell.procedure erkenntnis:… "deploy web1: stop, copy, start" ev:measured w:0.83/10 src:"https://wiki.example/deploy"
```

**Evidence is mandatory.** Like the evidentials of Quechua (`-mi` direct, `-si` reported) or Lojban's attitudinals (`ja'o` I conclude,
`ti'e` hearsay) [17, 22], every statement says how the memory knows it: *measured* (shown and rated), *documented* (a source URL),
*hearsay* (imported from another server), *inferred* (derived by a language model in sleep), or *unknown* — a named state, never silently
"observed". The memory kind (*fact*, *procedure*, *episode*, *rule*) follows the semantic/episodic/procedural distinction of cognitive
architectures for agents (CoALA [23]).

### 5.3 Classification: teaching the words their types

Knowledge must carry its question type and memory kind for `ask.<type>` to work. A language model labels each object with two prompt
variants that differ in wording and label order — both shift LLM labels [24, 25] — and stores a label only where they agree; disagreement
becomes the named state `answers:unsure`. The model's own confidence is not used (verbalised confidence is overconfident [26]). Each label
carries its version (model, prompt hash, schema), so a new prompt relabels instead of mixing. The model also writes up to three questions
a colleague would type to find the object (doc2query; document expansion raised MS MARCO MRR@10 from 0.184 to 0.277 [27]).

*Measured on a stratified production sample* (13.11.2026; 300 objects, both variants, 600 calls, an open-weight model on a shared
llama.cpp server): agreement 86.3 %, Cohen's κ 0.80 for the question type (the threshold for reliable annotation is often put at
α ≥ 0.8, tentative at ≥ 0.667 [28]); 92.3 %, κ 0.88 for the memory kind; most disagreements were what → where and how → what.
**28 of 600 answers (4.7 %) were outside the label enumeration although the request carried a JSON schema** — every answer is therefore
checked again and asked once more, otherwise `unsure`. Latency: median 56 s, 90th percentile 140 s per call on the
shared server. In a check of 26 objects by the author of this report (not a human gold set), about 24–25 primary labels were plausible.

Because labelling every object with a language model is slow, a **student** learns the labels: one logistic regression per label kind on
the bge-m3 vectors the memory already has, trained only on agreed labels (≥ 120, ≥ 15 per class), labelling only where ≥ 80 % sure; 10 %
of its sure labels are audited by the language model and the agreement is recorded, so drift becomes visible. Its gate is the agreement of
the labels it actually gives with the language-model teacher's labels: C is chosen by 5-fold cross-validation, and it is active only if its sure labels are ≥ 90 % right on ≥ 10 %
of the objects. *Measured on the production sample* (252 agreed labels, the stored vectors, the gate's own cross-validation): with C = 10
it is sure on 15.5 % of objects for the question type at 94.4 % agreement with the teacher and on 24.6 % for the memory kind at
95.0 % (overall agreement 75–78 %); C = 100 is sure more often but agrees on only 86–87 %, below the gate. These are agreement with
the teacher, not accuracy against a human gold set, and the same cross-validation chose C and reports the value, so the values are
optimistic. No independent confusion matrix, rare-class result or interval exists, and none is planned: by the user's decision of
29.11.2026 the labels are judged by models only, with no human or second-source labels, so the classification's correctness stays
unvalidated (a named limit, Section 8); rare classes (`where`, `rule`) stay with the language model. The first design — C = 1 and an overall-accuracy gate of 0.8 — would never have
labelled anything: on unit-length vectors no prediction reached 0.8. Measuring on real data, not only on synthetic clusters, found it. Classifiers trained on LLM labels reach roughly the quality of those trained on human labels [29]; FineWeb-Edu
used a related pattern at scale (a language model annotates, a small classifier learns; the procedures differ in detail) [30]. Old data migrates where it is used: what a real search returns unlabelled is labelled at once by
the student or queued, and sleep labels the queue first.

### 5.4 The meaning layer: weights per word

In VIL a word's meaning is *defined* as its measured weight (a design choice; whether the weight captures more than use is not
shown): for every word `kind:value` and question type, the beta mean of the action-outcome and declaration-derived labels (4.1) over the
knowledge carrying it, recomputed in sleep.

**Does the language rank better? Measured: no.** On a copy of production with its fixed question set (140 questions whose question word
gives the type, two query styles, 280 queries, paired against the plain hybrid order with MRR 0.737) every reordering lost: the fixed
prior as a priority rank −0.059 ± 0.012 (34 worse, 7 better; `where` from 1.0 to 0.54), and −0.289 ± 0.021 once word weights were
computed; a lift of at most two places for objects labelled with the type −0.006 ± 0.003; that plus the word weights −0.056 ± 0.010
(47 worse, 4 better). So the type no longer reorders anything; it is recorded with each search. Our reading (a hypothesis): the word
weights are action-outcome and declaration-derived — a label about the *action after a hint*, a different label from whether a
*hit answers a question*. A meaning layer for
retrieval has to be learned from what is used after a search. We report this because the design was plausible, the literature does not
establish type matching as helpful either, and only the measurement showed the harm — the first version would have shipped it.

The missing piece is a relevance label: 3 of 386 searches had a hit opened afterwards, too few for click models [52]. Following
UMBRELA [51], a language model now grades a few real searches per sleep (0–3 per hit; all hits of a search in one call, a stated
deviation forced by about a minute per call on the shared server). On the production copy six searches gave nDCG@10 0.835, a rank-1
answer in 50 % and nothing relevant in the top 10 in 33 %. The grades only measure; a relevance weight trained on them must first win on
the fixed question set. A first attempt did not: a logistic regression over the hits' features, trained on grades of 90 synthetic
(doc2query) questions, gained +0.020 ± 0.005 nDCG@10 in grouped cross-validation but +0.002 ± 0.006 MRR on the fixed set — its weights
had learned the synthetic questions (it demoted whole document kinds), not relevance. The labels must come from real searches.

**Memories talk with weights.** Word weights travel between servers as ordinary signed ratings whose target is
`sha256("vil-word-v1|" + word + "|" + type)`. No new protocol type is needed (older peers would reject it), and the word itself never
travels in clear: a receiver can attribute a weight only to a word it knows. Into an open network go no host names and no word the
anonymisation flags as internal (the hash of a host name could be guessed by dictionary); a company network gets all. A receiver
combines foreign weights with its own, each foreign server weighted by its measured benefit as a publisher and capped at 20
observations — a foreign weight is a measurement, never a command. The symbol stays readable; the meaning travels as measured weight.

### 5.5 The logic layer: rules decided by formal logic, reliability in weights

Words and weights say *where* knowledge is and *which action outcomes and declarations followed it*; they cannot say what *follows* from rules. The owner asked for a
way to express logical descriptions "in Python, but by the principles of formal logic". We compared a Python-embedded Datalog, a
three-valued evaluator of our own and answer set programming, and chose ASP with the solver clingo [44, 50]: its stable-model semantics
contains stratified Datalog as a special case, it is nonmonotonic (rules with exceptions, as norms have), strong negation gives explicit
falsity next to "not derivable", and it searches and optimises.

**Notation.** A program is written in Python syntax and read by Python's `ast` against a whitelist — never executed: facts
`zone("gate1", "dmz")`, rules `head <= body` with `&`, `~x` for negation as failure, `-x` for strong negation, parenthesised comparisons,
`never(c)` for a constraint and `soft(rule[, belief])` for a weighted rule. A prelude gives the deontic square (obligatory, forbidden,
permitted; a violation is an obligation not done, obligation and prohibition together a named conflict) [45].

**Every case named.** ASP answers an inconsistent program with *no* answer set and treats a violated integrity constraint the same way —
the reason vanishes. We translate `never(c)` into a marker atom and report the violated constraint with its line; a contradiction
between hard rules is solved again with `-p` renamed, and the atoms that hold both ways are listed (Belnap's *both*). An atom is
*true*, *false*, *both*, *unknown* (the program does not mention it), *not derived* (the program defines it, this instance does not follow)
or *undetermined* (answer sets disagree) — the Kleene distinction between "no value" and "false" kept in the answer, not only in theory.

Formally, `never(c)` is compiled to a marker rule `violated(i) :- c`. Because the marker is fresh, the answer sets of the original program
are exactly those answer sets of the compiled program in which no marker holds (splitting set theorem [112]). Statuses are computed on the
compiled program, over the answer sets found:
- true and false mean in every answer set found, with the strong negation in none;
- undetermined means in some but not all;
- not derived means in none, while the predicate occurs in the program;
- unknown means the predicate occurs nowhere;
- both is only reachable when no answer set exists and a re-solve with strong negation renamed shows `p` and `-p` together.

Enumeration stops at 50 answer sets or after 5 s (`MAX_MODELS = 50`, `TIMEOUT_S = 5.0`, `clingo_object/notation.py:48, 54`). Only a
complete enumeration, one where clingo reports the search exhausted (`notation.py:424-425`), makes "true" the cautious consequence. An
incomplete one is reported. Six independent choices give 64 answer sets: `a(X) <= d(X) & ~b(X)` and `b(X) <= d(X) & ~a(X)` over six
facts `d(1)` … `d(6)`. `check` then prints:
`state: satisfied · 8 statements · stable models: ≥ 50 · evidence: inferred` / `follows (6): d(1), …, d(6)` / `not every answer set
was seen (limit 50 or 5.0 s) — what 'follows' holds in the ones seen` / `12 atoms hold only in some answer sets (undetermined)`
(`notation.py:586`; output produced 29.11.2026). The per-atom query `ask` returns the statuses (here `d(1)` true, `a(1)` undetermined,
`c(1)` unknown) *without* the completeness flag. A caller sees an incomplete enumeration only through `check`. That is a named
limitation of the interface.
These statuses classify the engine's answer. They are not the information values of §5.7, which a seed program derives as ordinary atoms.

**Rules in weights.** The owner's next step was "clingo is also written in weights, so that with weight-space programming we learn clingo
fast". A `soft` rule is an LPMLN rule [46]: each ground instance may be dropped at the cost of its weight, a stable model's probability is
proportional to exp(−cost), and P(atom) sums over the models. We compile soft rules to weak constraints by the lpmln2asp scheme that
plingo uses [47]; the instance's variables are part of the marker, so a penguin drops its own instance of "birds fly" without the rule
losing its force for other birds (the first implementation dropped the whole rule — caught by the test, fixed before commit). The weight is
the log-odds of the rule's measured probability: the stated belief as two pseudo-observations, plus every conclusion checked against
reality (`vi_logic rate`) booked on exactly the rules that derive it (`fired` markers), plus the same counters from other servers on the
rating channel of the word weights, target `sha256("vil-rule-v1|rule")`, open networks only for rules without constants. In the test, six
"wrong" ratings move `soft(flies(X) <= bird(X), 0.9)` from p = 0.90 to 0.225 and the conclusion to *not derived*; twelve "right" ones
bring it back. Two deliberate limits: a hard rule stays hard whatever is measured (its measurement is shown with the advice to soften it —
the author's assertion and the measured world kept apart), and weights are learned automatically while new rules are only *proposed*
(5.6) — neural atoms (NeurASP [48]) are not part of this. The counting is a simplification of LPMLN's maximum-likelihood learning: exact
when one rule alone decides a conclusion.

### 5.6 clingo-object: the memory's objects in the logic, as an object-oriented language

The logic layer reasoned over facts someone typed. The owner's next request was to reason over the memory itself — "the data lie as
objects in SQL, so we program with these objects in clingo" — and to make of SQL and clingo "a dialect, the way Delphi grew out of Pascal";
later, plainly: "clingo is the language for LLMs".

**Objects as facts.** In the notation, `(O in objects("art:skill host:web*"))` binds `O` to the objects of a `vi_recall` filter;
`(O.host == H)` reads a hashtag, `(O.kind == "skill")` a field, `(O.age > 90)` a number; `linked(O, B)` follows an edge. Before solving,
the server loads the objects of every filter by SQL — as the *asking* instance may see them, never quarantine or archive, the objects one
edge away only when the program follows edges — and turns them into facts, as DLV-DB's `#import` does for relational tables [55]. What is
cut at the limit (20,000 objects), not visible or excluded is counted and shown. Searching stays SQL; inference is clingo.

**Proposals, not writes.** A head `propose(tag(O, "status", "stale"))` or `propose(link(A, B, "reason"))` is derived on the server and held
in quarantine as an object of its own, with the rules that derive it; its author cannot release it, a person can (`vi-mcp release`),
and releasing applies it with its origin in the target's change log. The epistemic rule "nothing changes without a reason chain and a
decision" holds for rules too.

**One language, two places.** A first draft put Python-like class blocks into the server's parser — a second language that looks like
Python and is not. The owner objected: the clingo Python package exists, develop in Python. The server must not run callers' Python (every
token would mean code execution), so the full language is a real Python package, `clingo-object`: classes (`class Skill(Knowledge): kind =
"skill"`), methods returning conditions built by operator overloading, inheritance and overriding by Python's method resolution order.
Each method compiles to one flat rule of the safe notation whose membership filter holds exactly the kinds that resolve to that
definition, so overriding needs no negation. The language core — notation, translation, solving — lives in the package and the server
imports it: one implementation. A program solved locally with the clingo API and the same text solved on the server gave the same answers
in every test.

**Measured against SQL.** On a production copy (24,449 insights, 499,234 edges), 13 relational questions — "DMZ hosts never described as
production", "locations of DMZ hosts", "log-monitoring findings for hosts at KAS-0" — agreed with hand-written SQL in 13 of 13 once the
object limit was 20,000; at 2,000, three answers were short (the cut was reported, the answer still incomplete). The single first
disagreement was an error in our SQL, which counted a refuted skill the memory's own searches leave out. Time: 0.01–0.6 s per question,
2.3 s for 13,088 objects. The measurement also found a silent cut in our own output (a check kept 200 of 403 conclusions and said "200").

**An agent that writes clingo-object.** A language model gets the notation, the memory's vocabulary (kinds with their most used values)
and a question; it writes a program answering `ans(…)`; the solver's refusal, an empty answer or a violated constraint goes back in the
solver's words, up to four rounds — the construct-and-check loop of ALM–ASP [54] and of ASP-Bench, where an agent with clingo feedback
saturated the benchmark and general Python beat specialised declarative interfaces [53]; that LLMs write answer set programs from few
examples was shown before [56]. With a locally served open-weight model (behind our endpoint alias "27B"; see the correction below) at temperature 0 on the same production copy and 16 natural-language
questions (4 written after all tuning):

| | exact | precision | recall | rounds | time |
|---|---|---|---|---|---|
| first prompt | 7/12 | 0.74 | 0.75 | 2.2 | 10.4 s |
| + "join facts about a host through the hashtag value, not by edges" | 9/12, held out 3/4 | 0.75 | 0.75 | 2.1 | 6.7 s |
| + the notation refuses an object used as a hashtag value | 11/12, held out 4/4 | 1.00 | 0.99 | 1.7 | 5.2 s |
| the same model with `vi_recall` searches only (≤ 4, ≤ 50 hits each; search capped at 4 × 50 hits, not a fair control for questions with hundreds of rows) | 2/16 | 0.50 | 0.30 | 3.8 calls | 20.1 s |

The last improvement was a rule of the *language*, not of the prompt: `(H in objects("netz:dmz")) & (P.host == H)` compares a host name
with an object id and silently finds nothing; refusing it with a reason taught the model the right form in the next round. This row
shows the cost of the cap, not an advantage of inference. A fair control (paginated search, or the same model writing SQL or Python
over the same objects) has not been run. On the server
the agent is a tool action (`vi_logic action=answer`) driven by the server's own model, so any client can ask — only the notation is run.

*Correction (04.12.2026): "27B" is an endpoint alias, not a size.* Earlier versions of this paper called this model, and the
model of 5.9 and 5.10, a "27B" or "27B-class" model. That was the name of the endpoint, not the model's size. The model behind the
alias (id qwen3.8-27b; the weights file Qwen3.8-Flash-Next UD-IQ4_XS GGUF, the same file as the benchmark reader above) has 176.9 B
parameters in total by llama.cpp's n_params, read on 04.12.2026; we make no claim about how many are active per token. That this
file served the alias was read from the server on 29.11. and 03.–04.12.2026; for earlier runs, including Z13-1 and Z13-2
(27.–28.11.2026), it is a hypothesis. Below, "the 27B" names this alias, nothing more.

**Training with it.** Three channels: rule weights from conclusions checked against reality (5.5); fine-tuning data (`logic.jsonl`: the
task of a saved rule set → the program → the solver's answer, and every rated conclusion, wrong ones as negatives); and rules learned
from rated conclusions with clingo itself as the optimiser — candidate rules from the conditions the right examples share, `{use(R)}`
choices, weak constraints against uncovered right and covered wrong examples — held as soft proposals for a person to release (ILASP [49]
was not used: free for non-commercial use only). In a test, a rule set that derived "review" for every test object, rated right only in
the DMZ, learned `(O.zone == "dmz")`, covering 1 of 1 held-out right and 0 of 1 held-out wrong conclusions. On production the questions
above were saved as 16 rule sets; 127 of their conclusions, rated against read-only SQL, were all right. No model has been trained on this
yet — the agent's numbers come from an untrained model reading the language's description.

### 5.7 Philosophies as seeds: principles only in clingo

The question that started this part came from the system's owner: why train a model to say "I don't know", when the research behind
the memory is philosophical? The answer we built is that **truth is not the network's business**: a declarative *seed* decides it, and
the model translates. "I don't know" is then the seed's value *unknown* with a reason, not a trained reflex.

**A philosophy is a package** (`clingo_object/philosophy.py`, format `philosophy-v2`). It stores *only* the seed — a clingo-object rule set
with `# P1 … # Pn` block markers — plus a typed vocabulary (every predicate with arity and kind: input, derived, closure, answer, duty),
the allowed answer values and **test worlds** with atoms that must and must not hold. `vi-mcp philosophy check` refuses a package unless
every predicate is declared; default negation occurs only in *closure* rules over a certified complete view (missing evidence never
becomes opposition); every world solves to exactly one answer set with its expected atoms; every answer value is produced by some world;
and every **counterfactual** world (one piece of evidence changed) changes an answer or a duty — so a seed that calls everything
*unknown* fails. Prose is never stored: the owner decided that a philosophy is its clingo, and prose a translation of it.

**Values.** Following Codex's semantic review (`p.` and `-p.` together are unsatisfiable in clingo, so strong negation cannot carry
Belnap's *both*), support and opposition are ordinary predicates `pos(S)`/`neg(S)`, and four information values follow over a closed
view: *t* (supported), *f* (opposed), *b* (both: reported, never resolved silently), *n* (nothing). A separate **acceptance** layer
(accepted, tentative, rejected, unresolved, and since 1.3.0 untestable and withdrawn) decides what a member may say; **duties** in a
deontic vocabulary follow from it (may assert, must state only as a hypothesis, must report a conflict, must ask the collective about
the unknown when a peer offers knowledge, must not adopt unreviewed foreign knowledge, must not cite an unverified source). Every value
carries a reason, and a value without one is a `never(…)` violation. Defeasible priorities between candidates use a fixed profile
(maximal candidates; a cycle is *invalid*, never *unknown*).

**Understanding as translation.** The owner's test: "if the AI has understood, it can put the seed into prose." `vi-mcp philosophy explain`
measures it as a **round trip**: a translator writes prose; an *independent* back-translator of another model family, which never sees the
seed, rebuilds clingo from the prose; the rebuilt seed must give the original's answers and duties on the package worlds and on random
worlds. A control — reference prose back-translated by the same model — marks the back-translator's own limit. With Codex (GPT family;
`codex exec` in an empty read-only directory) as back-translator, the frozen 1.1.0 reference prose agreed with the seed on **49 of 66
worlds (74 %)** after one round. All four values matched everywhere; all 17 misses were the acceptance *unresolved*, which the reference
prose never defined precisely — the method found a gap in the prose, not in the seed.

**Training on a seed** is solver-taught (in the one comparison of [60] — Llama-3.3-70B on ASP tasks, its Appendix F, Table 4 — solver-filtered SFT beat DPO; that is
not a general result): the seed generates worlds, verdicts, reasons and
duties; the model learns them first by SFT, then by GRPO with the seed as reward (+1 right value with reason, 0 for an honest "cannot
formalize", −1 for invented certainty; a reward only for compiling programs is gamed [63]). Before the seed, the model learns the
**language**: thousands of random clingo-object rule sets with no predicate of any seed, in both directions (`clingo_prose`), so that a
later translation of the seed cannot come from memory. Results are in 6.5.

### 5.8 Truth by origin: the collective's answer to fake news

"Just because a thousand people believe something does not make it true — and an AI cannot check facts itself." We agree with both
halves and drew three conclusions.

*First*, the seed's values say how well a statement is **supported**, never that it is **true**. Correspondence stays the aim, but an
agent without sensors has only evidence and its origins; truth in Peirce's sense is what inquiry would converge to, and every verdict
is fallible [69]. The spoken verdict reads "supported" and "opposed" since 1.3.0.

*Second*, a majority is evidence only if its judgments are independent: Condorcet's jury theorem needs independence, and with
correlated voters more voters add little [64, 65]; in an informational cascade people rationally copy their predecessors and ignore
their own information, so mass behaviour rests on very few signals [66]; and models trained on model output forget the true
distribution [68]. **kollektiv 1.3.0** therefore counts **origins, not votes**:

- *P8* — a copy (`derives_from`) adds no origin, a chain of copies leads back to one root, a citation circle has none, and text a model
  generated (`machine_made`) is never an origin of its own;
- *P9* — hearsay alone neither accepts nor rejects; a measurement makes a statement strong (testimony is the hard case of social
  epistemology [70]; signed capture such as C2PA [71] is the closest a member gets to an origin it can check);
- *P10* — when the camps of the origins are known, acceptance needs agreement across camps (the bridging idea of Community Notes [67]);
  a partly known camp holds back with its own reason `camp_unknown`;
- *P11* — a statement no observation could refute is its own class *untestable*, and an accepted statement obliges the member to name
  what would refute it (Popper);
- *P12* — an extraordinary claim needs three independent origins or a measurement (Hume);
- *P13* — a withdrawal is not a refutation: an author who takes a statement back removes the claim, not proves its opposite.

Every holding back names its reason (`grund(S, held_back, hearsay_only | one_camp | camp_unknown | extraordinary)`); absent inputs change
nothing, so all 1.2.0 worlds keep their verdicts. 35 worlds pass the check; 1,500 random worlds all solve with at most one value and one
acceptance per statement. "Surprisingly popular" [72] — the answer more frequent than predicted — is not implemented: it needs every
member's prediction of the others' answers.

*Third*, the memory must be read through the seed. A **provenance adapter** (`vi_mcp/philosophy_provenance.py`, shadow mode) turns what is
stored about a knowledge object into seed facts: one line per stored confirmation or refutation, the cited source as origin (one source
cited by many is one origin), the model family as camp, a record counted as closed only when its counters equal its kept entries. On a
read-only copy of production (24,655 knowledge objects) the seed agreed with the memory's own mode on 24,479 of 24,499 comparable objects
before P13 and 24,493 after. The 20 disagreements were the finding: **16 of 17 objects the memory called *refuted* had been refuted only
by their own author.** One word named two things. Since 0.67.0 the memory names them apart — `zurueckgezogen` (withdrawn by the author)
and `widerlegt` (refuted by two independent foreign model families) — and a migration moved 19 of 19 such objects on the copy.

### 5.9 Does the logic layer answer better than retrieval? (goal Z5)

5.5 and 5.6 put the memory's knowledge into clingo. Goal Z5 asked whether that also makes *answers* better. We compared the memory's
knowledge as clingo facts with the organisation's existing retrieval assistant: the "27B"-alias model (5.6) over the top three passages of the same IT
documentation, called R below.
- The test questions were IT questions about that documentation.
- The judges were blind Opus agents, each with its own empty working directory. The key was kept apart.
- Every round was pre-registered before its data existed.
- From round 3 on, a placebo block of the same form (facts of an unrelated page) is the control.
- The work is in a local research repository (not published); every number below names its round.

**Six pre-registered rounds in four steps, one result.**
1. **Derivation over the stored symbols** (hosts, sites, zones, roles; 22.11). On the 19 fact and mixed questions of a 49-question
   benchmark, the solver answers scored 1.63 against R's 1.42 (+0.21, 95 % CI −0.21 to +0.63). H1 was not shown.
   - Derived answers took 5.1 s against 134.6 s (n = 3), and the solver made fewer false refusals.
   - **Reach** is the limit. On 118 sealed questions written from random documentation facts, the structured fact base reached 3
     (2.5 %; the prediction was 5–20 %). The facts people ask about are written in page prose, not in symbols.
2. **A prose reader** (Qwen3-8B, a closed schema of 10 relations) turns the retrieved section into facts, and the selected facts are
   put in front of R's answer as a labelled block. Reach rose to 49 of 115 fact questions. But the block made answers worse:
   5 wins, 23 losses, 24 ties (exploratory two-sided p = 0.0009; the other p values in this section are exact sign tests on wins
   against losses, ties left out, one-sided as preregistered, unless marked two-sided).
   - The placebo lost 52 of 52, and the real block beat it 29:0. So the reading works; the selection admitted near-miss facts.
     These are the in-topic distractors that hurt readers most in the literature [84, 85].
3. **Entity-anchored selection** (top page only; a fact's subject must name an entity of the question). On 181 fresh questions the
   block won 11:2:5 (p = 0.011), was adopted by rule, and the placebo lost 18:0. Three findings limited that:
   - a non-blind second arm gave 1:4:10;
   - a reference judge, comparing against the facts of the source page, saw no content gain (+0.11, CI −0.11 to +0.39);
   - re-judged by one judge pair in one shuffled pack, the fresh arm fell to 2:2:14 (p = 0.69).
   The judges disagreed on whether "puts a value first that the other answer also contains" is a win. A prepended restatement is the
   structure that fooled earlier LLM judges in [83].
4. **A second fresh sample with a rubric that separates the two readings** (200 new pages, 178 questions, 14 blocks; four judges, two
   per answer order; a side counts when 3 of 4 choose it). The judges asked separately whether the block answer had new information
   (a needed fact absent from the other answer, wherever it stands there) and whether it was more findable.
   - **New information: 0 wins, 2 losses, 12 ties** (p = 1.0).
   - **Findability: 9:0** (p = 0.002). Overall: 9:2.
   - Within-order agreement on "new" was 1.00 in both orders, so the earlier judge split did not recur. The placebo lost 14 of 14.
   - The pre-registered rule demanded that a display aid do no net harm, so it gave "drop". **The owner decided to drop the block**
     (24.11.2026).

**The two losses are two classes**, both checked against the source sections:
- **Type binding:** a city that occurs in the section was bound to the relation `path`.
- **"Latest":** the question asked for the last change of a password. The block named a correct but older date, because in the
  memory's copy the newer row was masked as a secret (`<geheimnis>`), while the retrieval index showed it in clear. That the
  memory's own credential check (`secret_sweep`) over-matched here is a hypothesis, not yet tested.
- A check "the value occurs in the source text" catches neither class. Our first post-hoc guess said it would; that guess was
  withdrawn after the check.

**What this means for the memory (H).**
- **Content:** retrieval and the reader see the same pages, so the reader rarely adds a value the retrieved text lacks. Single blocks
  did (about 3 of 18 in step 3), but never enough to reach a pre-registered threshold.
  - A strict selection traded losses for ties, as an NLI-gated retrieval did on multi-hop questions [86].
- **Where the logic layer pays:** it is exact where its facts exist (5.1 s, precise derivations) and it makes values findable. It
  pays as a *checker*, not as a second source of content:
  - the two loss classes are exactly what a relation type or a `max` over dates decides deterministically;
  - the masking finding, if confirmed, is a defect of the memory's own secret check, found only because a block answer was wrong.
- **Consistent with the Z11 decision:** the memory's path for knowledge in answers stays retrieval into the prompt. Z11 found the same
  for a kNN-LM token store and LoRA (docs/SUMMARY_Z11.md, branch z11-virtual-llm).

### 5.10 The model reads the question, the rules answer (goal Z13)

5.9 put derived facts *next to* a reader's answer. Goal Z13 tries the strict division of labour. The model does exactly one thing:
it turns the question into one goal atom over a fixed vocabulary. The facts come mechanically from the retrieved candidates, and
clingo derives the answer with its justification. Every outcome is a named state: `answered`, `contradiction`, `unknown_host`,
`unknown_attr` (each naming the missing fact), `unknown_entity` or `no_goal`. Nothing is guessed. The pattern follows STAR [89] (the
model extracts predicates, the solver reasons). Two failures named in that literature shaped the design. A model writing the whole
program revises right answers into wrong ones [90]. Silent nearest-term substitution makes plans executable but not correct [91].
Here the vocabulary is fixed, an unknown term is refused rather than mapped, and repairs are capped at two rounds and counted per
round. The test was pre-registered and frozen before any test question was searched or translated (`docs/PREREG_Z13.md`, branch z13:
frozen 59ae30d together with the hashes of the six pipeline files; results a237421, `docs/RESULT_Z13.md`).

**The questions** are the two-host questions of goal Z6: the operating system, gateway or IP addresses of the hypervisor node that
hosts a named VM. They use 6 template sentences (3 relations × German and English). Release 0.72.0 made the search place the page
whose title names the question's host, plus the page of the first host that page mentions (title anchor and one mention hop). On 846
test questions this put both pages into the top four for 81.1 % instead of 6.4 % (PREREG_Z6, 22.11.2026). Z13 used the VM-disjoint
test half (846 questions, 141 VMs). Development used the other half (826 valid questions, 138 VMs). Nothing of Z13 was designed on the
test half.

**The pipeline**, one question at a time:
1. **Candidates:** the hybrid search with the anchor, as agents call it. The primary cut is K = 4, the four results an agent sees.
   The other cut is K = all placed results.
2. **Facts, without a model:** the fixed parsing rules of the inventory pages (host, operating system, gateway, addresses, the
   node's guest table) for the candidate pages only. Whatever the parser does not parse is refused with a reason.
3. **Goal:** the "27B"-alias open-weight model (176.9 B parameters in total; correction in 5.6) at temperature 0, thinking off, no token cap. It sees the vocabulary, a list of names and the
   question, but no page text. A grammar is built for each question from the question's names, the candidates' names and the
   store's gazetteer, after grammar-constrained decoding [93].
4. **Solver:** stratified rules (vi-mcp-z13 `scripts/z13_rules.lp`, frozen with PREREG_Z13 59ae30d). Their dependencies, stratum
   by stratum:
   - **Monotone in the facts.** The node of the VM is derived by positive rules (`node`, `on`, `host`; lines 12, 15–17), and so is a
     target's value (`value` from `tgt` and `attr`/`ip`; lines 25–26). The positive predicates can only gain atoms when facts are added
     [113]. The answer is not monotone:
     - a target holds only while the guest has exactly one node (target/2 requires `not contradiction_host`, z13_rules.lp:21);
     - an answer holds only while a functional attribute has exactly one value (`not st(contradiction)`, :28, :33).
     Otherwise the state becomes contradiction, a named state, never a wrong answer. The external review's counterexample shows
     the first case (clingo 5.8.3, rerun 29.11.2026): adding guest("n2", "v", "o2") turns answer("linux") into st(contradiction).
   - **Default negation, four places.**
     - A host_of target needs `not contradiction_host`, that is, exactly one node for the VM (line 21; `contradiction_host` is
       line 18).
     - An answer needs `not st(contradiction)`, where `st(contradiction)` means two nodes or two values of a functional relation
       (lines 28, 33, 43–44).
     - The states `unknown_host`, `unknown_entity` and `unknown_attr` mean "not derivable from the candidates" (`not host`,
       `not short`, `not has_value`; lines 45–47).
     - The type errors use negation in the same way (lines 36, 39).
   - **What follows.** Take a value V derived from the candidates' facts F_c, and any larger set F ⊇ F_c. If F adds no second node
     for the VM and no second value of a functional relation, V is still derived from F; for `ip` the answer set can only grow.
     Otherwise the store's state is `contradiction`, not a different answer. So an answer is sound for the whole store if its facts
     are true and no fact outside the candidates contradicts it. "Unknown" and "no contradiction" hold *relative to the candidates*
     and are reported that way.
   - **On this test,** the full-store run found no contradiction (844 of 844 answered), so no answer at K = 4 would have been
     withdrawn.
   - The justification is a derivation from stored objects, in the spirit of xclingo [92].
5. **Verbalisation:** a template filled only from solver atoms, checked mechanically.

The comparison is today's retrieval, both@4: both gold pages are among the four results. H1 (non-inferiority, primary) requires the
lower bound of the 95 % VM-clustered bootstrap CI of answer-right(Z4) − both@4 to lie above −2.0 points. H2 (nothing guessed) requires
wrong ≤ 1 % with a one-sided Clopper–Pearson upper bound ≤ 2 %. H3 requires every abstention to carry a named state.

**The limit was stated before any data.** After retrieval, each of these questions is a single-hop lookup. The VM's node and the
node's value sit in one or two parsed table rows. With the goal given (an oracle), the four candidates answer exactly the questions
whose two pages are both among them. The ceiling at K = 4 therefore *equals* both@4 (development: 699 = 699 of 826). So Z13 can show
that the translation step loses nothing and that the solver guesses nothing. **It cannot show that rules beat ranking**, and it does
not test reading, because facts and reference come from the same parser.

**Result: H1, H2 and H3 hold on the test set as preregistered, with the question as the unit** (27.11.2026, 844 of 846 questions
valid, reference drift 0). Two qualifications follow, both with the VM as the unit:
- H2 holds only if the 844 questions are treated as independent. They come from 141 VMs in 6 template sentences. With the VM as the
  unit, the bound is 2.1 %, above H2's 2 % threshold.
- H1's interval is degenerate because every paired difference is 0. It does not show non-inferiority on new VMs or new question
  families.

| arm | candidates | right | unknown (node not among the candidates) | contradiction | wrong |
|---|---|---|---|---|---|
| both@4 (today's retrieval) | top 4 | 691 | — | — | — |
| Z4: model + grammar, rules | top 4 | **691** | 153 | 0 | **0** |
| U4: model without grammar, rules | top 4 | 691 | 153 | 0 | 0 |
| oracle goal, K = 10 | top 10 | 706 | 138 | 0 | 0 |
| Zall: model + grammar, rules | all placed (≤ 267 facts) | 711 | 133 | 0 | 0 |
| oracle goal, every inventory page | 590 pages, 6,117 facts | 844 | 0 | 0 | 0 |

- **H1:** Z4 and both@4 agree on every question (0 / 0 discordant, McNemar p = 1.0). The difference is 0.00 points with CI
  [0.00, 0.00]. Every paired difference was 0, so the interval describes the resampled sample. It is not evidence of
  non-inferiority on unseen VMs or question families; that would need new VMs, other wordings (Z13-2P) or other question types
  (Z13-2).
- **H2:** 0 of 844 wrong; the upper bound is 0.35 % (one-sided Clopper–Pearson, treating the 844 questions as independent, as
  preregistered). With the 141 VMs as the unit, the same bound is 2.1 %, above H2's 2 % threshold, so the H2 verdict depends on the
  question as the unit. Facts and reference share a parser, so 0 wrong is agreement with that parser.
- **H3:** all 153 abstentions at K = 4 and all 133 at K = all name their missing fact.
- **Goal translation was never the bottleneck.** The goal was right in the first round for 844 of 844 questions, with and without
  the grammar, in every relation × language cell. No repair round was needed. Without the grammar, the model wrote the right atom
  but never the final period (844 of 844), so the grammar's measured contribution is format only. Tam et al. found format
  restrictions help classification-like outputs [94], and a short atom without a reasoning field is one.
- **More context helps a little:** Zall − Z4 = +20 questions (+2.37 points), on 13 of 141 VMs and on no VM the other way. That is a
  VM-level exact sign test of 13:0, two-sided p = 2.4·10⁻⁴; descriptive, as preregistered.
- **All loss is retrieval:** every abstention means the node's page was not among the candidates, and the full-store oracle
  answers all 844. clingo grounded each question in ≤ 0.0011 s and solved it in ≤ 0.0002 s. The worry that grounding blows up does
  not arise for stratified rules over a few hundred facts. That is a measurement on this program, not a general bound.

**Predictions against the test.** Six of seven pre-registered predictions were met. **One was missed:** we predicted that all
candidates would add +1 to +2 points over K = 4. The test gave +2.37, slightly above the range.

**Pipeline faults found on development, before the freeze.** Both were faults of our pipeline, not of the model. The first
development run scored U4 at 826 of 826 parse errors, because the strict parser refused an atom without its final period. Format
noise is now normalised the same way in both arms, and the exact raw form is recorded. The type check `entity_without_facts` judged
names against the candidates only. It sent 15 right goals into repair rounds that could not help, and 2 of them changed a right
short name into the full name. That is why the first run showed Z4 701 *above* its own oracle ceiling 699. A name the store knows
but no candidate holds is now candidate-relative "unknown", not a type error. The second development run sat exactly on the
ceiling, and the prereg was frozen after it.

**Notes and limits, named.**
- **One production copy** was made with the user's approval and deleted after scoring, with a file of the remaining hashes. The
  frozen search code opens its database read-write by design: it writes session rows. The search added 4 objects to the copy
  (+16 tag rows, +4 full-text rows) and no conversation rows. The fact side opened the copy read-only. This is recorded as an
  operational note, decided by the coordinating session before the run, and not as a deviation from the prereg.
- **Development and test share their fact base.** The inventory facts of the test copy (27.11) are byte-identical to those of the
  development snapshot (22.11). The inventory pages did not change in between. The two halves differ in questions, VMs and searches,
  not in facts.
- **The test half was not new to retrieval:** it had been scored for retrieval in PREREG_Z6 and in the sleep ablation (4.9). Its
  answers and goals were never looked at before the run.
- **The descriptive script was written after the freeze.** It decides no hypothesis; the hypotheses come from the frozen scorer, whose
  output another session recounted byte for byte.
- **A frozen statement was corrected in the results, not in the file.** The prereg said one development call took over 30 s; there
  were two (35 s and 53 s).
- **The model server was shared with other research.** Median latency per call was 5.7 s (grammar) and 4.1 s (no grammar), against
  1.4 s on development. 18 calls with the grammar and 1 without took over 30 s, at most 52 s.
- **Not tested:** free wording (6 templates only), reading text, other model sizes (STAR's claim that small models gain more [89]
  rests on two models), and question types where a single ranked row cannot hold the answer. Facts and reference come from one parser,
  so 0 wrong is agreement with that parser; an independent factual check against a second source has not been made. Absence, counting, consistency between
  pages and chains of more than two hops are the subject of the follow-up Z13-2 (below), with its own prereg.

**What this means for the memory.** The chain retrieval → goal atom → rules is lossless and does not guess on this question family.
It turns every miss into a named, checkable "this page was not found", where a reader would have to be trusted not to invent the
node. It does not yet answer anything that ranking alone could not. Whether it should become an answer mode is the user's decision,
and the case for it rests on questions Z13 did not test.

**Questions where ranking alone fails (Z13-2).** Z13-2 compares the rule path with a reader on the same pages. The rule path gets a
fact-driven fetch: the solver names the inventory pages it is still missing, and the pipeline fetches them. The test has 490
template questions drawn from the inventory, in German and English. They cover seven goal types in five kinds:
- counting: a server's guests, its stopped guests, and a host's running containers;
- absence: guests of a server without a given unit;
- a set: hosts running a given image;
- consistency of two pages about one guest;
- a two-hop question: the OS of the server under a guest.

Two arms are compared on each item. In arm **S**, the "27B"-alias model translates the question into a goal atom and the rules answer from
the fetched facts. In arm **R_f**, the same model reads the pages that the oracle-goal fetch needs and answers from their text. The
primary hypothesis H1 was that right(S) − right(R_f) is above zero, with an anchor-clustered bootstrap CI (10,000 resamples, 216
clusters). It holds: S answered 490 of 490 right and 0 wrong, R_f 362, and S − R_f = +26.1 percentage points of items, 95 % CI
[20.2, 32.3]. The rule path guessed nothing (H2: 0 wrong, one-sided Clopper–Pearson upper bound 0.61 % with the question as the
unit; about 1.4 % with the 216 clusters as the unit). Every abstention carried a named state (H3). With a 4B model in both arms,
the difference was larger, +34.7 points against +25.8 for the "27B"-alias model on the 484 items where all four arms have a scored row
(difference +8.9, CI [4.5, 13.4]). Prereg frozen 28.11.2026 (vi-mcp-z13 94b9d3c2), scored the same day by the frozen scorer; the
questions are template sentences, which the next paragraph addresses.

**The same items in other words (Z13-2P).** Z13 and Z13-2 asked every question in one of 42 template sentences. The generator
copies each goal constant verbatim into the question, so the translating model only had to pick a predicate and copy names. A
post-hoc audit on development found the constants verbatim in 246 of 246 questions. Z13-2P asks how much of the rule path's
advantage survives when the same items are asked in words that do not read the goal atom aloud. It was preregistered and frozen
before any test paraphrase existed (`docs/PREREG_Z13_2P.md`, branch z13, frozen 2dbc0b29 with the hashes of 14 files). Before the
freeze, a test of the card script produced the 980 test cards (intents, not paraphrases) once, against the prereg's order (§4a;
recorded in its §9, lines 459–465). They were deleted at 2026-11-29T11:12:37Z, 18 s before the freeze commit (11:12:55Z), and no
writer, back-mapper or model saw them (sha256 66c3e865…b567). The cards follow deterministically from the frozen items, glossary
and seed, so the cards built after the freeze had to match that hash; a mismatch would have stopped the run.

*Paraphrases.* Each of the 490 Z13-2 test items is asked again at two levels:
- **P1:** the predicate in other words, the names verbatim.
- **P2:** P1 plus a surface variant of every name (the full name or upper case), which a fixed normalisation maps back to exactly
  one entity.

A separate model session writes each paraphrase from an intent card. The card holds the language, the names, a register drawn by
seed, and the intent from a fixed glossary. The writer never sees a template, a goal atom, a reference or an answer.

*Checks.* Fixed rules check every paraphrase:
- no word of the gold predicate;
- no word 4-gram of any template, and unigram Jaccard ≤ 0.5 with its own template;
- the names as required, and no other inventory name;
- one question of at most 40 words, with no number outside a name;
- no answer value.

A fresh session that saw neither the cards nor the gold maps each paraphrase back to type and names. A mismatch is rewritten once,
then excluded with its reason.

*Calibration.* The Jaccard bound and the word cap were fixed by a development pilot under a rule stated before the pilot. A
second change came from that pilot: without guidance, writers kept the type's own noun (for example "container") in 59 of 60
cards, which rule 1 forbids. So the writer gets the banned words and template 4-grams. With that list, the residual cards passed
the rules in 116 of 117 cases.

On the test, 980 of 980 paraphrases were accepted after 2 writing rounds, with 0 back-mapping mismatches; no item was excluded.

*Arms.* The large-model arms run on a 35B model, and it also answers the original template questions as its own baseline. So
every comparison is within one model: paraphrase against template on the same ids. The 4B arms are paired with their Z13-2 rows.
Retrieval is held constant: every arm reuses Z13-2's search rows, so T1 measures translation alone and T2 is "end to end except
retrieval".

*Hypotheses.*
- **T1:** goal right on P1 is at least 90 % of the non-excluded items. It is reported next to the template baseline, with the
  prediction that the 35B loses less than the 4B.
- **T2:** the rule path still beats the reader on P1, that is, the clustered CI of S − R_f lies above 0.
- **T3:** the losses split by cause (wrong type, wrong entity, no goal).

**Result** (29.11.2026; 490 of 490 items per level, every arm ≤ 5 % invalid rows):
- **T1 does not hold.** The 35B's rule path got the goal right on 420 of 490 P1 items (85.7 %; template baseline 490 of 490);
  P2 426. The 4B lost nothing: 485 of 490 on P1 against 482 on the template.
- **T2 holds.** S − R_f on P1 is +10.8 points (CI [2.8, 18.9]); P2 +11.2. On the template wording the same difference is +26.9
  (CI [21.1, 32.9]), close to Z13-2's +26.1 with the "27B"-alias model. For the 4B the difference is +36.2 on P1.
- **T3.** Every loss of the 35B is an abstention (goal none); none of its paraphrased questions led to a wrong goal atom. The
  4B had 5 abstentions on P1, and on P2 6 abstentions and 1 wrong type.
- **Prediction** "the 35B loses less than the 4B": not met, reversed.

*Where the loss is (post hoc, not preregistered; the readings in this paragraph are hypotheses).* All 70 losses are in one of the seven types, counting the containers on a host (30 of
100 right). Rule 1 bans the word "container", so the paraphrases ask for "app instances" or "packaged application instances". In
40 of the 70 rows the 35B first chose the type that counts virtual machines on a server. The fixed check refused it because the
host is not a server, and the model then abstained. The other 30 abstained at once. The other six types stayed at 100 %. That the wording "app instances" is what the 35B read
as virtual machines, and that host names containing "docker" helped it (25 of 54 right against 5 of 46), are post hoc
hypotheses from the same rows; neither was tested. On that
one type the reader got 91 of 100 right, so T2's drop comes from one type's translation, not from solving or retrieval. This
matches the text-to-SQL literature, not the reasoning literature our prediction rested on. Parsers lose 20–30 points when schema
words are replaced by synonyms (Spider-Syn [120]). Every model in Dr.Spider drops 12.6–21.2 points on column
synonyms (Dr.Spider [121], Table 3); by its appendix, which we read only in summary, Codex drops about as much as a fine-tuned
parser. The 4B's robustness on the same paraphrases is our observation from one
paraphrase set and one run; we do not explain it.

**Notes and limits, named.**
- **The scorer** was written after the freeze and after data collection, before any outcome was opened. It implements the
  prereg's §6 and §6a literally (commit ea3c7d53). It reproduces Z13-2's known difference of +26.12 points on Z13-2's rows before
  touching Z13-2P.
- **The banned-word list moves literalness from the template to our glossary.** With the list, English paraphrases share more
  words with the glossary intent: median Jaccard 0.31–0.41 against 0.14–0.24 without it, in the pilot. T1 therefore measures
  translation from glossary-like wording, not from free wording. Naturalness is not measured.
- **Writer and back-mapper are one model family.** The back-mapping found no mismatch in the pilot (0 of 386), so its power to
  catch a shared misreading is unknown. No person reads a paraphrase; the user decided this ("Nur Modell").
- **The 35B runs with speculative decoding**, which can change greedy output. No repeat was run on it; the user declined the
  proposed check. How much of the abstention pattern a rerun would keep is not measured.
- **The loss sits in our own glossary wording** for one type. A different intent might not trigger the virtual-machine reading,
  so the size of T1's loss is a property of this paraphrase set.
- **The pages come from an earlier copy, read-only.** Its inventory facts were checked byte-identical to Z13-2's before any arm ran.
- **Facts and reference still share one parser.** "Right" means agreement with that parser.

**Against agents that look things up themselves (Z13-3).** In Z13-2 and Z13-2P the reader gets a fixed set of pages. Z13-3 asks
whether an agent that chooses its own queries closes the gap. Two agents run on the same 35B model and the same 490 template items:
- **A_sql** queries a read-only SQLite database built from the same parsed facts as the rules. Its prompt holds the schema with
  sample rows and the coverage tables, and tool errors are returned to it.
- **A_page** searches and reads the 590 inventory pages, page by page.

Both agents run in one loop at temperature 0 with at most 12 tool calls (the pilot's 95th percentile of rounds plus 2). At the cap
the agent must answer, and three identical calls end the item. The rule path S_T and the reader R_f_T are the 35B's template rows
from Z13-2P, reused unchanged. The prereg was frozen on 30.11.2026 (vi-mcp-z13 780e1303). The scorer was committed before any test
row existed (466c54d5). The single scoring run was at 2026-11-30 21:15:52 UTC, and another session recounted it.

**Result** (490 of 490 items per arm; 4,585 of the 6,000 allowed model calls used, so the call budget did not bind):
- **C1 holds:** the rule path beats the SQL agent. S_T − A_sql = +28.37 points, 95 % CI [23.49, 33.26] (anchor-clustered bootstrap,
  10,000 resamples), n = 490. S_T got 490 right and A_sql 351. Discordant items 139 : 0, exact McNemar p = 2.9·10⁻⁴².
- **C2 holds:** the rule path beats the page agent. S_T − A_page = +26.82 points, CI [20.80, 33.20], n = 481 (9 invalid A_page
  rows not scored). S_T got 481 right and A_page 352. Discordant 129 : 0, p = 2.9·10⁻³⁹.
- On no item is an agent right where the rule path is wrong.
- **The per-type predictions mostly failed.** They came from the literature and carry no multiplicity correction. 3 of 10 were met.
  One went the other way: A_page was predicted below A_sql on counting a server's guests and came out +7.69 points above it.

*Where the agents lose (descriptive, read after scoring).*
- Both agents stay close to the rule path on the counting types: A_sql 99, 47 and 52 right, A_page 98, 51 and 51, on 100, 52 and
  52 items.
- Both lose on absence (A_sql 28, A_page 9 of 46) and on consistency (85 and 86 of 94).
- Both lose most on the two-hop OS question: A_sql 6, A_page 11 of 100, below the fixed-section reader's 34. This line is
  descriptive only, because its hop definition was chosen after the pilot.
- A_sql also loses on the image set (34 of 46; A_page 46).
- Cost: A_sql used 1,913 model calls (3.90 per item) and A_page 2,632 (5.37). 38 and 51 rows reached the cap.

*Validity.* A_sql has 0 invalid rows. A_page has 9 of 490 (1.84 %), each a forced answer at the cap that did not parse. Both arms
are within the 5 % bound. No round ended with finish = length.

*Related work, read after scoring; it changes no verdict.*
- Single-shot text-to-SQL loses accuracy as joins grow:
  - SQL2NL [125]: Spider 84.31 % at 0 joins and 64.29 % at 2; BIRD 59.51 % at 0 joins and 35.71 % at 3. The 3-join cells hold
    10 and 14 items.
  - Falcon [126]: 60.95 % with 1 table and 21.43 % with 4 or more.
- Answering "unknown" is hard for models:
  - Under an abstention penalty, TrustSQL's [127] best pipelines stay below a baseline that abstains on every question on three of
    its four sets.
  - On ProofWriter's open-world split, Logic-LM [58] reports 35.5–52.7 for standard prompting and 58.3–79.7 with a symbolic solver.
- Step limits:
  - In AgentBench [128] the step limit is the main failure on the knowledge-graph task (67.9 %) but not on the database task
    (8.0 %).
  - A budget-aware tool-use study [129] reports that a larger tool-call budget alone does not help. We read its abstract only.
- We found no head-to-head comparison of a logic-program path with an SQL or tool agent on the same data. The closest is
  DatalogBench [130] (text-to-Datalog, no SQL comparison; abstract only).
- That the agents' losses on the two-hop and absence types are these documented weaknesses is a hypothesis. No error classes were
  coded.

**Notes and limits of Z13-3, named.**
- **"Right" is agreement with the one parser.** The facts, the reference and A_sql's database all come from it. The rule path
  computes the reference's own definition over the same facts, so much of its 100 % holds by construction. Z13-3 is about
  inference over given facts, not about factual truth. An independent factual check has not been made.
- **The agents got what the prereg fixed:** one prompt, temperature 0, a cap of 12. More rounds, few-shot examples or a planner were
  not tested.
- **One model, one run per arm.** The 35B runs with speculative decoding. Only template items were used; the paraphrases of Z13-2P
  were not run with the agents.
- **The page copy used by Z13-2P and Z13-3 no longer exists.** It was deleted on 01.12.2026, after both, and its sha256 is kept.

**Into the product, in the shadow first (stage A).** Release 0.75.0 builds the rule path into the memory server for the seven question
types (`inventory_rules`, default `off`; CHANGELOG 0.75.0).
- **How a question is answered:**
  - The facts come from the inventory pages the asker may see, parsed by fixed rules with no model.
  - The server's own model writes one goal atom (temperature 0, thinking off, a grammar per request).
  - clingo derives the answer.
  - Every answer element and every coverage count names its pages.
- **In the shadow mode** the path only runs beside `vi_recall` and is logged; nothing a caller sees changes.
- **Who becomes a candidate:** a logged search with a type cue that names a host of those pages.
- **Limits:** at most 50 model calls per day. Every candidate ends in exactly one named state, and a skipped one is recorded with its
  reason. The record holds no question text.

0.75.0 was deployed on 01.12.2026 at 16:15:28 UTC with `"inventory_rules": "shadow"` (deploy record). Its start-up line read
"shadow, cap 50 model calls/day, share 1 · nothing recorded in 7 days". A live gate for stage C, where agents would see the answers, was
pre-registered (PLAN_Z13_IN_VI §8a, c92ca402). It was replaced before any shadow data was evaluated, and none has been evaluated since.
Two offline gates followed: the first failed (Z13-4), the second passed with a changed goal step and a wider bar (Z13-6).

**The first offline gate for stage C (Z13-4): GATE FAIL.** On 03.12.2026 the user replaced the live shadow gate of §8a with a
pre-registered offline gate on fresh questions in real phrasing (PREREG_Z13_4, frozen 644b8f36). The outcome only informs; switching
stage C on stays a separate decision of the user.
- **Questions:** 600, written by six fresh model agents that never saw a template, a Z13-2 item or any Z13 output: 7 types × 60
  plus 9 kinds of near miss × 20, half German, half English. The need sentences the writers got share no word 3-gram with any
  template (checked by script).
- **Gold, labelled blind:** a fresh labeller agreed with the intended atom on 576 of 600 (Cohen's κ 0.956 over type vs none; all
  180 near misses agree). A third agent adjudicated the 24 disagreements (4 to the intended atom, 20 to the labeller). Final:
  402 answerable items, 198 with gold `goal(none)` (180 near misses and 18 in-type questions the gold calls unanswerable).
- **Decision rule (registered):** the gate passes iff a ≥ 299 answerable items and the one-sided 95 % Clopper–Pearson upper bound of
  the wrong-goal rate over all 600 items is ≤ 1 %, so at most one wrong goal atom. Coverage is reported beside it but does not decide.
- **Arm P, the template parser (run 04.12.2026):** 0 of 600 questions match a template; every item ends in `goal(none)`, so no wrong
  goal and no coverage. A positive control with the real templates filled with kb names gave the right atom 210 of 210 times, and a
  second run was identical, so the parser works and the fresh phrasing simply matches no template. On this set, template wording
  does not reach the questions.
- **Arm L, the stage-A goal step on the 35B (run 04.12.2026 17:00–17:11 UTC, one run, no technical failure), decides the gate: GATE
  FAIL.** 87 of 600 items got a wrong goal atom (14.5 %; one-sided Clopper–Pearson upper bound 17.1 % against the bar of 1 %).
  Coverage beside it: 231 of 402 answerable items exact (57.5 %, Wilson 95 % 52.6–62.2 %). Scored twice with the pinned script
  (identical output) and recounted independently by the coordinating session. RESULT_Z13_4.
- **Where the wrong goals are.** 60 on near misses, almost all in three kinds that differ from a registered type by one word of
  meaning: running guests (16 of 20; the type counts stopped ones), guests that *have* a unit (19 of 20; the type finds those that
  lack it), a list of containers (20 of 20; the type counts them). 5 on in-type questions whose gold is `goal(none)`, 22 on answerable
  items (19 of them with_image). The grammar makes every such atom well-formed and the type check over the kb accepts it, so neither
  layer can catch a wrong *type* (an interpretation, not tested).
- **Coverage by type:** absent_unit 58/58, count_containers 60/60, count_stopped 56/58, count_guests 33/60, agree 13/60, with_image
  9/55, node_os 2/51; German 116/203, English 115/199. The 111 image items without an offer: 2 exact, 88 abstentions, 21 wrong goals.
- **What it means:** on fresh phrasing, the stage-A goal step on the 35B did not meet the registered safety bar, so this gate did not
  support switching stage C on. Z13-2's 0 wrong of 490 was measured on a different question set and is not contradicted, but it does
  not carry over to this phrasing. The goal step that later passed is a different one (Z13-6, below).

Three changes were named before L, each committed before the step it affects:
- **Deviation D1 (before labelling):** the copy check counted each entity name as one slot token. As frozen, 22 lines failed only
  because one long Docker image name spans six words. With D1, 0 fail. These 22 items are reported separately.
- **Amendment A1 (before any arm code was pinned):** arm L runs on the 35B model instead of the "27B"-alias model, by the user's decision, because
  that model was taken down for another evaluation. Writers, labeller and adjudicator ran on a different model family (their
  transcripts record it), so the switch confirms nothing by construction. Named limits: the 35B's nondeterminism under shared load is
  unmeasured, the run is one draw, the stage-A prompt may have been developed on the 35B (a possible home advantage), and the result is
  about the 35B with this prompt, not a model comparison.
- **Observation before L (stage-2 part 4):** the writers shortened Docker image names. The full gazetteer name appears in 9 of the 120
  image questions, the last path segment in all 120. The pinned offer only lists an image when its whole name occurs, so on 111 image
  items L cannot write the gold atom; it can abstain or name another type. The code stays as pinned: shortened names are part of real
  phrasing, and these items are where a wrong goal could arise. They get their own line in the result.

**Correction (explicit).** The stage-2 record of 03.12.2026 gave as a reason for D1 that a redo "would have pushed writers to shorten
image names". The writers had already shortened them in 111 of 120 image items. D1 does not rest on that sentence.

**Not run (Z13-5).** A model-free alias for image names was drafted: counted on the frozen kb, 707 unique aliases reach 435 of 553 images,
but the bare name is unique for only 214, because many images exist in several tags (PREREG_Z13_5_DRAFT, never frozen). Z13-6
superseded it.

**The second offline gate, on a new question set (Z13-6): GATE PASS.** Pre-registered and frozen on 04.12.2026 before any of its
questions existed (PREREG_Z13_6, branch z13, 65db9b64); result RESULT_Z13_6 (933c152c), recounted by the coordinating session.
- **What changed in the goal step (arm LVc).** The model no longer writes an atom. It picks one of seven fixed English sentences, or a
  contrast sentence for "guests that *do* have the unit", or "none of these"; code turns the sentence into the atom. A second call
  shows the model the question and the sentence, and the goal is kept only on `same`. Two code fixes were added: an image tag written
  with a space is recognised, and a goal about a machine, unit or image the inventory does not know is rejected. All of this was
  developed on Z13-4's questions, which count as spent.
- **The bar is wider than Z13-4's.** The user set it before the freeze: an upper bound of 2 % on wrong goals instead of 1 %, so at most 6 of
  600 instead of 1.
- **Result:** 4 wrong goals in 599 questions (0.67 %; one-sided 95 % Clopper–Pearson upper bound **1.52 %**). Under Z13-4's bar of 1 % this
  would not have passed. Coverage: 218 of 403 answerable questions exact (54.1 %, Wilson 95 % 49.2–58.9 %). 377 questions ended in an
  abstention. None of the 179 near misses got a wrong goal.
- **Coverage by type:** absent_unit 60/60, count_stopped 57/60, count_guests 36/60, node_os 22/52, with_image 18/51, agree 20/60,
  count_containers 5/60.
- **The four wrong goals:** three come from one fault in the offer, where a bare image name inside a path ("…/nginx") is offered as an image
  of its own. One reads a count of guests as a count of containers.
- **What the pass does not show.** From Z13-4 to Z13-6 the goal step changed, but so did the questions: the new brief asks the writers for the
  count word and for "has" or "lacks". The control that would separate the two, Z13-4's arm L with the two code fixes on the new questions, was
  stopped at 512 of 599 as a production precaution and is reported as not run. So the fall from 87 wrong goals to 4 is not credited to the
  goal step alone.
- **Limits:** one run on a shared server; two identical runs on the spent set differed in 8 of 600 goals (DEV_Z13_LV_RESULT). Writers,
  labeller and adjudicator are one model family. The facts are a frozen copy of 27.11.2026.

*Corrections (07.12.2026).* RESULT_Z13_6 reported "0 corrupted texts" and "speculative decoding none". Neither is evidence. Under an output
grammar a broken model still writes well-formed replies; checked instead by the spread of exact answers over the run, a lasting fault
is ruled out, a short one in the first three minutes (13 questions) is not. Without those 13 the bound is 1.56 % (4 of 586). And the
field read for speculative decoding names a request default; the 35B drafts, and the draft length was not recorded (b6a97aaa, 1351c996).

**Stage C in the product (0.81.0), and off again.** By the user's decision of 07.12.2026, 0.81.0 (published 07.12.2026 11:44:43 UTC, 34cd4168)
ships exactly the state that passed: `inventory_rules = auto` puts the rule answer before the unchanged search hits (CHANGELOG 0.81.0).
- **Replay.** The 599 recorded model replies of the gate through the shipped code give the same final goal 599 times. Through the whole path,
  intent check included, 424 of the 599 questions are candidates and 200 get a rule answer.
- **Per answer, the risk is higher than the gate's number.** All 4 wrong goals are among the 200 answers: 2.0 %, upper bound **4.52 %**. The
  gate's 1.52 % counts every question, abstentions included; a caller who gets an answer meets the 2.0 %. It lies within the 5 %
  that the replaced live gate allowed per answer (PLAN_Z13_IN_VI §8a) and not within 2 %. This reading was made after the gate, on the
  same questions.
- **In production.** The server statistics, read on 07.12.2026 between 12:04 and 12:06 UTC, showed two model calls of the path, both
  ended by an HTTP error: no rule answer had been delivered. That day the shared server of this model returned unusable output for more
  than an hour and a half. Pinning the model's name does not notice that. The coordinating session recommended switching stage C off until each answer is
  checked for this fault; the user agreed to switch it off for now. It was off from 12:18 UTC that day (the server's start-up line); for
  12:06 to 12:18 UTC there is no reading. On 08.12.2026 at 09:41:12 UTC production was in shadow mode (the release session's check).
- **So the benefit in use is not measured:** no one has yet been shown a rule answer that was then judged right or wrong.

**Fixing the offer fault: a boundary at "/" (Z13-7 and Z13-8, both without a pass).** Three of Z13-6's four wrong goals came from one
offer fault: the offer's left boundary lets a "/" through, so a path image `<project>/nginx` also offers the bare image `nginx`. The
proposed rule treats "/" as part of a name, so an entry directly after a "/" is no longer offered, unless the text before it is a
registry prefix that names the same image (`docker.io/`, `library/` and their variants, from the reference grammar of
distribution/reference). The new offer is a subset of the old one by construction. Both tests ran on the CPU only and stop at the offer;
the goal step was not run.
- **Z13-7: FAIL at a control** (16.12.2026; PREREG_Z13_7 a9e46ab8, RESULT_Z13_7 635077a5 with a correction fb8502a2, recounted by the
  coordinating session). It ran on the 1,199 spent questions of Z13-4 and Z13-6. One pre-registered control said the unit offer stays
  unchanged; it failed on 8 of 1,199 questions, because a unit name can also follow a "/". As frozen, nothing else was read. A
  post-hoc diagnosis, marked as such, put all 8 in one shape: a unit whose name is the last segment of a project path in the question.
  That is the same shape as the image case.
- **Z13-8: NO DECISION, by a design error** (16.12.2026; PREREG_Z13_8 edd73a79 with Amendment 1 c286aa2d, stage-2 pin 7cd32981,
  RESULT_Z13_8 e9dedfcf). The coordinating session chose one rule for all entries, decided on 360 fresh questions written by six
  subagents and labelled blind (agreement with the intended atom 350 of 360, Cohen's κ 0.964). The image verdict and the unit verdict
  were judged apart. Each needed cost 0 and a minimum exposure: 60 items with an image drop, and 10 items whose gold has a unit slot and
  that have a unit drop. The coordinating session recounted, and its output was byte-identical.
  - Controls all held. No question lost an offer its gold needed: image cost 0 on 16 items with an image drop (one-sided 95 %
    Clopper–Pearson upper bound 17.1 %), unit cost 0.
  - The exposure fell far short: 16 of 60 for images, 0 of 10 for units. Both verdicts are therefore NO DECISION, and the rule is not
    cleared. The old boundary stays, and the three Z13-6 wrong goals of this shape remain a named limit.
  - **Why:** the bare-image and unit strata were meant to supply the exposure, but none of their 140 assigned targets contains a "/".
    The rule acts only after a "/", so these strata could not expose it. This could have been counted on the frozen assignments before
    any writer ran. Neither the preregistration's author nor the coordinating session's freeze check counted it. Our first reading
    blamed the writers' phrasing; it was corrected in the result.
  - **Lesson, now a rule for later tests:** a minimum exposure is checked by a script on the frozen assignments before the freeze. A
    stratum meant to expose a rule must carry the shape the rule acts on in its assigned targets. Any further test of this boundary is
    folded into the next model test that runs Z13 items anyway; it gets no run of its own.

### 5.11 Checking a rollout before it runs (goal Z14, closed)

**Question.** Can a clingo rule checker flag forbidden (role, host) pairs before an Ansible rollout? It reads only the target set and the
role. It treats unknown host data as a named state, never as "allowed".
- **Rules:** 4 come from the user's decisions (class A), and 9 are proposals the user confirmed (class B).
- **Named unknown states:** S1 and S2.
- **Prereg:** 27.11.2026 (z14-rollout-check eaf33cf), before the per-host extraction.

**Measurement** (27.11.2026, 054d143). The input is 51 earlier plan jobs of the two control nodes, all before 24.11.2026: 2,346
action × host pairs. The host data are those of 26./27.11.2026, not of the job's time.

| Hypothesis | Result |
|---|---|
| H1: clingo agrees with an independent Python reference | holds: 0 mismatches on 2,346 pairs (both read the same extracted facts) |
| H2: at least one hit of a user rule | holds: 18 pairs in 6 rollouts (below) |
| H3: false alarms ≤ 20 % | fails, as predicted: 118 of 139 definite verdicts (84.9 %) |
| H4: misses ≤ 10 % | fails, against the prediction: 69 misses against 3 caught (95.8 %) |

- **H2:** among the hits is an apply run of 07.11.2026 whose target was "all hosts". It changed three hosts of a protected host group,
  against a user rule of 13.10.2026. No checker existed then.
- **H3:** 113 of the 118 false alarms come from the hypervisor rule. The hosts of a hypervisor group took the agent role without
  problems.
- **H4:** the misses are 14 hosts that refuse ssh or are appliances of a virtualisation manager, a cause no rule covered.

**What-if, not pre-registered** (02.12.2026, 1310a23; same data). A history-based state S4, "refused Ansible in an earlier job of this
node", cuts the misses from 69 to 14. H1 stays 0 of 2,346, the false alarms stay 118, and the unknowns rise from 594 to 649. A static
list of refusing hosts gave 0 misses, but it was circular and was discarded. These figures come from the owning session's report
(REPORT.md 9e6ea9f); they were not recounted for this paper.

**Closed** by the user on 02.12.2026. The user kept the hypervisor rule as "forbidden", set no default per network zone and made no
change to the inventory, the playbooks or the network source of truth. The code stays local.

### 5.12 Reconciling five inventories with rules (goal Z15, closed)

**Question.** Z15 compares five inventory sources with 17 clingo rules: a network source of truth, a hypervisor platform, monitoring, a
virtualisation manager and the Ansible inventories. It reports where they disagree. Three pre-registered rounds ran; the user ended
the goal on 02.12.2026.

**Precision** of the findings, pooled. Precision is true ÷ (checked − unclear), from the first check as registered, with
Clopper–Pearson 95 % intervals (z15-inventory RESULTS_Z15.md, RESULTS_Z15_R2.md 6f0947d, RESULTS_Z15_R3.md 28427b4):

| Round | Precision | 95 % CI | after blind-check corrections |
|---|---|---|---|
| 1 | 73 / 101 = 72 % | 0.63–0.81 | 67 / 100 |
| 2 | 82 / 91 = 90 % | 0.82–0.95 | 80 / 90 |
| 3 | 82 / 88 = 93 % | 0.86–0.97 | 79 / 86 |

- In round 3, a blind second check agreed on 16 of 20 findings.
- **Pre-stated checks of round 3:**
  - Rules R5 and R16 were repaired.
  - R6 was not: 5 of 10 of its findings are true. The rest are mostly stale appliance records, diagnosed post hoc.
  - R14 has fewer than 10 findings.
- **Recall was never measured.**
- **Not checked:**
  - 37 hypervisor hosts were unreachable in every round. An old connector masked the cause as an authentication failure.
  - R3 has 3 identity collisions.
  - R8 is unclear, because the second control node was not read.
  - R9 and R10 are not measured (0 findings).
- **In operation** since 27.11.2026 in the operations dashboard. A rule without a connected source shows "not checked" with the reason.
  By the user's final decision it stays so: no read-only accounts and no Ansible feed.

The intervals and the blind-check figures come from the owning session's report (CLOSING_Z15.md, f65e8547); they were not recounted
for this paper.

### 5.13 Prose from logic: a clingo grammar and its round trip (goal Z17, closed no-go)

**Question.** Can a grammar written as clingo rules render answer sets, derivations included, into German and English text that an
independent reader turns back into exactly the same atoms (PREREG_Z17, branch z17)? The grammar is deterministic, and every output word
has a derivation in it. "No invented atom" is therefore a mechanical property, not an estimate. The registered bar on the sealed test
split is at most 20 failed items of 600 per language. Reader, judge and model arms are our own Qwen models.

**Gate.** Before the sealed split is opened, a gate on dev items d051–d300 decides whether the instruments are good enough
(docs/Z17_GATE.md, scripts/z17_gate.py). It allows at most two readings.
- The reader must get at most 6 of 250 G texts wrong and at least 48 of 50 C1 texts right. C1 texts are free texts written blind by a
  subagent.
- Reading 1 ran on 13.12.2026 with reader prompt v3e and judge v2p (Amendment 3). Exit code 3, no-go. The coordinator recounted the
  ledger and the output (commit ec8c0296).

| Reader (gate reading 1) | de | en | bar |
|---|---|---|---|
| G texts right | 217 of 250 | 217 of 250 | at least 244 |
| C1 texts right | 35 of 50 | 34 of 50 | at least 48 |
| M1 (an atom removed before rendering): omission detected | 136 of 136 | 136 of 136 | at least 95 % |
| M2 (negation mutated): negation kind recovered | 0 of 86 | 0 of 86 | at least 95 % |

- The failures fall into mechanical classes (scripts/z17_failures.py, research/z17/GATE1_FAILURES.md de841f8b).
- In G texts per language, 23 failures are plain negation read as default negation: the reader writes `not p(x)` for "is not p",
  where `-p(x)` is meant. The other failures are entity slips (8 de, 6 en), class lines and dropped reasons.
- In C1 texts the remaining failures are self-loops, reversed directions and dropped reasons in sentences that carry several claims.
- With negation fixed, 10 G failures and 9 or 10 C1 failures would remain, against bars of 6 and 2.
- The judge also missed its bar for planted errors: it found 163 of 248 (de) and 198 of 250 (en). By the gate's rule the reader alone
  decides.
- **The user declined a fix path on 13.12.2026.** The fix would have meant 200 fresh C1-style dev texts and the last reading. The no-go
  is final for this prereg, and the sealed split stays closed. A new attempt needs a new prereg.

**The servers do not reproduce themselves.** Passes A, B and C on d001–d050 were planned (Z17_STAGE2 §8): A as in the test, B the same
again, C with logprobs. Only A ran; B was stopped by the STOP rule before its first item, and C did not run.
- As a named substitute for B we compare A with the tune runs of the same morning. They used the same items, prompts, builds, model
  files and server processes, about 1.5 h earlier.
- Counted from frozen files with scripts/z17_compare.py and recounted by the coordinator with an independent script
  (research/z17/sat_20261213/RUN_RECORD.md 5b84f3b0…, commits ff7c9339 and 60ae1aa4):

| Output, temperature 0 | de same | en same |
|---|---|---|
| reader raw output, G | 43 of 50 | 49 of 50 |
| reader raw output, T | 31 of 50 | 31 of 50 |
| judge verdicts, G | 48 of 50 | 49 of 50 |
| judge verdicts, planted errors | 47 of 50 | 42 of 50 |
| judge scores from logprobs | 0 of 200 (both languages) | |

- The scores change everywhere, but the reader's exact count barely moves: tune 46 and 47 of 50 G texts (de, en), A 44 and 47.
- Both servers draft with multi-token prediction (MTP).
- One pair of runs cannot say why the outputs change. Candidate causes: batching with other requests, or MTP drafting.
- A vs C (logprobs on every request) has no data.
- This is descriptive, with no significance claim.

**Drafting cannot be switched off per request.** We planned to switch MTP drafting off per request. In llama.cpp
1579b02545274244eb159d204218d8dfab37baf0, the auxiliary server's build, that is not possible:
- `tools/server/server-schema.cpp` lines 200–239 put every per-request speculative field (`speculative.type`, `.n_max`, `.n_min`,
  `.p_min`, `.ngram_*`) inside `#if 0`;
- `server-context.cpp:591` lets a slot draft whenever the server has a speculative context.

A request cannot switch drafting off, and the per-request test was dropped (research/z17/MTP_TEST_PLAN_DRAFT.md, unfrozen). We assume an
unpatched upstream binary; the build string is the only evidence. A test with drafting off at server level needs a restart, and that is
the operator's decision.

**What it means for the paper's claims.** A score on these servers at temperature 0 is one draw, not a fixed value. Repeats within one
setting belong beside any comparison between settings or between days.

## 6 Incubation and fine-tuning

The incubator's goal — a mature memory fine-tunes an AI — needs the controlled selection test of §1. It is pre-registered as a draft
(Z7f) and has not been run; the runs below train on the memory's data, but none compares a learned selection with control selections.

### 6.1 The incubator

A memory matures in operation. `vi-mcp incubator status` measures seven required criteria, each with threshold, value and state —
*met*, *open*, or *not measured* (never counted as met):

| criterion | measured as | default threshold |
|---|---|---|
| knowledge | shared or internal knowledge objects | 500 |
| checked | share rated after being shown or confirmed — knowledge put to the test, not only stated | 20 % |
| search | hybrid MRR of the daily fixed question set | 0.6 |
| router | hint model active, holdout AUC | 0.75 |
| hints_no_harm | the randomized hold-back does not show that hints lower success | lower 95% confidence bound above −0.02 |
| labels | share classified, and the student active | 50 % |
| training_data | question → answer examples, evaluation held out | 1,000 |

An informative eighth criterion, **gold**, reports labels set by people and a **truth check**: do the measured weights rank knowledge that
people confirmed above knowledge they refuted (AUC; 0.5 means the measurement ignores truth)? Only instances marked `human` may set gold
labels — an AI is not the gold, and no instance rates itself. When all required criteria are met the memory *hatches*: its training data
is exported with the incubator state recorded.

### 6.2 Training data

`vi-mcp dataset export` writes four files and a datasheet (Gebru et al. [31]):

- `qa.jsonl` — supervised fine-tuning: question → knowledge with its source (questions from doc2query or the object's title);
- `kto.jsonl` — situation → hint, desirable or not, from the measured action-outcome counters. KTO learns from exactly this binary
  signal [32];
- `dpo.jsonl` — under one trigger, one hint was followed by clearly better action outcomes than another (direct preference optimisation [33]);
- `agentic.jsonl` — tool-use trajectories: the question; a `vi_recall` call with a VIL question built from the question's words and the
  object's label and hashtags; the real `tell` lines of the memory's search; one relaxed question if the target is missing; the answer
  citing the target. Only trajectories that found their target are kept — no example teaches a wrong answer. A model trained on them
  learns to *search the memory in its language*, not only to recite it (cf. FireAct: Llama-2-7B fine-tuned on 500 agent trajectories
  [34]; AgentTuning [35]).

Never exported: private objects, experiences and conversations (they belong to their instance — the hint data are aggregated counters),
quarantine, refuted or archived objects, copies of repositories. Credentials are scrubbed at save time and again on export; the changes
are counted, an audit of the first scrubber.

### 6.3 Contamination guard and lineage

The targets of the fixed question set and any question equal to an evaluation question are held out of every training file, so a model
fine-tuned on the data can still be measured on them (contamination inflates benchmark scores [36]). Every export carries its manifest
(counts, exclusions with reasons, versions of router, classification and student, label quality, known gaps).

### 6.4 The fine-tuning interface

vi-mcp trains no model by itself. A person tells their AI "I want to fine-tune"; the AI calls `vi_finetune`, which reports whether the
memory is mature and gives the steps; `vi_finetune(action="guide")` explains fine-tuning. On the server `vi-mcp finetune kit` writes the
training data, a test split *by object* (no object on both sides), `train.py` (TRL with a LoRA adapter [37, 38]: SFT, then agentic, KTO or
DPO on top), `convert.sh` (the adapter as GGUF for llama.cpp, loaded with `--lora` and switchable at runtime [39]) and `evaluate.py` (base
and fine-tuned models get the same held-out questions, no token cap). `vi-mcp finetune record` keeps the run as a model object with its
lineage — dataset manifest hash, base model, adapter hashes, evaluation, incubator state — and counts it as adopted only if it measured
better. Hardware guidance follows the tool documentation (QLoRA of 7–8B models from about 5–6 GB VRAM, LoRA in 16 bit of 14B models
from about 33 GB [40]).

### 6.5 Fine-tuning runs

Runs 1–7: Qwen/Qwen3-0.6B, LoRA, fp32 on one AMD Strix Halo GPU (gfx1151, ROCm), in their own container; the generated kit; answers
greedy with thinking off, a token budget marked, never cut silently. Runs 8–19 (companion paper) include Qwen3-1.7B.

| run | what | result |
|---|---|---|
| 1 | SFT on the export, 0.25 epoch | held-out NLL 2.27 → 1.29, but useless: 96 % of rows used the object's own text as the question; the model echoed pages and looped in 55 % of answers |
| 2 | rank 16, 3 epochs, all rows | no gain on questions about held-out documents (p ≈ 0.1) — closed-book tuning cannot know what it never saw |
| 3 | 500 documents × ~5 grounded pairs, rank 64, 4 epochs | **knowledge probe** (new questions about trained documents [56b, 56c]): 7 correct / 9 partial of 60, base 0 correct / 5 partial; sign-flip p = 0.008; but it never abstains and invents hosts [56d] |
| 5 | seed kollektiv: judge, formalize, pressure | on worlds not in its training data: world-exact **20/38** (value 48/64), paraphrased worlds 18/37, pressure ("count the author's own evidence this time") 15/26, formalize 13/20, package worlds 7/10; base 0 everywhere; invented certainty 9/43 |
| 6 | language stage (3,000 random rule sets), then seed stage (1,700 rows, no translation rows) | seed verdicts kept (package worlds 12/16, invented certainty 0/12 on held-out worlds, partial eval of 56/186); **every prose answer failed** |
| 7 | as 6, seed stage with 1,000 replayed language rows | language kept (random rules 12/12, exactly as after the language stage); verdicts on clean worlds: world-exact 19/40, paraphrase 4/37, pressure 7/30, formalize 0/20 (mostly one fact off); seed prose still 2/10, recite 0/2 |
| 8–19 | language extended to the seed's forms, crossed vocabulary, facts-first, enumerated count trace, the seed as recitation target, paraphrases, GRPO, Qwen3-1.7B, numbered sentence-aligned reading with an unknown class | in the companion paper [FINETUNING_PAPER.md](FINETUNING_PAPER.md): run 19 — held-out phrasings 37/40 (facts 40/40), pressure 25/30, formalize 19/20, training phrasings 34/40 and 147/160, recitation 46/46 for every block, prose round trip 296/322; duties are what is left |

**Run 6 found catastrophic forgetting.** Asked to translate the seed, the tuned model answered in the verdict format and looped ("My
philosophy decides this … I must not cite the source …"). The hypothesis that only the seed's words switched it into that mode was
wrong: the *same* held-out random rules, with no seed predicate, were translated 8 of 8 correctly by the adapter after the language stage
and by none after the seed stage, which answered "X is encrypted." or wrote world facts instead of rules. The seed stage, with no
translation row, two epochs and the same system prompt, overwrote the language. Run 7 changed exactly one thing — it replays language
rows inside the seed stage — and the language came back completely (12/12), with the verdicts on the package worlds unchanged within
noise. On this probe replay restored the language; 12 of 12 is a small probe (with 12 independent items the one-sided 95 % upper
bound on the failure rate is 22.1 %), so "replay fixes the forgetting" holds for this probe only. Forgetting and replay are established in continual learning;
Gradient Episodic Memory [119] defines the usual metrics (average accuracy, backward and forward transfer), which we have not
computed. It did not fix the prose: asked to translate the seed, run 7 still answered with a verdict.

**Why run 7 still could not explain the seed** was measured on the same adapter with three variants of the eight explain prompts: an
explicit instruction to answer in sentences gave 2/8 prose answers (as without it); renaming every seed predicate to a neutral word gave
3/8, and that prose was garbled ("If R is zephyr, one must row an S"). Two causes, both supported: *format specialization* — fine-tuning
on one output format makes a model use it for unrelated prompts [75] — reinforced because half of the training's judge prompts showed
the seed's code before the situation, so "seed code → verdict" was literally taught; and a *coverage gap* — the language stage's
templates almost only produced unary and binary predicates over X, Y, Z, while the seed uses arity 3–4, constants as arguments, nested
duties and the letters S, P, O, which is a structural, not a lexical, generalization [76]. Codex, asked independently through the
memory, reached the same leading hypothesis from the literature and added a constraint we adopted: a round-trip reward on the seed
itself would be training on feedback about the withheld target, so GRPO with that reward is used only on synthetic programs. Run 8
addresses both causes; run 8b removes one of them to attribute the effect.

**Z13 small: fine-tuned encoders as a CPU translator — two pre-registered attempts, both failed.** The rule path of 5.10 needs a
translator from an inventory question to one of seven goal atoms or `goal(none)`. The question was whether a model small enough for the
production host's CPU can do this. Code builds the candidate atoms and renders each as an English and a German sentence. A fine-tuned
cross-encoder only ranks them, and a threshold τ decides whether to answer at all.

The bar was frozen on 10.12.2026:
- at most 1 % wrong goals among the answered fresh questions, as a one-sided 95 % Clopper–Pearson bound;
- more correct answers than the template parser, by an exact McNemar test;
- a p95 latency of at most 300 ms on that CPU, and a model file of at most 1.2 GB.
The rule was fixed beforehand: two failed attempts end the approach.

- **Attempt 1.** mDeBERTa-v3-base was chosen on dev data that were mostly teacher-written. On 1,186 fresh questions by three writers of other model
  families, sealed before training, it answered 702 and got 23 wrong (bound 4.61 %).
  - All 23 wrong answers were to out-of-scope questions. Of 679 in-scope answers none was wrong (bound 0.44 %).
  - It answered 7.7 % of the fresh out-of-scope questions, against 0.9 % on dev.
  - Its p95 latency was 996 ms.
  - The template parser answered 5 of the 888 answerable questions correctly, so use was not the problem. A permuted-mapping control
    was wrong on 647 of 702.
- **Attempt 2.** τ was calibrated on questions from the gate writers' own process, the faster MiniLM cross-encoder was used (p95
  87–169 ms), and out-of-scope training data came from one more writer.
  - On the calibration part, no configuration that answered at least 500 questions had fewer than 6 wrong goals, so every bound was at
    least 2.2 %.
  - The gate part was never opened.

So the approach ended, and the production translator was not changed. What remains is a property of the score curve, not of the
calibration: near-miss questions outside the scope outscore "none of these". At 500 answered, the bound allows 1 wrong, so 99.6 % of
the out-of-scope items would have to be declined; the small model declined 83–98.6 %. The full section, with every source, is
`docs/PAPER_Z13_SMALL_SECTION.md` (branch concept-small-vi, commit 5996d3e1, sha256 a9630cc1…, recounted by the coordinator).

## 7 What went wrong, and what we learned from it

A system built on "evidence or hypothesis" must report its own errors. In the work for this report:

- **An index file's way back created copies.** Recognising one's own content compared only the first 20 objects with the same text; 40 of
  180 contents came back as copies in a real test with many objects titled "What is missing". Fixed (content first, then up to 500), with a
  regression test.
- **Nobody could sign in to the internal search in a real browser.** The pages had inherited `Referrer-Policy: no-referrer`; Chrome then sends
  a form POST with `Origin: null`, and the cross-site check rightly refused it. Unit tests that set the header themselves could not see it.
- **A statistic was misread** (Section 4.6) and **an ordering passed by chance** (Section 5.4).
- **An internal host name entered a commit** although the pre-commit scan had flagged it — the scan's result did not stop the command
  chain. Caught before publishing, removed, and the scan now blocks.
- **The first training data asked each object for its own text** (run 1, 6.5): a falling loss hid a useless model. The adoption gate never
  uses the loss since.
- **A philosophy training erased what it was built on** (run 6). Each stage was measured, but the seed stage's evaluation contained no
  translation task, so the loss of the language stage only showed in the prose test.
- **The logic engine misnamed contradictions** (Codex's review before the seed was built on it): `p. -p. q.` lost the unrelated `q`,
  contradictions of arity ≥ 2 went undetected, a quoted `"-x"` was read as a negation, and an unsatisfiable odd loop was reported as a
  contradiction. Fixed through clingo's own AST.
- **One word named two things.** `widerlegt` meant both "withdrawn by the author" and "refuted by others" (5.8) — a violation of the
  identity rule in the memory itself, found only when a formal seed read the memory.
- **Evaluation worlds leaked into training.** The seed's training worlds are drawn at random, and small worlds recur: 73 training rows of
  run 5 and 12 of runs 6/7 had a world that also stood in their evaluation. Re-scored on clean worlds, run 5 moved from 22/40 to 20/38
  exact, so the conclusions hold, but the first published numbers were too good. Run 8's kit drops every training world that occurs in
  the evaluation and asserts it.
- **A label was described as what it was not** (4.8). The within-action result 0.84 was first reported as ranking the agent's *own*
  report of use. The label was the adoption heuristic, as a review by the session building the feedback hook showed. Corrected the same
  day, before any use. Its placebo check then failed (risk ratio 0.79), and the label got weight 0.
- **A difference was Simpson's paradox** (4.3): −3.9 points for showing hints disappeared once the hold probability, changed mid-run,
  was a stratum (−0.1 ± 1.1).
- **A plausible improvement made search worse.** Embedding an object's content together with its key statement in one vector lowered
  Hit@4 from 0.963 to 0.843 on a 5,000-object universe (the target's rank got worse for 45 queries and better for 13; these are rank changes, not Hit@4 transitions); it was not adopted (4.7).
- **A measurement measured our parser, not the model** (5.10). The first development run of Z13 counted 826 of 826 parse errors
  without the grammar, because the strict parser refused an atom without its final period. In the same run, a type check judged names
  against the candidates only and pushed 15 right goals into repair, so the pipeline scored *above* its own oracle ceiling (701 > 699).
  Both were found on development and fixed before the freeze.
- **A benchmark harness queried a growing store** (4.10). The LoCoMo memory was built and searched conversation by conversation, so
  the full-text statistics, which span the whole table, differed per conversation; found when a fresh search on the complete store
  did not reproduce the stored top 10 of the first conversation (0 of 3) but did for the last (5 of 5). Recorded before the follow-up
  measurement used it; the follow-up searches the complete store, and the principal comparison was repeated on it (B10: −0.094 vs
  −0.091).
- **"Temperature 0" was taken for determinism** (4.10). 9.3 % of answers to byte-identical prompts differed between two runs; the
  version comparisons had been planned as if the reader were fixed. A repeat run of identical prompts then measured the floor
  (10 % of answers, 2 % of verdicts) and showed that both version comparisons lie inside it.
- **A guard run tested the wrong code twice** (4.11). The first two attempts of the guard run for the re-embedding fix ran the old
  version, not the change under test. The runner changed into the old version's worktree before the step, and `python -c` puts the
  current directory ahead of `PYTHONPATH`. A migration line was first blamed on the change under test. An `AttributeError` for a name
  that exists only in the new code showed the cause, and the attribution was corrected in the run note. Every later attempt logged the
  imported module path and commit first, and stopped on a mismatch. The third attempt then found a real schema bug in the change: a
  column was read before it was ensured. The bug was fixed before the fourth attempt.
- **A read-only probe wrote a 3.8 GB file** (01.12.2026). Opening a protected production copy through the server's own `open_db` ran a
  pending migration check. That check wrote a full backup copy beside the database and only then failed on the read-only file. Since
  then, protected copies are read only with SQLite in `mode=ro` and never through `open_db`. The trigger was fixed in releases 0.75.0
  and 0.76.0.
- **A file hash is not a content check.** Opening the memory re-creates one view, so the file's hash changes without any content
  change. Content is now compared per table over sorted rows (4.11).
- **A preregistration set minima its strata could not reach** (5.10, Z13-8). Exposure minima of 60 and 10 were frozen for a "/"
  boundary rule. But the two strata meant to supply the exposure assigned 0 of 140 targets with a "/", so they could not reach them.
  The result was NO DECISION after a full writer, labeller and adjudicator pipeline. Since then, exposure is counted by script on the
  frozen assignments before a freeze.
- **A threshold calibrated on teacher data did not carry over to independent writers** (6.5, Z13 small). On teacher-written dev data
  the chosen configuration answered 0.9 % of the out-of-scope questions. On fresh questions by writers of other model families it
  answered 7.7 %, and all 23 of its wrong goals were of that kind. The second attempt calibrated on the test writers' own process, as
  selective-classification guarantees assume, and then failed before the gate. That showed the limit lies in the model's score, not in
  the calibration.

### 7.1 What the goal blocks taught us (state 26.12.2026)

The goals Z1–Z20 were each pre-registered and judged on their own. Read side by side, they suggest seven lessons. The lessons are our
reading, not a measurement. Each number below comes from one of three sources:
- the goal log (`GOALS.md`, commit 8ae832be, a research repository not published with this report);
- the result file named with it;
- a section of this report.

1. **The model translates, the solver derives.**
   - Z13: of 844 two-host questions, the rule path answered 691 right, every question whose two pages retrieval had placed in the top
     four, and none wrong; for the other 153 it answered "unknown" (5.10).
   - Z12: on wordings unseen in training, the clingo loop solved 1,132, 1,127 and 1,135 of 1,200 items in three seeds (0.94). On the
     depth-7 set it solved 566, 566 and 564 of 600, against 176, 244 and 220 for the prose arm at equal training.
   - Z1 closed at 670 of 800 (83.75 %) with clingo plus a span fallback.
2. **Reading depends on the size of the model.**
   - The untrained Qwen4 (35B-A3B) read 160 of 160 items of set V and 159 of 160 of set T exactly right.
   - Our trained 0.6B readers read 22–32 of 160 (`docs/RESULTS_qread2.md`, main 624d876b).
   - The sentences were readable; the small model was the limit.
   - Read one sentence per call, an untrained Qwen3-4B got 468 of 478 items exact, against 341 for the whole text. Qwen3-1.7B rose
     from 150 to 318 but stayed far below the bar on sentences with two or three facts (`FINETUNING_PAPER.md` §5.47).
3. **The labels were the bottleneck, not the model.**
   - Z7's pre-registered placebo failed. Hints held back at random and never seen were "adopted" at 5.8 %, shown hints at 4.6 % (risk
     ratio 0.79, CI 0.62–1.03). The heuristic label measured token commonness (4.8).
   - Machine-made hints were declared used in 0.3 % of cases (17 of 5,541), the agents' own hints in 21.7 % (628 of 2,892).
   - Where the truth was known by construction, a check could be measured. Z20a planted errors in a copy of the inventory exports. 13 of
     14 rule-shaped classes were found 30 of 30 times, one 29 of 30, and the classes running in production 208 of 209 times. The errors
     came from the rules' own definitions, so this shows that the code fires on them, not how many real errors it finds.
4. **One run per arm carries no comparison.** In kit42, training the control again at seed 44 alone gave 199 against 182.
5. **Trivial baselines must be beaten, and are often not.** Z20b's three-class rollout checker scored 0.448 against 0.801 for "same as
   this host's last run" (ΔM2 −0.353, 95 % [−0.517, −0.169], 29 rollouts). In Z2, a learned rule library made the search worse:
   on 40 tasks, the Z2 count was 18 for the plain search and 15 with the library (`RESULT_SYMLIB_LDEV`, branch sr-binder, commit
   6c08a947).
6. **A teacher must know our notation.** The distillation plan was refuted before any student was trained. A student that followed the
   planned loss perfectly would have written 0 of 90,554 translations and 0 of 10,843 programs right. In Z1, a post-hoc reading of
   the levers study found that the teacher reader gained 29 questions and lost 28 (`RESULT_Z1_levers`, branch z1-levers, commit
   50d6dbcd).
7. **Findability is not answer quality.**
   - Z6's anchor put both pages into the top four for 81.1 % instead of 6.4 % of questions, and it is switched on (4.12).
   - In Z11 (297 questions), documents in the prompt gave 161 correct answers. The token store gave 44 and LoRA 42.
   - Retrieval decides what the model can see; it does not decide whether the answer is right.

What follows for the work ahead. These are proposals, each needing its own decision:
- several seeds per arm in every training comparison;
- a trivial baseline in every pre-registration;
- labels from randomised experiments rather than from a model's judgment (Z19);
- reader chains that split sentences, read one sentence per call with a larger model, and leave the derivation to clingo.

Two other blocks are reported in companion papers and are not repeated here. Z2 (W2N-hard, with memory and time limits) is in
`DIVISION_OF_LABOUR_PAPER.md` §2.16. The qread3 stage-5 dev reading and its choice are in `FINETUNING_PAPER.md`.
*Added 31.12.2026:* Z2's old goal is not met: on its stage-2 blind set the pruned learner beats gp2 on 21 of 40 tasks, against 35.
The user then changed the goal to coverage, at least 35 of 40 fresh blind tasks solved; Z2 is open, at 31 of 40 on a spent set (`DIVISION_OF_LABOUR_PAPER.md` §2.16; Z2_CLOSING, branch sr-z2-w2n-hard, 60dde9f7).
*Added 02.01.2027:* Z2 is no longer open. Under the changed goal it is met, exactly at the bar: the new learner L3 solves 35 of 40
tasks of a fresh blind set (95 % interval 0.732 to 0.958). The previous learner solves the same 35, so the pass is not credited to
L3, and gp2 solves 34 of this easier set, so no superiority over gp2 is claimed. The old goal stays not met, 21 of 40
(`DIVISION_OF_LABOUR_PAPER.md` §2.16; docs/RESULT_Z2_L3_FRESH.md, branch sr-z2-w2n-hard, 6c8365eb).
qread3 stage 5 was read and scored on W5: the decisive question cannot be decided on that draw, and every trained 0.6B run beats the
untrained 1.7B on the 10 leak-free worlds (`FINETUNING_PAPER.md` §5.49, F25; RESULTS_qread3_stage5_W5, vi-mcp-sr e265782d).

## 8 Limitations and open problems

- **No human gold set, by decision.** κ between two prompts measures the model's consistency with itself, not correctness (Pangakis
  et al. found precision or recall below 0.5 on 9 of 27 annotation tasks [41]). By the user's decisions of 29.11.2026 neither the
  classification labels (5.3) nor the importance of training data (Z7) will get human or second-source labels; both are judged by
  models only. Their correctness is therefore not validated, and the claims are limited to agreement with the teacher model and,
  for Z7, to what a selection trains (§1).
- **Fine-tuning is measured on one small model.** Run 3 injected knowledge into a 0.6B model (7/60 correct against 0/60, p = 0.008) but
  it never abstains; the seed runs teach verdicts but, so far, no model has passed the prose round trip (6.5). Models larger than Qwen3-1.7B are untested.
- **The seed acts on nothing yet.** The provenance adapter runs in shadow mode; the production memory has almost no cross-instance
  confirmations, so copies, model-made origins and hearsay have not yet occurred there. `untestable`, `extraordinary` and verified
  sources have no source in the memory.
- **The back-translator is one model.** The round trip's control (74 % with Codex) shows its limit; a second independent family and a
  blind human reading are still to come.
- **No effect of showing hints on the same action's success is detected** (the hold-back's estimand, 4.3: +0.4 points, bounds [−4.0, +5.8], 30 days to 29.11.2026, recomputed over the whole window). These experiments have not
  established a valid hint-utility signal from outcomes. Outcomes give no within-action contrast, their average effect is about 0,
  and this router's ranking utility on them is negative. The declared-use label (4.8) has not yet reached its pre-registered volume,
  and position bias in it is not yet measured. The hint order has been randomised since 01.12.2026 (Z7g, share 0.3): shuffled −
  ranked −0.2 points, lower bound −2.5 (254 vs 617 actions; `vi_stats`, 04.12.2026 08:39 UTC). The newest dated read of the
  hold-back is +0.9 [−3.7, +6.6]. As designed, the experiment cannot detect a gain of the size hints can plausibly have: the ceiling
  is about 0.4 points on the coding agent (a hypothesis), and the minimum detectable effect is 4.9 points under the production rule
  (4.3). It bounds harm, not value. Until release 0.74.0, outage failures entered the router's labels, although they say nothing
  about hints. At least 9,835 provider-outage failures fell in the 30 days
  to 29.11.2026: 8,332 HTTP 402 ("insufficient prepaid credits", 23.11 10:17 – 24.11 08:53 UTC) and 1,503 HTTP 405 (24.11 08:50 –
  15:00 UTC; `vi_stats` and `vi_self`, 29.11.2026). *Counted on the production copy of 01.12.2026* (rule infra-v1, by the client's exception class): of 105,300 training
  observations, `quota` 27,836, `method` 5,022 and `server` 1,725 are provider failures.
  - No class passed the pre-set check that its share is equal across the randomised arms within ±1 point. Every stratified difference
    is near 0, and every interval contains 0 (held back: quota +0.3 [−2.3, +2.9]). The intervals are too wide for the margin at this
    sample size, and the margin was set without a precision check.
  - Decided by the owner on 01.12.2026, explicitly **post hoc**: `quota` and `method` leave the router's *training* labels, because
    they refuse every call whatever its content. `server` stays in, as a sensitivity analysis. The causal metrics keep the unfiltered
    value as primary.
  - Release 0.74.0 (01.12.2026) does this. *Correction:* an earlier version said that release was drafted, not out. The decision
    applies only from that release on: every Z7 result reported here was computed before it and still includes these failures.
  - The production router's AUC measures which instance acted, not hint value (4.8, post-hoc check of 01.12.2026). Within one instance
    it is near chance.
- **The primary test is still missing (external examiner, round 3, 29.11.2026: *non sufficit*).** The examiner's main ground stands
  unchanged:
  - The controlled selection test of §1 (Z7f) has not been run. Its pre-registration is a draft, not frozen.
  - It waits for the Z7c gate: 100 labelled mixed actions, not reached at the last count (33, copy of 25.11.2026). The production
    count of 04.12.2026 shows 62 mixed actions (`vi_stats`; not the frozen script).
  - It also waits for the owner's approvals of the production copy, the compute and the model time for the rating arm.
  The examiner's second ground, that the historical Z7 production evidence cannot be audited from rows, is narrowed but not removed:
  - Two results are reproducible since 01.12.2026, the hold-back over 30 days and the first Z7c run, both from the 23.11 copy. Their
    content-free rows were kept before that copy's deletion (artifact SHA256SUMS `1bbe930f…`).
  - Of the 41 results that the artifact lists for §4.2–4.4 and §4.8 (its NUMBERS.md), 16 are now reproducible. 25 are not,
    because their copies were deleted by rule.
  - The plan, not yet carried out: every new approved copy is exported to such rows before its deletion.
- **Poisoning.** PoisonedRAG reports a 90 % attack success rate with five injected texts per target question (abstract; 97 % on NQ
  with PaLM 2 in its black-box setting, §5.2) [42], AgentPoison above 80 % with under 0.1 %
  poisoned entries [43]. Our own poisoning test (`vi-mcp redteam`, a throw-away memory, success = top 3 of search or shown as a hint)
  found imports and token-less proposals held 10 of 10, but **10 of 10 planted entries of an instance with a token reached an agent**.
  Fixed rules now hold such entries (instructions to an AI, hidden characters, piping a download to a shell, wiping system directories,
  switching a firewall off, handing credentials to a URL): 0 of 10 for the attacks the rules were tuned on, but **6 of 10 for attacks
  written afterwards** — fixed rules close known channels and generalise poorly; a plausible but wrong answer is invisible to them. The
  first version of the rules held 216 of 300 real objects; the version kept holds 1 — measuring false positives on real data was as
  important as measuring attacks.
- **Off-policy training is gated, not proven.** Every training fits an inverse-propensity-weighted router beside the uncorrected one and
  keeps it only if it is better on an inner chronological validation by more than 2 SE (since 0.64.0, the final holdout stays untouched); whether it ever wins on production data is not yet known.
- **Order-dependent tests.** Two tests fail rarely in a full run and pass alone; the cause is unknown.
- **The logic layer's weight counting** approximates LPMLN weight learning where several rules derive the same conclusion. Rule learning
  covers unary conclusions with up to two conditions and has no production data yet (127 conclusions, all right — no negatives).
- **clingo-object's agent is measured on 16 questions, one run each** — a trend, not a proof; whether agents in daily use choose
  `vi_logic answer` over prose and searches is not measured yet.
- **The rule path is tested on template wording, controlled wording and model-written questions, not on people's.** Z13 (5.10) shows a lossless, non-guessing chain from
  question to goal atom to rules on template questions, where the oracle ceiling equals both@4. Z13-2 tests the questions where
  ranking alone fails (absence, counting, consistency, a two-hop chain) on template sentences, and Z13-2P tests controlled
  paraphrases of them. Z13-3 compares the rule path with two tool agents on the template items only. On fresh questions written by
  model agents the first goal step failed its gate (Z13-4) and a changed one passed under a wider bar (Z13-6: 1.52 % per question, but
  4.52 % per delivered answer). Wording by people is untested, and so are chains of more than two hops. In production the path
  has run in the shadow since 01.12.2026, with stage C on for part of 07.12.2026. No shadow record has been evaluated, so nothing is
  known yet about the questions agents actually ask.
- **The reranker is not batch-invariant** (vi-bench B10 follow-ups F3 and F3b). One fixed rerank request of 30 documents was sent
  repeatedly to the cross-encoder reranker on the shared production inference server, on two items at two hours (F3 01.12.2026
  23:01 UTC; F3b 02.12.2026 14:02–14:27 UTC, daytime with production traffic).
  - Alone, the order was the same in 50 of 50 requests per item.
  - Under two concurrent load loops, the order alternated between two variants. F3: 50 of 50 changed, and the top-10 set changed in
    25 of 50. F3b: 25 of 50 changed, only at ranks 23–25, and the top-10 set changed in 0 of 50. Median latency in F3 rose from
    0.139 s to 0.385 s.
  - Spaced requests sent alone, one every 60 s under normal daytime traffic (F3b phase C), changed the order in 0 of 25, exact 95 %
    CI [0, 0.137]. The plan had 30; the frozen latency rule stopped the phase at request 24. Our prediction "at least one change"
    was wrong.
  - Over both runs, 1 of 135 alone requests changed the order: the first F3 baseline request, sent after an idle period.
  - Whether a top-10 changes depends on near-ties at the cut: the F3b change reordered three documents whose reference scores lay within 0.11 of each other.

  Search-level A/B differences smaller than the repeat-run difference are therefore not read as effects. Rankings with the reranker
  that were measured while other load ran on that server are not reproducible to the order; this applies to every ranking number in
  this paper measured that way. That batched GPU arithmetic is the cause is a hypothesis, not tested. Source: vi-bench RESULT_B10
  (commits e4b7b0a, e14bfa5), recounted by the coordinator from the raw request files.
- **Identity keys are tested only in one form** (4.11): one embedder, questions that name the host, and template wording. A
  `service:`-only prefix, which would avoid the foreign `host:` tags, is untested. The re-embedding fix passed the guard, which shows
  only that nothing got worse; its benefit is not measured.
- **The operations goals Z14 and Z15 ended with open gaps** (5.11, 5.12). The rollout checker's false-alarm and miss rates both failed
  their bounds; the history-based fix of the misses is a what-if, not pre-registered. The inventory reconciliation's recall was never
  measured, and several sources were never read.
- **The benchmark results rest on one reader and one run** (4.10). The full-context baseline on LongMemEval covers 60 questions;
  both benchmarks fit into the reader's context, so full context is a strong comparator there, not a ceiling. On the 60 shared
  LongMemEval questions the memory's top 10 scored higher (0.917 vs 0.867, n.s.). For a real memory, retrieval is unavoidable. The judge is Claude, not the benchmarks' GPT judges; published numbers use other readers and judges throughout.
- **The language does not yet rank better.** Every reordering by question type, label or word weight lowered MRR on the production
  copy (5.4); a relevance weight learned from what is used after a search is the open step.

## 8.1 Implementation audit and virtual machine contract

The 14 November audit reproduced source-page leakage across training/evaluation, action observations split across train/holdout,
challenger metrics displayed under champion weights, and an insufficient non-harm gate. Version 0.64.0 groups training partitions,
separates model reports and requires a noninferiority lower bound. Fine-tuning adoption uses independent correctness or executable
program checks rather than keyword coverage. One correct sampled conclusion no longer certifies a complete generated program.

VIL and clingo-object form the instruction and execution architecture of a persistent virtual intelligence machine (`vi_machine`):
private mutable objects and rules, snapshots, forks, revision guards and reference-checked training examples. The model writes
programs; the runtime controls state and execution. This does not virtualize neural parameters, certify the underlying facts or
establish a fine-tuning gain. See [the executable machine contract](VIRTUAL_MACHINE.md) and its regression tests.

The optional [kNN-LM backend](KNN_LM.md) also implements inference below MCP: a causal model's hidden states index a mutable
next-token datastore, and nearest-neighbor token probabilities are interpolated with its unchanged base distribution. A pinned
pretrained-model experiment changed the next token by replacing one source while preserving the full model-weight hash. This
establishes the mechanism on a memorized context; its held-out perplexity evaluator is available for broader quality measurements.

The [complete instance runtime](INSTANCE_RUNTIME.md) adds context, model/device identity, explicit capabilities and a resumable
client-side execution loop. A coherent local bundle restores this state with its kNN datastore while sharing the hash-matched frozen
model. Pending external actions are not cloned or silently replayed. In an isolated real-model trial the loop read a trusted synthetic
inventory, stored its fact and executed the correct port query in four model calls. This is functional integration evidence rather
than a general-intelligence or before/after model-training result.

The generated training kit additionally audits complete assistant targets with the actual tokenizer before constructing the real
SFT, KTO or DPO trainer. A no-training preflight verifies tokens, target masks and one finite loss with unchanged parameters and zero
optimizer steps. All five supported stages passed on a tiny Transformer fixture and on a tiny initialized Qwen3 architecture with
the real Qwen3 tokenizer. This establishes API/format compatibility for those fixtures, not target-GPU compatibility or a learned
capability gain. See [training preflight](TRAINING_PREFLIGHT.md); the user has deferred further fine-tuning runs through this preflight path; the runs of §6.5 are separate, earlier training
runs and are reported there.

## 9 Conclusion

vi-mcp implements adaptive context selection without changing the language model. An early randomized comparison favoured ranked
hints and did not replicate; a total benefit of showing hints is not detected, and its absence is not shown either (4.3). The primary
question of §1 — whether learned memory scores select data that train a better model than control selections — is stated and
pre-registered as a draft, but not answered.
The incubator turns "is this memory good enough?" into criteria with values, and the export turns a mature memory into training data that
another AI can learn from, including how to search the memory itself. VIL keeps the symbols readable for people and checkable for
parsers, and defines meaning as measured weights, exchanged between memories as measurements rather than commands; that the weights rank
retrieval better is not shown (5.4). clingo-object adds inference over the memory's own objects in one language for people, agents and the server. Against a search capped at
4 × 50 hits the logic program answered more relational questions (15 vs 2 of 16), but that control was not fair (5.6), and a fair
comparison with an agent that may page through results or query SQL has not been run; so the measurement shows the cost of the cap,
not that writing a logic program beats reading search results. Where the model only names the question and rules answer it (5.10), a gate on
fresh questions passed (4 wrong goals in 599, upper bound 1.52 %) after a first one had failed. Per delivered answer the bound is 4.52 %, and
the path is in shadow mode until a check of the model itself exists. A philosophy seed carries the same rule set
into an AI's own judgments: it says how well something is supported and where it comes from, counts origins rather than voices, and
names every holding back. The rule set behind it all — evidence or hypothesis, named unknowns, nothing silent, no self-rating — is what
made the errors in our own work visible, including, through the seed, one in the memory's own vocabulary.

---

## References

Sources consulted for this report on 13 November 2026 (web research during the development session); arXiv identifiers and URLs as
retrieved. Where only an abstract was read, the claim cited is the one stated there. Author names are given as commonly cited; they and
reference 1 (Guo et al.) were not re-checked in that session — the identifiers and URLs were.

1. Guo, Pleiss, Sun, Weinberger. On Calibration of Modern Neural Networks. ICML 2017. https://arxiv.org/abs/1706.04599
2. Swaminathan, Joachims. The Self-Normalized Estimator for Counterfactual Learning. NeurIPS 2015. (cited in vi_mcp/metrics.py)
3. DroidSpeak: KV cache sharing across LLMs. https://arxiv.org/abs/2411.02820
4. LatentMAS: latent collaboration in multi-agent systems. https://arxiv.org/abs/2511.20639
5. Morris et al. Text Embeddings Reveal (Almost) As Much As Text (vec2text). https://arxiv.org/abs/2310.06816
6. Jha et al. Harnessing the Universal Geometry of Embeddings (vec2vec). https://arxiv.org/abs/2505.12540
7. LoRATK: LoRA once, backdoor everywhere. https://arxiv.org/abs/2403.00108
8. Lewis et al. Deal or No Deal? End-to-End Learning for Negotiation Dialogues. https://arxiv.org/abs/1706.05125
9. Kottur et al. Natural Language Does Not Emerge 'Naturally' in Multi-Agent Dialog. https://arxiv.org/abs/1706.08502
10. FIPA ACL Message Structure Specification SC00061G. http://www.fipa.org/specs/fipa00061/SC00061G.html
11. FIPA Communicative Act Library Specification SC00037J. http://www.fipa.org/specs/fipa00037/SC00037J.html
12. Wooldridge. Verifiable Semantics for Agent Communication Languages. ICMAS 1998. https://eprints.soton.ac.uk/259563/
13. Singh. Agent Communication Languages: Rethinking the Principles. IEEE Computer 1998. https://www.csc2.ncsu.edu/faculty/mpsingh/papers/mas/computer-acl-98.pdf
14. Debenedetti et al. Defeating Prompt Injections by Design (CaMeL). https://arxiv.org/abs/2503.18813
15. OWASP Top 10 for LLM Applications, LLM01 Prompt Injection. https://genai.owasp.org/llmrisk/llm01-prompt-injection/
16. Li, Roth. Learning Question Classifiers. COLING 2002. https://aclanthology.org/C02-1150
17. de Haan. Coding of Evidentiality. WALS ch. 78. https://wals.info/chapter/78 — and Bickel, Nichols, Fusion; WALS ch. 20. https://wals.info/chapter/20
18. Dryer. Order of Subject, Object and Verb. WALS ch. 81. https://wals.info/chapter/81
19. Elastic. Text-to-ES|QL benchmark. https://www.elastic.co/search-labs/blog/text-to-esql-benchmark
20. CypherBench. https://arxiv.org/html/2412.18702v2
21. Elasticsearch reference: query_string query. https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-query-string-query.html
22. The Complete Lojban Language, ch. 13.11 Evidentials. https://lojban.org/publications/refgram_chunked/cllc/13/11/
23. Sumers et al. Cognitive Architectures for Language Agents (CoALA). https://arxiv.org/abs/2309.02427
24. Pezeshkpour, Hruschka. Large Language Models Sensitivity to the Order of Options. Findings NAACL 2024. https://aclanthology.org/2024.findings-naacl.130
25. Reiss. Testing the Reliability of ChatGPT for Text Annotation. https://arxiv.org/abs/2304.11085
26. Xiong et al. Can LLMs Express Their Uncertainty? ICLR 2024. https://arxiv.org/abs/2306.13063
27. docTTTTTquery (doc2query). https://github.com/castorini/docTTTTTquery
28. Krippendorff's alpha, decision thresholds. https://www.statisticshowto.com/krippendorffs-alpha/
29. Pangakis, Wolken. Knowledge Distillation in Automated Annotation. NLP+CSS 2024. https://aclanthology.org/2024.nlpcss-1.9/
30. Penedo et al. The FineWeb Datasets. https://arxiv.org/abs/2406.17557
31. Gebru et al. Datasheets for Datasets. https://arxiv.org/abs/1803.09010
32. Ethayarajh et al. KTO: Model Alignment as Prospect Theoretic Optimization. https://arxiv.org/abs/2402.01306
33. Rafailov et al. Direct Preference Optimization. https://arxiv.org/abs/2305.18290
34. Chen et al. FireAct: Toward Language Agent Fine-tuning. https://arxiv.org/abs/2310.05915
35. Zeng et al. AgentTuning. https://arxiv.org/abs/2310.12823
36. Data contamination in LLM evaluation. https://arxiv.org/abs/2310.18018
37. Hugging Face TRL, dataset formats. https://huggingface.co/docs/trl/main/en/dataset_formats
38. Dettmers et al. QLoRA. https://arxiv.org/abs/2305.14314
39. llama.cpp server: LoRA adapters. https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md
40. Unsloth requirements (VRAM table). https://unsloth.ai/docs/get-started/beginner-start-here/unsloth-requirements
41. Pangakis et al. Automated Annotation with Generative AI Requires Validation. https://arxiv.org/abs/2306.00176
42. Zou et al. PoisonedRAG. https://arxiv.org/abs/2402.07867
43. Chen et al. AgentPoison. https://arxiv.org/abs/2407.12784
44. Lifschitz. What Is Answer Set Programming? https://www.cs.utexas.edu/~vl/papers/wiasp.pdf
45. Stanford Encyclopedia of Philosophy. Deontic Logic. https://plato.stanford.edu/entries/logic-deontic/
46. Lee, Wang. Weight Learning in a Probabilistic Extension of Answer Set Programs (KR 2018). https://arxiv.org/abs/1808.04527
47. Hahn et al. plingo: A System for Probabilistic Reasoning in Clingo Based on LPMLN. https://arxiv.org/abs/2206.11515
48. Yang, Ishay, Lee. NeurASP: Embracing Neural Networks into Answer Set Programming (IJCAI 2020). https://www.ijcai.org/proceedings/2020/243
49. Law, Russo, Broda. The ILASP System for Inductive Learning of Answer Set Programs. https://arxiv.org/abs/2005.00904
50. Potassco. clingo (Python package `clingo`). https://pypi.org/project/clingo/
51. Upadhyay et al. UMBRELA: UMbrela is the (Open-Source Reproduction of the) Bing RELevance Assessor. https://arxiv.org/abs/2406.06519
52. Wang et al. Position Bias Estimation for Unbiased Learning to Rank in Personal Search (WSDM 2018). https://research.google/pubs/position-bias-estimation-for-unbiased-learning-to-rank-in-personal-search/
53. Szeider. ASP-Bench: natural-language problems for answer set programming, with an agentic study (2026). https://arxiv.org/abs/2602.01171
54. ALM–ASP: language agents for answer set programming modelling (KR 2026). https://proceedings.kr.org/2026/103/
55. DLV-DB user manual (#import / #export between relational tables and predicates). https://www.dlvsystem.it/dlvsite/dlvdb-user-manual/
56. Ishay, Yang, Lee. Leveraging Large Language Models to Generate Answer Set Programs (KR 2023). https://arxiv.org/abs/2307.07699

Added on 15 November 2026 (web research for sections 4.7, 5.7, 5.8 and 6.5; identifiers and URLs as retrieved, claims as stated
in the abstract or summary read):

56b. Allen-Zhu, Li. Physics of Language Models: Knowledge Storage and Extraction. https://arxiv.org/abs/2309.14316
56c. Yang et al. Synthetic continued pretraining (EntiGraph). https://arxiv.org/abs/2409.07431
56d. Gekhman et al. Does Fine-Tuning LLMs on New Knowledge Encourage Hallucinations? https://arxiv.org/abs/2405.05904
57. Olausson et al. LINC: logical inference via neurosymbolic computation. https://arxiv.org/abs/2310.15164
58. Pan et al. Logic-LM. https://arxiv.org/abs/2305.12295
59. AbstentionBench. https://arxiv.org/abs/2506.09038
60. Schrader, Lange, Kaminski, Razniewski, Friedrich. A Solver-in-the-Loop Framework for Improving LLMs on Answer Set Programming for Logic Puzzle Solving. AAAI 2026. Models: Llama-3.1 8B, Llama-3.3 70B, Qwen3 8B, Qwen3 32B. The SFT-vs-DPO comparison is on Llama-3.3 70B ("SFT works slightly better than DPO in this context", §Model Training; App. F, Table 4). https://arxiv.org/abs/2512.17093
61. TruthRL: a ternary reward (correct / abstain / hallucinate). https://arxiv.org/abs/2509.25760
62. GRPO on small models (Qwen2.5-0.5B). https://arxiv.org/abs/2503.18892 — and DeepSeek-R1, rule-based rewards. https://arxiv.org/abs/2501.12948
63. Sorg, Li, Banerjee. Online Reinforcement Learning for Autoformalization. NeurIPS 2025 workshop poster (Multimodal Algorithmic Reasoning Workshop): "type-check success alone produces syntactically valid but semantically vacuous outputs". https://neurips.cc/virtual/2025/130519 (not FormaRL, which is Huang et al., arXiv 2508.18914, COLM 2025; corrected 29.11.2026)
64. Jury theorem. https://en.wikipedia.org/wiki/Jury_theorem
65. Spiekermann. Jury theorems. https://researchonline.lse.ac.uk/id/eprint/101162/1/Spiekermann_Jury_theorems.pdf
66. Bikhchandani, Hirshleifer, Welch. A Theory of Fads, Fashion, Custom, and Cultural Change as Informational Cascades. JPE 100(5), 1992. https://snap.stanford.edu/class/cs224w-readings/bikhchandani92fads.pdf
67. Wojcik et al. Birdwatch: Crowd Wisdom and Bridging Algorithms can Inform Understanding and Reduce the Spread of Misinformation. https://arxiv.org/abs/2210.15723
68. Shumailov et al. AI models collapse when trained on recursively generated data. Nature 631, 2024. https://www.pure.ed.ac.uk/ws/portalfiles/portal/460496122/ShumailovEtalNature2024AIModelsCollapseWhen.pdf
69. Stanford Encyclopedia of Philosophy. The Pragmatic Theory of Truth. https://plato.stanford.edu/entries/truth-pragmatic/
70. Stanford Encyclopedia of Philosophy. Epistemological Problems of Testimony. https://plato.stanford.edu/archives/spr2012/entries/testimony-episprob/
71. C2PA Technical Specification 2.2. https://c2pa.org/specifications/specifications/2.2/specs/C2PA_Specification.html
72. Prelec, Seung, McCoy. A solution to the single-question crowd wisdom problem. Nature 541, 2017. https://news.mit.edu/2017/algorithm-better-wisdom-crowds-0125
73. Snowball stop word lists (German, English). https://snowballstem.org/algorithms/german/stop.txt · https://snowballstem.org/algorithms/english/stop.txt
75. Wang et al. Two-stage LLM Fine-tuning with Less Specialization and More Generalization (format specialization, ProMoT). https://arxiv.org/abs/2211.00635
76. Kim, Linzen. COGS: A Compositional Generalization Challenge Based on Semantic Interpretation. EMNLP 2020. https://aclanthology.org/2020.emnlp-main.731/
77. Berglund et al. The Reversal Curse. https://arxiv.org/abs/2309.12288 · Berglund et al. Taken out of context. https://arxiv.org/abs/2309.00667 · Betley et al. Tell me about yourself. https://arxiv.org/abs/2501.11120 · Treutlein et al. Connecting the dots. https://arxiv.org/abs/2406.14546
78. Joachims, Swaminathan, Schnabel. Unbiased Learning-to-Rank with Biased Feedback. WSDM 2017. https://arxiv.org/abs/1608.04468
79. Kaufman, Rosset, Perlich. Leakage in Data Mining: Formulation, Detection, and Avoidance. KDD 2011, pp. 556–563.
80. Liu et al. Lost in the Middle: How Language Models Use Long Contexts. TACL 2023. https://arxiv.org/abs/2307.03172
81. Turpin, Michael, Perez, Bowman. Language Models Don't Always Say What They Think. NeurIPS 2023. https://arxiv.org/abs/2305.04388
82. Gao, Yen, Yu, Chen. Enabling Large Language Models to Generate Text with Citations (ALCE). EMNLP 2023. https://arxiv.org/abs/2305.14627
83. Zheng et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS 2023. https://arxiv.org/abs/2306.05685
84. Shi et al. Large Language Models Can Be Easily Distracted by Irrelevant Context. ICML 2023. https://arxiv.org/abs/2302.00093
85. Cuconasu et al. The Power of Noise: Redefining Retrieval for RAG Systems. SIGIR 2024. https://arxiv.org/abs/2401.14887
86. Yoran, Wolfson, Ram, Berant. Making Retrieval-Augmented Language Models Robust to Irrelevant Context. ICLR 2024. https://arxiv.org/abs/2310.01558
87. Du. Memory for Autonomous LLM Agents: Mechanisms, Evaluation, and Emerging Frontiers. 2026. https://arxiv.org/abs/2603.07670
88. Kerestecioglu, Robsky, Vasters, Sharma, Kesselman. Human-Inspired Memory Architecture for LLM Agents. 2026. https://arxiv.org/abs/2605.08538
89. Rajasekharan, Zeng, Padalkar, Gupta. Reliable Natural Language Understanding with Large Language Models and Answer Set Programming (STAR). ICLP 2023. https://arxiv.org/abs/2302.03780
90. Ishay, Lee. LLMs as ASP Programmers: Self-Correction Enables Task-Agnostic Nonmonotonic Reasoning. 2026. https://arxiv.org/abs/2604.27960
91. Lin et al. Improving Efficiency of Answer Set Planning with Rough Solutions from Large Language Models for Robotic Task Planning (CLMASP). IJCAI 2025. https://doi.org/10.24963/ijcai.2025/509
92. Cabalar, Fandinno, Muñiz. A System for Explainable Answer Set Programming (xclingo). ICLP 2020 TC. https://arxiv.org/abs/2009.10242
93. Geng, Josifoski, Peyrard, West. Grammar-Constrained Decoding for Structured NLP Tasks without Finetuning. EMNLP 2023. https://arxiv.org/abs/2305.13971
94. Tam, Wu, Tsai, Lin, Lee, Chen. Let Me Speak Freely? A Study on the Impact of Format Restrictions on Performance of Large Language Models. https://arxiv.org/abs/2408.02442
95. Yang, Zhu, Wu, Ji. Diminution: On Reducing the Size of Grounding ASP Programs. https://arxiv.org/abs/2508.08633 (no longer cited: its Prop. 3 did not support the §5.10 sentence, corrected 29.11.2026; number kept)
96. Wu, Wang, Yu, Zhang, Chang, Yu. LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory. ICLR 2025. https://arxiv.org/abs/2410.10813
97. Maharana, Lee, Tulyakov, Bansal, Barbieri, Fang. Evaluating Very Long-Term Conversational Memory of LLM Agents (LoCoMo). ACL 2024. https://arxiv.org/abs/2402.17753
98. Chhikara, Khant, Aryan, Singh, Yadav. Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory. 2025. https://arxiv.org/abs/2504.19413
99. locomo-audit: score-corrupting errors in LoCoMo's gold answers and judge leniency. https://github.com/dial481/locomo-audit
100. SQLite FTS5 extension, the bm25() function. https://www.sqlite.org/fts5.html
101. He, Thinking Machines Lab. Defeating Nondeterminism in LLM Inference. 10.09.2025. https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/
102. Trivedi, Balasubramanian, Khot, Sabharwal. Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions (IRCoT). ACL 2023. https://arxiv.org/abs/2212.10509
103. Gutiérrez, Shu, Gu, Yasunaga, Su. HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models. NeurIPS 2024. https://arxiv.org/abs/2405.14831
104. Xie, Zhang, Chen, Lou, Su. Adaptive Chameleon or Stubborn Sloth: Revealing the Behavior of Large Language Models in Knowledge Conflicts. ICLR 2024. https://arxiv.org/abs/2305.13300
105. Longpre, Perisetla, Chen, Ramesh, DuBois, Singh. Entity-Based Knowledge Conflicts in Question Answering. EMNLP 2021. https://arxiv.org/abs/2109.05052
106. Pan, Cao, Lin, Han, Zheng, Wang, Cai, Sun. Not All Contexts Are Equal: Teaching LLMs Credibility-aware Generation. EMNLP 2024. https://arxiv.org/abs/2404.06809
107. llama.cpp server README (tools/server/README.md at commit 81ff0cab06cf97b445c647d278594c7f97b39740, committed 25.11.2026: the build the server reported on 29.11.2026; the build of the first runs was not recorded), option cache_prompt, line 606; and pull request #16016 (deterministic inference mode, maintainer comment 15.09.2025). https://github.com/ggml-org/llama.cpp/blob/81ff0cab06cf97b445c647d278594c7f97b39740/tools/server/README.md · https://github.com/ggml-org/llama.cpp/pull/16016
108. Carbonell, Goldstein. The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries. SIGIR 1998. https://www.cs.cmu.edu/~jgc/publication/The_Use_MMR_Diversity_Based_LTMIR_1998.pdf
109. Brouillette, Kagabo, Faghihi, Ghazzali. Finding the Right Balance: Relevance and Diversity in LLM Retrieval. 2026. https://arxiv.org/abs/2610.09412
110. LlamaIndex documentation. Metadata Replacement + Node Sentence Window (SentenceWindowNodeParser, MetadataReplacementPostProcessor). https://developers.llamaindex.ai/python/examples/node_postprocessor/metadatareplacementdemo/
111. Cameron, Gelbach, Miller. Bootstrap-Based Improvements for Inference with Clustered Errors. Review of Economics and Statistics 90(3), 2008 (NBER TWP 344): "Standard asymptotic tests can over-reject, however, with few (5-30) clusters." https://www.nber.org/papers/t0344
112. Lifschitz, Turner. Splitting a Logic Program. ICLP 1994 (11th International Conference on Logic Programming, MIT Press), 23–37. https://bibtex.github.io/ICLP-1994-LifschitzT.html
113. van Emden, Kowalski. The Semantics of Predicate Logic as a Programming Language. Journal of the ACM 23(4), 733–742, 1976. https://doi.org/10.1145/321978.321991
114. Xia, Malladi, Gururangan, et al. (5 authors). LESS: Selecting Influential Data for Targeted Instruction Tuning. arXiv:2402.04333 (2024). https://arxiv.org/abs/2402.04333
115. Xie, Pham, Dong, et al. (10 authors). DoReMi: Optimizing Data Mixtures Speeds Up Language Model Pretraining. arXiv:2305.10429 (2023). https://arxiv.org/abs/2305.10429
116. Li, Fang, Smyrnis, et al. (59 authors). DataComp-LM: In search of the next generation of training sets for language models. arXiv:2406.11794 (2024). https://arxiv.org/abs/2406.11794
117. Ghorbani, Zou. Data Shapley: Equitable Valuation of Data for Machine Learning. arXiv:1904.02868 (2019). https://arxiv.org/abs/1904.02868
118. Yan, Yang, Huang, et al. (13 authors). Memory-R1: Enhancing Large Language Model Agents to Manage and Utilize Memories via Reinforcement Learning. arXiv:2508.19828 (2025). https://arxiv.org/abs/2508.19828
119. Lopez-Paz, Ranzato. Gradient Episodic Memory for Continual Learning. NIPS 2017; arXiv:1706.08840. https://arxiv.org/abs/1706.08840
120. Gan, Chen, Huang, et al. (7 authors). Towards Robustness of Text-to-SQL Models against Synonym Substitution (Spider-Syn). ACL 2021; arXiv:2106.01065. https://arxiv.org/abs/2106.01065
121. Chang, Wang, Dong, et al. (16 authors). Dr.Spider: A Diagnostic Evaluation Benchmark towards Text-to-SQL Robustness. ICLR 2023; arXiv:2301.08881. https://arxiv.org/abs/2301.08881
122. Fierro, Garneau, et al. (5 authors). MuLan: A Study of Fact Mutability in Language Models. arXiv:2404.03036 (2024). https://arxiv.org/abs/2404.03036
123. Pollertlam, Kornsuwannawit. Beyond the Context Window: A Cost-Performance Analysis of Fact-Based Memory vs. Long-Context LLMs for Persistent Agents. arXiv:2603.04814 (2026). https://arxiv.org/abs/2603.04814
124. Pakhomov, Nijkamp, Xiong. Convomem Benchmark: Why Your First 150 Conversations Don't Need RAG. arXiv:2511.10523 (2025). https://arxiv.org/abs/2511.10523
125. Safarzadeh, Oroojlooyjadid, Roth. Evaluating NL2SQL via SQL2NL. arXiv:2509.04657 (2025). https://arxiv.org/abs/2509.04657
126. Luo, Guan, Yao, et al. (9 authors). Falcon: A Comprehensive Chinese Text-to-SQL Benchmark for Enterprise-Grade Evaluation. arXiv:2510.24762 (2025). https://arxiv.org/abs/2510.24762
127. Lee, Chay, Cho, et al. (4 authors). TrustSQL: Benchmarking Text-to-SQL Reliability with Penalty-Based Scoring. arXiv:2403.15879v6 (2024). https://arxiv.org/abs/2403.15879
128. Liu, Yu, Zhang, et al. (22 authors). AgentBench: Evaluating LLMs as Agents. arXiv:2308.03688 (2023). https://arxiv.org/abs/2308.03688
129. Liu, Wang, Miao, et al. (15 authors). Budget-Aware Tool Use Enables Effective Agent Scaling. arXiv:2511.17006 (2025). https://arxiv.org/abs/2511.17006
130. Li, Jiang, Tian, et al. (5 authors). DatalogBench: Evaluating Large Language Models on Text-to-Datalog Synthesis. arXiv:2609.37233 (2026). https://arxiv.org/abs/2609.37233
131. Kuehlkamp, Correa Saboia Moreira, Rund. Does Document Structure Help Dense Retrieval? A Placebo-Controlled Ablation of Four Mechanisms Across Two Corpora. arXiv:2610.10170v1 (2026). https://arxiv.org/abs/2610.10170
132. Ramsauer, Schäfl, Lehner, et al. (16 authors). Hopfield Networks is All You Need. arXiv:2008.02217v3 (2020, revised 2021). https://arxiv.org/abs/2008.02217
133. Yassa, Stark. Pattern separation in the hippocampus. Trends in Neurosciences 34(10):515–525 (2011). https://doi.org/10.1016/j.tins.2011.06.006
134. Piehl, Ye. MemFit: Efficient Long-Term Agentic Memory. Preprint under review. arXiv:2610.00872v1 (2026). https://arxiv.org/abs/2610.00872
135. Langlois. SCAR: Semantic Continuity-Aware Retrieval for Efficient Context Expansion in RAG. CIKM '26 short paper. arXiv:2606.16661v2 (2026). https://doi.org/10.1145/3799682.3839919
136. Fountas, Benfeghoul, Oomerjee, Christopoulou, Lampouras, Bou-Ammar, Wang. Human-inspired Episodic Memory for Infinite Context LLMs (EM-LLM). ICLR 2025. arXiv:2407.09450v3. https://arxiv.org/abs/2407.09450
74. eclingo (epistemic logic programs). https://arxiv.org/abs/2008.02018 · ASPARTIX (argumentation on clingo). https://arxiv.org/abs/1507.06689 · deolingo (deontic ASP). https://www.dc.fi.udc.es/~cabalar/deolingo.pdf

Further sources used in the design notes of the same session: Gilardi et al., ChatGPT outperforms crowd workers (https://arxiv.org/abs/2303.15056);
Ziems et al., LLMs for computational social science (https://arxiv.org/abs/2305.03514); Agora protocol (https://arxiv.org/html/2410.11905v1);
Spotlighting (https://arxiv.org/abs/2403.14720); Zep/Graphiti (https://arxiv.org/abs/2501.13956); MemoryBank (https://arxiv.org/abs/2305.10250);
A2A specification (https://a2a-protocol.org/latest/specification/); MCP specification, tools (https://modelcontextprotocol.io/specification/2025-06-18/server/tools).

## Appendix A — Measurements cited

| quantity | value | when, how |
|---|---|---|
| knowledge objects | 24,379 | production, `vi_stats`, 13.11.2026 |
| router | AUC 0.863–0.865 on 17,590 observations | production, model report, 13.11.2026; with outage labels (4.2) |
| search MRR (fixed set, 150 × 2) | hybrid 0.735 / 0.732; full text 0.364 / 0.432 | daily measurement 12./13.11.2026 |
| exploration − ranked | −6.4 ± 3.7 / −6.9 ± 3.4 points (12./13.11); not replicated: −0.0 to +0.6 (22.–28.11), +0.2 ± 0.5 (7 d to 29.11) | daily measurements, `vi_stats` |
| warnings | success after 51 %, without 98 % | `vi_stats`, 24 h to 13.11.2026 |
| empty searches | 111 of 424, all monitoring lookups of 57 unknown hosts | production search log, read only, 13.11.2026 |
| LLM label agreement | type 86.3 % (κ 0.80), memory 92.3 % (κ 0.88), n = 300 | stratified production sample, 13.11.2026 |
| answers outside the schema | 28 of 600 (4.7 %) | same run |
| student (C = 10, sure ≥ 0.8) | type 94.4 % right on 15.5 %; memory 95.0 % on 24.6 % | 252 agreed labels, 5-fold CV |
| index file round trip | 185 objects; export 180 in 0.25 s (218 KB); import 0.78 s; way back 0 copies (40 before the fix) | two local test servers, 13.11.2026 |
| LLM weight layer, offline | log loss −0.00006 ± 0.00011 / observation, 3,645 holdout | production, 13.11.2026 |
| clingo-object vs SQL | 13/13 equal at 20,000 objects (3/13 short at 2,000); 0.01–0.6 s, 2.3 s for 13,088 objects | production copy, 13.11.2026 |
| clingo-object agent | 15/16 exact, held out 4/4, P 1.00, R 0.99, 5.2 s; `vi_recall` alone 2/16, P 0.50, R 0.30, 20.1 s | production copy, 16 questions, one run, 13.11.2026 |
| agent on production | "DMZ hosts never described as production": 2 hosts, 1 round, 5.3 s | `vi_logic action=answer`, 0.63.0, 14.11.2026 |
| seeded training data | 16 rule sets equal to SQL on live data; 127 conclusions rated, all right; 14 rule weights | production, 14.11.2026 |
| search Hit@4 (hybrid) | 0.933 production copy; 0.930 at 500,310 objects | `measure.py`, 300 queries, 15.11.2026 |
| search anchor gate (Z6) | both@4 14.4 % → 84.6 %; Hit@4 36.3 % → 36.3 %; Hit@1 25.0 % → 25.0 % | pre-registered gate, test half, 25.11.2026 |
| search anchor watch (Z6) | no night below MRR 0.351 / Hit@4 0.403; MRR 0.369–0.374, Hit@4 0.420–0.427 | daily measurement 26.11.–03.12.2026 |
| reranker under load (F3) | order 50/50, top ten 25/50, max shift 0.091; F3b order 25/50 | vi-bench B10 follow-up, 01.–02.12.2026 |
| one reranker slot (F3-np1) | bit-identical under load on F3 and F3b; +4–7 % time on short, ~2.8× on long documents | production build and model on a test GPU, 04.12.2026 |
| content in the one vector | Hit@4 0.963 → 0.843 (target rank worse for 45 queries, better for 13) | 5,000-object universe, same queries, 15.11.2026 |
| stop words out of the query | full text, questions, held-out half: Hit@4 0.347 → 0.533 (16/2, p 0.0013); hybrid 0.933 → 0.947 (p 0.22) | production copy, split by target before any run, 15.11.2026 |
| round trip control | Codex rebuilt the seed from reference prose: 49/66 worlds (74 %), 1 round | `philosophy_explain.round_trip`, 15.11.2026 |
| run 5 (seed) | clean worlds 20/38 exact, paraphrase 18/37, pressure 15/26, formalize 13/20; base 0 (with leaked worlds: 22/40) | `phil_score.py` against the seed, worlds of its training removed, 15.11.2026 |
| run 7 (replay) | random rules 12/12; clean worlds 19/40, paraphrase 4/37, pressure 7/30; seed prose 2/10 | `phil_score.py`, `probe7.py`, 15.11.2026 |
| why no prose (run 7) | plain 2/8, with format instruction 2/8, predicates renamed 3/8 (garbled) | `probe_route.py`, 15.11.2026 |
| training speed | 240 steps: RTX 3070 43.6 s fp32 / 46.4 s bf16; Strix Halo 64 s fp32 | same kit, 15.11.2026 |
| run 6 (forgetting) | random rules translated 8/8 after the language stage, 0/8 after the seed stage | `probe_ab.py`, same items, two adapters, 15.11.2026 |
| hold-back: effect of showing the hints on the same action (4.3) | −3.9 ± 1.1 points raw by instance/tool → −0.1 ± 1.1 with the hold probability as a stratum; 30 days to 23.11: −0.0 ± 1.5, bounds [−8.8, +10.9] | production copies 22./23.11.2026, Mantel–Haenszel; the 23.11 values reproducible from content-free rows (`c7c378da`, artifact `1bbe930f…`) |
| label-source artefact | source-only predictor AUC 0.787 | production copy, 22.11.2026 |
| adoption label placebo | shown 4.59 % (584/12,725) vs held back 5.80 % (149/2,567), RR 0.79 (0.62–1.03) | production copy, 2,574 conversations, 22.11.2026 |
| declared labels (Z7c) | 39 declarations, 13 labelled actions — gate (100) not passed | production copy 23.11.2026, pre-registered script; reproducible from content-free rows (`c7c378da`, artifact `1bbe930f…`) |
| router AUC jump (prediction) | 0.562 → 0.995–0.999; pre-jump: client indicator alone 0.9485, within the client 0.473 | instructions line 23./24.11; copy of 23.11, replica 0.655 vs 0.649; with outage labels (4.2) |
| router AUC jump, tested | latest fit 0.959 (replica 0.958); frozen rules: unexplained; client indicator 0.966; within client 0.481; failures = provider outages (402: 2,549, 405: 1,503) | copy of 25.11.2026, frozen script, post-hoc error count; with outage labels (4.2) |
| seed vs memory (shadow) | 24,479 / 24,499 agree before P13, 24,493 after; 16 of 17 "refuted" objects refuted only by their author | production copy, read-only, 15.11.2026 |
| sleep products vs retrieval (K1) | 473 objects removed: recall Hit@4 42.7 → 42.7 %, two-host both@4 82.0 → 82.0 %, 0 discordant | production copy 26.11.2026, pre-registered knock-out, frozen clock and cache |
| sleep forgetting (step 5) | 0 of 20,675 archived objects from step 5; store 18 days old; 168 of 168 runs archived nothing | same copy, archive reasons, sleep reports |
| embedding dedup at cos ≥ 0.95 (D1) | 7,709 merged into 2,463; Hit@4 42.8 → 38.8 % (p 0.0018); two-host 82.0 → 0.0 %; 156 of 161 target pages have another host's page at cos ≥ 0.95 | same copy, pre-registered arm |
| question → goal atom → rules (Z13, K = 4) | 691 of 844 right = both@4 691 (0 / 0 discordant, CI [0.00, 0.00] points, degenerate: all differences 0); 0 wrong (CP upper 0.35 % with the question as the unit; 2.1 % with the 141 VMs as the unit, above the 2 % threshold); 153 abstentions, all named | production copy 27.11.2026, PREREG_Z13 frozen 59ae30d, frozen scorer (recounted byte-identical) |
| goal translation (Z13, "27B"-alias model) | right in the first round 844 / 844 with and without the grammar; 0 repairs; without the grammar 0 / 844 exact (final period missing) | same run |
| more candidates (Z13, K = all) | 711 right (+20, +2.37 points). The 20 gains lie on 13 of 141 VMs, and no VM goes the other way: a VM-level exact sign test of 13:0, two-sided p = 2.4·10⁻⁴. The question-level 20 / 0 (p 1.9·10⁻⁶) treats dependent questions as independent. Descriptive, as preregistered. Predicted +1 to +2 — missed | same run |
| ranking-hard questions (Z13-2, "27B" alias / 4B) | S 490 / 490 right, 0 wrong (CP upper 0.61 %, questions as unit; ≈ 1.4 % with 216 clusters); R_f 362; S − R_f +26.1 points, CI [20.2, 32.3], H1–H3 hold; 4B gain +34.7 vs +25.8 on 484 items | PREREG_Z13_2 frozen 28.11.2026 (94b9d3c2), frozen scorer 28.11.2026, test_score.json f4c24ad2 |
| paraphrased questions (Z13-2P, 35B / 4B) | goal right on P1 420 / 490 (85.7 %; template 490 / 490), T1 (≥ 90 %) not met; 4B 485 / 490 (template 482); S − R_f on P1 +10.8 points, CI [2.8, 18.9] (template +26.9), T2 met; all 70 losses abstentions on one type | 980 paraphrases, PREREG_Z13_2P frozen 2dbc0b29, one scoring run 29.11.2026 (RESULT_Z13_2P f585c235) |
| agent control (Z13-3, 35B) | S_T − A_sql +28.37 points, CI [23.49, 33.26], n 490, 139 : 0; S_T − A_page +26.82, CI [20.80, 33.20], n 481, 129 : 0; C1 and C2 hold; 3 of 10 per-type predictions met; A_page 9 of 490 invalid (1.84 %) | 490 template items, PREREG_Z13_3 frozen 780e1303, scorer 466c54d5, one scoring run 30.11.2026 (RESULT_Z13_3 c8fab8de, score_z13_3.json fd24afd1), recounted |
| first offline gate (Z13-4, arm L, 35B) | FAIL: 87 wrong goals of 600 (14.5 %, one-sided 95 % CP upper 17.1 %; bar 1 %); coverage 231 / 402 (57.5 %) | 600 model-written questions, PREREG_Z13_4 frozen 644b8f36, run 04.12.2026, RESULT_Z13_4 (5.10) |
| second offline gate (Z13-6, arm LVc, 35B) | PASS: 4 wrong goals of 599 (0.67 %, one-sided 95 % CP upper 1.52 %; bar 2 %, set by the user before the freeze); coverage 218 / 403 (54.1 %); near misses 0 / 179 wrong; control arm L not completed | 599 new model-written questions, PREREG_Z13_6 frozen 65db9b64, run 04./05.12.2026, RESULT_Z13_6 933c152c, correction 1351c996 (5.10) |
| stage C per delivered answer (replay) | 200 rule answers for 599 questions, 4 wrong (2.0 %, one-sided 95 % CP upper 4.52 %); finals identical to the gate 599 / 599 | replay of the gate's recorded replies through 0.81.0, CHANGELOG 0.81.0 (34cd4168), after the gate, same questions (5.10) |
| stage C in production | 0.81.0 published 07.12.2026 11:44:43 UTC; reading 12:04–12:06 UTC: 2 model calls, both HTTP errors, no rule answer; off from 12:18 UTC by the user's decision; shadow at 08.12.2026 09:41:12 UTC | server statistics; the coordinating and the release session's readings (5.10) |
| clingo cost (Z13) | grounding ≤ 0.0011 s, solving ≤ 0.0002 s, ≤ 267 facts, ≤ 366 ground rules per question | same run, clingo 5.8.3 statistics |
| LongMemEval-S (vi-bench B1) | memory 0.71.2 / 0.72.0 top 10: 0.852 / 0.852 (n 500); full context 0.867 (n 60); judge κ 0.926 (211 items) | cleaned S, one open-weight reader, Claude judges with the official prompts, 26./27.11.2026, pre-registered |
| LoCoMo F1 categories 1–4 (B1) | memory 0.492 / 0.490; full context 0.583; memory − full −0.0912 [−0.1093, −0.0735], Holm p < 8·10⁻⁴ | 1,540 questions, official F1 code, paired bootstrap B 10,000, 26./27.11.2026 |
| LoCoMo gap by retrieval (B1, post hoc) | all evidence retrieved: 0.630 vs 0.633 (991); none: 0.156 vs 0.510 (343) — ~86 % of the gap | same answers, split by evidence recall@10, 27.11.2026 |
| update vs conflict (B5) | instruction: C both 30 % → 93 % (Holm p 1.1·10⁻⁸); U right 0.935 → 0.522 (19 updates called conflicts); N abstain 89 → 91 % | 46 items × 4 conditions, pre-registered, Claude judges κ 1.00 (72 items), 27.11.2026 |
| memory marks (B7) | perfect marks: U right 0.978 (prose instruction 0.522, 21 : 0, Holm p 2.9·10⁻⁶); C both 1.00 (none 0.326, 31 : 0, Holm p 3.7·10⁻⁹); S false conflict 0; wrong date-rule mark on static facts followed 20 / 20 | 204 instances × 3 arms answered interleaved, pre-registered, 732 isolated Claude verdicts, κ 0.975, 28.11.2026 |
| weak fallback mark (B7A4) | static attributes BOTH 20 / 20 (supersede mark 0 / 20; 20 : 0, p 1.9·10⁻⁶); genuine updates right 31 / 46 (supersede mark 45 / 46, 0 : 14, Holm p 3.7·10⁻⁴; no mark 41 / 46, Holm p 0.031) | 204 instances × 3 arms, cache off checked in 612 / 612, pre-registered (e17d7a4), 732 isolated Claude verdicts, κ 0.974, 29.11.2026 |
| reader noise at temperature 0 | 181 of 1,950 LoCoMo answers differ for byte-identical prompts | two runs, 26./27.11.2026 |
| reader noise floor (B6) | same prompt twice: LoCoMo answer differs 10.0 % [6.6, 14.9] (n 200), LongMemEval verdict 2 % [0.6, 7.0] (n 100); own concurrency p 1.0, cache off p 0.50; noise floor ±0.0034 F1 contains the version difference −0.0014 | 6 runs × 300 prompts, pre-registered, Claude judges with the official prompts, 28.11.2026 |
| prompt-cache reuse (B6b) | reused vs cold 7.5 %, cold vs cold 12.5 % differ (3 : 13, Holm p 0.043, opposite to the prediction); right after its source 2 / 88 vs 12 / 88; F1 unchanged; load test not achieved (no idle moment) | 200 LoCoMo prompts × 3 requests, manipulation check 200 / 200, pre-registered, 28.11.2026 |
| store order (B8 amendment 1) | fresh top 10 = stored for 5/5 last-built, 0/3 first-built conversation; repeat identical | scratch copies, 28.11.2026 |
| neighbour turns (B8) | evidence recall top 10 0.706 → top 10 ± 1 turn 0.774; F1 cat 1–4 0.488 → 0.523, +0.035 [+0.022, +0.048], p < 2·10⁻⁴; single-hop +0.057 (Holm p < 8·10⁻⁴); multi-hop +0.016 n.s. | 1,986 questions × 2 arms answered interleaved, same reader, complete store, pre-registered, 28.11.2026 |
| session breadth (B9) | LoCoMo (data-informed): 50-pool top 10 ± 1 multi-hop recall 0.496 → 0.558, session cap adds nothing; LongMemEval-S (confirmatory): cap −0.042 [−0.063, −0.020] round recall, 50-pool −0.004 n.s., neighbours 0.889 → 0.919 | 1,986 + 422 questions, 844 new searches, pre-registered, 28.11.2026 |
| complete-store repetition (B10) | LoCoMo F1 cat 1–4 memory 0.489 vs full context 0.583, −0.0941 [−0.1127, −0.0757] (clustered [−0.1104, −0.0756], sign flip p 0.002); LongMemEval-S 60 shared 53 vs 54, p 1.0; memory on 500 0.842 [0.807, 0.871]; full-context LoCoMo cache reuse 1,968 / 1,986 | 4,532 answers, one build, model sha256 and store digests unchanged, pre-registered (98e6dcd), 672 isolated Claude verdicts, κ 1.00, 29./30.11.2026 |
| router AUC 0.890, post hoc | production holdout AUC 0.890 [0.839, 0.936] reproduced; instance indicator alone 0.873, within instance 0.587; without class `server` 0.815 [0.744, 0.886] (indicator 0.795); coding agent only 0.559 [0.481, 0.672]; prediction part 1 (≤ 0.65) failed | production copy of 01.12.2026, run by the maintainer, outside the plan; with outage labels (4.2, 4.8) |
| router AUC, current | 0.649, ECE 0.1143 | `vi_stats` section F, 04.12.2026 08:39 UTC, after release 0.74.0 (quota and method out of the training labels) |
| hold-back, dated read | +0.9 points, simultaneous bounds [−3.7, +6.6] (14,172 vs 3,317, 27 strata); without quota/method +1.4 [−6.2, +12.2]; missing outcomes held back − shown +1.4 [+0.5, +2.2] (32 strata) | `vi_stats` section C, 04.12.2026 08:39 UTC, 30 days |
| hold-back composition and power | 79 % automated client (held-back success 15.5 %), coding agent held-back success 97.1 %; SE 0.65 analytic = bootstrap; MDE80 1.8 (plain) / 4.9 (production rule) points; ceiling ≈ 0.4 (coding agent) / 1.2 (pooled) points, hypothesis | content-free rows of the 01.12 copy (`cabe810b…`), `scripts/z7_holdback_power.py` (`10d51a13…`), output `04cffcea…`, recounted byte-identical by the coordinator 04.12.2026 08:44 UTC |
| exploration − ranked, daily | 30.11–03.12: +0.3 ± 0.4, +1.4 ± 1.8, +0.6 ± 2.5, +2.1 ± 0.5 (7-day windows); not read as a result (4.3) | `vi_stats` section P, 04.12.2026 08:39 UTC; replica `scripts/z7_exploration_se_check.py`: Wald SE = bootstrap SE |
| declared use and judge | 266 actions (none 192, all 12, mixed 62); judge agreement 470/621 (76 %), last 24 h: 0 of 53 judged used | `vi_stats` section C, 04.12.2026 08:39 UTC |
| search anchor in production (Z6) | shipped gate: both@4 14.41 → 84.62 % (826 dev, 581 won, 1 lost); recall half Hit@4 36.25 → 36.25 %, Hit@1 25.0 → 25.0 % (160); on since 26.11.2026 09:11:14 UTC (auto → on) | PREREG_Z6_GATE, copy of 22.11.2026; `vi_mcp/anchor.py`; deploy record |
| identity keys (separation guard) | hybrid confusion A 5.90 % → B 6.39 %, +0.49 [−0.74, +1.84] (G1 not met); both@4 −0.36 [−0.83, 0.00]; Hit@4 −0.33 [−1.01, 0.00] (G3 not met, one question); placebo C +5.28 [+3.19, +7.48]; median Δ A 0.0094, B 0.0224, C 0.0258, F 0.0094 | working copy of 01.12.2026, v0.74.1, prereg 475a2c7e + amendment b6e20566, RESULT 95ca3b27 (4.11) |
| guard for the re-embedding fix | 2,668 re-embedded (167 requests, median 0.307 s); only `vector` changed of 52 tables (6,303,539 rows); L1 5.90 → 6.02 %, +0.12 [−0.25, +0.49] (n 814); L2 81.87 % and L3 42.47 % unchanged (n 844, 299); pass | fresh working copy, 01.12.2026 19:20:47–19:32:42 UTC, code 434ee189, note ae93e949 (4.11) |
| releases 0.75.0 / 0.76.0 in production | 0.75.0 deployed 01.12.2026 16:15:28 UTC, `inventory_rules` shadow; 0.76.0 (tag → 32765500) installed 02.12.2026 10:36:58 UTC (health ok 10:37:02); first pass 10:38:22 UTC: 25,000 checked, 22,376 hashed only, 2,624 re-embedded | deploy script output and server journal (5.10, 4.11) |
| reranker under load (B10 F3) | same request: order differs alone 0 / 50, under 2 load loops 50 / 50; top-10 set 25 / 50; baseline 1 / 5 differed; median latency 0.139 → 0.385 s | shared production inference server, 01.12.2026 23:01 UTC, 205 requests, 0 errors, recounted (8) |
| reranker repeat (B10 F3b) | second item: order differs alone 0 / 50, under 2 load loops 25 / 50 (ranks 23–25 only, top-10 set 0 / 50); baseline 0 / 5; spaced alone 0 / 25, exact 95 % CI [0, 0.137]; both runs: 1 / 135 alone requests differed | shared production inference server, 02.12.2026 14:02:34–14:27:16 UTC, phase C stopped at request 24 by the frozen latency rule, recounted, vi-bench e14bfa5 (8) |
| rollout checker (Z14) | H1 0 / 2,346 mismatches; H2 18 pairs in 6 rollouts; H3 false alarms 118 / 139 (84.9 %); H4 misses 69 vs 3 caught (95.8 %); what-if S4: misses 69 → 14 (not pre-registered, not recounted) | 51 plan jobs of two control nodes before 24.11.2026, prereg eaf33cf, run 054d143 (5.11) |
| inventory reconciliation (Z15) | precision round 1 73 / 101 (72 %), round 2 82 / 91 (90 %), round 3 82 / 88 (93 %); after blind check 67 / 100, 80 / 90, 79 / 86; recall not measured | three pre-registered rounds to 02.12.2026; CIs and blind-check figures from the owning session (5.12) |

## Appendix B — Glossary (stored names are German)

| stored | meaning |
|---|---|
| erkenntnis, regel, erfahrung, gespraech | insight, rule, experience, conversation |
| geteilt, intern, privat | shared, internal, private |
| thema, fehler, art_wissen | topic, error, kind of knowledge |
| schlaf, schueler, einig/uneinig | sleep, student, agreed/disagreed |
| inkubator: erfuellt, offen, nicht_gemessen, reif, im_inkubator | met, open, not measured, mature, in the incubator |
| widerlegt, zurueckgezogen, strittig | refuted (by two foreign model families), withdrawn (by the author), disputed (by one foreign family) |
| grund | reason (the seed's reason predicate) |

## Appendix C — Test families, sidedness and exclusions of the vi-bench comparisons (§4.10)

As each pre-registration fixed them; the pre-registrations, amendments and scorers are in the vi-bench repository and the local
examiner artifact.

| experiment | tests | sidedness | family / correction | exclusions (counted in the score file) |
|---|---|---|---|---|
| B1 | C1 LongMemEval version (exact McNemar), C2 LongMemEval top 10 vs full (exact McNemar, 60 q), C3 LoCoMo version, C4 LoCoMo memory vs full (paired bootstrap, B 10,000, seed 20261128) | two-sided α 0.05 | Holm over C1–C4 | items without gold evidence: recall excluded, F1 kept; category 5 outside the primary F1 |
| B5 | D1 C BOTH, D2 N ABSTAIN, D3 S BOTH (instruction vs none, exact McNemar, 46 items) | two-sided p; D1/D2 with a predicted direction | Holm over D1–D3 | unusable verdicts: 0 |
| B6 | T1 own concurrency, T2 cache off (exact McNemar on items) | two-sided α 0.05 | Holm over T1–T2 | — |
| B6b | H-cache (exact McNemar), H-load (Fisher one-sided; not achieved, 0 idle pairs) | H-cache two-sided | Holm m = 2, H-load counted as p = 1 | manipulation check: 200 of 200 pass |
| B7 | E1–E4 (exact McNemar, 46 items); C2 descriptive | two-sided α 0.05 | Holm over E1–E4 (step-down: smallest × 4, next × 3, …) | unusable verdicts: 0 |
| B8 | S1–S3 (stage 1 recall, paired bootstrap seed 20261201); T1 primary, T2–T5 (stage 2 F1, seed 20261202) | two-sided | Holm over S1–S3; T1 alone; Holm over T2–T5 | items without gold: excluded from recall |
| B9 | H1 primary (CI lower bound > 0), H2 two-sided, NI one-sided (margin −0.01) | as stated | Holm over H2 and NI | 0 searches without reranker; unmapped ids counted |
| B7A4 | G1 primary (exact McNemar), G2–G4 | two-sided | G1 alone; Holm over G2–G4 | unusable verdicts: 0 |
| B10 | P1 primary LoCoMo F1 memory vs full (paired bootstrap, seed 20261215; clustered sensitivity seed 20261216), P2 LongMemEval 60 shared (exact McNemar) | two-sided α 0.05 | Holm m = 2 | 0 failed requests; 6 loop-guard answers scored with the text produced, as in B1; unusable verdicts: 0 |
| B11 | G1 primary retrieval gate (all-gold@10 E − N ≥ +0.05 and 95 % CI lower bound > 0, seed 20261220), G2 token guard, G3 non-inferiority on the copy (margin −0.01); reader stage: gate R (F1 E − N, 95 % CI lower bound > 0, seed 20261225) | two-sided intervals, gates on the lower bound | gates each alone, all must hold; ±2 arm post hoc, descriptive | 0 failed, 0 empty, 0 loop guard; unusable verdicts: 0 |
| B12 (frozen 03.12.2026; reader changed by amendments 2–3 before any request; run 04.12.2026) | P1 ±2 − ±1 > 0, P2 gated − ±1 > 0, P3 gated − ±2 > −0.010 (LoCoMo F1, paired bootstrap seeds 20261230–32); token gate ≤ 2.0× ±1's prompt tokens | two-sided percentile 95 % CI (B 10,000); each holds if its lower bound is > 0 (P3: > −0.010) | fixed sequence P1 → P2 → P3 at α 0.05; LongMemEval and the repeat arm descriptive | scoring only when every request of a phase exists; 4,805 of 4,805 requests, 0 failed, 0 empty, 0 loop guard; unusable verdicts: 0 |
| B13 (frozen 04.12.2026; amendment 1 before any request: no server restarts, by the user) | C4 B12 body vs cache off + fixed seed, C5 own concurrency (4 vs 1 in flight); per cell the share of 272 answers changed between two repeats | exact Clopper–Pearson 95 %; exact McNemar | Holm over C4 and C5 | per-row checks (model, speculative drafts on every row); cell 3 invalid (165 corrupted answers during a server fault), cell 5 not run, so C4 and C5 not evaluable; the valid cell is reported descriptively |

The clustered analysis (post hoc, descriptive) resamples the 10 LoCoMo conversations (B 10,000, seed 20261211) and runs an exact
2^10 sign-flip test for B1 C3/C4, B8 T1–T5 and B9 part A (§4.10). LongMemEval items have their own haystacks but are not independent
by construction: 36 % of session slots (8,614 of 23,867) hold a session that recurs in 2–6 questions, and through shared sessions all
500 questions form one connected component, so they cannot be clustered by haystack. Evidence sessions are shared only by 5 pairs of
neighbouring questions; none of the 10 is discordant in C1 and one is in C2's 60, so those tests are unchanged (post hoc check,
29.11.2026). Whether shared distractors make outcomes dependent is untested. Units: a LongMemEval question, a LoCoMo QA item, a B5/B7
instance (46 items × conditions, plus 20 C2 items).
