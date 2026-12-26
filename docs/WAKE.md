# Wake: answering questions to idle sessions

A question asked with `vi_ask` reaches a session only at its next action: delivery is pull-only. If the session is idle, the question
waits. The wake dispatcher (0.87.0) closes that gap without changing the live session:

- A local service on the machine where the sessions run notices a question to an idle (or ended) session.
- It starts **one** model turn in a **fork** of that session's own conversation: the fork has the session's context, and the live
  transcript is never written.
- The fork can only read the VI. It returns an answer or "review"; the service posts the answer with a one-time grant, marked
  *via wake*. The live session is told at its next action what was answered in its name.

Design and reasons: [DESIGN_VI_WAKE.md](DESIGN_VI_WAKE.md).

## Off by default

Two switches, both needed:

1. **The server:** config key `wake` = `"on"` (default `"off"`; anything else than `on` is off). The start-up log and `vi_stats` name
   the effective state, e.g. `Wake: off (config wake = "off", the default …)`.
2. **The machine:** `~/.config/vi-mcp/wake.json` (0600), written by `vi-mcp wake setup`. Without it the hook names no machine and
   reports no turn state, so nothing on this machine can be woken.

## Setup on a machine

```sh
vi-mcp wake setup --server https://HOST/vi-mcp \
  --claude "$(command -v claude)" --claude-token-file ~/.config/vi-mcp/token-claude-code \
  --sender 'claude-code=claude-code@coordinator,[wake]'
```

Then edit `~/.config/vi-mcp/wake.json`:

- `max_context_tokens`: the largest context (tokens at the session's last turn) that may be forked. **Unset, nothing is woken**
  (`context_too_large`, detail `limit_unset`).
- `senders`: per recipient instance, the senders that may wake its sessions, each with a `topic` that must appear in the first 300
  characters of the question:
  - `instance#conversation` — exactly that conversation;
  - `instance@alias` — whichever conversation holds that alias when it asks;
  - `instance` — only questions asked without a conversation.
- Codex: `clients.codex` with `token_file`, `executable`, optionally `codex_home`, and `mode`: `fork` (the recipient's own thread) or
  `dedicated` with `thread` (a registered thread of its own).

New sessions name the machine from then on (the hook reads `wake.json` at its first call). Start the service:

```sh
install -m 644 deploy/vi-wake.service ~/.config/systemd/user/vi-wake.service
systemctl --user daemon-reload && systemctl --user enable --now vi-wake.service
vi-mcp wake probe      # what the server would offer now, nothing claimed
vi-mcp wake status     # the local record of decisions
journalctl --user -u vi-wake.service -n 30
```

## When a session is woken

All of the following must hold; otherwise the question gets a named class and waits for the live session:

- it is addressed to one conversation (`#serial`) or one alias (`@name`) — a question to a whole instance has no single session;
- that session is registered on this machine and idle for at least 120 s (its hook reported the end of its turn and has sent nothing
  since), or it has ended;
- the sender is registered for the recipient, and the topic is in the first 300 characters;
- the question names no blind material, slot, push, release, deploy or approval (a fixed rule, before any model call);
- at most 6 wakes per machine and hour, at most one wake per question, ever;
- the session's context is within `max_context_tokens`.

The fork returns `review` when the question needs the user, an approval, an action, or knowledge it does not have; nothing is posted
then (`needs_session`). An answer that holds a credential is refused by the server (`answer_secret`), and only the class is reported.

## Every outcome is named

`vi_stats` counts the classes; `vi_object <question id>` shows each one in the question's change history (`wake: <class>`):

| Class | Meaning |
|---|---|
| `answered` | the fork's answer was posted (via wake) |
| `needs_session` | the fixed rule (`rule:<word>`) or the model (`model`) kept it for the live session |
| `answer_secret` | the answer held a credential; nothing posted |
| `not_addressed` | a question to the instance as a whole |
| `recipient_not_registered` / `recipient_state_unknown` / `recipient_busy` | no registered session / no turn report yet / working or idle for less than 120 s |
| `sender_not_registered` / `topic_missing` / `rate_limited` | the local rules |
| `context_too_large` | above `max_context_tokens`, or the limit is unset |
| `run_failed:<detail>` | `max_turns`, `timeout`, `invalid_output`, `exit_N`, `no_transcript`, `no_adapter`, … — nothing posted |
| `uncertain` | the answer's response was lost or the run was interrupted; never retried, check `vi_questions(id=…)` |
| `answered_meanwhile` / `expired` / `question_changed` | the question changed state before the answer |
| `wake_off` | the server's switch is off |

## What the fork may do

- **Claude Code:** `claude -p --resume <transcript> --fork-session --no-session-persistence --restricted --tools "" --strict-mcp-config
  --mcp-config <0600 file> --allowedTools mcp__vi-mcp__vi_recall,mcp__vi-mcp__vi_object,mcp__vi-mcp__vi_questions
  --permission-mode dontAsk --permission-prompts none --max-turns 12 --output-format json --json-schema <schema>`; the prompt on stdin.
- **Codex:** `codex app-server` with `--disable` for hooks, shell, web search, apps, plugins and the other agent features, and
  `-c mcp_servers.<name>.enabled=false` for every MCP server of the user's config except vi-mcp.
  - Then `thread/fork` with `ephemeral` and `excludeTurns`, sandbox `read-only`, approval `never`, and `turn/start` with an output
    schema. Approval requests are refused.
  - Verified on 26.12.2026: without these switches `codex app-server` started 4 child processes for a new thread (the user's stdio
    MCP servers), with them none.
- **The server:** the fork's MCP connection carries the grant's nonce (`X-VI-Wake`) and may call only `vi_recall`, `vi_object`,
  `vi_questions` and `vi_drilldown`; any other tool is refused with "wake run: read-only".
- Token and nonce never appear in a command line.

Cost: one model run per wake. The fork reads the session's whole context. Measured on 26.12.2026 (E6, design note §14) with
Claude Code 2.1.358 and codex-cli 0.169.0 on a Team login:

| Fork of | Input tokens | Output tokens | Cost | Turns |
|---|---|---|---|---|
| a Claude Code session of about 2.6 k tokens | 6,390 | 278 | $0.0721 | 2 |
| the same session, an injected question (ended `needs_session`) | 6,421 | 546 | $0.0423 | 2 |
| a Claude Code session of 85,497 tokens | 89,338 | 229 | $1.3707 | 2 |
| a Codex thread of about 10 k tokens | 37,125 | 105 | not reported by Codex | — |

The session's own turn that built the 85 k context cost $0.6794.
- **Hypothesis, not measured:** the fork pays about twice that because it writes the whole context to the prompt cache again (its
  tool set and output schema differ from the session's, so the cached prefix does not match).
- **Recommended:** `max_context_tokens` = 100,000. By a linear **estimate** from the table, that is about $1.5 per wake at most, and
  about $9 per hour at the limit of 6 wakes.
- **Shipped default: unset, so nothing is woken.** A long session above the limit stays with the normal delivery at its next action.

The client's own report (`total_cost_usd`, tokens) is stored with the answer and summed in `vi_stats`.
