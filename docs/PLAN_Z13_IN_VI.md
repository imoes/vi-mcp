# Plan: the Z13 rule path inside vi-mcp

Status: plan, not built. Written 2026-12-01 for the coordinator and the user, before any code. Source of the method: the Z13 research
branch (handover `HANDOVER_Z13_TO_VI.md`, research repository, commit 8c1632a2). The user decided on 01.12.2026 that it is built
into the VI. Everything marked *recommendation* is a proposal; everything else restates the handover or the code of this repository.

## 1 What it does

A structural question about the inventory ("how many guests run on node N?", "which guests of N lack unit U?", "does the node named
on G's page list G?") is answered by rules, not by reading pages:

1. retrieval selects the inventory pages at hand;
2. their content becomes clingo facts by fixed rules (no model);
3. a language model turns the question into exactly one goal atom `goal(TYPE, ARG1, ARG2)` or `goal(none)`, under a per-question
   grammar (one call, at most 3 repair rounds on a type error);
4. clingo derives the answer, its coverage and its justification; missing pages are named and fetched by a model-free loop (at most
   3 rounds).

Measured in the research (template questions only): the rule path answered 490 of 490 template rows with 1.00 model call per item;
a SQL agent 351 (3.90 calls), a page agent 352 of 481 valid (5.37 calls); rule path minus SQL agent +28.37 points [23.49, 33.26].
The limits travel with it (§7).

## 2 API surface — recommendation: a mode of `vi_recall`, introduced in three stages

| Stage | What the caller sees | Switch |
|---|---|---|
| A shadow | nothing changes; for a question that fits one of the seven types the path runs beside the search and its outcome is logged (`search_log`) | config `inventory_rules = shadow` |
| B opt-in | `vi_recall(..., answer="rules")` returns the rule answer first, then the normal hits | parameter, config `on` |
| C auto | a structural question gets the rule answer by itself, after an offline gate and the shadow measurement | `auto`, gate as `search_anchor` (0.72.0) |

Why `vi_recall` and not a new tool: agents already search first (the rules in the instructions); a new tool would be deferred in
Claude Code and rarely called — measured for `vi_capabilities`: 0 calls since 19.11.2026. Why not `vi_logic`: that tool runs a
caller's program; here the program is the server's own, fixed and tested.

The model call happens inside the request that asks — the passive principle holds (no background job). Translator: the server's
configured model (classify, else `llm`), as for the philosophy prose (0.73.0); temperature 0, thinking off, no token cap, a GBNF
grammar per request where the endpoint supports it.

## 2a Cost of the shadow (stage A) — the model is called only for candidates, capped

- **No model call per search.** A model-free intent check runs first: the question must (1) name a host the inventory knows (the
  short-name gazetteer of §3, built on access) AND (2) contain a cue of one of the seven types from a fixed word list (counts:
  "how many", "wie viele", "count", "Anzahl"; guests/Gäste/VMs; containers; unit/service/Dienst; image; "agree"/"stimmt";
  OS/Betriebssystem). Only then the goal atom is asked for.
- **Cap and sample:** at most `inventory_rules_daily_max` model calls per day and server (default 50), and a sample share
  `inventory_rules_share` of the candidates (default 1.0 while under the cap). Calls beyond the cap are counted as `skipped_cap`,
  never silent.
- **Expected load (estimate, named as such):** `vi_recall` on production ran 1,451 searches in 7 days (about 207 a day; 188 in the
  24 h before 01.12.2026, `vi_stats`). In the Z6 gate, 6 of 188 logged agent searches named a host with its own page (3 %). With the
  type cue on top, the candidates are expected at 2–10 % of searches: **about 4–20 model calls a day**, each with a prompt of at most
  ~1,000 tokens (research: median 296, max 961) and a median of 1.25 s (p95 5.07 s, 35B model). Measured, not assumed, in stage A:
  the candidate count and the calls per day go to `vi_stats`.
- The model is the server's configured one (classify, else `llm`). If that is the endpoint behind another service, the cap is the
  guard; the coordinator is told the measured calls per day after the first week.

## 2b Privacy of the shadow log

- The shadow record holds: the question type, the goal's arguments as **page object ids** (not host names), the state, the coverage
  counts, the page ids used, the model call's duration and token count, and the id of the `search_log` row it belongs to. **No
  question text** in the shadow record.
- The question text already exists in `search_log` for every `vi_recall` (as today, internal, with its retention). The free-wording
  measurement reads it from there — the same visibility and retention as the asker's own search, no second copy. A question masked
  by the existing prompt masking (`vi_prompt_context`) stays masked; the shadow never sees an unmasked hook prompt.
- Nothing of it leaves the server: no network export, no external service.

## 3 Data → facts

- **Objects:** knowledge objects tagged `label:kb-inventar`, active (not archived, not in quarantine), **visible to the asking
  instance** — a page the viewer may not see yields no fact (the same rule the user set for Z6b: hidden pages never influence an
  answer, not even as an intermediate step).
- **Parser:** ported from the research parser into `vi_mcp/inventory_facts.py` — key/value lines and the section tables (enabled
  and running units, running containers, a node's guest table) by fixed rules; German page labels map to fact keys (`Standort` →
  it_site, `Servertyp` → type, `Proxmox-Rolle` → pve_role, `Proxmox-Host` → pve_host, `Betriebssystem` → os, `Standard-Gateway` →
  gateway, plus IPv4 addresses).
- **Vocabulary:** `page(O,S)`, `attr(S,K,V,O)`, `ip(S,V,O)`, `guest(N,Vmid,G,Status,O)`, `unit(S,U,O)`, `container(S,C,I,O)`,
  `units_listed(S,O)` — every fact carries the object id `O` of the page that states it.
- **Entities:** short names (first DNS label, lower case); a short name held by more than one host is `ambiguous` and gets no item.
- **Refused and counted, never silent:** table header rows, guest rows of unknown type or status, container states other than
  running/restarting, facts of ambiguous hosts, keys outside the list — the counts go to `vi_stats`.
- **Edges: none** (as in the research). A guest's node comes from page content. Using VI edges would be a design change and is
  not measured; not part of this plan.
- **Facts are built on access, not ahead:** the pages a question needs are parsed when it is asked (cached per content hash), no
  background pass.

## 4 The answer — named states, four values, never a silent guess

Exactly one state per question:

| State | Meaning | What the caller gets |
|---|---|---|
| `answered` | the rules derived the answer over complete facts and a complete enumeration | the answer, coverage, `why` (§5) |
| `incomplete` | the enumeration stopped (0.74.0 `IncompleteError`), the fetch cap was reached (`fetch_cap_reached`), or a mention search was truncated (`truncated`) | what is known, marked partial, with the reason — never as the answer |
| `both` | the sources contradict each other (two nodes for one guest, two values of a functional key; type `agree` → `disagree`) | both values, each with its page |
| `unknown_entity` / `ambiguous_entity` / `no_goal` | the question names no known host, an ambiguous one, or fits no type | the normal search hits, with the reason in the search note |

This is the four-valued reading (true / false / both / undetermined) plus the named failure states. Prerequisite: the complete flag
of clingo-object (0.74.0, `notation.certain_atoms`, `IncompleteError`) — done on the 0.74.0 draft.

**Fallback:** every state except `answered` returns the ordinary hybrid search as today; the state and its reason stand in the
search note, so an agent sees why no rule answer came.

## 5 Justification — recommendation: `why/…` before stage B

The Z13-2 rules give state, coverage counts, truncation flags and the pages used, but not which facts produced each answer element.
Before stage B, each of the seven types gets `why` atoms in the form of the earlier Z13-1 rules: every answer element names the page
objects that state it, every coverage count names the pages it counts. Answer rules stay positive; default negation only on input
facts (pages present, fetcher reports) — stratified, as in the research.

## 6 Question types (from the research, unchanged)

`count_guests`, `count_stopped`, `count_containers`, `absent_unit`, `with_image`, `agree`, `node_os` (3 hops; descriptive only in
the research). The rules file moves into the package (`vi_mcp/rules/inventory.lp`), with the research's coverage atoms.

## 7 Limits carried into the design

- Template questions only; paraphrases (35B): goal right on 420 of 490, all 70 losses abstentions on one type. Free wording by
  people: untested — stage A measures it.
- "Right" means agreement with one parser; no independent factual check yet.
- One model per study, one run per arm.
- More than 2 hops: untested.

## 8 Tests (in order — each must pass before the next stage)

1. **Fact-builder parity:** on a read-only copy, the ported builder against the research parser byte for byte — fact count, sha256
   of the sorted facts, refusal counts.
2. **Oracle parity:** with the oracle goal, the rules over all pages equal the research's Python reference on every type (kept as a
   test in the package).
3. **Visibility:** a page private to another instance yields no fact and changes no answer.
4. **Justification:** every answer element and every coverage count names its pages.
5. **Named states end to end:** `unknown_entity`, `ambiguous_entity`, `fetch_cap_reached`, `truncated`, `incomplete`, `both` — each
   reaches the caller as what it is; none becomes an answer.
6. **Off = unchanged:** with `inventory_rules = off`, `vi_recall` output is byte-identical to 0.74.0.
7. **Portable SQL:** the suite on SQLite and PostgreSQL.
8. **Shadow measurement (stage A, production, read only):** share of real questions that fit a type, share of `goal(none)`, the
   distribution of states, latency (model call p50/p95). Pre-registered before stage C, with the offline gate.
9. **Independent factual check** of a sample against the source system — before stage C.

## 8a The gate for stage C — pre-registered here, before any shadow data is read

Frozen by the commit of this section (its sha is sent to the coordinator); a change after the first shadow row is read is a named
deviation. Amended once before any shadow data existed (01.12.2026, the coordinator's review): fallback counts as R = S, and the
retrieval-vs-answer asymmetry is named. Data: the shadow records of stage A from the first day on, until at least 100 questions with a goal other than
`goal(none)` exist (or 8 weeks; fewer → the gate is "not decided", stage C stays off).

- **Unit:** a question that the intent check passed and the model gave a goal for.
- **Outcome R (rule path):** the state is `answered` AND the answer agrees with an independent check of the source (the inventory
  collector's raw data or the host, read only) — judged blind to which arm produced what.
- **Outcome S (plain search):** the plain `vi_recall` top 4 of the same question contains a page that states the right answer
  (same judge, same reference).
- **The system as a whole is compared:** where the rule path falls back to the search (any state other than `answered`), R for that
  question is the search's outcome, R = S. So the comparison is "vi_recall with the rule path" against "vi_recall without it".
- **Primary:** R − S paired over the same questions, exact one-sided McNemar on the discordant pairs, α = 0.05: R better than S.
- **Named limit (asymmetry):** S measures retrieval — a page with the answer among the top 4, which the asker still has to read and
  count — while R measures a derived answer. A win of R may partly be the reading the search leaves to the agent; the comparison
  says which form gives the asker the right answer more often, not that the search failed to find the page.
- **Safety, both required:** (1) wrong answers of the rule path (state `answered`, answer disagrees with the reference): one-sided
  95 % Clopper-Pearson upper bound ≤ 5 %; (2) no named state (`incomplete`, `both`, `unknown_entity`, `ambiguous_entity`,
  `no_goal`) reaches a caller as an answer — every one checked.
- **Cost:** p95 of the added latency ≤ 6 s per rule answer; model calls within the cap on ≥ 95 % of days.
- **Decision:** all of primary, safety and cost hold → stage C may be switched on (`auto`), with the user's OK at release. Otherwise
  stage C stays off and the result is reported with its numbers.

## 9 CHANGELOG entry (draft for the release that ships stage A)

> **What is new:** structural questions about the inventory are answered by rules, in the shadow first. For a question that fits
> one of seven types (guest counts, containers, a missing unit, guests running an image, whether two sources agree on a guest's
> node, the operating system behind an image), the server builds facts from the inventory pages the asker may see, a language
> model writes one goal atom, and clingo derives the answer with the pages it rests on. In this release it only runs beside the
> search and is logged (`inventory_rules = shadow`); nothing a caller sees changes. Measured in the research on template questions:
> 490 of 490 answered, +28.4 points over a SQL agent — free wording is untested, and stage A measures it.

## 10 Order and cost (estimates)

Port and parity (tests 1–3): about one day. States, `why` and fallback (4–7): one to two days. Stage A ships with them; stage B
after the shadow numbers; stage C after a pre-registered gate. Release, push and deploy each only with the user's explicit OK.
