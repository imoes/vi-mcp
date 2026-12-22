# Disputation P1, part §5.5–5.10 (logic layer, Z5, Z13): answers to the examiner's report

Examiner's report: Codex (GPT-5.5 with web search) on `docs/PAPER.md` of the vibench-paper worktree at commit 45262334 (sha256 of the
file 2309d961…9631, identical to the examined copy). Report date 29.11.2026. Answers written 29.11.2026 by the Z13 session.

Every point is answered with one of:
- **ACCEPT**: the point holds. A replacement text is proposed. The paper file is owned by session 60, so the text is changed there,
  in coordination with 60, not by this document.
- **DEFEND**: the point does not hold as stated. The evidence is given.
- **CANNOT VERIFY**: the evidence is not in reach.

In the evidence, "file:line" refers to the repository named with it, at the commit named.

---

## 1 Must-fix 8a: formal execution and diagnostic semantics (§5.5, §5.7, §2)

**ACCEPT.** The paper names six statuses (§5.5), the K3 reference (§2) and four information values (§5.7), but does not say how they
relate. It also does not say which guarantees hold for the original program and which for the transformed one. The code defines all
of this precisely. The paper should say it.

**What the code does** (vibench-paper worktree at 45262334):
- **Constraints.** `never(c)` is not passed to clingo as `:- c.` It is compiled to `vi__violated(i) :- c.` (`clingo_object/notation.py:376`).
  - Call the original program P and the compiled one P′. The marker is a fresh atom that occurs in no rule body.
  - So by the splitting-set theorem (Lifschitz & Turner 1994), the answer sets of P are exactly the answer sets of P′ in which no
    `vi__violated` atom holds, restricted to P's atoms.
  - Every status is computed on P′, the program without the constraints. A violated constraint is reported, not silently UNSAT.
- **Statuses.** `_values` (`clingo_object/notation.py:700-726`) computes them over the set M of answer sets found:
  - *true*: the atom is in every model of M and its strong negation is in none.
  - *false*: the strong negation is in every model and the atom is in none.
  - *both*: atom and strong negation are in every model. This is only reachable through the signed view, a re-solve in which `-p` is
    renamed, when P′ has no model (`notation.py:688-696`).
  - *undetermined*: the atom or its negation is in some models but not in all.
  - *not derived*: the atom is in no model, but its predicate name occurs in the prelude or the program text (`notation.py:719`).
  - *unknown*: the predicate occurs nowhere.
- **Two limits the paper does not state:**
  1. M is enumerated with a limit of 50 models and a timeout (`notation.py:48`, `:399-420`). *true* equals the cautious consequence
     only when the enumeration is complete. Beyond 50 answer sets it means "true in the models found".
  2. *not derived* is a syntactic test on the predicate name. It is not a semantic test of whether the atom is in the program's
     signature.
- **The layers are different.** The six statuses classify the engine's answer over answer sets. The four values t, f, b, n of §5.7
  are not engine statuses. They are answers *of a seed program*, computed by ordinary predicates `pos/neg` over a closed view.
  K3 (§2) is the reference for "no value is not false". Here it maps as follows:
  - *unknown* and *not derived* are two reasons for K3's u: nothing is said, or the closed world denies it.
  - *undetermined* is u because the models disagree (brave but not cautious).
  - *both* is Belnap's b, not a K3 value.

**Proposed text for §5.5, after "Every case named"** (for 60):

> Formally, `never(c)` is compiled to a marker rule `violated(i) :- c`. Because the marker is fresh, the answer sets of the original
> program are exactly those answer sets of the compiled program in which no marker holds (splitting set theorem [Lifschitz & Turner
> 1994]). Statuses are computed on the compiled program, over the answer sets found:
> - true and false mean in every answer set found, with the strong negation in none;
> - undetermined means in some but not all;
> - not derived means in none, while the predicate occurs in the program;
> - unknown means the predicate occurs nowhere;
> - both is only reachable when no answer set exists and a re-solve with strong negation renamed shows `p` and `-p` together.
> Enumeration stops at 50 answer sets. Only a complete enumeration makes "true" the cautious consequence, and an incomplete one is
> reported. These statuses classify the engine's answer. They are not the information values of §5.7, which a seed program derives
> as ordinary atoms.

The splitting-set reference needs a final check of its bibliographic entry by 60: Lifschitz & Turner, "Splitting a Logic Program", ICLP 1994.

---

## 2 Must-fix 8b: [95] Diminution, Proposition 3 (§5.10)

**ACCEPT, and the point goes further than the report says.**

**The citation.** I read Proposition 3 of arXiv 2508.08633v1 (Yang, Zhu, Wu, Ji, *Diminution: On Reducing the Size of Grounding ASP
Programs*; arxiv.org/html/2508.08633v1, read 29.11.2026). It states that "an admissible diminution for P1 need not be an admissible
diminution for P2" when the two are strongly equivalent after grounding. It does not establish candidate-relative unknowns, nor the
absence of contradiction. Its proof example does show something related: restricting the constant set changes a conclusion that is
derived by default negation, `r(c) :- not r(b)`. But that is an illustration, not the stated claim. The citation is removed.

**The sentence it supported is also inaccurate.** §5.10 says "stratified rules with positive answer rules" (PAPER.md:821). The Z13
rules (`scripts/z13_rules.lp` in vi-mcp-z13 at branch z13, frozen with PREREG_Z13 59ae30d) contain two rules with default negation
on the answer path:
- `target(N,O) :- goal(_,host_of,S), on(S,N,O), not contradiction_host.` (line 21)
- `answer(V) :- value(V,_,_), not st(contradiction).` (line 33)

**So the correct statement has two parts:**
- **Monotone part.** The derivation of a value is positive: `on`, `host` and `value` (lines 15–17, 25–26). Facts of more pages can
  only add values.
- **Non-monotone part.** That the answer *stands* requires "no contradiction among the candidates' facts". That condition is default
  negation. A page outside the candidates could name a second node and turn an answer into `contradiction`.

So an answer is sound for the whole store only if the facts are true **and** no fact outside the candidates contradicts them.
"Unknown" and "no contradiction" hold only relative to the candidates.

**Empirical check on this test** (RESULT_Z13, `docs/RESULT_Z13.md` at a237421, table "oracle goal, every inventory page"):
- With all 590 pages (6,117 facts), the oracle answered 844 of 844 with 0 contradictions.
- Hence no K = 4 answer of Z4 is withdrawn at full store on this question family. That is a measurement on this test, not a general
  property.

**Proposed text for §5.10, pipeline step 4** (for 60):

> **Solver:** stratified rules. The value is derived by positive rules from stored objects, so the justification is a derivation in
> the spirit of xclingo [92], and facts of more pages can only add values. Two conditions use default negation: an answer stands
> only if the candidates' facts hold no contradiction, and "unknown" means "not derivable from the candidates". Both are
> non-monotone, so they hold *relative to the candidates* and are reported that way. An answer is sound for the whole store if its
> facts are true and no fact outside the candidates contradicts it. On this test the full-store run found no contradiction (844 of
> 844 answered), so no answer at K = 4 would have been withdrawn.

Reference [95] is dropped from this sentence. If 60 wants a reference for monotonicity of the positive part, the standard one is van
Emden & Kowalski 1976 (least Herbrand model); the bibliographic entry is still to be checked.

---

## 3 Must-fix 8c: independent factual checks and fair controls before an inference advantage (§5.6, §5.10)

**Partly DEFEND, partly ACCEPT.**

**§5.10 (Z13): DEFEND.** The paper does not claim an inference advantage there. It states the opposite, before the data:
- "It cannot show that rules beat ranking, and it does not test reading, because facts and reference come from the same parser"
  (PAPER.md:833-834).
- The same limit is in PREREG_Z13 at 59ae30d, as "the limit stated before any data".

The comparison it does claim is non-inferiority to retrieval (H1), and that is what was tested.

**§5.6 (clingo-object agent): ACCEPT.**
- The table's last row compares the agent with "the same model with `vi_recall` searches only (≤ 4, ≤ 50 hits each)", 2/16. The
  text then reads "a search that shows fifty hits cannot be complete; a program over all objects of a filter is".
- That is an advantage claimed against a control capped below what the task needs.
- The fair comparison the section already has is answer agreement with hand-written SQL (13 of 13). That one compares answers, not
  agents.

Proposed change (for 60):
1. Keep the row, but label it "search capped at 4 × 50 hits; not a fair control for questions with hundreds of rows".
2. Replace the "cannot be complete" sentence with: "This row shows the cost of the cap, not an advantage of inference. A fair control
   (paginated search, or the same model writing SQL or Python over the same objects) has not been run."

**Independent factual check: ACCEPT as a named limit. It cannot be run now.**
- In Z13 and Z13-2, facts and references come from the same `kb_pages` parser. So "0 wrong" means "agrees with the parser", not
  "true".
- An independent check needs a second source for a sample of items, for example the live inventory systems, read-only. That needs a
  new prereg and the user's approval.
- Proposed sentence for §5.10's limits: "Facts and reference come from one parser, so 0 wrong is agreement with that parser. An
  independent factual check against a second source has not been made."

---

## 4 The test-convention table (§5.9, goal Z5)

The numbers come from the Z5 rounds in the vi-facts repository (local, not published). I checked them against the result files and
the preregistrations there.

| Paper | Reported | Exact test that gives it | Prereg | Verdict |
|---|---|---|---|---|
| prose block 5:23 | 0.0009 | two-sided exact sign test | not preregistered in this direction; the paper says "exploratory two-sided" (RESULT_R3.md:23) | **DEFEND** |
| anchored 11:2 | 0.011 | one-sided exact sign test, P(X ≥ 11 \| 13) = 92/8192 = 0.0112 | PREREG_R4A.md:80 "one-sided exact sign test p < 0.05"; RESULT_R4A.md:25 | **DEFEND** the number; **ACCEPT** that the side must be named |
| rejudgment 2:2 | 0.69 | one-sided exact sign test, P(X ≥ 2 \| 4) = 11/16 = 0.6875 | PREREG_R4B.md:41 "per arm … a one-sided sign test"; RESULT_R4B.md:15 | **DEFEND** the number; the test is specified, just not in the paper. **ACCEPT** naming it |
| new information 0:2 | 1.0 | one-sided exact sign test, P(X ≥ 0 \| 2) = 1 | PREREG_R4B.md:131, :142; RESULT_R4B.md:106-110 ("p (one-sided)") | **DEFEND** the number; **ACCEPT** naming it |
| findability 9:0 | 0.002 | one-sided exact sign test, 0.5⁹ = 0.00195 | PREREG_R4B.md:131, :142; RESULT_R4B.md:110 | **DEFEND** the number; **ACCEPT** naming it |

- The report's two-sided values are correct for two-sided tests. They are not the preregistered tests.
- Proposed text for §5.9 (for 60, and coordinated with the Z5 owner): after the first p value add "(p values in this section are
  exact sign tests on wins against losses, ties left out, one-sided as preregistered, unless marked two-sided)". Mark the
  prose-block value "exploratory, two-sided", as it already is.
- Preregistration commits in vi-facts: PREREG_R4A in force at d8840cb (2026-11-23), PREREG_R4B(a) at 077ffc8 (2026-11-24).

---

## 5 §5.10, Zall − Z4 = 20:0 and VM clustering

**ACCEPT, resolved by a count on the kept test rows.** In the prereg, Z4 vs Zall is a *descriptive* comparison with no test named
(PREREG_Z13.md:227 at 59ae30d). The exact McNemar p = 1.9·10⁻⁶ is therefore a descriptive value over questions that are not
independent: 6 questions per VM, 3 relations × 2 languages.

**Clustered count** (`test_z.jsonl` of the Z13 test, sha256 63a792b4… in its KEEP file; jq over 844 valid rows, 29.11.2026):
- The 20 questions where Zall is right and Z4 is not belong to **13 of the 141 VMs**: 10 VMs with 1 question, and 1 VM each with 2,
  3 and 5.
- **No VM** has a question where Z4 is right and Zall is not.
- A VM-level exact sign test gives 13:0, two-sided p = 2·0.5¹³ = 2.4·10⁻⁴.

Proposed text (for 60): "More context helps a little: Zall − Z4 = +20 questions (+2.37 points), on 13 of 141 VMs and on no VM the
other way. That is a VM-level exact sign test of 13:0, two-sided p = 2.4·10⁻⁴; descriptive, as preregistered."

---

## 6 The 0-wrong bound (§5.10, H2) and the zero-width CI (point 10)

**ACCEPT.**
- 0.35 % is the one-sided 95 % Clopper–Pearson bound for 0 of 844 under independent sampling. The 844 questions come from 141 VMs
  in 6 template sentences.
- With 141 independent all-correct groups the analogous bound is 1 − 0.05^(1/141) = **2.1 %**, which is **above** H2's 2 %
  threshold.
  - So if the VM were taken as the unit, H2's second criterion (upper bound ≤ 2 %) would not be met.
  - The preregistered unit was the question (PREREG_Z13.md:220 "wrong answers in Z4 ≤ 1 % of scored questions, and the one-sided 95 %
    Clopper–Pearson upper bound ≤ 2 %"), so the verdict stands as preregistered.
  - But the sensitivity has to be stated next to it.
- The bootstrap CI [0.00, 0.00] follows from every paired difference being 0. It describes the resampling distribution, not zero
  uncertainty about new VMs or question families.

Proposed text (for 60), after "H2: 0 of 844 wrong; the upper bound is 0.35 %":

> (one-sided Clopper–Pearson, treating the 844 questions as independent, as preregistered. With the 141 VMs as the unit, the same
> bound is 2.1 %, above H2's 2 % threshold, so the H2 verdict depends on the question as the unit. Facts and reference share a
> parser, so 0 wrong is agreement with that parser.)

and after "CI [0.00, 0.00]":

> (every paired difference was 0; the interval describes the resampled sample, not uncertainty about unseen VMs or question families)

The same caveat applies to Z13-2's H2: 0 of 490, a cluster-level rule-of-three estimate of about 1.4 % over 216 anchors (Z13-2
RESULTS_NOTES, "Limits for the results text").

---

## Summary

| Point | Answer | Change to the paper |
|---|---|---|
| 8a semantics of statuses, constraints, layers | ACCEPT | §5.5 paragraph; two new limits named: 50-model enumeration, syntactic *not derived* |
| 8b [95] Diminution | ACCEPT | citation dropped; §5.10 step 4 rewritten, because the answer rules use default negation (z13_rules.lp:21, 33) |
| 8c inference advantage, controls, independent check | §5.10 DEFEND; §5.6 ACCEPT; independent check ACCEPT as a limit | §5.6 control row relabelled; one limit sentence in §5.10 |
| §5.9 test conventions | DEFEND the numbers (one-sided as preregistered); ACCEPT naming the side | one sentence in §5.9 |
| §5.10 20:0 clustering | ACCEPT, resolved | 13:0 VMs, p = 2.4·10⁻⁴ two-sided, descriptive |
| 0-wrong bound, zero-width CI | ACCEPT | sensitivity 2.1 % (above the 2 % threshold) and the parser caveat |

Not changed here: the paper file. The proposed texts go to session 60, which owns `docs/PAPER.md` in the vibench-paper worktree.
