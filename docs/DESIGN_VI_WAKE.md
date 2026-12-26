# Design note: the wake dispatcher (answering `vi_ask` questions to idle sessions)

**Status: design for review, 2026-12-26. No code yet.** Branch `vi-wake` from `origin/main` f230bd32.

## 0 Why, and what is out of scope

Delivery of a question is pull-only:
- an idle session sees a question only at its next action (`vi_mcp/questions.py` `deliver()`, called from `vi_before`);
- on a Team plan today, neither Claude Code channels (the Owner has not enabled them) nor the MCP Events extension (it needs MCP
  2026-07-28 and a Pro/Max/Ultra plan) can push to a session.

The one path that works today: a local process notices a question to an idle session and starts **one** non-interactive model turn
that answers it.

Out of scope:
- push into a running session (channels, events): §9 follow-up;
- any action of the woken turn other than reading and answering.

## 1 Decisions in short

| # | Question | Decision |
|---|---|---|
| D1 | Who runs the model turn | A local user service `vi-mcp wake serve` on each machine where sessions run. The server keeps only the registry, the turn state and the grants. |
| D2 | Which context answers | A **fork** of the recipient's own conversation (`claude -p --resume <id> --fork-session`; Codex `thread/fork` with `ephemeral`). It never writes into the live transcript. A dedicated answer thread per agent (the draft's model) is the fallback mode. |
| D3 | When a session counts as idle | The hook's turn state: busy from `UserPromptSubmit` until `Stop`; then idle; `SessionEnd` makes it ended. It does not rely on timing alone. |
| D4 | How the answer stays bound to the question | A server-minted **wake grant**: one question, one target, one answer, with a TTL. The model gets **no write tool**. It returns structured output, and the dispatcher posts it with the grant. |
| D5 | Who may wake a session | Senders registered per recipient, plus the topic in the first 300 characters (as in the draft). Never `all`, `net:*`, quarantined or network questions. |
| D6 | When the model shall not answer | It returns `decision: "review"` (needs the session, an approval or an action). The question stays open for the live session, and the reason is recorded. |

## 2 Facts this design rests on (checked 2026-12-26, `date -u` 13:09Z)

- **Two writers on one transcript lose messages.**
  - The sessions doc (https://code.claude.com/docs/en/sessions, "Branch a session") says: "If you resume the same session in two
    terminals or two `claude -p` runs at the same time, both write to one transcript. When you resume that session later, messages
    from one of them can be missing. To keep both conversations, add `--fork-session` to each `claude` command."
  - The brief's hypothesis (b) is therefore documented. Plain `--resume` of a live session is ruled out.
- **Local Claude Code is 2.1.337.** `claude --help` lists these flags:
  - `--fork-session`, `--resume` (an id, or per the cli-reference a `.jsonl` path);
  - `--permission-mode` (… `dontAsk` …), `--permission-prompts host|none`;
  - `--tools` ("" = no built-in tools), `--allowedTools`, `--disallowedTools`;
  - `--restricted` (no code-running tools and no WebFetch; ignores the user, project and local settings files);
  - `--strict-mcp-config`, `--mcp-config <file>`, `--json-schema`, `--no-session-persistence`, `--max-budget-usd`, `--bare`.
- **What these flags do, per the docs:**
  - `--bare` reads only `ANTHROPIC_API_KEY` or an apiKeyHelper ("OAuth and keychain are never read"), so it is unusable on the
    Team OAuth login.
  - `--tools`, `--allowedTools` and `--disallowedTools` must be passed again on every resume; Claude Code does not restore them
    (sessions doc).
  - With `dontAsk`, "Calls to tools you didn't list run if they need no approval" (https://code.claude.com/docs/en/headless).
    So the toolset is set with `--tools` plus `--allowedTools`, not with `--allowedTools` alone.
- **The hook and the server.**
  - The hook already sends the Claude `session_id` at `initialize`, as `clientInfo.claude_session` (`hook/vi_hook.py:263-267`).
    The server does not store it today: `vi_mcp/server.py:129-132` reads only `name`, `version` and `cwd`.
  - The hook already handles `UserPromptSubmit`, `Stop` and `SessionEnd` (`hook/vi_hook.py:4-18`).
- **Answering is bound to the session.**
  - `answer_question` refuses an answer from another conversation when the question is bound to a conversation (`#`) or an alias
    (`@`) whose session is still open (`vi_mcp/questions.py:294-298`).
  - `same_session` holds only for the hook conversation and the agent conversations paired with it, a pairing kept in memory
    (`vi_mcp/session.py:96-213`).
  - So a `-p` run, which opens a new MCP connection, is a stranger to the server. This is the brief's problem (c).
- **Codex 0.169.0.** `codex app-server generate-json-schema` (v2) has:
  - `thread/fork` with `ephemeral` and `lastTurnId` ("the referenced turn cannot be in progress");
  - `turn/start` with `outputSchema`, `sandboxPolicy` and `approvalPolicy`;
  - `ThreadStatus` with exactly four states: `notLoaded | idle | systemError | active`.

## 3 Registration (brief 3a)

Opt-in per machine: `vi-mcp wake setup`, which writes `~/.config/vi-mcp/wake.json` (0600).
- It holds a random machine id (`wake_host`), the list of local clients the service may start (`claude`, `codex`), and the
  registered senders per recipient.
- Nothing is woken without this file.

What the hook adds, without a new hook event:
1. `initialize` additionally sends `wake_host` when the file exists.
2. The server stores `claude_session` (an opaque UUID) and `wake_host` on the hook's conversation object. It stores no paths: the
   transcript is found locally by the dispatcher, with the hook's `transcript_path` in a private state file as the first choice.
3. **Turn state:**
   - `UserPromptSubmit` → `busy`;
   - `Stop` → `idle`, but only when the hook does not hold the turn itself (`stop_hook_active` or its own block → stays `busy`);
   - `SessionEnd` → `ended`.
   - It is sent in the existing `/signal` call, with a new kind `turn` and no text.
   - The server keeps the state on the session root (`session.root`), so every paired agent conversation shares it.

Codex:
- The hook runs with `--codex` and already announces `codex-hook`.
- Whether the Codex hook's `session_id` equals the app-server `threadId` is **hypothesis H5**, test E5.
- Until E5 passes, Codex recipients use the fallback mode: a dedicated registered thread, as in the draft.

## 4 Idle and the trigger (brief 1)

A question is **wakeable** when all of the following hold. Otherwise it gets a named skip reason (§7).
- state `open|delivered`, not expired, mode not quarantine;
- `to` is an instance, never `all` or `net:*`;
- the recipient is a registered session (§3) on a `wake_host` with a running dispatcher (heartbeat ≤ 5 min);
- the sender is registered for that recipient, and the topic is in the first 300 characters (§6);
- the recipient's turn state is `idle` for ≥ 120 s (the same window as `ALIAS_IDLE_S`), or `ended`;
- no earlier wake grant exists for this question (at most one per question, ever).

The cases are exhaustive:
- **busy:** the live session gets the question from its own hook at its next action, so no wake is needed. Skip reason
  `recipient_busy`, re-checked every round.
- **idle:** wake.
- **ended:** wake the transcript (a fork of an ended session has no concurrency at all). The question is answerable by any
  conversation of the instance anyway (`_target_ended`).
- **unknown** (no turn state yet, e.g. a session from before the hook update): `recipient_state_unknown`, no wake.

## 5 Binding the answer: the wake grant (brief 3c)

1. The dispatcher asks the server for wakeable questions: a new tool `vi_wake(action="due")` for the instance's token. It returns
   only questions to sessions on its own `wake_host`.
2. `vi_wake(action="claim", id)` creates a grant: `{question id, target root conversation, nonce hash, expires +15 min, uses 1}`.
   - It is stored in the database, so it survives a server restart.
   - The question's change log records "wake claimed by <wake_host>".
   - A second claim is refused with its reason.
3. The dispatcher starts the model turn (§8). That run's MCP connection sends the header `X-VI-Wake: <nonce>`.
   - The server marks that conversation `wake_of = <target root>`, `wake_question = <qid>`, **read-only**: every writing tool is
     refused there with the reason "wake run: read-only".
   - This is defence in depth on top of the client-side toolset.
   - The model can read the memory (`vi_recall`, `vi_object`, `vi_questions(id=)`) but cannot learn, ask or answer.
4. The model returns JSON (`--json-schema` / `outputSchema`): `{decision: reply|review, text, evidence}`.
5. The dispatcher re-reads the question. If it is still open, from the same sender, with the same text, it calls
   `vi_wake(action="answer", id, nonce, text, evidence)`.
   - The server accepts exactly this one answer for this one question.
   - The answer entry carries `conversation = <target root>`, `via = "wake"` and the fork's cost. It is therefore the target
     session's answer, marked as automatic.
6. The live session is told at its next `vi_before`: "your wake run answered [question:…] in your name: <first 400 characters>".
   Nothing is said in its name without it learning so.

Why no write tool for the model:
- a question is untrusted text;
- with only read tools, an injected "now vi_learn X / vi_ask Y" cannot act;
- the dispatcher checks length, decision and the open state before the single write (as the draft does).

## 6 Safety (brief 4)

- **Senders.**
  - A sender is registered per recipient in `wake.json` as `<instance>@<alias>` or `<instance>#<conversation>`.
  - The server asserts the sender: the instance from the token, the conversation from the server.
  - Named limit: every session of one instance shares one token, and an alias passes to another session after 120 s idle
    (`questions.py:49`). So the sender list guards against other instances and the network, **not** against another session of the
    same instance. Within one instance, the topic rule and `review` are the guard.
- **Toolset, Claude:**
  - `--restricted --tools "" --strict-mcp-config --mcp-config <0600 file>`;
  - `--allowedTools mcp__vi-mcp__vi_recall,mcp__vi-mcp__vi_object,mcp__vi-mcp__vi_questions`;
  - `--permission-mode dontAsk --permission-prompts none`;
  - plus the server-side read-only mark.
  - The MCP config file holds the token and the nonce. It is never in argv, which `ps` would show, and it is deleted after the run.
- **Toolset, Codex:**
  - `sandbox: read-only`, `approvalPolicy: never`;
  - only the vi-mcp MCP server, with the wake header;
  - shell, plugins, apps, hooks and web search disabled (the draft's list).
- **Only the same question:** the grant is per question; a different id is refused.
- **No approvals by wake:**
  - the prompt says that anything needing an approval, an action, or context the fork does not have is `review`;
  - `review` posts nothing. The question stays open for the live session, and the dispatcher records `needs_session`.
  - This keeps the coordinator rule intact: approvals come from the coordinator session, never from a woken fork.
- **Rate and cost:**
  - at most 6 wakes per hour per machine and 1 per question (the draft's numbers);
  - the cost of each wake is recorded from the client's own report (`total_cost_usd` in Claude's JSON result, token usage in
    Codex `turn/completed`) and counted in `vi_stats`.
- **Loop guard:** a wake run cannot ask, so an answer can never trigger another wake.

**Open for the coordinator (O1):**
- `--max-turns` and `--max-budget-usd` both stop a run mid-way.
- The user's rule forbids token caps, because a cut-off output is useless.
- Proposal:
  - `--max-turns 12` as a loop guard;
  - no dollar cap, but a refusal **before** the run when the transcript to fork is above a size limit (reason `context_too_large`;
    the limit is set in O2 after measurement E6);
  - a run stopped by either posts nothing and is recorded with its reason, never a partial answer.

## 7 Nothing disappears silently

Every question the dispatcher sees ends in exactly one named class. It is stored server-side on the question's change log and in the
dispatcher's private SQLite, and `vi_stats` counts it:

- `answered`;
- `needs_session` (the model chose `review`);
- `recipient_busy` (re-checked);
- `recipient_state_unknown`;
- `recipient_not_registered`;
- `sender_not_registered`;
- `topic_missing`;
- `rate_limited` (re-checked);
- `context_too_large`;
- `answered_meanwhile`;
- `question_changed`;
- `expired`;
- `run_failed:<class>` (exit code, max turns, schema-invalid output);
- `uncertain`: a lost response after a possible write. It is never retried automatically, as in the draft, and a person looks at
  `vi_questions(id=…)`.

## 8 Adapters (brief 2)

**Claude Code**:
```
claude -p --resume <transcript.jsonl or session id> --fork-session --no-session-persistence \
  --restricted --tools "" --strict-mcp-config --mcp-config <tmp 0600> \
  --allowedTools mcp__vi-mcp__vi_recall,mcp__vi-mcp__vi_object,mcp__vi-mcp__vi_questions \
  --permission-mode dontAsk --permission-prompts none --max-turns 12 \
  --output-format json --json-schema '<reply/review schema>'
```
The prompt goes on stdin, never in argv. It holds the question as data, the decision rule of §6 and "answer in the sender's
language". The working directory is the session's own, so the resume finds its transcript.

**Codex** (app-server over stdio, one process per wake):
- `initialize`, then `thread/fork {threadId, ephemeral: true, sandbox: read-only, approvalPolicy: never, config: {mcp_servers: vi-mcp + header}}`;
- then `turn/start {threadId: <fork>, input, outputSchema}`;
- wait for `turn/completed`.
- Fallback, until E5: the draft's dedicated thread via `codex exec resume --json --output-schema`.

**From the existing draft** (`docs/VI_WAKE.md`, `scripts/vi_wake.py`, `deploy/vi-wake.service`, `tests/test_vi_wake.py`; untracked
in the main checkout, mtime 2026-12-22, author unknown, not written by this session):

| Taken over | Changed |
|---|---|
| the private state database | Codex-only → one adapter per client |
| atomic claim | a dedicated thread → a fork of the recipient's own thread, the dedicated thread kept as the fallback |
| `uncertain` never retried | a sender list on one machine → the server-side registry and the grant |
| process lock | a script in `scripts/` → the module `vi_mcp/wake.py` and the command `vi-mcp wake` |
| 6 wakes per hour | the unit file `deploy/vi-wake.service` (packaged) |
| re-read the question before answering | |
| structured reply/review | |
| systemd hardening | |

## 9 Experiments before the code relies on them

All of them run in an isolated `CLAUDE_CONFIG_DIR` / `CODEX_HOME` against a throw-away vi-mcp on localhost, never against live
sessions or production. E1, E2, E5 and E6 need real model turns, so they cost money; each is one or two turns.

| | Hypothesis | Pass criterion |
|---|---|---|
| E1 | `--restricted` in `-p` keeps the OAuth login (it ignores settings files, not credentials) | the run answers; `claude auth status` unchanged |
| E2 | `--resume <jsonl> --fork-session --no-session-persistence` is accepted while the source session is open in a terminal | the source transcript's sha256 is identical before and after; the fork's answer is in the JSON result; no new transcript file |
| E3 | with `dontAsk`, `--tools ""` and the `--allowedTools` list, a call to `vi_learn` is denied, and the read tools run | a deny with its reason in the result, reads present |
| E4 | `--json-schema` returns the object in the JSON result | schema-valid `structured_output` |
| E5 | the Codex hook's `session_id` equals the `threadId`; `thread/fork ephemeral` leaves the source rollout unchanged | ids equal; sha256 unchanged |
| E6 | the cost of a wake on a large context | `total_cost_usd` and input tokens for forks of a small and a large transcript; this sets the O2 limit |

Isolated tests need a login inside the isolated config dir. **Open (O3):** a separate `claude setup-token` login for the tests, or
copying credentials. I would not copy them without the user's yes.

## 10 Tests in the repository (no model calls)

- **Server:**
  - registry and turn state on `session.root`;
  - exactly the wakeable classes of §4;
  - claim once;
  - grant TTL, one use, wrong question refused;
  - read-only enforcement for a wake conversation;
  - the answer carries `via: wake` and the target conversation;
  - the notice to the live session;
  - every skip reason counted.
  - Also with `VI_MCP_TEST_PG`.
- **Dispatcher:**
  - fake `claude` and `codex` executables that print recorded JSON;
  - argv never contains the token, the nonce or the question;
  - review → nothing posted;
  - a changed question → `question_changed`;
  - a lost response → `uncertain`, not retried;
  - the rate limit.
- **Hook:** the turn-state transitions, including `stop_hook_active`.

## 11 Follow-up: push once channels are enabled

- When the Owner enables channels, re-run the `--channel` end-to-end check (`docs/PUSH.md` §5).
- `allowedChannelPlugins` lists **plugins** only. Without `--dangerously-load-development-channels` (interactive only), vi-mcp
  needs its served Claude plugin (0.71.0) to start `vi-mcp stdio --channel` as a channel server, because channels are stdio only.
- With push in place, an idle interactive session is reached directly, and the wake path stays for ended sessions and Codex.

## 12 Open decisions for the coordinator

- **O1:** loop and cost bounds (§6): `--max-turns 12`, no dollar cap, a pre-run size refusal.
- **O2:** the size limit, after E6.
- **O3:** the login for the isolated tests.
- **O4:** whether `ended` sessions are woken at all, or only idle ones. Proposal: yes; it is the safest case.
- **O5:** whether a woken fork may read files of the session's working directory (`--tools "Read,Grep,Glob"`, read-only) for
  questions about code. Proposal: off at first, so the run uses the VI only.
