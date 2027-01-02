# Runbook: Codex CLI writes and reviews the blind set `blind_z2h`

**Status: DRAFT, 2026-12-22 (date -u; written after 10:41:41Z, before the time of its commit).** Author: strand 72.
It is executed only after the coordinating session has checked it and written "verified".

This runbook is a copy of docs/Z2B_CODEX_RUNBOOK.md (the route by which blind_z2b was written on 2026-12-11). Only the set name, the
paths, the brief and the task counts change. The measured results of that route stay in Z2B_CODEX_RUNBOOK.md §1b–§1e. They are not
copied here, because they were measured for blind_z2b; the dry run of step 2 measures them again for this set.

**The decision (2026-12-22, coordinating session, with the user's yes to PREREG_Z2_W2N_HARD):**
- A fresh Codex CLI run is the author of blind_z2h, and two fresh Codex runs of the same kind are the reviewers, both in the strict
  form (step 5).
- Both run in a container with a fresh CODEX_HOME, with no VI hook and no MCP.
- Only the brief (docs/Z2H_AUTHOR_BRIEF.md, sha256 6a6bbdf822e7d2a8688458f70bece7c9cc9f24a4ad01bc1a0c7a7d7b82e4808f) goes to OpenAI.
  Its interface description is the brief's §2. Nothing internal is sent: no threshold, no stratum, no hypothesis, no result.
- The output is stored sealed with its sha256. Neither strand 72 nor the coordinating session reads the tasks before the run of
  PREREG_Z2_W2N_HARD has been counted.
- Strand 72 operates the tooling and reads no output beyond what §"No step prints task content" allows. The coordinating session
  freezes and seals the set with hashes only.
- The Codex version, the model and the timestamps (date -u) are logged.

The code is in research/symbolic_regression/z2h_codex/, a copy of z2b_codex/ with "z2b" → "z2h" in names and paths, the brief sha
and the strict-form line count (300 lines for 60 tasks) changed. events_meta.py, name_check.py and review_depth.py are byte-identical:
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
| Nothing internal reaches OpenAI | network: the container runs on the docker network `z2h-int`, created with `--internal`; its only proxy is the relay sidecar `egress:3128` (`egress_relay.py`), which alone gets the upstream proxy and forwards only `CONNECT host:443` to hosts equal to or ending in `.openai.com` or `.chatgpt.com`. Prompt = a fixed wrapper (in run_codex.sh) + the brief file; its sha256 is checked before each run, and the run stops on a mismatch. Mounts are only /work, /sealed and /codex. `--hostname author` (or review*), `--dns-search .`, and `--user` with no passwd entry. `shell_environment_policy.inherit=core` | the dry run: the names of the environment variables the agent's shell sees (no proxy variable among them); the lines of PID 1's environment that contain the upstream host string (must be 0); egress_probe.py, 9 cases (direct pypi.org and github.com fail; through the relay pypi.org, github.com, evilopenai.com, api.openai.com port 80 and a plain GET get 403; chatgpt.com:443 and auth.openai.com:443 get 200) |
| Version and model logged | `codex --version` from the image; the model is pinned with `-m` (default gpt-6.1-sol, effort high, as for blind_z2b). The run is not `--ephemeral`: before the throw-away CODEX_HOME is deleted, code reads only the distinct values of the keys "model" and "effort" from its session record (log line `session_record`) | runbook_log.txt: start, end (date -u), return code, version, pinned model, reported models, sha256 of the event log |
| Output sealed | author output in Z2H_DATA/author/work and the class file in Z2H_DATA/author/sealed; the event logs are stored unread; `seal` writes SHA256SUMS and makes the files read-only | SHA256SUMS goes to the coordinating session |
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
- `Z2H_DATA`: a data directory outside the repository, given by its real path;
- `BRIEF=docs/Z2H_AUTHOR_BRIEF.md`;
- optionally `CODEX_MODEL`, `CODEX_EFFORT` and `CODEX_VERSION`.

1. **`run_codex.sh build`:** builds the image z2h-codex:0.169.0 (node 22, Python 3, clingo 5.8.0, @openai/codex 0.169.0). The proxies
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
3. **`run_codex.sh author`:** the author run, at most 4 h. It runs only once: a second run is refused if Z2H_DATA/author exists.
   - The log gets start, end, return code, the metadata line, the relay counts and the sha256 of the event log.
   - Then, by code in two fresh copies without network: gen_tasks.py and check.py must both give rc 0, and both copies must reproduce
     blind_tasks.py and the class file byte for byte. Only return codes and equality are printed.
4. **`run_codex.sh names <old blind_tasks.py …>`:** the name check of brief §8.1, with blind_g8d1, g8e, g8f, g8h, blind_z2 and
   blind_z2b as the old sets.
   - It prints only the colliding names and their count.
   - If there are collisions, the collision JSON is the findings file of a fix run (step 6).
5. **`REVIEW_STRICT=1 run_codex.sh review 1`, then `REVIEW_STRICT=1 run_codex.sh review 2`:** two independent reviews of brief §8.2,
   each in a fresh directory with a fresh CODEX_HOME. Each reviewer gets `blind_tasks.py`, the sealed class file and a prompt with the
   brief's §3–§5, the §8.2 checklist and the strict form.
   - The strict form is one `CHECK <task> <check> OK|PROBLEM` line for each task and each of the 5 checks inert, class_label,
     name_leak, duplicate and gates: 300 lines for 60 tasks.
   - Its findings go to review.md, unread. Only `{"problems": n, "tasks_with_problems": m}` is printed.
   - review_depth.py, in the container without network, prints the coverage as integers. A review counts only with 300 of 300
     (task, check) pairs, 60 of 60 task ids, 5 check names and 0 unknown ids or names.
   - **Carried over from blind_z2b, approved there by the coordinating session:** the reviewer gets §3–§5 instead of "only §3", and the
     review is in the strict form. Here both reviews are strict from the start.
6. **If problems > 0, a review is incomplete, or there are name collisions: `run_codex.sh fix N <findings file>`.** This is a new
   author run with the brief, in the author's work directory. The findings file (review.md or the collision JSON) is copied in unread.
   - The author fixes only through the generator and records the change in the README.
   - Then steps 4 and 5 are repeated with the next numbers. **At most 3 rounds**; after that the coordinating session decides.
   - The delivered files are compared with delivered.sha256 before and after each review; a review must change nothing.
7. **`run_codex.sh seal`:** writes SHA256SUMS over the deliverables and the sealed class file, and makes them read-only.
   - The list goes to the coordinating session. It freezes the set with the sha256 of `blind_tasks.py` and of `classes_blind_z2h.json`
     (brief §8.3).
8. **The run of PREREG_Z2_W2N_HARD** uses the frozen `blind_tasks.py` by code, with `W2N_HARD_TASKS` pointing to a file of that sha256
   and `W2N_HARD_SET=z2h`.
   - The class file is opened only after the result has been counted.
   - The task file goes into the repository only after unsealing.

## 3. What goes where

| Data | Goes to | Never to |
|---|---|---|
| wrapper + brief (author, fix), wrapper + brief §3–§5 + strict form (review) | OpenAI, via Codex | — |
| the author's files, the event logs, review.md | Z2H_DATA, sealed | anyone's context, the VI, the repository before unsealing |
| sha256 values, counts, colliding names, version, model, timestamps | runbook_log.txt, the coordinating session, the VI status object | — |
| auth.json | a fresh CODEX_HOME per run (mode 600), deleted after the run | logs, the repository, output |
| the threshold N, the stratum, the hypothesis, any result | nowhere in this route | the author, the reviewers, OpenAI |
