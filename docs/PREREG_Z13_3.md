# PREREG Z13-3 — a fair agent control for the rule path

**Status: frozen 2026-11-30, after the coordinator's freeze check of draft v4 (9da7695f). Frozen files and their sha256: §10 and `docs/PREREG_Z13_3.sha256`. Changes from v4: the > 2-hop line is descriptive only (§5); the run continues across windows (§8).** User decision on the resources, relayed 29.11.2026: "Beide Agenten, Kopie
behalten (Empfohlen)" (both agents; `vi-prodcopy-2311` stays read-only until Z13-3 ends). Nothing is frozen before the pilot. User decision, relayed 29.11.2026:
"Ja, planen (Empfohlen)". It comes after Z13-2P's scoring.

## 1 Question

The examiner's report P1, must-fix 8, asked for "independent factual checks and fair SQL/Python or paginated-search controls
before claiming an inference advantage".
- Z13-2 compared the rule path S with a reader R_f that sees a fixed set of page sections.
- §5.6 compared a logic-writing agent with a search capped at 4 × 50 hits.
- Neither is a fair control: an agent that may *query the same data as long as it needs* was never run.

**Does the rule path still answer more items right than an agent with the same model, the same facts and open-ended access to
them?** Two access modes:
- **A_sql.** The agent queries the parsed inventory facts with read-only SQL and may page through results.
- **A_page.** The agent searches the inventory pages and pages through the hits, then reads whole page views.

Facts and references still come from one parser. This study tests *inference over the same facts*, not factual truth; see §7.

## 2 What the literature says

A research subagent read the sources on 29.11.2026. Each is marked:
- [full]: the extracted text was queried section by section;
- [abstract]: only the abstract was read.

Two quotes were re-checked here in the extracted text (ReAcTable Table 6; MCI-SQL §3.3.3).

**SQL and table agents with execution feedback, same data.**
- TAG (2408.14717) [full, §4.1–4.3, Table 1]. On 80 BIRD-derived queries, all on Llama-3.1-70B, exact match was:
  - Text2SQL 0.17, RAG 0.00, Text2SQL+LM 0.13, hand-written TAG 0.55;
  - RAG "leaves computational tasks (e.g., counting, math and filtering) to a single invocation of the error-prone LM".
- Spider 2.0 (2411.07763) [full, incl. App. C.1]. The agent succeeds on 12–21 % of tasks. In 300 errors: wrong data analysis 35.5 %,
  wrong schema linking 27.6 %, JOIN errors 8.3 %.
- BIRD (2305.03111) [full, §6.6]. ChatGPT's errors: schema linking 41.6 %, misunderstood database content 40.8 %. Gold answers
  exclude NULL by construction (§3.4), so BIRD does not measure unknown-value handling.
- DIN-SQL (2304.11015) [full, Table 4b]: GPT-4 91.1 / 79.8 / 64.9 / 43.4 % from easy to extra hard. Negation (NOT IN, EXCEPT) falls
  in the nested class.
- MAC-SQL (2312.11242) [full, A.3]: at most three correction rounds. It names as a limitation that a non-empty wrong result is
  not corrected.
- ReAcTable (2310.00815) [full, Tables 1, 6, 7]: WikiTQ 68.0 %. Accuracy falls with the iterations used (72.3 % at 2, 46.2 % at 5).
  A cap sweep gives 49.2 / 65.1 / 67.3 / 68.0 % at 1 / 2 / 3 / unlimited.
- StructGPT (2305.09645) [full, Tables 1, 3]: the same model with iterative reading interfaces goes from 31.0 to 93.9 on 2-hop
  MetaQA, and from 70.1 to 74.8 on Spider.

**Fairness conventions in these studies.**
- One backbone model for every method.
- **Step caps, not token caps:** ReAct 7 or 5 steps with a fallback at the cap; Spider-Agent 30 steps and a stop on three identical
  results; MAC-SQL 3 correction rounds; IRCoT 8 steps and 15 paragraphs.
- The schema is shown with sampled cell values (Spider 2.0-lite), and execution errors are returned to the model.
- No source describes a Python sandbox.

**Iterative or paginated retrieval against fixed top-k.**
- IRCoT (2212.10509) [full, Table 4]: F1 +7 to +15 on two multi-hop sets, about 0 on a third.
- ReSP (2407.13101) [full, Table 2]: HotpotQA 47.2 vs 38.6, 2Wiki 38.3 vs 20.1. Its named failure modes are context overload and
  repeated sub-questions.
- QAMPARI (2205.12665) [full, §4.3]: on list questions, BM25 recall is 61.0 even at top-200. Quote: "the retriever must score all
  necessary passages at its top-K results".
- So an exhaustive question needs paging. That is why A_page pages.

**Absence, NULL and the open or closed world.**
- With NULL among the right-hand rows, `NOT IN` yields NULL, not true (PostgreSQL docs §9.25.3).
- MCI-SQL (2603.13390) [full, §3.3.3]: "LLMs tend to filter out None values (e.g., by adding IS NOT NULL) to obtain valid results.
  However, this approach typically violates the user's intent."
- A SQL agent may therefore silently count a guest whose units are unknown as lacking the unit, or drop it.
- The rule path names that case only because the coverage atoms exist. ASP's default negation is closed-world as well, so without
  the explicit `units_listed` and inventory atoms it would make the same error. That last point is an inference, not a source.

**No head-to-head found.** No primary source compares an ASP or logic-program path with a SQL or Python agent on the same data.
The closest work is Ishay & Lee (2604.27960) [abstract]: LLM+ASP against SMT, not SQL.

## 3 Items

Z13-2's 490 frozen test items in their template form; ids, goals and references unchanged. The rule-path rows on the same model
already exist: S_T, the 35B on the templates, from Z13-2P.

For development: Z13-2's 193 development items. Every pilot decision is made on these only.

## 4 Arms (all with the 35B of Z13-2P, temperature 0, thinking off, no token cap)

| Arm | Access | Reused or new |
|---|---|---|
| S_T | goal atom → clingo over the candidates' facts (Z13-2 code, 35B) | reused from Z13-2P, no new call |
| A_sql | read-only SQL over all parsed facts | new |
| A_page | paginated term search over the 590 inventory pages, plus reading page views | new |
| R_f_T | fixed page sections (Z13-2's reader, 35B) | reused from Z13-2P, for reference |

**A_sql's data.** One SQLite file built deterministically from `kb.lp` (sha256 0dd7f508…) by the frozen `z13_2_kb.Kb2`, holding
exactly the facts S can use, after the same refusals.
- Built by `scripts/z13_3_agent.py build-sql`: twice on 29.11.2026, byte-identical, sha256 b805d0fe…064a. Rows: host 549, ip
  1,305, guest 437, unit 20,984, units_listed 549, container 825.
- Tables: `host(name, page, os, gateway, type, pve_role, pve_host, it_site)`, `ip(host, ip)`,
  `guest(node, vmid, guest, status)`, `unit(host, unit)`, `units_listed(host)`, `container(host, name, image)`.
- The schema and one example row per table go into the system prompt.
- The file is opened `mode=ro`, and only `SELECT` is executed (the tool refuses anything else).
- No production copy is needed for this arm.

**A_page's data.** The text of the 590 inventory pages, as Z13-2's `Pages.from_db` reads it (`mode=ro`).
- Tools: `search(term, page)` returns 10 page titles per page with the total hit count; `read(page_id)` returns the page's view
  (Z13-2's `z13_2_view`).
- This arm needs the page texts (§9, copy).

**The agent loop** (one script, frozen before the test):
- Each round, the model either calls a tool or gives the final answer in the reader's answer form (`answer` plus `not_checkable`).
- A tool result is returned verbatim. A SQL result is capped at 200 rows *per call*, with the total count and "use LIMIT/OFFSET for
  more". So paging is always possible, and the agent is never blind to the size.
- A **round cap** R bounds the number of tool calls. It is a step cap, not a token cap, following ReAct, Spider-Agent, MAC-SQL and
  IRCoT (§2), and is fixed by the pilot (§4a).
  - When the cap is reached, one final call asks for the answer now, as in ReAct's fallback. A row is invalid only if that call does
    not parse.
  - Three identical consecutive tool calls also end the loop with the forced answer, as in Spider-Agent's stop rule.
  - A reply that is neither a tool call nor an answer is a format error. It is answered with a fixed correction message and uses
    one of the R rounds.
  - **Context guard:** a call whose prompt exceeds 110,000 tokens (the server holds 131,072 per slot) also leads to the forced
    answer.
  - A SQL query running longer than 10 s is stopped and its error is returned. The SQL tool admits only reading (an SQLite
    authorizer denies everything else, pragmas included).
  - A_page's search matches the term as a whole word, not case sensitive (the same pattern as Z13-2's mention search). A page
    view is returned in parts of 20,000 characters; on the 590 pages the views are at most 7,729 characters (median 1,135), so
    one part almost always suffices.
- **Schema with sample rows and error feedback.** The system prompt shows every table with three rows drawn by the fixed seed
  "z13-3-schema", as in Spider 2.0-lite (the inventory is shared by all items; only the items are split). A SQL error is returned verbatim, as in MAC-SQL.
- **The unknown cases are visible as data.** Because of §2's NULL finding, they are given to the agent explicitly, the same way the
  rules get them:
  - `units_listed(host)` says whether a unit list exists at all;
  - guests without an inventory page appear in `guest` but not in `host`.
  The schema text says that a guest without a unit list cannot be decided and belongs to `not_checkable`. This is the same
  definition the reference uses (PREREG_Z13_2 §3.2).
  In this inventory every host with a page lists units (549 of 549; every reference has `units_not_listed` = 0), so the
  uncovered guests are those without a page.
- Answers are scored by the frozen `score_reader` (Z13-2), the same as R_f.

**Why no Python arm.** SQL covers every relation these items need (filters, joins, counts, anti-joins). A Python sandbox would add
code execution on the analysis host, a risk with no measurement gain here. It is named as not run.

## 4a Development pilot (before the freeze)

On the 193 development items, A_sql and A_page with a cap of 20 (coordinator slot 29.11.2026 19:00–23:00 UTC). A smoke of one
development item per type and arm runs first; the pilot starts only if all 14 smoke rows are valid. A hard budget of 2,500
35B calls covers smoke and pilot (coordinator, 29.11.2026; the user approved about 5,450 for the study): each item reserves its
maximum of 21 calls before it starts and returns the unused part, so the budget cannot be exceeded; if it binds, the pilot stops
cleanly and the recomputed total goes to the user before the test. Fixed before the pilot:
- **Round cap.** R = the 95th percentile of rounds used on the development items that ended with an answer, plus 2, at most 20.
  "Rounds used" counts every reply that is not a final answer: tool calls and format errors alike. The 95th percentile is the
  nearest-rank value over both arms' answered rows together; one R holds for both arms.
  The literature uses 5–30 (§2), and the items here are simpler than Spider 2.0's. The pilot runs with a cap of 20.
- **Rounds distribution.** On the test, the distribution of rounds used is reported per arm and type. That is a descriptive
  stand-in for ReAcTable's cap sweep (Table 7), which would need reruns.
- **Prompt.** One revision of the system prompt is allowed, only for tool-use format errors. The count of format errors before and
  after is reported. No revision is allowed for wrong answers.
- **Report:** rounds per type, invalid rows, format errors, and right per type. No threshold of the test is set from the pilot's
  rates.

### 4a.1 Pilot result (2026-11-29, 19:00:48–20:14:11 UTC)

Agent at 14406468 (sha256 8b40cb4a…1c10), facts.sqlite b805d0fe…064a, cap 20. Report: `z13_3_pilot_report.py` on the rows
(sha256: dev_sql 932ce677…dae0, dev_page 255a023b…ec9, report cee1d2cb…4e0e; smoke rows 7b318b1b…197f and 3b7a6dd5…4127).
- **Smoke:** 14 of 14 rows valid; it passed.
- **The budget bound.** 2,485 of 2,500 calls were used. A_sql finished 193 of 193 items (926 calls). A_page stopped cleanly before
  item 169 (168 items, 1,450 calls). Items run in type order, so 25 of A_page's 26 `with_image` items are missing.
- **Ended:**
  - A_sql: 169 answer, 13 cap, 1 cap_unparsed, 10 repeat; 1 invalid.
  - A_page: 123 answer, 24 cap, 8 cap_unparsed, 12 repeat, 1 repeat_unparsed; 9 invalid, 8 of them `absent_unit`.
- **No finish = length.** The largest prompt was 21,480 tokens, below the context guard.
- **Round cap by the rule:** 292 answered rows, nearest-rank p95 of rounds used = 10, so **R = 12**. It is computed on
  incomplete data: A_page lacks `with_image`, the type with A_sql's longest answered runs.
- **Tool-use format errors found:**
  - A_page: 101 `read` calls named a page id that does not exist. In 92 of them, the search had listed the id with its prefix
    (`insight:doc-…`) and the model dropped the prefix. In 9, the id did not exist even with the prefix. 62 of 168 rows had at
    least one such call.
  - A_sql: 39 format rounds in 4 rows. 17 of them are one row repeating a complete answer object followed by an extra `}`, which
    the parser rejects. 22 replies contain no JSON object.
- **The prompt revision (the one allowed, for format errors only):** one sentence in A_page's system prompt says to copy the
  page_id exactly as the search lists it, including the part before the colon. Nothing has run with it yet. The count of format
  errors after it needs calls beyond the pilot's budget.
- **Not revised:** wrong answers. One is named here only as a pilot observation, not as a result: on `node_os`, A_sql never
  queried `pve_host` or `guest` to go from the machine to its Proxmox node (0 of 30 rows).
- **Calls for the test, recomputed from the pilot's rates** (an estimate: it truncates the pilot's rows and does not simulate a
  different cap):
  - cap 20: A_sql 4.80 per item, about 2,350 for 490; A_page 8.63 per item, about 4,230.
  - R = 12: about 2,040 + 3,410 = **about 5,450 for the test alone**, above §8's 3,900.
  - A_page's rate lacks `with_image`, and the prefix errors inflated it.
- These were open after the first run and are decided (§9): the A_page rerun, R recomputed after it, and the test's cap.

### 4a.2 A_page rerun with the revised prompt (2026-11-29, 20:37:08–21:33:19 UTC)

Agent ea6c3860…bc6f (commit dbc47e03), all 193 development items, cap 20, own budget of 1,400 calls (1,366 used, 1,357 of them
model calls in rows). Rows `dev_page_v2.jsonl` 3cb73543…409f, report (A_sql from the first run, A_page from the rerun)
`pilot_report_v2.json` 66eec6c1…0918. A first start at 20:36:56 was 4 s before its own time window and stopped with no model call.
- **193 of 193 items** ran.
- **Ended:** 165 answer, 20 cap, 4 cap_unparsed, 4 repeat.
- **Invalid:** 4 of 193 (2.1 %), all `absent_unit`. The first run had 9 of 168 (5.4 %), above §6's bound; the rerun is within it.
- **No finish = length.** The largest prompt was 15,538 tokens.
- **Format errors before and after the revision:**

  | | First run (168 items) | Rerun (193 items) |
  |---|---|---|
  | `read` calls | 689 | 673 |
  | read of a listed id with the prefix dropped | 92 | 0 |
  | read of an id that does not exist at all | 9 | 4 |
  | read of an existing id with a part out of range | 0 | 1 |
  | rows with such an error | 62 | 4 |
  | format rounds (no parsable JSON object) | 1 | 0 |

  A_sql's parser is unchanged (coordinator), and A_sql was not rerun. Its 39 format rounds in 4 rows (§4a.1) stand as they are
  and are reported the same way on the test.
- **R by the same rule**, on 334 answered rows (169 A_sql, 165 A_page): nearest-rank p95 of rounds used = 10, so **R = 12**. It
  is the same value as on the first run.
- **The test runs with R = 12 for both arms.** The prompts are the ones of agent ea6c3860. The cap number in both prompts
  ("at most {cap} tool calls") is 12. The frozen agent (541c4bcb…2f23) differs from ea6c3860 only in run control: the window is
  checked before every item (§8). Its prompts, tools, parser and scoring are unchanged (`git diff dbc47e03` touches the docstring and
  three lines in the item loop).
- **Not revised, pilot observation only:** on `node_os`, A_page has 1 of 30 right and A_sql 0 of 30.
- **Calls, recomputed from the two runs by truncating each row at R + 1 = 13 calls:**
  - A_sql 4.17 per item, so about 2,040 for 490.
  - A_page 6.02 per item, so about 2,950.
  - Together about **4,990**, under the 6,000 cap (§8). It is an estimate, not a simulation of the cap.
  - Seconds per item in the pilot: A_sql 16.4, A_page 17.4.

## 5 Hypotheses (to be fixed before any test call)

- **C1 (primary):** S_T − A_sql in right, paired on the 490 items, with an anchor-clustered bootstrap CI (10,000 resamples, seed
  "z13-3-2026").
  - "The rule path beats a fair SQL agent" holds iff the lower bound > 0.
  - "The two are practically equal" holds iff the CI lies inside ±5 points.
  - Anything else is inconclusive.
  - **No directional prediction for C1.** No primary source compares the two on the same data (§2). The SQL-agent literature
    reports strong filters and counts on clean schemas, and schema-linking and JOIN errors that our six tables make less likely.
- **Directional predictions per type** [direction], with their basis:
  - A_sql is at least as good as S_T minus 5 points on the three counting types and on the set type. Basis: TAG and StructGPT, where
    computation goes to the executor, not the model.
  - A_sql is below S_T on absence items with uncovered guests (`not_inventoried` or `units_not_listed` > 0). Basis: MCI-SQL §3.3.3
    and the NOT IN / NULL semantics. These items are scored separately as a subgroup.
  - **Descriptive only, no decision rule (coordinator's freeze check):** A_sql against S_T on > 2 hops. The expectation, written
    before the pilot, was that A_sql is below S_T there. Basis: the JOIN errors in Spider 2.0, and the fall of accuracy with
    iterations in ReAcTable. It is reported as the paired difference on `node_os` with its CI (same bootstrap as below), marked
    "descriptive: definition chosen after the pilot (§4a.1)". It is not counted as a met or failed prediction.
    - **Operational definition, added after the pilot.** Hops are the relation steps from the item's anchor to the answer:
      - `node_os` has three: image → machine (container), machine → node (`pve_host` or `guest`), node → OS (host).
      - `absent_unit` has two, the counts and `with_image` one, and `agree` one step per source.
      - So "> 2 hops" is exactly `node_os` (100 of the 490 test items).
    - **Disclosure.** The prediction was written before the pilot (commit 2ed80276, 2026-11-29T16:35:04Z). Its operational
      definition was not; it is added here after the pilot, which showed A_sql at 0/30 on `node_os` (§4a.1). The test of this
      prediction would not be independent of what was seen on the development items: a confirmatory label would test an
      operationalisation picked on the data. So it is descriptive only.
  - A_page is above R_f_T on absence and set. Basis: IRCoT, ReSP, QAMPARI (paging against fixed top-k).
  - A_page is below A_sql on counting. Basis: TAG, where counting is left to the model.
- **Decision rules for the per-type predictions** (all of the above except the descriptive > 2-hop line). They are secondary: there is no correction for multiplicity, and they are
  reported as secondary. All use the paired difference in right on the items of that type or subgroup, with the same
  anchor-clustered bootstrap (10,000 resamples, seed "z13-3-2026"), as a two-sided 95 % CI.
  - "A_sql ≥ S_T − 5 points" holds iff the lower bound of A_sql − S_T is > −5.
  - "X below Y" holds iff the upper bound of X − Y is < 0.
  - "X above Y" holds iff the lower bound of X − Y is > 0.
  - Otherwise the prediction is not met. A subgroup with fewer than 10 items is reported descriptively only.
- **Reused rows** (no new call), sha256 as in RESULT_Z13_2P:
  - S_T: `test_s_t.jsonl` 53b17201…8c16.
  - R_f_T: `test_rf_t.jsonl` e4a0acf5…58a2.
  - Items: `test_items.jsonl` b643311c…cd54.
- **Scorer:** written after the freeze and before any Z13-3 outcome is opened, as in Z13-2P. It uses Z13-2's frozen
  `score_reader` (`z13_2_reader.py` 3e267393…7c36, as in PREREG_Z13_2.sha256). It runs once, after both arms have finished or
  the cap has bound.
- **C2:** S_T − A_page, the same way.
- **C3, per type** (descriptive): where A_sql loses. Expected candidates are absence with coverage (closed-world semantics) and the
  > 2-hop join.
- **C4 (descriptive):** the cost per item (rounds, tool calls, time) of each arm.

## 6 Validity

- Invalid rows ≤ 5 % per arm. In the pilot: A_sql 1/193; A_page 9/168 on the first run, 4/193 after the revision (§4a.2). A row is invalid if the forced final answer at the cap does not parse, or a model call fails after 3
  attempts. Such rows are counted per type and not scored. Rows that ended by the cap are counted separately, whether right or
  wrong.
- Server record (build, slots) at each arm's start and end.
- No host, unit or image name in code, prompt or schema description. The schema names columns, not values.

## 7 Limits known now

- **One parser.** A_sql reads the same parsed facts as S, so "right" is still agreement with the parser. An independent factual
  check (a second source) is a separate step that needs its own decision.
- **One model**, the 35B. Speculative decoding as in Z13-2P.
- **Templated items** only. Z13-2P covers the wording.
- **A_sql is given the parser's refusals.** Facts the parser refused are absent for it as for S. That is fair for the inference
  question, and it hides parser errors from both arms alike.

## 8 Resources (approved by the user)

Model calls on the 35B only. A round is one call.
- The v2 estimate was about 1,550 calls for the pilot and 3,900 for the test (4 rounds per item). The pilot used 2,485 calls, plus
  the A_page rerun (§4a.1).
- **Test:** hard cap of **6,000 calls** for both arms together. User decision, relayed 29.11.2026: "Ja, bis 6.000 für den Test
  (Empfohlen)". Night windows on the 35B. If the cap binds, the run stops cleanly and the missing items are named.
- The recomputed estimate is about 4,990 calls at R = 12 (§4a.2). It is a truncation of the pilot's rows, not a simulation.
- **Order and split, so that a binding cap cannot remove a whole type or the primary line:**
  - A_sql runs first, on all 490 items, for C1. It is the primary line and the cheap arm, at about 4.2–4.8 calls per item in
    the pilot.
  - A_page runs after it, with what remains of the 6,000.
  - Both arms take the 490 items in one seeded random order (seed "z13-3-order", the same order for both arms), not in type
    order. Missing items are then a seeded random subset, never a type.
  - C1 and C2 are computed on the items their arm finished, paired with S_T on the same ids. The number of missing items is
    reported per type.
  - The order file is `z13_3_order.py` on Z13-2's frozen `test_items.jsonl` (b643311c…cd54), giving `test_items_order.jsonl`
    (13ac35ed…6983). The build is deterministic: two builds are byte-identical.
- Time, scaled from the pilot: A_sql about 16 s per item, so about 2.2 h for 490; A_page about 17 s per item, so about 2.4 h.
  This is an estimate.
- **Slots (coordinator):** A_sql on 30.11.2026 from 19:00 UTC, A_page on 01.12.2026 from 19:00 UTC, each in the window
  19:00–22:58 UTC.
- **Across windows.** An arm that does not finish in its window continues in the next window the coordinator gives, with the same
  order file, the same output file and the same budget file. A_page starts only after A_sql has all 490 rows or the cap has bound.
  - The agent checks the window before every item, with no model call. When it is over, the process stops before the next item.
    An item started inside the window runs to its end: in the pilot at most 139 s (A_sql) and 114 s (A_page).
  - A restart skips every id that has a row, valid or not, so no item is run twice and none is retried by choice.
  - The budget file carries the count across windows. A process killed during an item keeps that item's reservation, so the
    count can only be too high, never too low.
  - Checked offline before the freeze by `scripts/z13_3_resume_check.py` (fake model, 7 smoke items, window closed after 3):
    3 rows, a clean stop, then 4 more on restart in the same order, none twice; budget 7 then 16, as computed.
- Load rules as in Z13-2P: at most 2 in flight with the guard, and short prompts by day on working days or in a coordinator slot.
- No 3070 and no Claude subagent sessions.

## 9 Decisions (taken)

All relayed by the coordinator, verbatim:
- Both agents, and the DB copy is kept: "Beide Agenten, Kopie behalten (Empfohlen)". This is option 1a below.
- The pilot's A_page rerun: "Ja, alle 193 Fragen (Empfohlen)".
- The test cap: "Ja, bis 6.000 für den Test (Empfohlen)".
- R is recomputed after the rerun by the same rule. That was the coordinator's call.
- The A_sql parser is unchanged. Also the coordinator's call.

The options as they were put:

1. **The DB copy for A_page.** It needs the 590 inventory page texts. Two options:
   - (a) Keep `vi-prodcopy-2311` read-only until Z13-3 ends, instead of deleting it right after Z13-2P. No new copy; its kb equality
     is already checked (0dd7f508…), and it is deleted after Z13-3 with KEEP_SHA256. **Recommended**: one copy fewer than (b).
   - (b) Delete it after Z13-2P as planned, and make a new copy for Z13-3. That copy needs the approval and a new kb-equality
     check.
   A_sql needs no copy: it is built from `kb.lp`.
2. The resources of §8.
3. Whether A_page is run at all, or only A_sql (then no copy question).

## 10 Frozen files (sha256, also in `docs/PREREG_Z13_3.sha256`)

- `docs/PREREG_Z13_3.md`: in the .sha256 file (a file cannot hold its own hash).
- `scripts/z13_3_agent.py` 541c4bcbdba209d61b9f64ab53976e2947f1dc158d311215a0073a9bb4f62f23
- `scripts/z13_3_order.py` 23f2dfdacb03d012f90a0b175263919b6109908c135c929e6e57ac8a6c7e0ce8
- `scripts/z13_3_pilot_report.py` 4334e3926cab054fe7edb7f551d220cdb618f09a3d2681d9ab8c5220f74ece47
- `scripts/z13_3_resume_check.py` 0d3e26d8ca558c3c4efb354591b67d40e00be816270dd569d69215e1cc0f6d5c
- `scripts/z13_2_reader.py` 3e26739321841c37546980a2d25ba938c5b0168259688b469f3f89577a12b0dc (Z13-2's, unchanged)
- `scripts/z13_2_llm.py` 81b4f78331c999e23a4381f8410f1d6c191c2ba5a8474b4ffb00bbf5be1c930b (Z13-2's, unchanged)
- Data, not in the repository: `facts.sqlite` b805d0fe8bd2bb1bd8e43dea4565bcd35e2673e25f39aeaea31c7bf313f2064a;
  `test_items.jsonl` b643311c9a02b4025bb9ba8b09e059a29f09c9fda67fbff1b812ab50cfcfcd54; `test_items_order.jsonl`
  13ac35edf08e9e17b3261ec28474330d6f98ed632121d292bef8542df4166983; reused rows `test_s_t.jsonl`
  53b1720106e0bac27b8fd1cd296944d8e0b710e8bfbe27d122cb99d377d38c16 and `test_rf_t.jsonl`
  e4a0acf5f13ef1a6a8b44e8e866f3312883b220085511eba3d731683b0b358a2.
- **Not frozen yet, by design:** the Z13-3 scorer. It is written after this freeze and before any test row is opened, uses the
  frozen `score_reader` above, and is committed with its sha256 before the first test row is read (coordinator, freeze check).
