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
