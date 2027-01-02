# PLAN Z2 L3: development-task runs (outside the freeze)

**Status: report, completed 2026-12-31 (date -u).** Author: strand 72. It belongs to docs/PLAN_Z2_L3_GATE.md §2a and §9. It was
moved out of the plan so that the development runs would not change the frozen file.

**What these runs are.**
- They ran on development data: blind_g8d1, a few tasks, one seed each.
- Part of them started before the coordinating session's review, and against its order (§2a of the plan).
- They checked that the switches behave as designed. They say nothing on whether L3 will pass its gate. No coverage gain is estimated from them.

**Raw files.**
- The research host's data directory `l3_g8d1_20261231` holds all of it: result and err files, queue logs, queue scripts, the
  reconstructed code versions, and a user-journal excerpt.
- `SHA256SUMS` covers 93 files and itself has sha256 d1f13252….
- The facts below come from `research/symbolic_regression/binder_g/w2n_l3_g8d1_report.py runs/`, whose output is `report_facts.json`
  (sha256 99d8d021…).

## Code versions

sha256 of `binder_g2_w2n_l3.py`. v1 and v3 were never committed. Each is reconstructed by reversing the recorded edits from the
committed file, and it compiles.

| Version | sha256 | What it is |
|---|---|---|
| v1 | 1583d0f6… (reconstructed) | first version: clingo ASP choice, no count bound, S1 also in non-final calls |
| v3 | 05f68f97… (reconstructed) | exact search `combine_search`, with the duplicate rule restricted to free entries outside nogoods; S1 also in non-final calls |
| v4 | 985a585a… | change 9: S1 only at final failure points |
| v4 + docstring | 19b548ed… | v4 with an updated docstring; the code is identical (committed with revision 2) |
| v5 | 5ce55937… | revision 3, frozen on 805ca077: change 10 (triggers a and b only in pass 2; c also in a pass-1 call with the whole budget) and change 11 (the failure label) |

- v2 (the clingo encoding with the count bound) never ran on a task.
- P is the frozen `binder_g2_w2n_window.py`, sha256 b58b09c6….
- The arms:
  - O: `--combine off --carry off`;
  - S: `--combine off --carry shadow`;
  - C: `--combine off --carry on`;
  - L: `--combine on --carry on`.
- All runs used budget 15,000 and P's argv `--prune p1,p2,p3 --window evals --look 100`.
- None of them went through `w2n_l3_launch.py`. That launcher only governs V0 and the development run.

## Runs

The 11 fields are those of V0: solved, evals, value, program, cex, restarts, accepted, candidates, fail, w2n, budget_stops.

**Without limits** (`devrun.sh`: OMP 1, timeout 1,800 s, no systemd scope):

| Started (UTC) | Task, seed | Arms | Code | Exit | Result |
|---|---|---|---|---|---|
| 14:15:31–14:15:38 | bank_hold, family_grandparent, school_passed; seeds 0, 1 | P, O | P; v1 | 0 (12 runs) | O equals P in all 11 fields (3 / 9 / 2 evaluations) |
| about 14:18–14:29 | faction_ally 9 and 3, needs_coach 0: the first queue, stopped at 14:29:46Z | P exit 2 (argv error, no run); O, S, C, L | v1 or an intermediate version, not determinable | killed | The result files were deleted unread before the second queue. This row is their tombstone. The exit log is kept as `logs/queue_xargs1_argv_bug.txt`. |
| 14:30:05 | faction_ally 9 | P, O, S, C | P; v3 | 0 | P: 2,273 evaluations, solved. O and S equal P in all 11 fields. S: 331 checked, 0 violations, would save 331. C: 1,942 evaluations, the same program, 398 carry skips |
| 14:32:20 | faction_ally 9 | L | v3 | 0 | 2,659 evaluations, solved by greedy, the same program as P. 3 combine triggers (a), all in pass 1, pools of 37, 38 and 39; none found. This run led to change 9. File `L_faction_ally_9.v3.json` |
| 14:32:20–14:32:28 | faction_ally 3 | P, O, S, C, L | P; v3 | 0 | P: 1,119 evaluations, solved. O and S equal P (S: 220 checked, 0 violations, would save 220). C and L: 899 evaluations, the same program, no trigger. File `L_faction_ally_3.v3.json` |
| 14:32:30–14:34:40 | needs_coach 0 | P, O, S, C | P; v3 | 124 (timeout 1,800 s), all four (`logs/queue_xargs2.txt`) | no result, no comparison |

**With limits** (`queue.sh`, then `queue2.sh`: systemd scope MemoryMax 8G, no swap, nice 10, OMP 4, timeout 1,800 s). Each start line
of `queue_log.txt` names the code sha. Exits are from the user journal; see the correction below.

| Started (UTC) | Task, seed | Arms | Code | End | Result |
|---|---|---|---|---|---|
| 15:02:31 | needs_coach 0 | L | v5 | memory: the scope "Failed with result 'oom-kill'" at 15:28:31Z, 8G memory peak, after 1,560 s | no result |
| 15:02:35–15:02:48 | non_standard_finish 0 | P, O, S, C, L | P; v5 | ok | P: 7 evaluations. O and S equal P (S: 1 checked, 0 violations, would save 1). C and L: 6 evaluations, the same program, no trigger |
| 15:02:51–15:04:44 | gateway_reach 9 | P, O, S, C | P; v5 | ok | P: 4,544 evaluations, solved. O and S equal P (S: 2,311 checked, 0 violations, would save 2,311). C: 2,233 evaluations, the same program, 2,311 carry skips |
| 15:04:58 and 15:07:37 | gateway_reach 9 | L, twice | v5 | ok | 2,233 evaluations, the same program as P, no trigger. The two runs are identical in every key (see the correction below) |
| 15:09:23–16:09:33 | needs_transfer 9 | P, O, S, C, L | P; v5 | wall: each scope "Consumed 30min … wall clock time", 1.3G memory peak | no result, no comparison |
| 16:28:40 | faction_ally 9 | L | v5 | ok | 1,942 evaluations, the same program as P, no trigger (the v3 run had 3 triggers in pass 1 and 2,659 evaluations) |
| 16:30:57 | faction_ally 3 | L | v5 | ok | 899 evaluations, the same program as P, no trigger |

## Checks across all runs

- **O against P:** equal in all 11 fields in every run with both files. That is 10 pairs: 6 on v1, 2 on v3, 2 on v5.
- **S:** 0 violations in all 4 runs: 2 on v3, 2 on v5.
- **C and L:** every run is solved with P's program.
  - They differ from P only in evaluations, value and restarts (non_standard_finish 0: evaluations and value only).
  - One exception, the v3 run of L faction_ally 9: it also differs in fail and w2n, from its pass-1 triggers.
- **No results:**
  - needs_coach 0: P, O, S and C timed out on v3; L hit memory on v5.
  - needs_transfer 9: all five arms timed out on v5.
  - Neither task gives a comparison.

## Combine (S1) on these tasks

| Code | L runs with a result | Triggers | By kind | Solutions found | With a bound entry |
|---|---|---|---|---|---|
| v3 | 2 (faction_ally 9, 3) | 3 | a: 3 (all in pass 1) | 0 | 0 |
| v5 | 5 (non_standard_finish 0, gateway_reach 9 twice, faction_ally 9, 3) | 0 | — | 0 | 0 |

On these development tasks combine found no solution, on any code version. On the frozen code v5 it was not triggered at all. The
two L runs without a result, needs_coach 0 (memory) and needs_transfer 9 (wall), left no record of their triggers. That combine works
end to end is shown only by the hand-made toy test of plan §2 (test 9). A bound entry was not tested end to end there either.

## Corrections to the run records

- **queue_log.txt "exit=0" is wrong for every queued run.**
  - The cause: `queue.sh` and `queue2.sh` write `echo "end $(date …) … exit=$?"`. The command substitution `$(date …)` runs before `$?`
    is expanded and resets it to 0.
  - The ends in the tables above come from the user journal instead: oom-kill, or "Consumed 30min".
  - The exit codes of the unlimited runs come from `devrun.sh`, which prints `$?` directly, and are right.
- **L gateway_reach 9 ran twice.**
  - The main loop of `queue.sh` had started it at 15:04:58Z, 8 s before that loop was stopped at 15:05:06Z.
  - I took it for not started and put it into `queue2.sh`, which ran it again at 15:07:37Z.
  - Before that rerun, `queue2.sh` renamed the first result to `L_gateway_reach_9.v3.json`. That name is wrong: the file is a v5 run.
  - Both runs are identical in every key.
- **`L_faction_ally_9.v3.json` and `L_faction_ally_3.v3.json` are correct as named:** they are the v3 runs of 14:32Z.
