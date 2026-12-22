# PREREG CT S2 — Amendment 2: scorer fix for non-ASCII programs (written 30.11.2026, before any code change)

Status: FROZEN once its sha256 is in PREREG_CT_S2_AMEND2.sha256 and committed. It amends PREREG_CT_S2.md (sha fb91be81…, commit
1764216c) and PREREG_CT_S2_AMEND1.md (sha 8b817188…, commit 706d30e7).
- Written 30.11.2026 from 12:40 UTC, after G:1 (arm G, seed 1) crashed in its evaluation. User decision relayed by the
  coordinator, ~11:13 UTC: "Nachtrag, dann neu werten" (option 2 of ~/Dev/data/ct-s2/G1_CRASH_20261130.md).
- Results known when this was written:
  - all seed-0 results;
  - D:1 complete;
  - for G:1, the per-test-set lines that finished before the crash (seen by the CT author in G_s1.out, not used).
  - GR:1 has been evaluating on the old code since 12:30:10 UTC.
- It changes one function of the frozen scorer, s2_score.solve(). No other code, data, hypothesis, analysis or run changes.

## What happened
- queue.log has `2026-11-30T11:07:50 end G:1 exit=1`. Training had finished (adapter 10:33 UTC). The evaluation aborted in
  clingo's Python logger callback: `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe2`, then
  `PANIC: exception in nothrow scope`.
- Cause, reproduced with clingo 5.8.3, the version in train_done.json `env.clingo`:
  - When a generated program has a non-ASCII character where the lexer does not accept it, clingo's syntax-error message quotes
    a single byte of that character.
  - The message is then not valid UTF-8. Decoding it inside the callback raises, and clingo aborts the process.
  - `except RuntimeError` in solve() never sees it.
- Probes, 30.11.2026 ~11:20 and ~12:38 UTC:
  - `a :- b → c.` aborts.
  - `answer(x) :- p(X), q(X) ≠ r.` aborts.
  - `answer(é).` aborts.
  - `a :- b. % → ok` parses; a comment is not lexed.
  - `a("é").` parses and solves; a string literal may hold UTF-8.
  - Without a Python logger, clingo raises a normal `RuntimeError: parsing failed` for `a :- b → c.` and does not abort.

## Rule (amended)
- A generated program with a non-ASCII character where clingo does not accept one is classed **`error`**: the syntax error that
  clingo itself reports. Such a place is outside a comment or a string literal.
- **Refinement of the relayed wording ("outside a comment"), disclosed:** a string literal may legally hold non-ASCII text (probe
  `a("é").` above). A plain ASCII check would therefore class some valid programs as errors. So the decision is left to clingo:
  - **Implementation:** a program that contains any non-ASCII character is passed to clingo **without the Python logger
    callback**. Every other program is handled exactly as before.
  - If clingo parses, grounds and solves it, scoring is unchanged.
  - If clingo fails, solve() returns `("error", line)`, as for every other clingo error. `line` is the first line of clingo's
    exception text (`parsing failed` for a lexer error), because the message that would crash the process is never read.
- **Consequence for GR's repair feedback:** for such a program, s2_score.report() says `clingo error: parsing failed`, without
  clingo's position text. Every other program gets the same feedback as before.
- **Scope:** all arms and all seeds.
- **Finished runs are unaffected:** a finished evaluation never met such a program, or it would have aborted. Their eval.json
  files stay as they are and are not re-scored.
- A unit test (test_s2_amend2.py) runs the five probe programs above against the amended solve(). It also checks that an ASCII
  program's results are unchanged:
  - a gold program;
  - a syntax error with its clingo message line.

## Runs
- **G:1 is evaluated again from its stored adapter** (runs/G_s1/adapter, written 10:33 UTC). No retraining. Command, the same image
  and mounts as run_ct_s2_3070.sh:
  `python s2.py eval --arm G --adapter runs/G_s1/adapter --data data --out runs/G_s1/eval.json`.
  - It runs only in a free RTX 3070 slot that the coordinator confirms, about 35–90 min, and never in the user's night booking
    21:30–06:00 UTC.
  - Its train_done.json stays; its sha256 lines are appended to runs/SHA256SUMS as the runner does.
  - Never pass G:1 to the runner again: it removes an unfinished run directory and retrains from scratch.
- **GR:1** is evaluating on the old code, by the coordinator's instruction not to touch the running queue. If it aborts the same
  way, it is evaluated again from its adapter like G:1, in a confirmed slot. If it finishes, it stands as it is: it never met
  the case.
- **D:2, G:2 and GR:2:** on the GPU host, the amended s2_score.py and the updated code.sha256 are put in place only with the
  coordinator's go:
  - **between** two runner processes. The runner checks code.sha256 once at queue start, and each evaluation is a new Python
    process that imports s2_score.py from disk.
  - **Both files together**, or Tuesday's runner refuses with HASH-MISMATCH.
- Any evaluation that ran on the old code and aborted this way is named and evaluated again from its adapter. None is dropped.

## Code
- s2_score.py changes only in solve().
- CODE_S2.sha256 gets the new s2_score.py hash; its other seven lines stay unchanged. Tests are not listed there, as before.
