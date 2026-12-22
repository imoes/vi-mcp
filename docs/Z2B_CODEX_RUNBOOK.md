# Runbook: Codex CLI writes and reviews the blind set `blind_z2b`

**Status: DRAFT, 2026-12-11 (date -u 11:13Z).** Author: strand 72. It is executed only after the coordinating session has checked it
and written "verified".

**The user's decision (sheet 11.12., item 5, relayed by the coordinating session):**
- Codex CLI is the author of blind_z2b, and a second Codex run of the same kind is the reviewer.
- Both run in a container with a fresh CODEX_HOME, with no VI hook and no MCP.
- Only the accepted brief (docs/Z2B_AUTHOR_BRIEF.md, commit 0b157774, sha256 64d902b5…) and its interface description go to OpenAI.
  The interface description is the brief's §2. Nothing internal is sent.
- The output is stored sealed with its sha256. Neither strand 72 nor the coordinating session reads the tasks before stage 2 has run.
- The Codex version, the model and the timestamps (date -u) are logged.

The code is in research/symbolic_regression/z2b_codex/:
- Dockerfile;
- run_codex.sh, the steps below;
- events_meta.py, metadata only from the event log;
- name_check.py, which prints only names that collide.

**No step prints task content.** What a person sees is limited to:
- sha256 values, file names and sizes;
- counts: event types, tokens, review problems, name collisions;
- the names that collide, which are already known from earlier sets.

## 1. Isolation, and how each part is checked

| Requirement | How | Checked by |
|---|---|---|
| No VI hook, no MCP, no user rules | a fresh CODEX_HOME per run, holding only a copy of auth.json (mode 600) and an empty config.toml; flags `--ignore-user-config --ignore-rules --ephemeral`; the container sees no host `~/.codex` (so no hooks.json and no AGENTS.md) | the dry run: events_meta.py counts lines containing "AGENTS.md", "hooks.json", "mcp_servers", "vi_recall" or "vi-mcp" (must be 0) and events of an "mcp" type (must be 0) |
| Nothing internal reaches OpenAI | network: §1d (internal docker network, egress relay with an allow list; the upstream proxy only in the relay); prompt = a fixed wrapper (in run_codex.sh) + the brief file. Its sha256 is checked before each run, and the run stops on a mismatch. Mounts are only /work, /sealed and /codex. `--hostname author` (or review*), `--dns-search .` (no internal search domain), and `--user` with no passwd entry (no user name). `shell_environment_policy.inherit=core`: the shell the agent runs gets no proxy variables, so the proxy's host name stays out | the dry run prints only the **names** of the environment variables the agent's shell sees, and none may be a proxy variable |
| Version and model logged | `codex --version` from the image; the model is pinned with `-m` (default gpt-6.1-sol, effort high, the same as the coordinator's Codex configuration). The `--json` stream of codex-cli 0.169.0 names no model (dry run 2026-12-11T11:17:49Z). Therefore the run is **not** `--ephemeral`: its session record stays in the throw-away CODEX_HOME, and before that directory is deleted, code reads only the distinct values of the keys "model" and "effort" (log line `session_record`) | runbook_log.txt: start, end (date -u), return code, version, pinned model, reported models, sha256 of the event log |
| Output sealed | author output in Z2B_DATA/author/work and the class file in Z2B_DATA/author/sealed; the event logs are stored unread; `seal` writes SHA256SUMS and makes the files read-only | SHA256SUMS goes to the coordinating session |
| No one reads the tasks | no step uses `cat` or prints the deliverables. The name check runs **in the container with `--network none`**, because importing blind_tasks.py executes code written by the author. The review result is read only as two integers | this runbook |

**Remaining limits (named):**
- Since §1d, the container reaches only OpenAI hosts on port 443, through the relay. The agent could still send data to those hosts,
  which is the same channel Codex itself uses.
- `--dangerously-bypass-approvals-and-sandbox` is used because the container is the sandbox. Codex's own sandbox (Landlock) does not
  reliably work inside Docker. **Hypothese, not tested here.**

## 1b. Dry run result (2026-12-11, date -u)

- **Run 1, 11:17:41Z–11:17:49Z:** rc 0, codex-cli 0.169.0.
  - Isolation flags all 0, mcp_events 0, errors 0.
  - The agent's shell saw only these variable names: CODEX_APPLY_PATCH_PRESERVE_LINE_ENDINGS, CODEX_CI, CODEX_SESSION_ID,
    CODEX_THREAD_ID, CODEX_TOOL_CALL_ID, CODEX_VERSION, COLORTERM, GH_PAGER, GIT_PAGER, HOME, LANG, LC_ALL, LC_CTYPE, NO_COLOR, PAGER,
    PATH, PWD, SHLVL, TERM, _. There is no proxy variable.
  - The stream reported no model. This led to the change of §1.
  - Events sha256 34ed8851….
- **Run 2, after the change, 11:18:15Z–11:18:25Z:** rc 0.
  - `session_record {"model": ["gpt-6.1-sol"], "effort": ["high"]}`, which equals the pinned values.
  - Isolation flags 0, and the same variable names as run 1.
  - No throw-away CODEX_HOME is left behind.
  - Events sha256 1f057207….

## 1c. Author attempt 1 was blocked by the environment (2026-12-11, date -u)

- **The run:** 11:19:42Z–11:23:34Z, rc 0, session_record gpt-6.1-sol / high, isolation flags 0, events sha256 a75438dd….
  - It wrote **no file** to work/ or sealed/.
  - Its final line, read on its own because no task content existed: "BLOCKED: Python cannot import clingo, pip is unavailable, and
    installation attempts time out; …".
- **Cause, checked:** Codex runs commands in a login shell. Debian's /etc/profile resets PATH for non-root users to
  /usr/local/bin:/usr/bin:…, so `python3` resolved to the system interpreter without clingo.
  - A symlink to the venv interpreter does not fix this, because the venv is lost; that was checked.
- **Fix:** the image puts wrapper scripts `python3` and `python` into /usr/local/bin, which exec /opt/py/bin/python3. The dry probe now
  also runs `python3 -c "import clingo"`.
  - Dry run 3 (11:24:53Z–11:25:05Z) still failed, with the symlink.
  - Dry run 4 (11:25:42Z–11:25:56Z) passed with the wrapper: rc 0, clingo 5.8.0, session_record gpt-6.1-sol / high, isolation flags 0,
    the same variable names, events sha256 cacfeffd…. The image id is 5ad192d4….
- **The attempt is kept, unread,** as Z2B_DATA/author_attempt1_blocked. A second author run needs the coordinating session's
  release, because run_codex.sh allows only one.
- **What went to OpenAI in attempt 1:** the wrapper and the brief, plus the outputs of the agent's own shell commands in the empty
  container, which were Python and pip errors. No internal data.

## 1d. Isolation gap found before attempt 2, and the egress relay (2026-12-11, date -u)

- **The finding:** the run container got the host's proxy variables through `docker run -e`. That put the proxy URL, including the
  internal proxy host name, into the environment of the container's PID 1. `/proc/1/environ` is readable by the agent's uid.
  - shell_environment_policy=core hid the variables from the agent's shell, but an agent that read /proc could have found the host name.
  - It could also have used the proxy to reach the internet.
  - Checked by starting a container with the same flags: https_proxy and http_proxy were present in /proc/1/environ.
- **No leak happened.** Code counted the event-log lines that contain the proxy host string: 0 in attempt 1 and 0 in dry runs 1–4.
  Attempt 1's pip calls timed out, which fits a shell without proxy variables and without a direct route out.
- **The isolation intended (the coordinating session's question):** the agent cannot fetch packages or code from the internet, and it
  never sees an internal name. Before the fix, this held only as long as the agent did not read /proc. After the fix it is enforced by
  the network.
- **Fix** (approved in principle by the coordinating session at 11:2xZ, before the code check):
  - The Codex container runs on the docker network `z2b-int`, created with `--internal`, so it has no route out. Its only proxy
    setting is `http://egress:3128`.
  - `egress:3128` is a relay sidecar (`egress_relay.py`) running from the same image. Only the sidecar gets the upstream proxy, as
    `UPSTREAM`.
  - The relay forwards only `CONNECT host:443` where the host equals or ends in `.openai.com` or `.chatgpt.com`, matched on a dot
    boundary. Everything else gets 403: other hosts, other ports and any method other than CONNECT.
  - The relay log holds only the date, ALLOW or DENY, and host:port. Its counts go into runbook_log.txt.
- **Dry run 5** (probes 11:28:37Z–11:28:47Z, Codex 11:28:48Z–11:29:09Z), all as expected:
  - Lines of PID 1's environment that contain the upstream host string: 0.
  - egress_probe.py, all 9 cases as expected:
    - direct pypi.org and direct github.com fail (no name resolution);
    - through the relay, pypi.org, github.com, evilopenai.com, api.openai.com on port 80 and a plain GET all get 403;
    - chatgpt.com:443 and auth.openai.com:443 get 200, so a token refresh would pass.
  - The Codex run: rc 0, clingo 5.8.0, session_record gpt-6.1-sol / high, isolation flags 0, no proxy variable among the shell's
    variable names, events sha256 8471048a….
  - Relay counts during the Codex run:
    - allowed: chatgpt.com:443 12 times and ab.chatgpt.com:443 once;
    - denied: 6, all to `*.oaiusercontent.com:443` (an OpenAI content host). The run completed without them, so they stay denied.

## 1e. Author attempt 2, the reviews and the seal (2026-12-11, date -u)

- **Author attempt 2** (11:30:44Z–11:39:59Z): rc 0, gpt-6.1-sol / high, final word DONE.
  - Relay: allowed chatgpt.com 34 times and ab.chatgpt.com once; 6 denied.
  - Events sha256 1f3728af….
  - Checks by code in two fresh copies without network: gen_tasks.py and check.py both give rc 0, and both copies reproduce
    blind_tasks.py and the class file byte for byte.
- **Name check:** 0 collisions against blind_g8d1, g8e, g8f, g8h and z2.
  - Disclosure: the check's output showed strand 72 four counts of distinct names (task 40, input 98, answer 44, helper 12). The
    coordinating session accepted this as harmless (runbook_log.txt).
- **Review 1** (11:43:27Z–11:46:17Z): problems 0, but the review was **short** (170 s, 1,902 reasoning tokens). That is named as a limit.
  Its review.md (f80bb60e…) is stored unread.
- **Named deviation** (the coordinating session, 11:46:44Z): a review 2 without a fix round, in the strict form. The form is one
  `CHECK <task> <check> OK|PROBLEM` line for each task and each of the 5 checks inert, class_label, name_leak, duplicate and gates.
  Depth is counted by code (review_depth.py, in the container without network, integers only).
- **Review 2** (11:47:27Z–11:51:41Z): rc 0, gpt-6.1-sol / high, 3,654 reasoning tokens.
  - Relay: allowed chatgpt.com 22 times and ab.chatgpt.com once; 6 denied.
  - Coverage complete: 200 of 200 (task, check) pairs; 40 of 40 task ids; 5 check names; 0 unknown ids or names.
  - 0 PROBLEM lines, and problems = 0.
  - review.md 7b9db8aa… is stored unread. Events sha256 36580af9….
- The 6 delivered files were unchanged before and after each review (sha256 check against delivered.sha256).
- **Seal** (11:51:51Z): SHA256SUMS sha256 e667c37f…, 6 files equal to the delivered list, all files read-only.
  - blind_tasks.py 1c01a047…, classes_blind_z2b.json 1b0a131b….
  - The coordinating session freezes the set with these two values.

## 2. Steps

Environment for every step:
- `Z2B_DATA`: a data directory outside the repository;
- `BRIEF=docs/Z2B_AUTHOR_BRIEF.md`;
- optionally `CODEX_MODEL`, `CODEX_EFFORT` and `CODEX_VERSION`.

1. **`run_codex.sh build`:** builds the image z2b-codex:0.169.0 (node 22, Python 3, clingo 5.8.0, @openai/codex 0.169.0). The proxies
   are passed only as build args. The image id is logged.
2. **`run_codex.sh dry`:** one call with the probe prompt (run `env | cut -d= -f1`). The prompt sends no task content.
   - **Pass condition:**
     - return code 0;
     - all isolation flags 0 and mcp_events 0;
     - the reported model equals the pinned model;
     - no proxy variable among the names.
   - **If any condition fails, stop.** The setup is fixed before the author run.
3. **`run_codex.sh author`:** the author run, at most 4 h. It runs only once: a second run is refused if Z2B_DATA/author exists.
   - The log gets start, end, return code, the metadata line and the sha256 of the event log.
4. **`run_codex.sh names <old blind_tasks.py …>`:** the name check of brief §8.1, with g8e, g8h and blind_z2 as the old sets.
   - It prints only the colliding names and their count.
   - If there are collisions, the collision JSON is the findings file of a fix run (step 6).
5. **`run_codex.sh review 1`:** the independent review of brief §8.2. It uses a fresh directory and a fresh CODEX_HOME. The reviewer
   gets `blind_tasks.py`, the sealed class file and a prompt with the brief's §3–§5 and the §8.2 checklist.
   - Its findings go to review.md, unread.
   - Only `{"problems": n, "tasks_with_problems": m}` is printed.
   - **Deviation from the brief, for the coordinating session to decide:** brief §8.2 says the reviewer gets "only §3". To judge
     "a class label that does not match the REFERENCE", "inert" and "duplicate shape", the reviewer needs:
     - the class definitions (§4.2);
     - the gates (§4.5);
     - the feature names (§5).

     I therefore propose §3–§5. All of it is text of the accepted brief, so nothing new goes to OpenAI.
   - **Named deviation, approved:** the coordinating session approved §3–§5 for the reviewer in its check of 6a15269b. Strand 72 received
     it before 2026-12-11T11:17:24Z by date -u. Correction: the time "~11:35Z" in that message was guessed, not read, as the
     coordinating session wrote itself; its own date -u bound is "before 11:18:46Z". run_codex.sh already sends §3–§5 (`section 3 6`).
6. **If problems > 0 or there are name collisions: `run_codex.sh fix N <findings file>`.** This is a new author run with the brief, in
   the author's work directory. The findings file (review.md or the collision JSON) is copied in unread.
   - The author fixes only through the generator and records the change in the README.
   - Then steps 4 and 5 are repeated with the next number. **At most 3 rounds**; after that the coordinating session decides.
7. **`run_codex.sh seal`:** writes SHA256SUMS over the deliverables and the sealed class file, and makes them read-only.
   - The list goes to the coordinating session. It freezes the set with the sha256 of `blind_tasks.py` and of `classes_blind_z2b.json`
     (brief §8.3).
8. **Stage 2** runs the binder on the frozen `blind_tasks.py` by code. That is the W2N preregistration §Stage 2 plus whatever the
   window test (docs/PREREG_Z2_W2N_WINDOW.md) brings back to the user.
   - The class file is opened only after the result has been counted.
   - The task file goes into the repository only after unsealing.

## 3. What goes where

| Data | Goes to | Never to |
|---|---|---|
| wrapper + brief (author, fix), wrapper + brief §3–§5 (review) | OpenAI, via Codex | — |
| the author's files, the event logs, review.md | Z2B_DATA, sealed | anyone's context, the VI, the repository before unsealing |
| sha256 values, counts, colliding names, version, model, timestamps | runbook_log.txt, the coordinating session, the VI status object | — |
| auth.json | a fresh CODEX_HOME per run (mode 600), deleted after the run | logs, the repository, output |
