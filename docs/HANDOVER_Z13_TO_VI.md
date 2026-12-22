# Handover: the Z13 rule path into vi-mcp

For the vi-mcp session that builds it. State on 2026-12-01; research branch `z13` of vi-mcp-z13 at 80840f0e. The decision to build it
is the user's (01.12.2026, relayed by the coordinator). The text below covers what exists and what was measured. Every
recommendation is marked as one.

## 1 The path in four steps

1. **Pages → facts.** A parser turns the VI's inventory pages into clingo facts by fixed rules, with no model involved.
2. **Facts in the Z13 vocabulary.** The facts are re-keyed by short name and page object. Parser defects are refused and counted.
3. **Question → one goal atom.** The model writes exactly one `goal(TYPE,ARG1,ARG2).` under a per-question grammar, or `goal(none).`
4. **clingo answers.** Rules over the facts of the pages at hand give one named state, the answer and the coverage. When pages
   are missing, the rules name them, and a fetcher without a model gets them, for at most 3 rounds.

## 2 Files and functions

| Step | File (commit of last change) | What to take |
|---|---|---|
| 1 | vi-facts `vi_facts/kb_pages.py` (7275ce2; local repository, no remote) | `parse(object_id, content)` → fact lines plus skip reasons; `collect(db)` reads the pages `mode=ro` |
| 2 | `scripts/z13_2_kb.py` (b5d35604) | `Kb2`: `by_page`, `facts(pages)`, gazetteers `known_names/units/images`, `nodes_of`; `reference()` is an independent Python reference of every type |
| 3 | `scripts/z13_2_goal.py` (faf72a37) | `SYSTEM` prompt, `names_for`, `mentioned`, `gbnf` (grammar), `parse`, `feedback`, `translate` (at most 3 rounds) |
| 4 | `scripts/z13_2_rules.lp`, `scripts/z13_2_solve.py` (b5d35604) | `solve(facts, goal)`, `run(kb, pages, cands, goal)` (fetch loop, `CAP = 3`, `MENTION_MAX = 50`), `Pages.mention` |
| model call | `scripts/z13_2_llm.py` | temperature 0, thinking off, no token cap, a GBNF grammar per request |
| justification (Z13-1) | `scripts/z13_rules.lp` (909ab02c) | `why/3` (see §5) |
| tests | `tests/test_z13_2.py`, `tests/test_z13_solve.py` | fixtures with known answers |

Frozen protocols: `docs/PREREG_Z13.md`, `PREREG_Z13_2.md` (94b9d3c2), `PREREG_Z13_2P.md` (2dbc0b29), `PREREG_Z13_3.md` (780e1303).

## 3 Data the path uses: object kind, tags, edges

- **Objects:** knowledge objects tagged `label:kb-inventar`, except those in mode archive or quarantine. Their title has the form
  `# [KB] <fqdn>`. Their `content` is a set of `key | value` lines plus `## … > <section>` tables, written by the inventory collector.
  The `page:` tag is read only to exclude pages.
- **Keys** (German labels on the page → fact key): Standort → it_site, Servertyp → type, Proxmox-Rolle → pve_role,
  Proxmox-Host → pve_host, Betriebssystem → os, Standard-Gateway → gateway, plus `IPv4-Adressen`.
- **Sections:** `Aktivierte Dienste (Autostart)` and `Laufende Dienste` give units, `Laufende Docker-Container` gives containers,
  `Proxmox Gäste` gives a node's guest table.
- **Edges: none.** No VI edge is read. A guest's node comes from page content: the guest's own `pve_host` value and every node's
  guest table that lists it. Moving the path onto VI edges would be a design change, and it has not been measured.
- **Entities** are short names (the first DNS label, lower case). A short name held by more than one host is `ambiguous`: it has no
  page, and no item is built on it.
- **Refused and counted** (`Kb2.refused`): table header rows, guest rows of unknown type or status, container states other than
  running/restarting, facts of ambiguous hosts, keys outside the list.

Vocabulary handed to the rules: `page(O,S)`, `attr(S,K,V,O)`, `ip(S,V,O)`, `guest(N,Vmid,G,Status,O)`, `unit(S,U,O)`,
`container(S,C,I,O)`, `units_listed(S,O)`. Every fact carries the object id `O` of the page that states it.

## 4 Question types and their rules (`z13_2_rules.lp`)

| Type | Goal | Rule in short | Answer and coverage |
|---|---|---|---|
| count_guests | `goal(count_guests,N,none)` | `#count` of the guests in N's guest table | number |
| count_stopped | `goal(count_stopped,N,none)` | the same, status "stopped" | number |
| count_containers | `goal(count_containers,H,none)` | `#count` of the containers on H's page | number |
| absent_unit | `goal(absent_unit,N,U)` | guests of N with their own page that list units but not U | set; `cov(inventoried)`, `cov(units_not_listed)`, `cov(not_inventoried)` |
| with_image | `goal(with_image,N,I)` | guests of N with their own page that run a container from image I | set; inventoried and not_inventoried counts |
| agree | `goal(agree,G,none)` | node named on G's page vs every node table listing G | `agree` / `disagree` / `one_source` |
| node_os | `goal(node_os,I,none)` | image → hosts running it → their node → the node's os (3 hops) | set of os values; hosts, nodes and the ones without node or os |

- **Named states, exactly one per run:** `answered`, `fetch` (pages still needed), `unknown_entity`, `ambiguous_entity`, `no_goal`.
  The loop adds `fetch_cap_reached`.
- **Stratified rules:** default negation applies only to input facts (pages present, fetcher reports), never to derived answers.
- **A type error is the only reason for a repair round.** `count_of_a_non_node` asks for a guest count of a host that is not a node.
- **Fetcher reports go back in as facts:** `no_page(S)`, `ambiguous(S)`, `searched(T)`, and `truncated(T)` when a mention search
  hit its cap of 50 pages.

## 5 How the answer is justified

- **Z13-2 rules (the seven types above):** the justification is the named state, the coverage counts, the truncation flags and the
  list of page objects the run used (`run()` → `pages`). Each fact carries its page id, but these rules do **not** show which facts
  produced the answer.
- **Z13-1 rules (`z13_rules.lp`, one-hop attribute questions):**
  - They show `why(Value, LinkObject, ValueObject)`: the page that links the entity to its node, and the page that states the value.
  - Answer rules are positive. Negation appears only in the named states, following the xclingo principle.
  - A contradiction (two nodes, or two values of a functional key) is a named state, never an answer.
- **Recommendation:** give the seven Z13-2 types `why/…` atoms of the same form before production. Each answer element should name
  the page objects that state it, and each coverage count should name the pages it counts.

## 6 Measured limits

- **Template items only.** Every question came from one of 42 template sentences that copy the goal constants verbatim.
- **Paraphrases (Z13-2P, 35B):** goal right on 420 of 490 at level 1. All 70 losses were abstentions on one type (counting
  containers), and no paraphrase produced a wrong goal. Free wording written by people is untested, and so are chains of more
  than 2 hops (`node_os` is the 3-hop line, and it is descriptive only).
- **"Right" means agreement with one parser.** Facts, references and the SQL agent's database all come from `kb_pages.py`. The rules
  compute the reference's own definition, so the rule path's 490 of 490 holds partly by construction. No independent factual
  check has been made.
- **One model per study, one run per arm.** The 35B runs with speculative decoding, and no repeat was made.

**Validity and cost of the rule path, on its 490 template rows** (`test_s_t.jsonl` from Z13-2P, sha256 53b17201…, recomputed
2026-12-01):
- 0 invalid rows; 490 answered, 490 right.
- 1.00 model call per item. The goal was right in the first round, so no repair was needed.
- 0.78 fetch rounds on average, at most 2. Pages used: median 3, at most 56.
- Model call: median 1.25 s, 95th percentile 5.07 s. Prompt: median 296 tokens, at most 961.
- clingo: grounding ≤ 0.0063 s, solving ≤ 0.0002 s, at most 3,183 facts.

**The agent controls (Z13-3), for comparison** (`docs/RESULT_Z13_3.md`, c8fab8de):

| | Invalid rows | Model calls per item | Right of 490 | Rule path minus agent |
|---|---|---|---|---|
| SQL agent | 0 | 3.90 | 351 | +28.37 points [23.49, 33.26] |
| page agent | 9 (1.84 %) | 5.37 | 352 of 481 valid | +26.82 [20.80, 33.20] |

## 7 What I would test first in production form (recommendations)

1. **Fact-builder parity.** Run the moved fact builder on a read-only copy and compare its facts with `kb_pages.py` + `Kb2` byte
   for byte: same fact count, same sha256 of the sorted facts, same refusal counts. Any difference is a bug until it is explained.
2. **Oracle parity.** With the oracle goal, the rules over all pages must equal `reference()` on every type. Use the existing
   check, `z13_2_solve.py main --cands all`. Production should keep that reference as a test, not drop it.
3. **Justification before answer mode.** Add `why/…` for the seven types (§5) and test that every answer element and every
   coverage count names its pages.
4. **Real questions, read only.** Log real questions that fit the seven types, and run the path in the shadow: the user gets
   nothing from it yet. Measure the share of `goal(none)` and of named states. This is the first measurement on free wording.
5. **A failure that shows.** Test `unknown_entity`, `ambiguous_entity`, `fetch_cap_reached` and `truncated` end to end. Each
   must be named to the user as what it is, never turned into an answer.
6. **An independent factual check** of a sample against the source system. Until it exists, "right" means "agrees with the
   parser".
