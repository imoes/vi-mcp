# PREREG binder-G on the G8d-1 blind tasks — does the data-ranked symbolic engine find rules on tasks nobody tuned it on, with fewer evaluations than gp2? (frozen 22.11.2026 by docs/PREREG_binder_g8d.sha256, before any binder-G run on a test task)

**Goal served:** Z2 "finding rules" (docs/GOALS.md on branch symbolic-regression, adopted by the user 22.11.2026 10:33 UTC):
≥ 35 of the 40 G8d-1 blind tasks solved with fewer evaluations than gp2.

**How it came about (stated, not hidden).** PREREG_binder (21.11.2026): the data-ranked binder solves 450/450 trained shapes at
5.7 clingo calls vs 83.7 for enumeration, chain3/join 150/150 through a shape grammar, fresh kinship 374/375 by covering — all on
synthetic random worlds in kit R2's format (binary target, binary/unary inputs). Open: does the idea carry to tasks of another
format, written by someone who saw no part of the engine? The G8d-1 blind set (40 tasks, docs/PREREG_G8d1.md) is that test: gp2
was run on it with seeds 0–9 (policy U = gp2 itself), so the comparator exists and is frozen.

**The engine** (`research/symbolic_regression/binder_g/binder_g.py`): the binder generalised to gp2's task format — every design
decision below was made on the 33 DEVELOPMENT tasks (`research/blind_tasks/blind_tasks.py`, the G8b-1 set), whose reference rules I
read; the blind references were not read (see "What I saw").
- Per answer predicate (several per task, learned one after another), FOIL-style sequential covering: a clause is accepted when,
  with the clauses already accepted, it derives ≥ 1 uncovered positive and no atom outside the gold answers on any training world;
  at most 4 clauses per answer predicate.
- Order of candidates: smallest first (size = body literals + constants; a negated sub-conjunction counts its core; a constant costs
  as much as a literal), within a size by the binder's score = geometric mean of the informative literals' marginal shares on the
  still uncovered positives (no candidate evaluated for ranking); ties: fewer new variables, then generation order.
- Grammar: 1–3 positive literals, 0–2 negated literals (no new variables), 0–1 inequality, ≤ 2 variables beyond the head's, every
  literal linked to earlier variables, safe; typed variables and value constants from gp2's own type inference (gp2.Task); size ≤ 6.
- Recursion: the answer predicate may appear once in a body (ranking: its extension = the gold positives).
- Derived helpers built from the task's input predicates by fixed templates: transitive closure of a same-typed binary predicate;
  reachability from a unary predicate along a binary one, forward and backward (backward added by symmetry, not needed by any
  development task); the same with a unary guard on the stepping node.
- Negated sub-conjunction: ~h(args) with h = 1–2 positive literals (+ ≤ 1 negated) and exactly one new variable; unbound arguments
  bound by the clause's own positive literals.
- Counting = gp2's "evals": one candidate program (accepted clauses + candidate + the helpers used) on all current training worlds,
  cached by text. The final program is checked exactly on the training worlds with gp2's evaluator (counted once when it is a new
  program, i.e. with several answer predicates), then on the exhaustive verification domain and the 200 stress worlds (gp2's
  `Search._verify`, uncounted as in gp2); a failing world joins the training worlds and the search restarts, count kept.
- Fixed settings: `MAX_POS, MAX_NEG, MAX_NEW, MAX_CLAUSES, MAX_SIZE = 3, 2, 2, 4, 6`, `RANK = "pos"`, budget 15,000 evaluations.

**Development history (all on the 33 development tasks, seeds 0–9; files under binder_g/):**
1. Eager enumeration of the whole grammar: 431,678 candidates on one task, a run that did not finish in 600 s → lazy generation by size.
2. Seed 0: 31/33. Two causes, both fixed: (a) a bug — the helpers of already accepted clauses were missing from the evaluated
   program; (b) entity identifiers that gp2's typing offers as constants (four plant ids) produced small consistent clauses that
   used up the clause limit → constants count towards size. After the fix: 33/33 (seed 0), then 330/330 (seeds 0–9).
3. Counting: the final training-world check was first counted always; it re-evaluates the same program when there is one answer
   predicate, so it is now counted only when it is a new program.
4. Ranking variant "contrast" (positive share × (1 − product of the literals' shares on non-answer tuples)) vs "pos":
   pos 330/330 solved, fewer evaluations than gp2 arm Z (G8b-1, same gp2, same seeds) on 30 tasks, more on 2, tie 1, median of task
   medians 11 vs 174.5; contrast 320/330, fewer on 26, more on 6 → **pos** is frozen. (dev2pos/, dev2con/, dev2pos_score.json)
5. Score script dry run on development data (pos vs gp2 Z): H-G1 analogue p = 1.3e-06; Z2 analogue 30/33 — the tasks binder-G does
   not win there are the trivial kind-a tasks gp2 often hits in its start phase (1–5 evaluations): bank_hold 3 vs 2,
   sports_available 9 vs 5, kitchen_nut_label 5 vs 5. This is a known handicap for Z2 on the blind set and is stated before the run.

**What I saw of the blind set before this freeze (no reference read):** `blind_tasks.py` lines 1–120 (the Picker, two world builders
hub_flight and barn_quarantine, the start of played_on) and lines 740–761 (TASKS/KINDS/world_text); the 40 task names and gp2's
per-task medians in `g8d/d1_score_final.json` (numbers only); field names and numbers of one gp2 run record (no program text); the
author's notes as quoted in PREREG_G8d1.md (default negation, invented helpers, arity 3, split_ticket needs 5 body literals). No gp2
solution program and no REFERENCE text of a blind task was read. The grammar was not changed after seeing any of this.

**Tasks (test):** the 40 G8d-1 blind tasks, copied unchanged to `binder_g/blind_g8d1/blind_tasks.py`
(sha256 0aba13746edbf11af5d9681bc101f7bb1e20290eccef7f85e7150870d830382b — the hash frozen in PREREG_G8d1.md), kinds a/b/c = 10/15/15.

**Runs:** every task × seeds 0–9 = 400 runs, `./run_dev.sh blind_g8d1/blind_tasks.py blind 0 1 2 3 4 5 6 7 8 9` in `binder_g/` with `BG_ARGS="--rank pos"`:
3 in parallel, each in its own memory scope (6 GB, no swap), `nice`, `OMP_NUM_THREADS=4`, wall limit 900 s. Training worlds,
verification domain and stress worlds are gp2.Task(name, seed) — the same worlds gp2 had for that seed. A run that ends without a
result file (crash, timeout, memory) is rerun once with the same arguments; if it fails again it counts as unsolved (CENSOR) and
is reported with its reason. No code change after the freeze; a bug found on a test task is reported, not fixed, for this test.

**Comparator (frozen):** gp2 policy U of G8d-1, the 400 runs `{task}_{seed}_U.json` (copied to `binder_g/gp2_U_d1/`, concatenated
sha256 57dbe9571961d535175551bda3a051f728d215237d924a57d18a0990df72c1b6); value = `first_solution.evals` (all evaluations including
the start phase, to the first verified exact program), unsolved = CENSOR.

**Outcome:** per run, evaluations to the first verified exact program; unsolved / timed out / crashed = CENSOR = 15,100 (above every
possible gp2 value: start phase ≤ 70 + budget 15,000). Task value = median over its 10 seeds.

**Hypotheses (one-sided, α 0.05), computed by `score_bg.py`:**
- **H-G1 (primary):** binder-G < gp2 U on the 40 task medians — `scipy.stats.wilcoxon(B, G, alternative="less", zero_method="wilcox")`.
- **Z2 (goal, counted, not a test):** number of tasks with binder-G median < gp2 U median ≥ 35 (ties count as not fewer).
- **H-G2:** binder-G solves more seeds per task than gp2 U — exact one-sided sign test over tasks, ties dropped.
- Descriptive: solved runs; by kind a/b/c; median of task medians; wall seconds (mean, max); counterexample restarts; per task the
  failure reason ("no clause in round k" = the grammar has no consistent clause; "clause limit"; timeout/crash).

**The deliverable — which shapes the engine lacks:** after scoring (and only then), the REFERENCE of every task binder-G does not solve
in ≥ 5 of 10 seeds, and of every task where it needs more evaluations than gp2, is read and classified into exactly one of these
classes, fixed now: (i) more positive literals than 3; (ii) more than 2 new variables; (iii) a helper mechanism outside the three
templates and the negated sub-conjunction (named); (iv) constants in the head or a constant the typing does not offer; (v) more than
4 clauses or more than 2 negations; (vi) inside the grammar but not reached within budget/time (ranking failure); (vii) found but
the counterexample loop did not converge; (viii) inside the grammar and solved, only slower than gp2's start-phase luck (trivial
task); (ix) other (named). The list goes into docs/SR_BINDER_G8D.md as the next grammar candidates — to be tested on a NEW blind
set, never on this one.

**Decision:**
- H-G1 holds and Z2 met: the symbolic engine replaces gp2 as the rule finder of the research model; gp2 stays the fallback for
  shapes outside the grammar.
- H-G1 holds, Z2 missed: the classified gaps decide the next grammar extension; tested on a NEW blind set (new author), not here.
- H-G1 fails: the binder idea does not carry to this format — counts as the first failed pre-registration of binder-G (goal rule:
  an approach failing twice ends).

**Hashes (sha256):** binder_g/binder_g.py 1010efbb1b3915e5af03ef6fe3cf3e94c78aa9e9abc704434c444a35000655f6 ·
binder_g/run_dev.sh 7bb944fc9ff2d01f0771f9eec124ea66b68c5ec12c97238b747fa0fb918f314c ·
binder_g/score_bg.py 4643db36e0f17e510be926f8bba5fa330d10c7892eb5a524e4f4e0121d9285cd ·
g8b/gp2.py 9789e1eee001280ccc7e6569e36ca30cbcec044f399abf8110ea32627fc52699 ·
g8/g8_eval.py 95cf9fcd03d1c07bfdf7d2b9d99293b5fdff954fe8e0a8a2a090e19a92a5b3f6 ·
binder_g/blind_g8d1/blind_tasks.py 0aba13746edbf11af5d9681bc101f7bb1e20290eccef7f85e7150870d830382b ·
development tasks research/blind_tasks/blind_tasks.py 448a28eb907bade6998e0b038f6ba2d1ebe0649f3c04fb2c7844b4f77c2b7ae3 ·
environment: Python 3.12.3, clingo 5.8.3, scipy 1.18.1 (the vi-mcp venv), the first CPU host.

**Named limits:** one task author, synthetic everyday domains; the grammar was designed while reading the development references
(an engineered prior, exactly what the blind set tests); gp2's start-phase hits on trivial tasks make Z2 hard to reach by
construction; evaluation counts compare search effort, not wall time (binder-G's ranking and helper extensions cost CPU outside the
count, reported as wall seconds); censoring at 15,100 understates differences where one engine never solves.

## Amendment 1 (22.11.2026 10:48 UTC, date -u; compute only — no result read)
The coordinating session reduced this strand's allotment on the first CPU host from 3 to 2 processes (another session needs it).
At 10:47:58 UTC the dispatcher of the 3-process runner was stopped (its PID only); the three runs in flight finished normally. The
remaining runs go through `binder_g/run_blind2.sh` (sha256 502adcc3ee96ad892a186d991419ecbcd4a65c96d2fc4aca359d28988b7f138a) — a copy of
`run_dev.sh` whose only change is the parallelism (`PAR`, default 2); same scopes, limits, nice, arguments and skip rule (a run with a
result file is not repeated). Parallelism can change wall time but not an evaluation count (the count does not depend on time; the
900 s limit is the only time-dependent rule, and every run's wall seconds are recorded). The frozen text above is the one hashed in
docs/PREREG_binder_g8d.sha256 (commit 0f0329f); this amendment is appended after the freeze. Analysis and hypotheses unchanged.
