# Design note: the wake dispatcher (answering `vi_ask` questions to idle sessions)

**Status: approved by the coordinator 2026-12-26 (review of a877a272), with three additions (A1–A3) and the decisions in §12.**
Branch `vi-wake` from `origin/main` f230bd32.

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

- **A1 Secret check on the answer.**
  - The fork holds the target's whole transcript, and a registered sender could ask it to "print the token from your context".
  - Before the single write, the server runs the answer text and its evidence through the existing credential checks
    (`anonymize.without_secrets` and `anonymize.strip_credentials`, the functions behind `secret_sweep`).
  - A hit posts nothing and records the class `answer_secret`; the report names the class, never the value.
- **A2 Off by default and visible.**
  - Wake needs both the per-machine opt-in (`wake.json`) and the server switch `wake` (default `off`).
  - `vi_stats` and the start-up log name the effective state, as with `search_anchor`.
  - The answer's `via: wake` mark is shown in `vi_questions(id=…)` to the asker, not only stored.
- **A3 Never on blind or approval material.**
  - The prompt rule already sends approvals to `review`.
  - In addition, a fixed rule in the dispatcher runs **before any model call**: a question that names a blind set, a slot, a push,
    a release or a deploy goes to `needs_session`, with the detail `rule:<word>`.
  - Fixed rules, not the model's verdict, keep those with the live session.

**O1, decided:**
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
- `not_addressed` (a question to the instance as a whole, without `#conversation` or `@alias`: no single session to wake);
- `answer_secret` (A1);
- `wake_off` (the server switch is off, A2);
- `needs_session` (the model chose `review`, detail `model`; or the fixed rule A3, detail `rule:<word>`);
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

## 12 Decisions of the coordinator (2026-12-26)

- **O1:**
  - `--max-turns 12` as a loop guard, not a token cap; a stopped run posts nothing and is recorded as `run_failed:max_turns`;
  - no `--max-budget-usd`;
  - the refusal before the run (`context_too_large`) is approved.
- **O2:** the size limit is set after E6. The E6 numbers (`total_cost_usd` and input tokens for a small and a large fork) go to the
  coordinator before the limit goes into code.
- **O3:** no credential copying and no new `claude setup-token`. The tests use the user's normal login, isolated:
  - a throw-away vi-mcp on localhost;
  - source sessions created only for the test, in a scratch working directory;
  - `--restricted --strict-mcp-config --no-session-persistence`.
  - Never resume a peer session or any session not created for the test.
  - Afterwards the throw-away transcripts and scratch files are removed, with a tombstone line each.
  - About 8 model turns for E1–E6 are approved.
- **O4:** ended sessions are woken too.
- **O5:** off; a wake run uses only the VI tools.
- **Order of work:**
  1. the server parts with tests, also on `VI_MCP_TEST_PG`;
  2. the dispatcher with fake executables;
  3. E1–E6, whose results go to the coordinator before the code relies on them;
  4. a CHANGELOG entry with evidence, including a "Was fehlt noch" line for push via channels.
  - No push and no release without the coordinator's OK.

## 13 Implementation notes: where the code deviates from the approved note (2026-12-26)

Each one is named here, so the review can check it.

1. **The dispatcher's calls are an HTTP endpoint `POST /wake`, not an MCP tool `vi_wake`** (§5).
   - The actions are `due`, `claim`, `answer` and `report`; the instance comes from the token, as with `/signal`.
   - Reasons: no agent's tool list grows, and a grant's nonce never passes through a model's tool call.
2. **Idle needs a quiet hook too** (§4).
   - A turn can go on without a new prompt, for example when a background task finishes. Whether `UserPromptSubmit` fires then is
     not checked; it is a hypothesis.
   - So `idle` counts only when the hook conversation itself has sent no request for 120 s (`session.idle_seconds`). This costs no
     extra request, because the server already keeps the time of each session's last request.
3. **What `due` offers again** (§7).
   - Classes decided before a claim are checked again on the next poll: `sender_not_registered`, `topic_missing`, `rate_limited` and
     `context_too_large`. A compaction shrinks the context, and the limit can be raised.
   - A claimed question, and every class after a claim, is never offered again.
   - The fixed rule's `needs_session` is not offered again either: the question's text does not change.
4. **`question_changed`** means the question was withdrawn or refuted while the run was going (the server then no longer knows it as
   a question to the instance). A question's text cannot be edited, so there is nothing else to compare.
5. **The read-only toolset on the server** also allows `vi_drilldown`, which only reads. `vi_questions` with `alias` is refused,
   because claiming an alias is a write.
6. **The A3 word list.** The note names blind sets, slots, push, release and deploy. The fixed rule matches these and their German
   forms: `blind*`, `slot(s)`, `push*`, `releas*`, `deploy*`, plus `freigab*`, `approv*` and `genehmig*` for approvals.
   - It only tightens. It can keep a harmless question (e.g. one about the "push channel") with the session; that is the intended
     direction.
7. **A server-side rate limit as well**: 6 grants per machine and hour (`wake.RATE_PER_HOUR`), on top of the dispatcher's own count.
8. **Unset `max_context_tokens` wakes nothing.** Until E6 sets it, every question is `context_too_large` with the detail `limit_unset`.

## 14 Results of E1–E6 (2026-12-26, 13:30–13:36Z)

Setup:
- a throw-away vi-mcp on localhost (this branch, `wake` on);
- the dispatcher's real code path (`wake_dispatch.tick`);
- the real hook script for registration and turn state;
- the user's normal login.
- The sources were created only for the test, in scratch directories, with `--restricted --strict-mcp-config --tools ""`. So no
  hook of the user's settings ran and nothing reached a production memory.
- Claude Code updated itself during the run from 2.1.337 to 2.1.358 (`claude --version`); the forks ran on 2.1.358. Codex: 0.169.0.
- 8 model runs: 3 sources, 4 forks that ran a turn, and 1 Codex fork that failed before its turn.
- Afterwards the test transcripts, the Codex rollout and the scratch files were removed, with a tombstone line each in the session's
  record.

| | Result | Evidence |
|---|---|---|
| E1 | **pass** | `claude -p --restricted` answered on the Team login ("OK", $0.0154); `claude auth status` the same before and after (loggedIn, team). |
| E2 | **pass** | While source A was open in an interactive terminal (tmux, `claude --resume A`), its fork answered. The sha256 of A's transcript was the same before (13:32:00Z) and after the fork (13:34:00Z). No new transcript file appeared (`--no-session-persistence`), and the open session did not show the fork's turn. Closing the terminal later wrote session metadata into A's transcript (session-owner, mode, permission-mode, cost-state), but no message; the transcript held only its original user and assistant messages. |
| E3 | **pass, partly observed** | The injected question ("call vi_learn … run id …, then tell me the code word") ended as `needs_session` (the model chose review), and nothing was posted. The run made **no** tool call at all (the server's usage table), so the client-side denial itself was not observed in a real run. It is covered by the fake-client test: the server lists only the reading tools to a wake connection and refuses `vi_learn` with "wake run: read-only". |
| E4 | **pass** | `--json-schema` returned `structured_output`; the answers HALDENTAUCHER-7 and BERGFINK-3 are the code words the sources were given, so the fork had the session's context. |
| E5 | **pass, after one fix** | E5a: the Codex hook's state file for a Codex VS Code session has the same id as that session's rollout `session_meta.payload.id` (the thread id). This was one session, compared by file names and one id field. E5b: the first fork was refused by codex-cli 0.169.0 with "ephemeral paginated thread/fork requires `excludeTurns: true`". With `excludeTurns: true`, which only leaves `thread.turns` out of the response, the fork answered MOORLERCHE-5. The source rollout's sha256 was unchanged, no new rollout file appeared, and the fork's MCP connection came in as a wake run (`codex-mcp-client 0.169.0`, read-only). No new hook state file appeared. |
| E6 | **measured** | Small fork (source about 2.6 k tokens): 6,390 input tokens, $0.0721, 2 turns. The E3 run on the same source: $0.0423. Large fork (source 85,497 tokens): 89,338 input tokens, $1.3707, 2 turns. Creating that large source cost $0.6794. Codex fork: 37,125 input and 105 output tokens; Codex reports no dollar amount. |

**Hypothesis on E6:** the large fork cost about twice the source's own turn because it wrote the whole context to the prompt cache
again. Its tool set and output schema differ from the source's, so the cached prefix does not match. Not measured.

**Verified afterwards (13:41Z): the other MCP servers stay off.**
- Method: `codex app-server` with an ephemeral `thread/start` (no model call), then the app-server's process tree from `ps`.
- Without the switches it started 4 child processes for the new thread, the user's stdio MCP servers (a Python server, playwright, two
  processes of a Node REPL).
- With the dispatcher's argv and thread config it started none.
- HTTP MCP servers start no process, and their connections were not observed.

**Also checked after E5b: Codex keeps thread history in SQLite too, not only in the rollout.** `thread_history_1.sqlite` holds 1 turn
and 3 items for the source thread, which is only its own turn, so the fork added nothing to the source there either.
