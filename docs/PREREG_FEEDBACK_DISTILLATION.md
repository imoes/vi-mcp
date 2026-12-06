# Pre-registration: feedback as distillation — the acting model grades, the router learns by KL — DRAFT, not frozen

Written 2026-12-06 (date -u) on branch `feedback-train`, after PREREG_FEEDBACK_TRAINING was frozen (9a248c1a). This is the separate,
later pre-registration that the frozen plan's §4 requires for the arms (c) and (d).

- The idea is the user's (2026-12-06, relayed by the coordinator): the acting large model has read and used the hints, so it is the
  teacher.
- The project rule is also the user's (2026-12-06, VI insight:b42bbc75): everything that can be written as a program in Python or
  clingo exists as code. **The model only grades.** Validation, storage, labels, the loss, the router fit and every check are code.

Nothing here is built before this file is frozen.
- The vi_feedback interface change is a release, so it needs the user.
- The effect is judged only by the randomised counter-test of §5. The data it needs exists only after that release.

## 0. What the literature says, and what transfers

Read in full on 2026-12-06. Parts that were available only as a model summary of the paper are marked "(summary)", and no decision
below rests on them alone.

- **Izacard & Grave 2012.04584 — the reader teaches the retriever.**
  - The teacher signal: the reader's cross-attention, averaged over tokens, layers and heads, then a softmax over the passages of one
    question (§3.2).
  - The retriever learns by **KL(teacher ‖ student)** over the same candidate set (§3.4).
  - KL beat MSE and max-margin on every metric: NQ R@20 76.4 against 60.3 for max-margin, against 61.2 for MSE (Table 5, summary). The
    iterated procedure improved retrieval in every round from BM25 (Table 1, verbatim).
  - Stated assumption: the attention is "a good proxy for the usefulness of a passage" (§3).
  - **Transfers:** a per-action distribution over the shown hints as the target, and KL over the shown set as the loss.
  - **Differs:** our teacher states its grades explicitly instead of exposing attention; we never retrain the teacher.
- **Sun et al. 2304.09542 (RankGPT) — an LLM's rankings distilled into a small ranker.**
  - 10,000 MS MARCO queries × 20 BM25 passages, permutations from gpt-3.5-turbo (§4.1), RankNet loss (footnote 4).
  - A 435M student beat the 3B supervised monoT5 on BEIR, 53.03 against 51.36 (Table 7, verbatim). Already ~1K queries sufficed
    (§7.2, Fig. 4).
  - Named problems:
    - LLM permutations are "very unstable" (§7.1);
    - the result is "highly sensitive to the initial passage order" (§6.5);
    - no significance tests.
  - **Transfers:** a listwise or pairwise student loss works with modest data.
  - **Danger for us:** the hints are shown in an order, so the teacher's grade may follow the position. This must be measured, and we
    can measure it: Z7g shuffles the order on a random 30 % of actions.
- **Jeong et al. 2403.14403 (Adaptive-RAG) — labels made automatically are noisy.**
  - Silver labels from which strategy answered correctly, plus dataset-origin labels.
  - The classifier reached 54.52 % accuracy overall, 30.52 % on the no-retrieval class (Table 4, verbatim).
  - Errors: A taken for B about 47 %, C taken for B about 31 % (§5, prose).
  - Labels are "one specific instantiation" and may be wrong (Limitations).
  - **Transfers:** a teacher's labels must be checked against an independent signal before they steer anything. Here that signal is
    the randomised lift of the frozen plan's §1.2.

## 1. What the teacher returns (the interface; a release)

vi_feedback gains optional fields, beside today's `used`/`wrong`, for one `before_id`:

- **`grades`**: `{hint_id: 0|1|2|3}` for hints of that action. 0 = not useful, 1 = related, 2 = useful, 3 = decisive. The
  four-point scale follows UMBRELA, already used by `relevance.py`.
- **`missing`**: up to 5 entries, each either an object id or a filter in vi_recall syntax (kind:value terms) for knowledge the
  agent needed and did not see.
- **`reasons`**: clingo facts from a closed vocabulary, checked by `notation.parse_rules`:
  - `useful(H, R)` with R ∈ {host_match, program_match, error_match, procedure, fact, decision};
  - `not_useful(H, R)` with R ∈ {wrong_host, wrong_program, outdated, generic, duplicate, misleading};
  - `missing(Q)` with Q the index of a `missing` entry.

**Code checks at feedback time (fixed rules; the model is never asked):**
- A grade or reason for an id that is not in that action's `before.shown` is rejected and counted ("not shown"). A teacher may only
  grade what it saw.
- A malformed or unknown reason is rejected and counted by class.
- A `missing` filter is resolved by `vi_recall(reinforce=false)` at feedback time. The resolved ids and their ranks are stored with
  the filter.
- Each missing id is classified as:
  - `candidate_unshown`: it was in `before.offer` but not shown — a ranking error;
  - `not_candidate`: it exists but was not a candidate — a trigger gap;
  - `unknown_id`.
- An action graded twice keeps the first grading; later ones are counted, never merged.

## 2. Storage (the frozen plan's step 2 log)

One `feedback_event` row of event `distilled` per graded action. It carries:
- `before_id`, instance, conversation, tool, triggers, and the shown list with each hint's position, p_offer, q and π;
- the grades, the resolved `missing` with its class, the accepted reasons, and the reject counts;
- `content_sha256` of each graded hint;
- the teacher: client name and version from the MCP session;
- whether the action's order was shuffled (Z7g arm) and its permutation.

Append-only, as in the frozen plan §2.1.

## 3. The labels (code)

- **The teacher distribution** for an action with ≥ 2 graded shown hints: t_h = softmax(g_h / T) over the shown hints, with
  T = 1 fixed.
  - An action whose grades are all equal gives a uniform target. It is kept and counted: "no preference" is information.
- **Missing context** adds a second target, kept apart from the KL:
  - per `candidate_unshown` id m, pairs m ≻ h for every shown h graded 0;
  - `not_candidate` and `unknown_id` are counted and reported as trigger gaps. They are not trained here: the ranker cannot rank
    what was never a candidate.

## 4. The student and the arms (code)

The student is the existing hint router: the logistic feature model of `learning.py`, the same features. Only the training target
changes. It is fit offline on T1 and never deployed by this pre-registration.

- **(a) counters:** today's label, the advantage-over-base-rate Beta counters, a pointwise logistic fit.
- **(b) IPS:** the frozen plan's §1.2 labels, as pointwise targets with their sign. Only hints with a randomized row.
- **(c) distillation:** per graded action, minimise **KL(t ‖ softmax(s))** over its shown hints, with s the student scores, plus
  the RankNet term of §3 for `candidate_unshown` pairs at weight λ = 1.
- **(d) distillation + IPS:** as (c), but a hint whose §1.2 randomized label is undesirable (90 % interval below 0) has its
  teacher mass removed before the softmax. The randomized evidence overrides the teacher; it is never the other way round.

## 5. The counter-test (fixed now, run only on data collected after the release)

- **Data:**
  - one production copy, read only, approved by the user, taken when ≥ 1,000 distilled actions exist after the release. This is a
    hypothesis-level floor from RankGPT §7.2, ~1K queries.
  - At most 60 days after the release. Without 1,000 actions by then, the test is "not evaluable", with the count.
  - T1 = the first two thirds of the window by time, T2 = the last third.
- **Target (independent of all four arms):** the T2 off-policy value of each arm's ranking, as SNIPS of success over the T2
  actions with randomised exposure.
  - The policy is "show the arm's top 4 among the action's candidates". The logged joint π are those of the frozen plan §1.1.
  - Only actions where the arm's top 4 is a ranking the logging policy could have shown with probability > 0 count. They are
    counted.
- **Metric:** V(arm) − V(a), with a 95 % interval by a cluster bootstrap over T2 conversations, B = 2000, seed 20261206.
- **Bar:**
  - (c) or (d) is adopted as a training target only if the lower 95 % bound of V − V(a) is > 0 AND it is not below (b): the lower
    bound of V(c or d) − V(b) > −1 point.
  - Otherwise distilled feedback stays stored, but it is withheld from training, as observational.
- **Checks before the effect is read:**
  - **Teacher validity:** on the hints with a randomized label (frozen plan §1.2) in T1, the mean grade of desirable hints minus
    that of undesirable hints. 95 % interval. This is reported; a validity below 0 stops (c) from adoption but not (d).
  - **Position bias:** in Z7g-shuffled actions, the mean grade by shown position. A slope whose 95 % interval excludes 0 is a named
    bias. Then (c) and (d) are re-fit with position-centred grades (g minus the mean grade at that position), and both fits are
    reported.
  - **Answer rate:** graded actions / actions where the grading was asked, per client.

## 6. Named limits

- A grade is a self-report of the acting model, not an outcome. Adaptive-RAG's automatic labels were 54.5 % accurate. That is why
  only the randomized value V decides, and why (d) lets randomized evidence override grades.
- The teacher can only grade what it saw. A missing hint it did not know about stays invisible: no `missing` entry, no signal.
- Success is the tool outcome `ok:yes`, not task success. This is the frozen plan's limit too.
- The interface costs tokens at every feedback. The hook asks for grades only on actions with ≥ 2 shown hints, as today's feedback
  request does.

## 7. Order and estimate (Schätzung)

1. Freeze this file (the coordinator's check).
2. Build, about 2–3 days:
   - vi_feedback fields and the code checks;
   - the `distilled` event in the step 2 log;
   - the label code and arms (c)/(d) as offline fits;
   - fixtures: a teacher grading an unshown id is rejected; a position-biased synthetic teacher is detected; KL fit on a synthetic
     teacher recovers its order.
3. Release with the user's OK, plus the hook's grading request.
4. Wait for ≥ 1,000 distilled actions. How long that takes is not estimable before the answer rate is known.
5. The counter-test on the approved copy: about 0.5–1 day.
