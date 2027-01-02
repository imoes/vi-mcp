# binder-G on the G8d-1 blind tasks — result and the shapes the symbolic engine lacks (22.11.2026)

Pre-registration: [PREREG_binder_g8d.md](PREREG_binder_g8d.md) (frozen 10:46 UTC, commit 0f0329f; amendment 1 compute only). Goal served:
Z2 "finding rules" (docs/GOALS.md). Files: `research/symbolic_regression/binder_g/` — engine `binder_g.py`, runs `blind/` (400),
score `blind_score.json`, comparator `gp2_U_d1/` (the 400 gp2 U runs of G8d-1). Plan for Z3: [PLAN_Z3.md](PLAN_Z3.md).

## Result (scored 11:31 UTC, date -u, with the frozen score_bg.py; 400/400 runs exit 0, 0 missing)
| measure | binder-G | gp2 U | test | verdict |
|---|---|---|---|---|
| task medians, evaluations to the first verified exact program | fewer on 22, more on 12, tie 6 | | Wilcoxon one-sided p **0.074** | **H-G1 fails** |
| Z2 goal: tasks with fewer evaluations | **22 / 40** | | needed ≥ 35 | **not met** |
| solved seeds per task | more on 4 tasks, fewer on 6 | | sign test p 0.83 | **H-G2 fails** |
| solved runs | 302 / 400 | 315 / 400 | | descriptive |
| median of task medians | 19.5 | 98.75 | | descriptive |
| wall seconds per run | mean 13.1, max 268 | mean 169 (d1_score_final.json) | | descriptive |

By kind (descriptive):
| kind | tasks | binder-G fewer | median binder / gp2 | solved runs binder / gp2 |
|---|---|---|---|---|
| a (one rule, no negation) | 10 | 4 | 4 / 3 | 100 / 100 |
| b (negation, inequality, several rules) | 15 | 12 | 11 / 35 | 140 / 129 |
| c (invented helpers, recursion) | 15 | 6 | 15,100 / 11,763 | 62 / 86 |

Where binder-G is strong: kind b, and tasks gp2 rarely solves — multi_homed 10/10 at 11 evaluations (gp2 1/10), same_rank 10/10 at
1,627 (gp2 0/10; binder-G's program equals the reference), split_ticket 10/10 at 41 (gp2 8/10 at 3,875; binder-G found a shorter
equivalent: two votes whose parties are not the same, via a negated sub-conjunction), final_delegate 9 vs 4,107, pen_exposure 9/10
at 175 vs gp2 5/10 (learned without a helper, by recursion on the answer predicate).

**Decision as pre-registered (H-G1 fails):** the binder idea, as frozen, does not carry to this task format with fewer evaluations
than gp2 on the whole set. This is the **first failed pre-registration of binder-G** (goal rule: an approach that fails twice ends).
gp2 stays the rule finder for kind c; binder-G is the better finder for kind b on this evidence (descriptive, not a test).

## The deliverable: why binder-G loses or fails (references read after scoring, classes fixed in the pre-registration)
| task | kind | binder-G / gp2 (median evaluations; solved seeds) | class | what is missing |
|---|---|---|---|---|
| barn_quarantine | a | 5 / 4.5 | (viii) | trivial; gp2 hits in its start phase |
| hub_flight | a | 3 / 2 | (viii) | trivial |
| ready_understudy | a | 3 / 1 | (viii) | trivial |
| required_by | a | 11 / 3.5 | (viii) | trivial |
| outage_risk | a | 20 / 6 | (viii) | 3-literal chain, inside the grammar; slower |
| travel_ready | a | 45 / 17 | (viii) | two constants → size 4 under the description-length rule; slower |
| verdict_changed | b | 25 / 6 | (viii) | inside the grammar; slower |
| misshelved | b | 445 / 21.5 | (ii) | needs 3 new variables (C, S, D); solved only through a constant workaround |
| sighting_confirmation | b | censored / censored (0 / 0) | (iii) | negation of ANOTHER answer predicate (retract <= announced & ~confirmed); as a negated sub-conjunction it needs 2 new variables + an inequality |
| dead_bus | c | censored / censored (0 / 3) | (iii) | reachability over a link in BOTH directions (undirected) |
| faction_ally | c | censored / 2,891 (3 / 9) | (iii) | mutual recursion between the answer and an invented predicate |
| needs_coach | c | censored / censored (0 / 0) | (iii) | closure over the UNION of two predicates (rail ∪ coach) + negated closure + inequality |
| safe_cabinet | c | censored / 9,571 (0 / 7) | (iii) | negated sub-conjunction with 3 literals and 2 new variables |
| trapped_room | c | censored / censored (0 / 0) | (iii) | reachability with a NEGATED guard (~smoke) |
| unassignable_case | c | censored / censored (0 / 0) | (iii) | nested negation (a negated helper that itself contains a negated helper) |
| gateway_reach | c | censored / 635.5 (0 / 10) | (vi) | inside the grammar (base + recursive clause with a relay guard) — not reached |
| reachable_port | c | censored / 11,763 (0 / 8) | (vi) | inside the grammar (recursion with a negated sub-conjunction, size 4) — not reached |
| task_readiness | c | censored / censored (0 / 4) | (vi) | inside the grammar (negated sub-conjunction) — not reached |

Counts: (viii) 7, (iii) 7, (vi) 3, (ii) 1; (i), (iv), (v), (vii), (ix) 0.

**Class (vi) — the mechanism (from the accepted clauses in the run files, e.g. blind/task_readiness_0.json):** the derived helpers
(closures, reach sets) make many SMALL clauses that happen to be consistent on the 30 training worlds without being right, e.g.
`ready(A) <= inv_rb_completed_requires(A) & ~inv_rf_completed_requires(A)`. Covering accepts the smallest consistent clause first;
these spurious clauses take clause slots and budget before the right clause (size 3–4, among 8,000–174,000 candidates) is reached, or
they pass training and fail verification (gateway_reach: counterexample restarts at 883 and 7,165 evaluations). On the development
set this never happened, because its kind-c tasks were exactly the helper templates' own shapes.

**Class (viii) — a limit of the measure, stated before the run:** on trivial tasks gp2's start phase draws the right rule in 1–5
evaluations; binder-G's deterministic order costs 3–45. Even with every kind-c gap closed, this set allows binder-G at most 33/40
"fewer" — Z2's ≥ 35/40 is out of reach on this set by construction. Whether Z2's measure should tolerate ties within the start
phase is a decision for the user/coordinator for FUTURE sets; it is not applied here.

## Candidates for the next engine (to be tested only on a NEW blind set by a new author, never on this one)
1. **Acceptance (vi):** hold out a third of the training worlds as validation — a clause is accepted only if it is also consistent there;
   within a size level, take the best of the first k consistent clauses by positives covered (FOIL gain) instead of the first.
2. **Mechanisms (iii), each as a fixed template:** undirected reach (both directions); reach with a negated guard and with the guard on
   either end; closure over the union of two same-typed binary predicates; answer predicates usable in later answers' bodies (learn
   answers in dependency order: an answer that solves alone first); negated sub-conjunctions with up to 3 literals / 2 new variables
   (+ inequality); one level of nested negation. Mutual recursion (faction_ally) only through a generic invented binary predicate —
   the most expensive extension, last.
3. **Variables (ii):** MAX_NEW 3, guarded by the size order.
Each extension enlarges the candidate space; the size-first order plus the acceptance fix must keep kind b's advantage — that is the
second (and, by the goal rule, last) pre-registration of binder-G.

## Development vs blind (what generalised)
Development (33 tasks, design set): 330/330 solved, fewer evaluations than gp2 on 30/33. Blind: 302/400, fewer on 22/40. Kinds a
and b transferred (b: 12/15 fewer, more solved than gp2); kind c did not — the development set's helper shapes became the grammar's
templates, and the blind kind-c tasks needed seven mechanisms the development set did not contain. The engineered prior is the
limit, as the pre-registration named.
