# Runbook: Codex CLI writes and reviews the blind set `blind_z2f`

**Status: verified by the coordinating session, 2027-01-01T23:31Z for build and dry run, and 2027-01-01T23:44:46Z (date -u when written) for the author run, names, reviews and seal.** Drafted 2027-01-01 (date -u; after 23:29:27Z). Author: strand 72.
It is executed only after the coordinating session has checked it and written "verified".

This runbook is a copy of docs/Z2H_CODEX_RUNBOOK.md (the route by which blind_z2h was written), which was itself a copy of
docs/Z2B_CODEX_RUNBOOK.md (the route of blind_z2b, 2026-12-11). Plan docs/PLAN_Z2_L3_GATE.md §6 allows changes only to the names,
the paths and the brief sha. The brief is docs/Z2B_AUTHOR_BRIEF.md, unchanged, as the goal's own definition: 40 tasks. The task
counts of the strict review follow from that brief (200 lines for 40 tasks). Three further lines change because the set and its
measurement are new: the old sets of the name check (step 4, blind_z2h added), the decision below, and step 8 (the measurement that
uses the set). The measured results of the earlier routes stay in their runbooks; the dry run of step 2 measures them again for this
set.

**The decision (2026-12-31 and 2027-01-01, coordinating session; the user's goal change of 2026-12-31; plan §6; development gate
passed and recounted, docs/RESULT_Z2_L3_GATE.md):**
- A fresh Codex CLI run is the author of blind_z2f, and two fresh Codex runs of the same kind are the reviewers, both in the strict
  form (step 5).
- Both run in a container with a fresh CODEX_HOME, with no VI hook and no MCP.
- Only the brief (docs/Z2B_AUTHOR_BRIEF.md, sha256 64d902b55fddacca700f345595d6421f7b1b33bb6cc3b54ef5c96d38763eb0a0) goes to OpenAI.
  Its interface description is the brief's §2. Nothing internal is sent: no criterion, no chance, no hypothesis, no result.
- The output is stored sealed with its sha256. Neither strand 72 nor the coordinating session reads the tasks before the closing
  measurement of plan §6 has been counted.
- Strand 72 operates the tooling and reads no output beyond what §"No step prints task content" allows. The coordinating session
  freezes and seals the set with hashes only.
- The Codex version, the model and the timestamps (date -u) are logged.

The code is in research/symbolic_regression/z2f_codex/, a copy of z2h_codex/ with "z2h" → "z2f" in names and paths, the brief sha
and the strict-form line count (200 lines for 40 tasks) changed. It equals z2b_codex/ byte for byte after the rename "z2f" → "z2b"
(same brief, same counts). events_meta.py, name_check.py and review_depth.py are byte-identical:
- Dockerfile;
- run_codex.sh, the steps below;
- egress_relay.py and egress_probe.py, the egress relay and its probe;
- events_meta.py, metadata only from the event log;
- name_check.py, which prints only names that collide;
- review_depth.py, which counts the coverage of a strict review as integers.

**No step prints task content.** What a person sees is limited to:
- sha256 values, file names and sizes;
- counts: event types, tokens, review problems, name collisions, distinct names;
- the names that collide, which are already known from earlier sets.

## 1. Isolation, and how each part is checked

| Requirement | How | Checked by |
|---|---|---|
| No VI hook, no MCP, no user rules | a fresh CODEX_HOME per run, holding only a copy of auth.json (mode 600) and an empty config.toml; flags `--ignore-user-config --ignore-rules`; the container sees no host `~/.codex` (so no hooks.json and no AGENTS.md) | the dry run: events_meta.py counts lines containing "AGENTS.md", "hooks.json", "mcp_servers", "vi_recall" or "vi-mcp" (must be 0) and events of an "mcp" type (must be 0) |
| Nothing internal reaches OpenAI | network: the container runs on the docker network `z2f-int`, created with `--internal`; its only proxy is the relay sidecar `egress:3128` (`egress_relay.py`), which alone gets the upstream proxy and forwards only `CONNECT host:443` to hosts equal to or ending in `.openai.com` or `.chatgpt.com`. Prompt = a fixed wrapper (in run_codex.sh) + the brief file; its sha256 is checked before each run, and the run stops on a mismatch. Mounts are only /work, /sealed and /codex. `--hostname author` (or review*), `--dns-search .`, and `--user` with no passwd entry. `shell_environment_policy.inherit=core` | the dry run: the names of the environment variables the agent's shell sees (no proxy variable among them); the lines of PID 1's environment that contain the upstream host string (must be 0); egress_probe.py, 9 cases (direct pypi.org and github.com fail; through the relay pypi.org, github.com, evilopenai.com, api.openai.com port 80 and a plain GET get 403; chatgpt.com:443 and auth.openai.com:443 get 200) |
| Version and model logged | `codex --version` from the image; the model is pinned with `-m` (default gpt-6.1-sol, effort high, as for blind_z2b). The run is not `--ephemeral`: before the throw-away CODEX_HOME is deleted, code reads only the distinct values of the keys "model" and "effort" from its session record (log line `session_record`) | runbook_log.txt: start, end (date -u), return code, version, pinned model, reported models, sha256 of the event log |
| Output sealed | author output in Z2F_DATA/author/work and the class file in Z2F_DATA/author/sealed; the event logs are stored unread; `seal` writes SHA256SUMS and makes the files read-only | SHA256SUMS goes to the coordinating session |
| No one reads the tasks | no step uses `cat` or prints the deliverables. The name check and review_depth.py run **in the container with `--network none`**, because importing blind_tasks.py executes code written by the author. The review result is read only as integers | this runbook |

**Remaining limits (named, as for blind_z2b):**
- The container reaches only OpenAI hosts on port 443, through the relay. The agent could still send data to those hosts, which is the
  same channel Codex itself uses.
- `--dangerously-bypass-approvals-and-sandbox` is used because the container is the sandbox. Codex's own sandbox (Landlock) does not
  reliably work inside Docker. **Hypothese, not tested here.**
- The model gpt-6.1-sol and codex-cli 0.169.0 were current on 2026-12-11. If either is no longer available, the dry run fails and
  strand 72 stops and asks the coordinating session; nothing is substituted silently.

## 2. Steps

Environment for every step:
- `Z2F_DATA`: a data directory outside the repository, given by its real path;
- `BRIEF=docs/Z2B_AUTHOR_BRIEF.md`;
- optionally `CODEX_MODEL`, `CODEX_EFFORT` and `CODEX_VERSION`.

**Login guard (coordinating session's conditions, 2027-01-01).** Every step except build runs through
`research/symbolic_regression/z2f_guard.sh <step …>`, which:
- refuses to start when the login file was last written more than 7 days ago. It uses the file's modification time only (on
  2027-01-01 it equalled the login's last refresh, 2026-12-26T06:35:41Z); a refresh inside the copy could invalidate the original.
  After the limit, the run waits until a normal Codex session has renewed the login.
- logs whether the login file's sha256 changed during the run (changed=yes|no, never the value). A change stops the route; the
  coordinating session is told.
- counts codex_home_* left in Z2F_DATA before and after every run, also after an abort (must be 0).

1. **`run_codex.sh build`:** builds the image z2f-codex:0.169.0 (node 22, Python 3, clingo 5.8.0, @openai/codex 0.169.0). The proxies
   are passed only as build args. The image id is logged.
2. **`run_codex.sh dry`:** the code probes (PID 1 environment, egress_probe.py) and one Codex call with the probe prompt (`env | cut -d=
   -f1` and `import clingo`). The prompt sends no task content.
   - **Pass condition:**
     - return code 0, clingo 5.8.x;
     - all isolation flags 0 and mcp_events 0;
     - PID 1 environment lines with the upstream host string 0, and all 9 egress cases as expected;
     - the reported model equals the pinned model;
     - no proxy variable among the names.
   - **If any condition fails, stop.** The setup is fixed, and the coordinating session told, before the author run.
3. **`run_codex.sh author`:** the author run, at most 4 h. It runs only once: a second run is refused if Z2F_DATA/author exists.
   - The log gets start, end, return code, the metadata line, the relay counts and the sha256 of the event log.
   - Then, by code in two fresh copies without network: gen_tasks.py and check.py must both give rc 0, and both copies must reproduce
     blind_tasks.py and the class file byte for byte. Only return codes and equality are printed.
4. **`run_codex.sh names <old blind_tasks.py …>`:** the name check of brief §8.1, with blind_g8d1, g8e, g8f, g8h, blind_z2,
   blind_z2b and blind_z2h as the old sets (blind_z2h is the one set added against the Z2H runbook: it is an earlier set now).
   - It prints only the colliding names and their count.
   - If there are collisions, the collision JSON is the findings file of a fix run (step 6).
5. **`REVIEW_STRICT=1 run_codex.sh review 1`, then `REVIEW_STRICT=1 run_codex.sh review 2`:** two independent reviews of brief §8.2,
   each in a fresh directory with a fresh CODEX_HOME. Each reviewer gets `blind_tasks.py`, the sealed class file and a prompt with the
   brief's §3–§5, the §8.2 checklist and the strict form.
   - The strict form is one `CHECK <task> <check> OK|PROBLEM` line for each task and each of the 5 checks inert, class_label,
     name_leak, duplicate and gates: 200 lines for 40 tasks.
   - Its findings go to review.md, unread. Only `{"problems": n, "tasks_with_problems": m}` is printed.
   - review_depth.py, in the container without network, prints the coverage as integers. A review counts only with 200 of 200
     (task, check) pairs, 40 of 40 task ids, 5 check names and 0 unknown ids or names.
   - **Carried over from blind_z2b, approved there by the coordinating session:** the reviewer gets §3–§5 instead of "only §3", and the
     review is in the strict form. Here both reviews are strict from the start.
6. **If problems > 0, a review is incomplete, or there are name collisions: `run_codex.sh fix N <findings file>`.** This is a new
   author run with the brief, in the author's work directory. The findings file (review.md or the collision JSON) is copied in unread.
   - The author fixes only through the generator and records the change in the README.
   - Then steps 4 and 5 are repeated with the next numbers. **At most 3 rounds**; after that the coordinating session decides.
   - The delivered files are compared with delivered.sha256 before and after each review; a review must change nothing.
7. **`run_codex.sh seal`:** writes SHA256SUMS over the deliverables and the sealed class file, and makes them read-only.
   - The list goes to the coordinating session. It freezes the set with the sha256 of `blind_tasks.py` and of `classes_blind_z2f.json`
     (brief §8.3).
8. **The closing measurement of plan §6** uses the frozen `blind_tasks.py` by code. Its job list is fixed before the set exists:
   - L3 and P, 400 jobs each (every task, seeds 0–9): `research/symbolic_regression/binder_g/w2n_l3_fresh.py`, with
     `W2N_Z2F_TASKS` pointing to a file of the frozen sha256 and `W2N_Z2F_SHA` set to that sha256. The driver refuses any other
     file and any count other than 40 tasks.
   - gp2 U, 400 jobs, by the stage-2 route unchanged: `W2N_HARD_TASKS=<same file> W2N_HARD_SET=z2f w2n_hard.py gp2prep GDIR`,
     then two workers of `w2n_stage2_gp2_run.sh GDIR <G8d-1 code dir> 2099-12-31T00:00`.
   - The class file is opened only after the result has been counted.
   - The task file goes into the repository only after unsealing.

## 3. What goes where

| Data | Goes to | Never to |
|---|---|---|
| wrapper + brief (author, fix), wrapper + brief §3–§5 + strict form (review) | OpenAI, via Codex | — |
| the author's files, the event logs, review.md | Z2F_DATA, sealed | anyone's context, the VI, the repository before unsealing |
| sha256 values, counts, colliding names, version, model, timestamps | runbook_log.txt, the coordinating session, the VI status object | — |
| auth.json | a fresh CODEX_HOME per run (mode 600), deleted after the run | logs, the repository, output |
| the criterion (35 of 40), the chance, the hypothesis, any result | nowhere in this route | the author, the reviewers, OpenAI |
