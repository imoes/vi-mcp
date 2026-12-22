# PREREG Z13-4: the offline gate for stage C, on fresh questions in real phrasing

**Status: FROZEN** at the commit that adds docs/PREREG_Z13_4.sha256. Written 2026-12-03 by the Z13 strand (40); draft f03c3cef
(12:11:45Z date -u) checked by the coordinator, who answered §10 and asked for a rewrite of table A2 (below). Before the freeze no
question was generated, no writer, labeller or translator ran, and no Z13-4 data existed. Any change after the freeze is a named
deviation.

**Decisions:**
- User decisions of 03.12.2026, relayed by the coordinator (received here before 12:06:37Z date -u), verbatim "7b, 3 ja großes
  Modell testen":
  - (7b) The live shadow gate of PLAN_Z13_IN_VI §8a is replaced by a pre-registered offline gate on a fresh question set.
  - (3) The large model is tested as the goal translator on real phrasing.
- Requirements set by the coordinator (12:06Z): questions in real phrasing written by agents that never saw the templates, the
  Z13-2 items or any Z13 output; gold atoms labelled blind by a second agent, disagreements adjudicated and counted before any run;
  arms parser and large translator; primary measure the wrong-goal rate with a one-sided 95 % Clopper–Pearson upper bound ≤ 1 %;
  everything pinned by sha before generation; one run; data internal; large-model calls only 17:00–07:00Z after Z2 night 2.
- **The outcome only informs.** Switching stage C on stays a separate user decision.

**Owners:** this prereg, the question set, the gold labels and the scoring: strand 40. The large-translator arm (code in the
vi-logic-path branch): session-86. Recount: the coordinator.

## 1. Question

Z13's goal step turns a question into one goal atom `goal(TYPE,"ARG1",ARG2).` or `goal(none).`; clingo does the rest. Every
measurement so far used template questions:
- the literalness audit of 28.11.2026 found the gold constants verbatim in 246 of 246 Z13-2 development constants;
- the template parser reproduces 490/490 Z13-2 test atoms with 0 wrong (RESULT_LOGIC_GATE_D1, d1);
- the 7 real searches with a type cue logged on production between 24.11 and 01.12.2026 were keyword style, 5–12 words, and the 42
  templates matched none of them (coordinator's count).

**Question:** on questions phrased the way people search, how often does the large translator write a goal atom that is wrong, and
how many questions does it answer at all?

**Prior expectation (Hypothese):** the parser covers close to 0 % of the answerable items. The large translator covers more, with
most losses as `goal(none)`. Its wrong goals are rare but not zero, because real phrasing leaves the type open more often than a
template ("vms on N" may mean all guests or the running ones).

## 2. The frozen inventory

- **Fact base:** kb/kb.lp of Z13-2, 29,881 facts, sha256 0dd7f5081a83be1e7b314d73a03659feb90a24dfa19dbfabb083aa85d6c3b9c9 (its
  kb_meta.json names the production copy of 27.11.2026 it came from; that copy is deleted, the facts remain). No new production
  copy is needed.
- The same file is the knowledge base for both arms, for the type check inside the repair rounds and for the end-to-end answers.
  It is read by the vi-logic-path package's own fact loader, as in gate d1.
- **Entities:** the eligible (type, arguments) pairs come from Z13-2's own eligibility code (scripts/z13_2_items.py anchors(),
  commit 240f5fd0) over this kb. Counts on this kb (computed for this draft; counts only):

  | type | eligible pairs | distinct first argument |
  |---|---|---|
  | count_guests | 52 | 52 |
  | count_stopped | 52 | 52 |
  | count_containers | 185 | 185 |
  | absent_unit | 1,309 | 17 |
  | with_image | 416 | 18 |
  | agree | 498 | 498 |
  | node_os | 553 | 553 |

  The 10 short names held by more than one host are excluded, as in Z13-2.
- No train/test split is needed: no arm is tuned on these questions. The template parser and the large-translator prompt are
  frozen code (§5).

## 3. The questions

### 3.1 Assignments (deterministic, written before any writer runs)

A script `scripts/z13_4_assign.py` (pinned by sha before generation) draws **600 assignments** with
`random.Random("z13-4/<class>")`:

| intended class | n | entities |
|---|---|---|
| each of the 7 types | 60 (30 de, 30 en) | drawn from §2's eligible pairs; an entity occurs at most twice per type, then in both languages. absent_unit and with_image: spread over their nodes first (round robin), then over units / images |
| out-of-type ("near miss"), 9 kinds × 20 | 180 (90 de, 90 en) | drawn from the same pools as the type they resemble |

The 9 near-miss kinds are needs about the same entities that no type answers exactly:
1. how many guests on node N are running;
2. which guests on node N do have unit U;
3. the operating system of host H;
4. the IP address of host H;
5. which containers run on host H (a list, not a count);
6. which node has the most guests (no entity);
7. how to restart unit U on host H;
8. which hosts run image I (no node named);
9. CPU or memory of node N.

The intended atom (or `goal(none)` for a near miss) is stored with the assignment and is never shown to a writer, the labeller or
the adjudicator.

### 3.2 Writers

- **6 fresh subagents** (general-purpose, a new context each), 100 assignments each. The 600 assignments are shuffled with
  `random.Random("z13-4/deal")` and dealt round robin, so every writer mixes classes and languages.
- Each writer gets **only** the brief (scripts/z13_4_writer_brief.txt, Appendix A) and its 100 lines of "id + language + need".
  No template, no Z13-2 item, no Z13 output, no other writer's lines, no type names, no goal atoms.
- Each need is a plain-language sentence with the entity names filled in (scripts/z13_4_needs.json, Appendix A table A2). The
  files are authoritative; the appendix reproduces them.
- **No template wording (rule set by the coordinator):** no need sentence and no sentence of the brief shares a word 3-gram with
  any Z13-2 template, German or English. Checked by scripts/z13_4_need_overlap.py (lower-cased words; a template slot and a need
  placeholder are the same token, so 3-grams around names count; nothing excluded). The first draft's table failed this check
  (the coordinator counted up to 7 shared 3-grams per sentence, e.g. with_image and node_os); it was rewritten until every count
  was 0. The counts and shas are in §3.4. The need texts were still written by this
  strand, which knows the templates; the parser arm's exact share remains the measure of what template wording reaches the
  questions (§6).
- Output per writer: one JSONL line per assignment, `{"a": <assignment id>, "q": <search text>}`.
- **Fixed checks (no model):** every assignment has exactly one non-empty line; 2–20 words; no line break; no quotation of the need
  sentence (a word 6-gram shared with the need text is a copy). A failing line goes back to the same writer once, with the check's
  name; a second failure drops the item (counted, with the reason).

### 3.3 Gold labels, blind

- **Labeller:** one fresh subagent. It gets Appendix B (verbatim, pinned), the gazetteer of the kb (host short names, guest names,
  units, images — the lists the package's loader builds) and all questions, shuffled with `random.Random("z13-4/label")`, with
  their ids only. It does not see assignments, intended atoms, writers or any translator output.
- For each question it writes a **gold set**: the acceptable atoms, or `goal(none)`. The rule (Appendix B): an atom is acceptable
  iff the answer its type returns, for the entities named, contains what the question asks for, without a further step and without
  answering a different quantity; entity arguments are written exactly as in the gazetteer; a question whose entity matches no
  gazetteer entry or more than one gets `goal(none)`.
- **Agreement check (fixed rule):** agreement iff the labeller's set contains the intended atom, or both are `goal(none)`.
- **Adjudication:** every disagreement goes to a third fresh subagent with Appendix C, the question, the gazetteer and the two
  labels as "label 1" and "label 2" in random order (`random.Random("z13-4/adj")`), not saying which is the intent. Its set is
  final. The counts (agreements, disagreements by intended class, adjudicated to which side, neither) are committed before any arm
  runs.
- **Answerable item:** its final gold set contains an atom other than `goal(none)`.

### 3.4 Pinned at the freeze

| file | sha256 |
|---|---|
| scripts/z13_4_needs.json | 7b7396f3428d0483402fe4931bd07144302dffd4732375dee5e0756a9764ee80 |
| scripts/z13_4_writer_brief.txt | e4b2b3d93c1e7f337461d8408d7545f92837b33ee204e37b4478cb9f939653a1 |
| scripts/z13_4_need_overlap.py | 3622f9717a6af256a1c70d909cc7c78bef880f1c1229223020b15621315d9c7e |
| scripts/z13_2_templates.json (the reference of the check) | 18bf5d1aca74eac0a6ed82ba4593193acc7ee3da4a37f523f74a33920c53a4f6 |

Overlap check at the freeze: 314 distinct template 3-grams; shared 3-grams 0 for each of the 16 need sentences and 0 for the brief.

### 3.5 Stage-2 pin (before any arm runs)

A short addendum, docs/PREREG_Z13_4_stage2.md, records only: the sha256 of the assignment file, of each writer's output, of the
question file, of the labeller's and the adjudicator's output and of the final gold file; the counts of §3.2–3.3; n and the number
of answerable items; the arm code commits and file shas. It may not change §5–§7. The questions and labels themselves stay in the
internal data directory and are never committed.

## 4. What the questions may and may not test

- They are written by Claude subagents from need descriptions, not by people. They test phrasing that was not built from the
  templates; they are not a sample of real searches.
- The entity names are given to the writers as short names (images and units may be shortened "as a person would", Appendix A).
  Questions without an exact gazetteer name are expected to cost coverage, not to cause wrong goals.

## 5. Arms (the same offer of names, units and images for both)

**The offer.** Both arms get the lists of the package's goal step: `names_for(kb, cands, question)` and `mentioned(question, …)`
for units and images (vi_mcp/inventory_rules.py, vi-logic-path).
- **Candidates are empty** (`cands = []`): this offline gate has no search. In production the candidates come from the search's
  hits. The difference matters only when the question names no host-like word: the package already restricts the offer to the names
  the question contains whenever it contains one (research change 8). Named as a limit.
- The type check inside the repair rounds runs against all pages of the frozen kb, as in gate d1.

| arm | translator | role |
|---|---|---|
| **L (primary)** | `large`: vi_mcp.inventory_rules.translate, the stage-A goal step: the 27B model behind the shared endpoint, the per-question GBNF grammar, at most 3 rounds (one call and at most 2 repairs after a parse or type error), temperature 0, thinking off, **no max_tokens / n_predict** | decides the gate |
| P | `parser`: the template parser ported from parser M (vi_mcp.inventory_translate, default translator) | descriptive: what template wording remains |

- The final atom of L is the atom after the last round; a run that ends in an error counts as abstention.
- Pinned in the stage-2 addendum, before any arm runs (§3.5): the vi-logic-path commit and the sha256 of inventory_rules.py, inventory_translate.py,
  inventory_facts.py, rules/inventory.lp and the arm script; the model name the endpoint reports (from its /props or /v1/models),
  recorded at run start and end. The arm's author (session-86) never sees the questions, the labels or any output before the
  pin; the arm code is pinned before it first runs on the questions.
- **Load rules for L:** 1 request in flight; the coordinator's /slots rule; only 17:00–07:00Z and only after Z2 night 2 has
  finished. Estimate (Schätzung): 600–1,800 short calls, about 1–2 h.

## 6. Measures (per item; arms kept apart)

Every item falls into exactly one class per arm:
- **exact:** the final atom is in the gold set and is not `goal(none)`;
- **wrong_goal:** the final atom is not `goal(none)` and is not in the gold set. This includes a goal on an item whose gold is
  `goal(none)`;
- **abstain:** `goal(none)`, a parse or type error after the last round, or a run error. Never counted as wrong.

Secondary and descriptive:
- **Coverage:** exact / answerable, Wilson 95 % CI; per type, per language, per writer.
- **wrong_goal split:** on answerable items (wrong type or argument) and on `goal(none)` items (a goal where none fits); per
  near-miss kind.
- **First round:** the same classes on the first round's atom; the number of repair rounds used.
- **End to end:** for every item with a non-none final atom, `inventory_rules.answer` over all pages of the frozen kb (as gate d1),
  compared with the answer of the gold atom: equal / named state / different. For wrong goals the answer is reported as what the
  caller would have seen.
- **Latency of L:** the summed call time per item, p50 and p95; prompt tokens.
- **Literalness:** the share of answerable items where P is exact (template wording), and the share where every gold argument occurs
  verbatim in the question.
- **Clustering:** an entity-clustered bootstrap of L's wrong_goal rate (10,000 resamples, `random.Random(0)`), descriptive only;
  the primary bound treats items as independent (named limit).
- **Labelling:** agreement before adjudication, Cohen's κ over the classes {intended type, none}.

## 7. Decision (registered; arm L; unit = item)

Let n = all scored items after §3.2's drops, a = the answerable items among them, k = L's wrong_goal count over all n items.

- **GATE PASS** iff a ≥ 299 and the one-sided 95 % Clopper–Pearson upper bound of k / n is ≤ 1 %.
  For n = 600: k = 0 gives 0.50 %, k = 1 gives 0.79 %, k = 2 gives 1.05 %. So at n = 600 the gate passes with at most 1 wrong goal.
- **GATE FAIL** iff a ≥ 299 and the bound is > 1 %.
- **NOT DECIDED** iff a < 299, or arm L did not finish on every item. Reported with the reason.
- P never changes the verdict. A GATE PASS says the large translator is safe enough on this kind of phrasing; it does not say
  stage C helps. There is no coverage minimum (coordinator, §10). **The RESULT's first lines state the verdict and L's coverage
  side by side** (with its CI), because the user decides on stage C with both.

## 8. Procedure

1. **Freeze** this prereg after the coordinator's check (commit + sha file), and send the sha.
2. **CPU:** write and pin `z13_4_assign.py`; run it; record the assignment sha.
3. **Writers** (6 subagents, Appendix A), fixed checks, at most one redo per failing line.
4. **Labeller** (Appendix B), agreement check, **adjudicator** (Appendix C) on disagreements; final gold.
5. **Stage-2 addendum** committed (§3.5); sha to the coordinator. session-86 sends the arm commit and shas; both pinned there.
6. **Arm P** on CPU. **Arm L** in one night run under §5's load rules. One run; a rerun only after a technical failure, documented
   with its cause. Every reply is written to disk as it arrives.
7. **Scoring** with a pinned score script, twice, sha compared; the coordinator recounts; the result goes to the user through the
   coordinator. Nothing further starts by itself.

**Data:** the questions contain internal host names. They stay in an internal data directory (`~/Dev/data/z13-4/`, not committed,
never sent to a cloud GPU or external service other than the model provider that runs this session's own subagents). The 27B runs
on the internal endpoint. Only counts and hashes are committed.

## 9. Limits named in advance

- **Writers are models, not people.** One model family writes, labels and adjudicates. The phrasing is fresh, not real.
- **The need texts were written by a strand that knows the templates** (§3.2); the parser's coverage shows how much template
  wording leaked.
- **Gold is a judgement.** One labeller plus one adjudicator; the agreement is reported.
- **Candidates empty** (§5): production differs for questions without a host-like word.
- **Old facts.** The kb is from 27.11.2026; answers are checked against it, not against the systems today. No independent factual
  check (PLAN_Z13_IN_VI §8 test 9 stays open).
- **One run on a shared endpoint.** At temperature 0 the 27B endpoint gave a different answer for 10 % of identical short prompts
  under shared load (VI insight:8db20f3c…, 28.11.2026); this run is one draw.
- **Entities repeat** (up to twice per type; 52 nodes for the two count types). The primary bound assumes independent items; the
  clustered bootstrap is reported beside it.
- **Mix of classes is chosen, not observed.** 420 intended in-type and 180 near-miss questions do not reflect how often each occurs
  in real searches; the wrong-goal rate is a rate on this mix.

## 10. The coordinator's answers to the draft's open points (03.12.2026, after 12:12Z)

1. The bound is over **all** items; a goal on a near-miss is the harmful error. "a ≥ 299" stays a separate condition.
2. 420 in-type + 180 near-miss: accepted; the mix limit stands in §9.
3. The writers get no real search as an example; the style description of the brief is enough (no copying, and the real searches
   are internal text).
4. No coverage minimum in the gate; coverage stands next to the verdict in the RESULT's first lines (§7).
5. Table A2 had template wording; rewritten under the 3-gram rule (§3.2, §3.4).
6. Data: the questions pass through the model provider of this session family's subagents, the same exposure as all internal work
   in these sessions; covered. They stay out of git, RunPod and public repositories.

## Appendix A — writer brief (verbatim copy of scripts/z13_4_writer_brief.txt; table A2 = scripts/z13_4_needs.json)

> You work in the IT department of a media company. Your internal knowledge base has one documentation page per server. A hypervisor's page (Proxmox) lists the VMs and LXC containers it carries, each with its state. Other servers' pages list the Docker containers that are up, with their images, and the enabled and active systemd services.
>
> Below are 100 lines. Each line has an id, a language (de or en) and something you want to find out. For each line, write the text you would type into the knowledge base's search box to find it out, in that language.
>
> - Write it the way you really search: usually a few keywords, about 5 to 12 words; sometimes a short question. Lower case and missing articles are fine.
> - Do not copy the description; say it in your own words, and vary your wording from line to line.
> - Use server and machine names exactly as given. Image and service names you may shorten the way a colleague would (for example without a registry prefix, a tag or ".service").
> - Write only the search text, no explanation.
>
> Answer with one JSON object per line: {"a": "<id>", "q": "<your search text>"}

**Table A2 — need sentences** (N hypervisor = Proxmox node, H server, G machine, U systemd service, I Docker image; the sentence is
English for both languages, the line's language field tells the writer which to write in):

| class | need sentence |
|---|---|
| count_guests | Find out the total count of VMs and LXC containers that hypervisor N carries, in any state. |
| count_stopped | Find out how many of the VMs and LXC containers hosted by hypervisor N are currently shut down. |
| count_containers | Find out the count of Docker containers that are up on server H. |
| absent_unit | Find out which VMs hosted by hypervisor N lack the systemd service U. |
| with_image | Find out which VMs hosted by hypervisor N have a Docker container built from image I. |
| agree | Find out on which hypervisor the machine G is placed. |
| node_os | Find out what OS the hypervisors run that carry the machines using Docker image I. |
| near 1 | Find out how many VMs and LXC containers hosted by hypervisor N are up right now. |
| near 2 | Find out which VMs hosted by hypervisor N have the systemd service U. |
| near 3 | Find out the operating system of server H. |
| near 4 | Find out the IP address of server H. |
| near 5 | Get a list of the Docker containers that are up on server H. |
| near 6 | Find out which hypervisor carries the most VMs. |
| near 7 | Find out how to restart the systemd service U on server H. |
| near 8 | Find out which servers have a Docker container built from image I. |
| near 9 | Find out how many CPU cores or how much RAM hypervisor N has. |

## Appendix B — labeller brief (verbatim)

> You label search questions about servers with the query that answers them. There are seven query types. Each returns exactly
> what is listed, for the names given:
>
> | atom | returns |
> |---|---|
> | goal(count_guests,"NODE",none). | the number of guests (VMs and containers) a Proxmox node lists, all states together |
> | goal(count_stopped,"NODE",none). | the number of a Proxmox node's guests that are stopped |
> | goal(count_containers,"HOST",none). | the number of containers running on a server |
> | goal(absent_unit,"NODE","UNIT"). | the guests of a Proxmox node that do not have the systemd unit |
> | goal(with_image,"NODE","IMAGE"). | the guests of a Proxmox node that run a container from the image |
> | goal(agree,"GUEST",none). | the Proxmox node(s) the documentation names for a machine, and whether those sources agree |
> | goal(node_os,"IMAGE",none). | the operating systems of the Proxmox nodes that host the machines running the image |
>
> For each question write the set of atoms that are acceptable:
> - An atom is acceptable if what it returns contains what the question asks for, for the names in the question, without a
>   further step and without answering a different quantity (for example, "running guests" is not "all guests").
> - Write names exactly as they appear in the attached lists (NODE, HOST and GUEST from the names, UNIT from the units, IMAGE from
>   the images). If a name in the question matches no entry, or more than one, the question cannot be answered.
> - If no atom is acceptable, the set is ["goal(none)."].
> - Usually one atom is acceptable. List more only if each of them fully answers the question.
>
> Answer with one JSON object per line: {"id": "<id>", "gold": ["<atom>", …], "note": "<at most one sentence, only if unsure>"}

## Appendix C — adjudicator brief (verbatim)

> Two people labelled the search question below with the query that answers it, using the rules and lists attached (the same as
> theirs). They disagree. Decide the correct set of acceptable atoms by the rules. You may choose label 1, label 2, or a different
> set. Answer with one JSON object: {"id": "<id>", "gold": ["<atom>", …], "reason": "<one sentence>"}
>
> (Attached: Appendix B's rules and table, the lists, the question, label 1, label 2.)
