"""Generates docs/REFERENCE.md from the code (0.54.0) — every MCP tool with every parameter, the command line, both configuration files,
the configuration catalogue, environment variables, HTTP endpoints and modules.

  python3 scripts/gen_reference.py           write docs/REFERENCE.md
  python3 scripts/gen_reference.py --check   exit 1 if docs/REFERENCE.md is not what the code says, or something has no description

What the code cannot say by itself (what a config key means, what an environment variable does) is written in the tables below; the
check fails when the code has a key, field, variable or endpoint that is missing here — a gap shows up in the test, not with a user.
"""
from __future__ import annotations

import argparse
import contextlib
import glob
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vi_mcp import api_en, config, configure, net_cli, net_service, tools  # noqa: E402

OUT = ROOT / "docs" / "REFERENCE.md"

#: config.json — what each key means (English since 0.51.0; the German names of older files in brackets are still read)
CONFIG_KEYS = {
    "bind": ("`\"127.0.0.1\"`", "Address(es) the server listens on: one string or a list, e.g. `[\"127.0.0.1\", \"172.19.0.1\"]` for a Docker gateway."),
    "port": ("`8765`", "TCP port of the MCP server (HTTP; TLS comes from a reverse proxy). `vi-mcp port N` changes it."),
    "db": ("`~/.local/share/vi-mcp/vi.db`", "The memory: an SQLite file on a local file system, or (0.50.0) a `postgresql://` URL without password — see OPERATIONS, PostgreSQL."),
    "instances": ("—", "[`instanzen`] Who may connect: `{name: {token_sha256, reflexes, release, human, family}}` — `reflexes` [`reflexe`] may write reflexes, `release` [`freigabe`] may release sensitive imports, `human` [`mensch`] may send user signals, `family` [`familie`] the model family (independent lines). Without an instance the server does not start."),
    "ttl": ("`{}` (120 s each)", "Validity of remembered tool answers per tool in seconds (at most 3600)."),
    "origins": ("localhost", "Allowed `Origin` headers for browser clients; requests without Origin are allowed."),
    "embed": ("—", "Embedding service `{url, token, model}` [`modell`]: OpenAI-compatible `/v1/embeddings` for vectors (semantic search). `vi-mcp embed setup` sets it."),
    "rerank": ("—", "Cross-encoder `{url, token, model}` (0.57.0): OpenAI/Jina-style `/v1/rerank`; `vi_recall` orders its best 30 hybrid hits by it. Off without it — measured: MRR 0.75 → 0.82, but ~2.3 s per search instead of ~0.65 s. `vi-mcp embed setup` sets it to the own service `vi-rerank` (0.60.0) when 30 documents take ≤ 5 s."),
    "hold_back": ("0.05", "Share of the actions with hints whose hints are held back at random (0.61.0, at most 0.25; 0 = off) — `vi_stats` C and the daily measurement compare them with the rest: the causal total effect of hints."),
    "feedback_nudge_off": ("0.2", "Share of conversations in which the feedback request under the hints is left out (0.68.0, at most 0.5; 0 = always ask) — `vi_stats` C compares feedback and success of both arms: the A/B test of asking."),
    "use_rate_share": ("0.0", "Share of conversations whose hints are ranked by the agents' use rate per hint instead of the bandit (Z7, at most 0.5; 0 = off) — the A/B test of `use_rate.py`; every decision logs `before.use_rate_arm` and the candidates' `before.use_rate_scores`."),
    "search_anchor": ("`\"auto\"`", "`auto` | `on` | `off` | `ab` (0.72.0): `vi_recall` places the documentation page whose title names a host of the question, followed by the page of a host that page mentions, among the first hits (goal Z6: both pages in the top 4 for 81.1 % instead of 6.4 % of 846 test questions). `auto` is on exactly when the offline gate shipped with the release passed (`anchor.GATE`; vi_stats and the start-up log name it); `off` switches it off (config and restart), `on` forces it. Anchor and hop pass the search's filter and visibility; the search note names them. `ab` gives it to a share of conversations (`search_anchor_share`). Unknown values are `off`."),
    "machine_hints_off_for": ("[]", "Instance names (a list) whose hints before an action leave out what the server wrote itself — solutions from episodes, repeated-error rules, other sleep products, author instance `vi`; imports, network knowledge and pages stay (Z7k, 0.84.0). The next candidates move up; each action logs `machine_left_out` and the hint line counts them. Error hints after a failure and the prompt context are unchanged. Anything but a list of names is off."),
    "order_shuffle": ("0.0", "Share of actions (at most 0.5) that show their ≥ 2 hints in uniformly random order (Z7g, 0.74.0) — only the order changes, never the set; held-back actions are never shuffled. The decision logs `order` {arm, probability, ranked ids, permutation} and `exploration_id`, so position bias in declared use can be measured apart from the ranker (Joachims et al. 2017). 0 = off: the coin is never drawn."),
    "withhold": ("0.0", "Share (at most 0.25) with which each would-be shown hint of an eligible action that was not held back as a whole is withheld on its own independent coin (Z19 Phase 1, PREREG_Z19_PHASE1). Hints tagged `topic:requirement` (the user's rules) get no coin. The decision logs `withhold_probability`, `withhold_coins`, `withheld` and `withhold_exempt`. A value outside [0, 0.25] is off; 0 = off: no coin is drawn. Monitor: `scripts/z19_phase1_monitor.py`."),
    "router_infra_exclusion": ("`\"on\"`", "`on` | `off` (0.74.0): failed actions whose error carries the model client's exception class (`LLMInvocationError`) or a provider quota refusal are classified (quota, method, server, timeout, connection; `request` for HTTP 400 or context length and `auth` for 401/403 are never left out) and counted per class and instance in `vi_model` and `vi_stats`; the classes in `router_infra_classes` are left out of the router's labels. The experience and its `ok:` tag are never changed. `off` trains exactly as before 0.74.0."),
    "router_infra_classes": ("`[\"quota\", \"method\"]`", "The provider classes left out of the router's TRAINING labels (0.74.0): the user's decision of 01.12.2026 — quota (402) and method (405); server (5xx) stays in as a sensitivity class. The causal effects (hold-back, exploration) are not filtered by it: their unfiltered value is the primary one, the filtered value is shown beside it. `[]` leaves nothing out. `vi-mcp`'s `scripts/infra_check.py` counts the classes and runs the arm check on a database copy."),
    "inventory_rules": ("`\"off\"`", "`off` | `shadow` (Z13 stage A): the inventory rule path beside `vi_recall`. With `shadow`, a logged search (not `reinforce=false`) whose words carry a type cue (how many, guests, containers, unit/service, image, agree, OS — English and German) and name a host or image of the `label:kb-inventar` pages the asker may see becomes a candidate: the server's own model (`classify`, else `llm`; temperature 0, thinking off, no token cap, a GBNF grammar per request) writes one goal atom, clingo answers over the facts of those pages (`vi_mcp/rules/inventory.lp`), and the outcome is stored in table `inventory_shadow` with exactly one named state (answered, incomplete, both, unknown_entity, ambiguous_entity, no_goal; skipped_cap, skipped_sample, no_model, no_solver, model_error), the goal's arguments as page ids, and the id of its `search_log` row — never the question text. The caller's answer is the same as with `off`; `vi_stats` E (Search) shows candidates, model calls, the cap and the states. `auto` (Z13 stage C): the same candidates get the rule answer first, then the same hits — the state that passed Z13-6 (translator LVc, `inventory_lvc.py`, byte copies of the research runner; 4 wrong goals of 599, CP 1.52 %; coverage 218/403), and only with the pinned model of `inventory_model`. Any other state (not_pinned, skipped_cap, grammar_off, no_final, goal_none, check_different, incomplete, both, unknown_entity, ambiguous_entity, invalid, …) adds one line naming it before the unchanged hits; no named state is an answer. Unknown values are `off`."),
    "inventory_model": ("`null`", "With `inventory_rules: auto`, the rule path's own model: `{url, token, model, expect}`. Before a model call the endpoint's `/v1/models` must report the id in `expect` (re-read at most hourly); otherwise the state is `not_pinned` and the search answers alone. The start-up line and `vi_stats` E name the check's state and the llama.cpp build (`/props` build_info)."),
    "inventory_rules_daily_max": ("50", "With `inventory_rules: shadow`, at most this many model calls per UTC day and server (Z13 stage A); a candidate beyond it is recorded as `skipped_cap`. `0` makes no model call."),
    "inventory_rules_share": ("1.0", "With `inventory_rules: shadow`, the share of candidate questions that are run while under the cap (Z13 stage A, 0 to 1); the others are recorded as `skipped_sample`."),
    "logic_path": ("\"off\"", "`off` | `on` (VI logic path): `vi_machine` instruction `ask.inventory QUESTION` — the question becomes one goal atom (`logic_translator`), clingo answers over the facts of the `label:kb-inventar` pages the asker may see (`vi_mcp/rules/inventory.lp`), and the reply carries exactly one named state, a value only when `answered`, and the derivation (pages per answer element). The page set is pinned by one digest in the machine; a changed set is `incomplete`/`world_changed` until `payload.refresh: true`. Default off until the Z13 gate (PLAN_Z13_IN_VI §8a) has passed; when on, every reply says it is unvalidated on production phrasing. Unknown values are `off`."),
    "logic_translator": ("\"parser\"", "With `logic_path: on`: `parser` (the Z13-2 question templates, `vi_mcp/rules/inventory_templates.json`; 490/490 exact and 0 wrong on the frozen Z13-2 test items — only template phrasings parse, anything else is `no_goal`/`no_template_match`) | `large` (the server's own model under a grammar; unmeasured on production phrasing, said in every reply) | `small` (refused as `translator_unavailable`: RESULT_Z3F_Z13 CANNOT REPLACE). Never a fallback from one translator to another."),
    "gate_stage": ("`\"off\"`", "`off` | `shadow` | `randomised` (Z7i, `gate.py`, gate-v1): the abstention gate on the hints before an action — a place of the ungated hint list is shown iff (G1 specific ∧ G2 lower80 ≥ τ) ∨ G3 strong match, and a removed place stays empty. `shadow`: every conversation is control, the verdict is only logged (`before.gate`), the hints shown are those without the gate and no random number is drawn. `randomised`: per conversation by a stable hash, needs `gate_tau` (without it the stage runs as shadow and says so). `vi_stats` C shows the stage and the stage-S aggregate per τ. Switching it on is the user's decision."),
    "gate_share": ("0.5", "With `gate_stage: randomised`, the share of conversations in the arm `gate` (at most 0.5 = 1:1)."),
    "gate_tau": ("`null`", "With `gate_stage: randomised`, τ of G2 (0 < τ < 1), set from the stage-S aggregate by the pre-registered rule (PREREG_Z7H §2.10); `null` = not set."),
    "feedback_log": ("`\"on\"`", "`on` | `off` (PREREG_FEEDBACK_TRAINING step 2, `feedback_log.py`): the append-only training form — every write of an experience's or a conversation grade's data appends events (outcome, offered with the joint propensity, error_offered, feedback, declared, judge, score, rating). Its counters equal `bandit.recompute`'s on the same actions (tested). A write failure never breaks the action and is counted (`vi_stats` C)."),
    "feedback_log_days": ("365", "Retention of the feedback log in days (at least 30); older whole days are deleted daily and counted in `vi_stats` C."),
    "wake": ("`\"off\"`", "`off` | `on` (0.87.0): the wake dispatcher — a question to an idle or ended session is answered by one model turn in a fork of that session, started by a local dispatcher (`vi-mcp wake serve`) and posted with a one-time grant, marked *via wake*. `off` (default): nothing is registered, `POST /wake` refuses with the reason. Anything other than `on` is off. vi_stats and the start-up log name the state. [WAKE](WAKE.md), [DESIGN_VI_WAKE](DESIGN_VI_WAKE.md)."),
    "search_anchor_share": ("0.0", "With `search_anchor: ab`, the share of conversations that get the anchor (0.72.0, at most 0.5), by a hash of the conversation serial — one conversation keeps one arm; the search kind is `hybrid+anchor` (or `hybrid+rerank+anchor`) where it was applied."),
    "local_models": ("—", "`auto`/`off` (0.60.0): whether the packages set up the own embedding service and reranker (`vi-mcp embed auto`); configure question `local_models`."),
    "llm": ("—", "Language model `{url, token, model}` [`modell`]: OpenAI-compatible chat endpoint for sleep, scorer and reviewer."),
    "p2p": ("`{}`", "The memory side of the networks: `networks` [`netze`] `{name: {kind, instance, auto_release, local, start}}` (`start`: the server the network starts from, written by `net wiki on --start`, 0.54.1), `reflexes_from` [`reflexe_von`], `auto_release` [`auto_freigabe`], `public_domains` [`oeffentliche_domains`], `internal_names` [`interne_namen`], `local` [`lokal`] (URL and token of the standard network's local listener). Kinds: `free`, `open`, `company` [`frei`, `offen`, `firma`]."),
    "reviewer_prompt": ("—", "[`pruefer_prompt`] Path of the reviewer's system prompt for foreign content; without it imports wait for a person."),
    "archive_days": ("built in", "[`lager_tage`] Days after which unused objects move to the long-term archive, per kind, e.g. `{\"erfahrung\": 30}`."),
    "open": ("`false`", "[`offen`] Open wiki mode: requests without a token are the instance `offen` — read, report actions, propose knowledge (quarantine)."),
    "socket": ("`/run/vi-mcp/mcp.sock` (package)", "Local Unix socket for `vi-mcp stdio` (Linux); the kernel names the user. `$VI_MCP_SOCKET` overrides."),
    "local": ("`{}`", "[`lokal`] Local users allowed on the socket: `{user: instance}`. `vi-mcp local USER INSTANCE` sets it."),
    "web": ("`false`", "The read-only web page of the free and open networks under `/web` (0.46.0). `vi-mcp web on|off`."),
    "web_base": ("`/web`", "[`web_basis`] Path the browser sees behind the reverse proxy, e.g. `/vi-mcp/web`."),
    "web_internal": ("`false`", "Internal knowledge search in the browser under `/intern` (0.62.0): sign-in with a VI token, shared and internal knowledge, never private."),
    "web_internal_base": ("`/intern`", "Path of the internal search as the browser sees it, e.g. `/vi-mcp/intern`; it scopes the session cookie."),
    "plugins": ("`true`", "Serve the client integration under `/plugins` (0.71.0): Claude Code marketplace and plugin archive, the hook file. Nothing served there is secret."),
    "public_url": ("from the request", "The URL clients see in front of `/plugins` and `/mcp`, e.g. `https://host/vi-mcp` behind the reverse proxy (0.71.0). Claude Code takes the plugin archive only over https."),
}

#: /etc/vi-p2p/<network>.json — the network service; in brackets the German keys of files before 0.51.0
NET_FIELDS = {
    "mode": "`standalone` (off), `peer` (outgoing only, behind a firewall) or `peerhost` (also reachable). [`modus`]",
    "net": "Name of the network (`standard` for /etc/vi-p2p/config.json). [`netz`]",
    "kind": "`free` (anyone may join), `open` (by invitation, anonymised) or `company` (one organisation, internal knowledge). [`art`]",
    "db": "Logbook: SQLite file, or a `postgresql://` URL — then the schema `netz_<name>`.",
    "seed": "Private key of this server in the network (Ed25519 seed).",
    "bind": "Address the service listens on (peerhost).",
    "port": "Port the service listens on (peerhost); several networks on 443 share the reverse proxy, each on its own port.",
    "address": "Public address others reach this server at, e.g. `https://HOST/vi-p2p/<net>`. [`adresse`]",
    "tls_cert": "Own TLS certificate (peerhost without reverse proxy).",
    "tls_key": "Key of `tls_cert`.",
    "ca_file": "CA bundle for peers' certificates. [`ca_datei`]",
    "founders": "Public keys of the founders (closed networks: they invite). [`gruender`]",
    "startpeers": "Addresses to start from (a free network: one server is enough).",
    "tick_s": "Seconds between rounds — the fallback since 0.52.0 (a peer keeps a long poll open). [`takt_s`]",
    "min_round_s": "Minimum seconds between two rounds. [`min_runde_s`]",
    "neighbors": "Peers per round. [`nachbarn`]",
    "http_allowed": "Allow unencrypted HTTP to other machines (lab only). [`http_erlaubt`]",
    "believe": "Publishers whose knowledge this server imports at all (`*` = every member). [`glauben`]",
    "mcp_url": "The memory's MCP endpoint the service talks to.",
    "mcp_token_file": "Token file of the service's own memory instance (`p2p`, `netz-<name>`). [`mcp_token_datei`]",
    "torrent": "`{active, directory, port}` [`aktiv`, `verzeichnis`]: large backlogs as torrent segments (needs python3-libtorrent).",
    "proxy": "HTTPS proxy for outgoing connections (CONNECT).",
    "no_proxy": "Hosts reached without the proxy. [`kein_proxy`]",
    "local_port": "Port of the local listener (127.0.0.1) for the memory's live searches and nudges. [`lokal_port`]",
    "local_bind": "Address the local listener binds to (0.63.0; default 127.0.0.1). In a container setup the address the memory container reaches; set by `net setup|join --local-bind`.",
    "local_token_sha256": "SHA-256 of the local listener's token (the memory holds the token). [`lokal_token_sha256`]",
    "pow_bits": "Free network: proof-of-work bits of the identity entry. [`arbeit_bits`]",
    "new_quota": "Free network: entries per day for publishers without measured benefit. [`quote_neu`]",
    "blocked": "Public keys or addresses this server does not accept, relay or answer. [`sperren`]",
    "private_ok": "Free network: allow private addresses learned from others (lab). [`privat_erlaubt`]",
}

ENV_VARS = {
    "VI_MCP_CONFIG": "Path of the server configuration (default `~/.config/vi-mcp/config.json`; the package: `/etc/vi-mcp/config.json`).",
    "VI_MCP_EXPORT_KEY": "Ed25519 key that signs index files (`vi-mcp index export`, 0.62.0; default `export.key` in the network directory `/var/lib/vi-p2p`, made on the first export).",
    "VI_MCP_EXTRA_PYTHON": "Directory with Python packages that the distribution lacks — clingo for the logic layer (`vi-mcp logic install`, 0.62.0; default `/var/lib/vi-mcp/python` as root, else `~/.local/share/vi-mcp/python`), appended to the import path after the system's packages.",
    "VI_MCP_CONFIGURE_STATE": "Which configuration questions were answered (default `/etc/vi-mcp/configure.json`).",
    "VI_MCP_TOKEN_DIR": "Where `vi-mcp configure` writes the token of a new instance (default `/root`, file `vi-mcp-token-<name>`, 0600).",
    "VI_MCP_FREIGABE_TOKEN_FILE": "Token file of `vi-mcp release` (the release right).",
    "VI_MCP_FEEDBACK_NUDGE": "Hook: `0` switches off the feedback request at `Stop` (0.59.0; since 0.71.0 once per round, per hinted action with its `before_id`).",
    "VI_MCP_GRADE_NUDGE": "Hook: `0` leaves out the grading request (grades, missing, reasons — PREREG_FEEDBACK_DISTILLATION) from the feedback request at `Stop`; it is asked only for actions with two or more shown hints.",
    "VI_MCP_HOOK_SCRIPT": "Setup: the hook file the client entries point at (0.71.0; the served installer `vi-mcp-setup.pyz` sets it to its copy under `~/.local/share/vi-mcp/hook`).",
    "VI_MCP_FIRST_TASK": "Claude Code hook: `0` switches off the first task after start, resume and context compaction — search the memory before working (event `SessionStart`, 0.70.12).",
    "VI_MCP_STATUS_DUTY": "Claude Code hook: `0` switches off the status duty — a round with at least 8 tool calls that updated no status object (`vi_learn` key `status:…`) is held once (event `Stop`, 0.70.12).",
    "VI_MCP_KEIN_DIENST": "Tests and containers: `vi-mcp net …` does not start or stop systemd services.",
    "VI_MCP_KEIN_MENUE": "Package installation without the interactive menu.",
    "VI_MCP_KEIN_WIKI": "At installation: do not join the public wiki network (same as `VI_MCP_WIKI=false`).",
    "VI_MCP_NO_ENABLE": "Package installation (Arch, CachyOS): do not enable vi-mcp.service; an enabled one is restarted after an upgrade.",
    "VI_MCP_SOCKET": "Local Unix socket of the server (`vi-mcp stdio`), instead of config `socket`.",
    "VI_MCP_URL": "Client side (hook, `vi-mcp image`): URL of the VI server.",
    "VI_MCP_TOKEN": "Hermes Agent: the token referenced as `${VI_MCP_TOKEN}` in its MCP configuration (`~/.hermes/.env`).",
    "VI_MCP_TOKEN_FILE": "Client side (hook, `vi-mcp image`): file with the instance token.",
    "VI_MCP_SIGNAL_TOKEN_FILE": "Hook: token of the human instance for user signals (corrections, grades).",
    "VI_MCP_WAKE_FILE": "Hook and wake dispatcher (0.87.0): the machine's wake opt-in, default `~/.config/vi-mcp/wake.json` (0600). Only while it exists does the hook name the machine at initialize and report the turn state; the dispatcher reads its server, clients, senders and `max_context_tokens` from it.",
    "VI_MCP_WAKE_STATE": "Wake dispatcher (0.87.0): its private state directory (0700), default `~/.local/state/vi-mcp/wake` — the local record of decisions and the lock.",
    "VI_MCP_RELEASE_KEY": "Release: private Ed25519 key that signs SHA256SUMS (default `~/.config/vi-mcp/release-ed25519.pem`).",
    "VI_MCP_RELEASE_SCHLUESSEL": "Old name of `VI_MCP_RELEASE_KEY`.",
    "VI_MCP_REPO_GNUPG": "Release: GnuPG home with the OpenPGP key of the apt/dnf repository (default `~/.config/vi-mcp/repo-gnupg`).",
    "VI_P2P_CONFIG": "Path of a network service's configuration (default `/etc/vi-p2p/config.json`; `--network NAME` → `/etc/vi-p2p/NAME.json`).",
    "VI_P2P_DIR": "Directory of the network configurations (default `/etc/vi-p2p`).",
    "VI_MCP_TEST_PG": "Tests: run the whole suite against this PostgreSQL URL (every test its own schema).",
}
#: VI_MCP_<KEY> of the configuration catalogue are listed from configure.QUESTIONS, not here

ENDPOINTS = [
    ("memory server", "POST", "/mcp", "MCP over Streamable HTTP (JSON-RPC): initialize, tools/list, tools/call. Bearer token = instance."),
    ("memory server", "DELETE", "/mcp", "End the conversation (`Mcp-Session-Id`)."),
    ("memory server", "GET", "/health", "Health: `ok vi-mcp <version>`. Old name `/gesund` still answered."),
    ("memory server", "POST", "/signal", "User signals from the hook (correction, grade) — token of a human instance. Since 0.71.0 also `feedback_asked` (the hook asked the agent to label these actions, `before_ids`) — any instance, for its own session. Since 0.87.0 also `turn` (`state`: busy, idle or ended — the wake dispatcher's view of the session), any instance for its own session."),
    ("memory server", "POST", "/wake", "The local wake dispatcher (0.87.0, config `wake`): `action` due · claim · answer · report, with the machine's `host` id. 409 with the reason when refused (switch off, not wakeable, claimed before, rate limit, no valid grant, `answer_secret`)."),
    ("memory server", "GET", "/web", "Read-only web page of the free and open networks (config `web`)."),
    ("memory server", "GET", "/plugins", "Client integration (0.71.0, config `plugins`): index, `/plugins/claude/marketplace.json`, `/plugins/claude/vi-mcp-<version>.zip` (sha256 in the marketplace), `/plugins/vi-mcp-setup.pyz` (installer for Codex and Hermes: the package's setup with the hook), `/plugins/hook/vi_hook.py`. No token."),
    ("network service", "GET", "/netz/health", "Health and version (peers gate new entry types on it). Old name `/netz/gesund` still answered."),
    ("network service", "POST", "/netz/koepfe", "Exchange heads: the highest sequence number per publisher."),
    ("network service", "GET", "/netz/log/<pub>", "Entries of one publisher from `ab`, at most `max`."),
    ("network service", "POST", "/netz/eintraege", "Push entries (a peer behind a firewall pushes its own)."),
    ("network service", "POST", "/netz/anstoss", "Nudge: something new, run a round now."),
    ("network service", "POST", "/netz/warten", "Long poll of a peer (0.52.0): answered at once when there are entries it lacks or a relayed search."),
    ("network service", "POST", "/netz/suche", "Live search of a member; a peerhost also relays it to its waiting peers (0.52.0)."),
    ("network service", "POST", "/netz/suche/antwort", "A waiting peer's signed answer to a relayed search."),
    ("network service", "GET", "/netz/peers", "Peer exchange (free network)."),
    ("network service", "GET", "/netz/segmente/<pub>", "Torrent segments of a publisher."),
    ("network service", "POST", "/netz/beitritt", "Join with a one-time code (closed network)."),
    ("local listener (127.0.0.1)", "POST", "/lokal/suche", "The memory's live search through the service (token)."),
    ("local listener (127.0.0.1)", "POST", "/lokal/anstoss", "The memory has something new for the network (0.52.0)."),
]


def _md(s) -> str:
    return " ".join(str(s or "").split()).replace("|", "\\|")


def _tools() -> list[str]:
    german = {en: de for de, en in api_en.TOOL_ALIASES.items()} if hasattr(api_en, "TOOL_ALIASES") else {}
    pa = {en: de for de, en in api_en.PARAM_ALIASES.items()}
    out = ["## MCP tools", "", f"{len(tools.TOOLS)} tools. German names (before 0.22.0) remain valid as aliases (`vi_mcp/api_en.py`). "
           "`OPEN` = usable without a token (open wiki mode).", ""]
    for t in tools.TOOLS:
        n = t["name"]
        alias = f" · German alias `{german[n]}`" if n in german else ""
        out += [f"### `{n}`", "", _md(t["description"]) + ("" if n not in tools.OPEN_ALLOWED else " **OPEN**") + alias, ""]
        props = t["inputSchema"].get("properties", {})
        req = set(t["inputSchema"].get("required", []))
        if props:
            out += ["| Parameter | Type | Required | Meaning |", "|---|---|---|---|"]
            for p, spec in props.items():
                typ = spec.get("type", "")
                if spec.get("enum"):
                    typ += " (" + ", ".join(map(str, spec["enum"])) + ")"
                if typ == "array":
                    typ = "array of " + str((spec.get("items") or {}).get("type", "")) if spec.get("items") else typ
                desc = spec.get("description") or ""
                if p in pa:
                    desc = (desc + f" (German: `{pa[p]}`)").strip()
                out.append(f"| `{p}` | {_md(typ)} | {'yes' if p in req else ''} | {_md(desc)} |")
            out.append("")
    return out


class _StableHelp(argparse.HelpFormatter):
    """The option column as Python ≤ 3.12 writes it ("--network NETWORK, --netz NETWORK"): 3.13 writes the metavar once
    ("--network, --netz NETWORK"), so the generated reference differed by Python version and --check failed on 3.13/3.14 (issue #3)."""

    def _format_action_invocation(self, action):
        if not action.option_strings or action.nargs == 0:
            return super()._format_action_invocation(action)
        args = self._format_args(action, self._get_default_metavar_for_optional(action))
        return ", ".join(f"{o} {args}" for o in action.option_strings)


def _stable(parser):
    parser.formatter_class = _StableHelp
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for sub in action.choices.values():
                _stable(sub)
    return parser


def _help(parser) -> str:
    """print_help as text; a usage line whose sub-command list wraps keeps its "..." on the same line (Python ≥ 3.13 does, 3.12
    moved it to a line of its own)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        parser.print_help()
    return re.sub(r"\}\n[ ]+\.\.\.\n", "} ...\n", buf.getvalue()).rstrip()


def _cli() -> list[str]:
    import ast  # not imported: vi_mcp/__main__.py runs the command line when it is imported
    usage = (ast.get_docstring(ast.parse((ROOT / "vi_mcp" / "__main__.py").read_text(encoding="utf-8"))) or "").strip()
    out = ["## Command line", "", "`vi-mcp` (package) or `python3 -m vi_mcp`. German command names stay valid as aliases.", "", "```text", usage, "```", ""]
    out += ["### `vi-mcp net`", "", "Network service commands; `--network NAME` addresses a further network (`/etc/vi-p2p/NAME.json`, service `vi-p2p@NAME`).", ""]
    parser = _stable(net_cli._parser()) if hasattr(net_cli, "_parser") else None
    if parser is None:
        return out
    out += ["```text", _help(parser), "```", ""]
    for action in parser._subparsers._group_actions if parser._subparsers else []:
        if not isinstance(action, argparse._SubParsersAction):
            continue
        seen = set()
        for name, sub in action.choices.items():
            if id(sub) in seen:
                continue
            seen.add(id(sub))
            out += [f"#### `vi-mcp net {name}`", "", "```text", _help(sub), "```", ""]
    return out


def _config() -> list[str]:
    out = ["## Server configuration (`config.json`)", "",
           "`$VI_MCP_CONFIG`, default `~/.config/vi-mcp/config.json`; the package uses `/etc/vi-mcp/config.json` (root:vi-mcp 0640). "
           "English keys since 0.51.0; the German keys of older files (in brackets) are still read and rewritten in English at the next "
           "package install (a copy of the old file stays).", "", "| Key | Default | Meaning |", "|---|---|---|"]
    out += [f"| `{k}` | {d} | {_md(m)} |" for k, (d, m) in CONFIG_KEYS.items()]
    fields = net_service.NetConfig.__dataclass_fields__
    out += ["", "## Network service configuration (`/etc/vi-p2p/<network>.json`)", "",
            "`/etc/vi-p2p/config.json` is the network `standard`; `vi-mcp net --network NAME setup …` writes `/etc/vi-p2p/NAME.json`. "
            "Keys are the field names below (English since 0.51.0; old German keys in brackets are still read).", "",
            "| Field | Default | Meaning |", "|---|---|---|"]
    for name, f in fields.items():
        default = f.default if f.default is not f.default_factory else None
        if f.default_factory is not getattr(__import__("dataclasses"), "MISSING"):
            default = f.default_factory()
        out.append(f"| `{name}` | `{default!r}` | {_md(NET_FIELDS.get(name, ''))} |")
    out += ["", "## Configuration catalogue (debconf, `vi-mcp configure`, `VI_MCP_<KEY>`)", "",
            "Asked at the first installation (Debian: debconf; RPM and everywhere: `vi-mcp configure`); unattended through the environment "
            "variable of each key.", "", "| Key | Variable | Default | Question |", "|---|---|---|---|"]
    out += [f"| `{q.key}` | `{q.env}` | `{q.default}` | {_md(q.title)} — {_md(q.text)} |" for q in configure.QUESTIONS]
    return out + [""]


def _env() -> list[str]:
    out = ["## Environment variables", "", "Besides the `VI_MCP_<KEY>` of the configuration catalogue above.", "", "| Variable | Meaning |", "|---|---|"]
    return out + [f"| `{k}` | {_md(v)} |" for k, v in sorted(ENV_VARS.items())] + [""]


def _endpoints() -> list[str]:
    out = ["## HTTP endpoints", "", "| Process | Method | Path | Meaning |", "|---|---|---|---|"]
    return out + [f"| {w} | {m} | `{p}` | {_md(d)} |" for w, m, p, d in ENDPOINTS] + [""]


def _modules() -> list[str]:
    out = ["## Modules (`vi_mcp/`)", "", "First line of each module's docstring.", "", "| Module | Purpose |", "|---|---|"]
    for p in sorted(glob.glob(str(ROOT / "vi_mcp" / "*.py"))):
        name = Path(p).stem
        if name == "__init__":
            continue
        src = Path(p).read_text(encoding="utf-8")
        m = re.match(r'\s*(?:#[^\n]*\n\s*)*(?:"""|\'\'\')(.*?)(?:"""|\'\'\')', src, re.S)
        first = (m.group(1).strip().splitlines()[0] if m and m.group(1).strip() else "")
        out.append(f"| `{name}` | {_md(first)} |")
    return out + [""]


def render() -> str:
    from vi_mcp import __version__
    head = ["# vi-mcp reference", "",
            f"Generated from the code of vi-mcp {__version__} by `scripts/gen_reference.py` — do not edit by hand; a test fails when it is out "
            "of date. Explanations: [README](../README.md) · design: [ARCHITECTURE](ARCHITECTURE.md) · operations: [OPERATIONS](OPERATIONS.md) · "
            "all documents: [docs/README](README.md).", "",
            "Contents: [MCP tools](#mcp-tools) · [Command line](#command-line) · [Server configuration](#server-configuration-configjson) · "
            "[Network service configuration](#network-service-configuration-etcvi-p2pnetworkjson) · "
            "[Configuration catalogue](#configuration-catalogue-debconf-vi-mcp-configure-vi_mcp_key) · "
            "[Environment variables](#environment-variables) · [HTTP endpoints](#http-endpoints) · [Modules](#modules-vi_mcp)", ""]
    return "\n".join(head + _tools() + _cli() + _config() + _env() + _endpoints() + _modules()).rstrip() + "\n"


def gaps() -> list[str]:
    """What the code has and the tables above do not describe."""
    out = []
    src = (ROOT / "vi_mcp" / "config.py").read_text()
    for k in sorted(set(re.findall(r'raw\.get\("([a-z_0-9]+)"', src)) | {"p2p"}):
        if k not in CONFIG_KEYS:
            out.append(f"config key {k}")
    for f in net_service.NetConfig.__dataclass_fields__:
        if f not in NET_FIELDS:
            out.append(f"network field {f}")
    code = "\n".join(Path(p).read_text(encoding="utf-8", errors="replace") for p in glob.glob(str(ROOT / "vi_mcp" / "*.py")) + glob.glob(str(ROOT / "hook" / "*.py"))
                     + glob.glob(str(ROOT / "deploy" / "*.sh")) + glob.glob(str(ROOT / "deploy" / "windows" / "*.ps1")) + glob.glob(str(ROOT / "tests" / "conftest.py")))
    catalogue = {q.env for q in configure.QUESTIONS}
    for v in sorted(set(re.findall(r"\b(VI_MCP_[A-Z_]+[A-Z]|VI_P2P_[A-Z_]+[A-Z])\b", code))):
        if v not in ENV_VARS and v not in catalogue and v not in ("VI_MCP_",):
            out.append(f"environment variable {v}")
    served = "\n".join((ROOT / "vi_mcp" / f).read_text() for f in ("server.py", "net_service.py"))
    listed = {p for _w, _m, p, _d in ENDPOINTS}
    for p in sorted(set(re.findall(r'"(/(?:netz|lokal|signal|gesund|health|mcp)[a-z/_]*)"', served))):
        if p not in listed and p not in OLD_NAMES and not any(x.startswith(p) for x in listed):
            out.append(f"endpoint {p}")
    return out


OLD_NAMES = {"/gesund", "/netz/gesund"}  # 0.59.1: still answered, described next to /health


def main(argv: list[str]) -> int:
    text = render()
    missing = gaps()
    if "--check" in argv:
        bad = []
        if missing:
            bad.append("undescribed: " + ", ".join(missing))
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            bad.append(f"{OUT.relative_to(ROOT)} is out of date — run python3 scripts/gen_reference.py")
        for b in bad:
            print(b, file=sys.stderr)
        return 1 if bad else 0
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text.splitlines())} lines)" + (f"; undescribed: {', '.join(missing)}" if missing else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
