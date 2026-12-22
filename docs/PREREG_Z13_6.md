# PREREG Z13-6: the LVc goal step with the offer fix and the entity check, on a fresh question set

**Status: FROZEN** at the commit that adds docs/PREREG_Z13_6.sha256. Written 04.12.2026 by the Z13 strand (40) at the coordinator's
request (~22:27Z).
- **Draft history:**
  - revision 1 at 57a7269c / 9d977ced;
  - revision 2 at 35d5a618 (sha 9c0858bf…): the user's bar, the answers to O2–O5, the entity check.
  - The coordinator reviewed revision 2 and approved the freeze. The approval was received between 23:27:31Z (the end of the entity
    regression) and 23:31:37Z (date -u). The condition: the writer brief and
    the labeller and adjudicator rules (Appendices A–C) are frozen in the same commit, under final names, with their shas pinned.
- **Changes from revision 2 to this frozen text:**
  - the brief's final name and sha (§2, §3);
  - the full verbatim Appendices A–C;
  - the pinned CPU scripts and seeds (§3);
  - the leak and brief-copy checks (§3);
  - count-type confusion as the error class to watch (§6).
- **No Z13-6 data existed at the freeze:** no assignment, writer, labeller or arm had run. Any change after the freeze is a named
  deviation.

**History:**
- Z13-4 failed its gate: arm L had 87 wrong goals of 600 (RESULT_Z13_4.md).
- Development on Z13-4's spent items (DEV_Z13_LV.md, DEV_Z13_LV_RESULT.md, DEV_Z13_LVC.md) found the arm LVc:
  - 14 wrong goals and coverage 0.4776, on spent items only;
  - 9 of those 14 cannot be reached by tuning sentences or the check: 4 none-gold boundary items and 5 image offer misses.
- The offer miss is fixed in the logic tree (§2). The boundary items are addressed in the writer brief and the labeller rules
  (Appendices A and B).
- The coordinator capped tuning on the spent set, so this is the next step whatever the spent-set count is.

## 1 Question

On a fresh set of questions in real phrasing, how often does the frozen LVc goal step with the offer fix write a wrong goal atom? How
many answerable questions does it answer exactly?

**Prior expectation (Hypothese):**
- Whether the wrong-goal count stays within the 2 % bar (k ≤ 6 at n = 600, §5) is open.
  - On the spent set, LVc had 14 wrong goals. 5 were offer misses, now fixed; 4 were boundary items that the new brief should
    reduce.
  - The offer-fix run had 9 wrong goals, one of them the "v3" case that the entity check now rejects.
- A fresh set is expected to bring new near-miss and phrasing errors that the spent set did not show.
- Coverage is expected near the spent set's 0.48. The polarity check costs count_guests (§6).

## 2 The arm (frozen before any Z13-6 question exists)

| part | pinned |
|---|---|
| runner | `scripts/z13_6_run.py --arm LVc` (O3), z13 commit 1a12744a, sha 32d9dba37b55ec1cace5b470f922965efc4f6fa1ac8f39dccd310d8d8f35daa0: a copy of `scripts/z13_lv_dev.py` (2808d897, sha 97afa616…) with one change, the goal step's type check calls `inventory_rules.type_check` |
| sentences, contrast sentence, prompts | `lvc_sha256` 04fa92a8f2a1d36b47a1c79cbaac985d58ffdb6fb63134f6afc9dc2754907248; the old arms' `sentences_sha256` d91bd7d1… |
| logic tree (offer, type check, rules) | vi-logic-path **3de7a36b**, which contains (1) 0b39e8c4, the offer fix: `mentioned` also matches a `name:tag` entry written with spaces for its last colon; and (2) 3de7a36b, the entity check (O5): `type_check` also rejects a machine, unit or image the kb does not know (`unknown_name`, `unknown_unit`, `unknown_image`). File shas: inventory_rules.py 6fd3a847…, inventory_facts.py 43164da9…, inventory_shadow.py d3c6b3fe…, rules/inventory.lp 5930a3f4…. `run()` is unchanged; its output still equals the research run's (parity test). |
| fact base | kb.lp 0dd7f508… (frozen Z13 kb, 27.11.2026) |
| writer brief | `scripts/z13_6_writer_brief.txt`, sha 1d7ba635d16a9d452faa38a9da8cd2196807ddcc1581cc5ff93b7bfa633bad4f (Appendix A) |
| model | the 35B on `<shared endpoint>/qwen35b` (`/models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf`), recorded from /props at run start and end |
| call rules | temperature 0; thinking off; **no max_tokens / n_predict**; 1 request in flight; /slots wait rule; ≤ 3 goal rounds; one check call per non-none goal |

**The offer fix, regression-checked on the spent set** (§7.1; result in DEV_Z13_LVC.md):
- On the 600 Z13-4 questions, 17 image offers change and 0 unit offers change.
- The 5 with_image items were expected to change. The 12 others, including 2 near8 items that now get an image offered, are named in
  DEV_Z13_LVC.md together with the run's 22 changed finals.

**The entity check (O5) is a correctness fix, not tuning.**
- A goal about an entity that does not exist cannot be right, whatever the question says. The check uses only the kb, never the
  questions or the gold.
- It was found because the offer fix let a tag token ("v3" of "traefik v3.7") reach the goal as a host.
- Unit test: unknown host, unit and image are rejected; known goals give exactly the solver's verdict as before; an ambiguous short
  name stays the named state `ambiguous_entity`.
- Regression of LVc on the spent set with this logic (DEV_Z13_LVC.md):
  - 13 finals changed against the offer-fix run. 2 went through the entity check: q193 and q507, both near8, wrong → abstain. The
    other 11 are within the 8–14 floor.
  - Counts: exact 207, wrong 7, abstain 386; coverage 0.5149; near-miss wrong goals 0 of 180.

**Descriptive arm L (O2: yes).**
- Z13-4's arm runner `scripts/z13_4_arm.py --translator large`, in vi-logic-path at the final logic, sha 1210065d…. Its translate()
  uses `type_check`, so it gets the offer fix and the entity check.
- Same model and same questions as the primary arm.
- **Never a gate.** It separates what LVc's sentences and check add from what the logic fixes add on fresh items.

## 3 Questions (new set; nothing from Z13-4)

### 3.1 Assignments

- **Script:** `scripts/z13_6_assign.py`, sha 4be9221f1e05cba0bd74a56354619d731a01dd3226a44266f94f8a4ad4c8354f. It is a copy of
  `scripts/z13_4_assign.py` whose only change is the seed prefix: `z13-6/<class>` and `z13-6/deal` (was `z13-4/…`).
- **Run:**

  ```
  python3 -I scripts/z13_6_assign.py ~/Dev/data/z13-2/kb/kb.lp scripts/z13_4_needs.json ~/Dev/data/z13-6
  ```

- **Sizes:** 600 assignments, as in PREREG_Z13_4 §3.1.
  - Each of the 7 types: 60 (30 de, 30 en).
  - The 9 near-miss kinds × 20 = 180, including near1, near2, near5 and near8.
  - The 600 are dealt round robin to 6 writers.
- **Entities** come from the same eligible pairs. They may repeat Z13-4's entities (the two count types have only 52 nodes); the
  questions are new.
- **Needs file:** Z13-4's `scripts/z13_4_needs.json`, sha 7b7396f3428d0483402fe4931bd07144302dffd4732375dee5e0756a9764ee80,
  unchanged.

### 3.2 Writers and fixed checks

- **Writers:** 6 fresh subagents (general-purpose, a new context each), 100 assignments each.
  - Each writer gets **only** the brief (Appendix A, `scripts/z13_6_writer_brief.txt`) and its own lines (id + language + need).
  - A writer sees no Z13-4 question, label or output, no template, no Z13 item, no type names and no goal atoms.
- **No template wording:** the overlap check (`scripts/z13_4_need_overlap.py`, sha 3622f971…, against `scripts/z13_2_templates.json`,
  sha 18bf5d1a…) gives 0 shared 3-grams for the brief and for each of the 16 need sentences. It was run on the final brief at the
  freeze.
- **Fixed checks (no model):** `scripts/z13_6_prepare.py check DATA WRITERS d1 scripts/z13_6_writer_brief.txt
  ~/Dev/data/z13-4/questions.jsonl`. The script's sha is 921958cd7e1b3772f213021513a0d69c36136a4544a52d22ad057ae06bb665de. A
  copy of `z13_4_prepare.py` with the seeds `z13-6/label` and `z13-6/adj` and the two checks below.
  - As in Z13-4: exactly one non-empty line per assignment; 2–20 words; no line break.
  - No copy of the need: no word 6-gram shared with the need text, where entity names count as one slot token. This is Z13-4's
    deviation D1, adopted here from the start.
  - **New, leak check:** no question equal to a Z13-4 question, after lower-casing and normalising whitespace. The Z13-4 question
    file is pinned as sha 0ed78e98463709af031dbbe79abf656db84dfaad3c40d4a37653bd29037f94b1.
  - **New, brief-copy check:** no word 6-gram shared with the writer brief.
  - A failing line goes back to the same writer once, with the check's name. A second failure drops the item, which is counted with
    its reason.

### 3.3 Gold labels, blind

- **Labeller and adjudicator:** as in PREREG_Z13_4 §3.3 (`z13_6_prepare.py label | agree | final`; seeds `z13-6/label`,
  `z13-6/adj`).
- **Briefs:**
  - The labeller gets Appendix B **of this prereg**, verbatim. It has the two boundary lines added to Z13-4's Appendix B.
  - The adjudicator gets Appendix C (verbatim, unchanged from Z13-4) with Appendix B attached as its rules, so the boundary lines
    reach the adjudicator too.
- **Agreement check, adjudication, answerability and κ:** as in Z13-4.

### 3.4 Stage-2 pin (before any arm runs)

`docs/PREREG_Z13_6_stage2.md` records only:
- the shas of the assignment file, each writer's output, the question file, the labeller and adjudicator outputs and the gold file;
- the counts of §3.2–3.3, with n and the number of answerable items;
- the logic and z13 commits and the file shas of §2.

It may not change §2 or §4–§5. The questions and labels stay in `~/Dev/data/z13-6/` (internal, never committed).

### 3.5 Data

Internal only. The questions contain internal host names. They go to no cloud GPU and no external service other than the model
provider that runs this session family's subagents (as in Z13-4 §10.6). Only counts and hashes are committed.

## 4 Measures

As in PREREG_Z13_4 §6: exact, wrong_goal and abstain per item, over all items.

Also reported:
- coverage (exact / answerable) with Wilson 95 %, per type, per language and per writer;
- the wrong-goal split (answerable vs none-gold, per near-miss kind);
- first-round classes; check verdicts (same / different); contrast-sentence hits by intended class;
- the entity-clustered bootstrap;
- the labelling agreement and κ.

**New:** wrong goals and coverage on the items whose offer the fix changed (counted from the offer, no model needed).

## 5 Decision

- **Bar: 2 % at n = 600, one-sided 95 % Clopper–Pearson upper bound.**
  - **USER DECISION**, relayed by the coordinator at 23:04:15Z (date -u) on 04.12.2026; the user answered in the coordinator's window.
  - At n = 600 this passes **at most 6 wrong goals**: the bound is 1.96 % at 6 and 2.18 % at 7.
- **Replaced value, kept visible:** ~~1 % at n = 600~~ (Z13-4's bar, PREREG_Z13_4 §7, at most 1 wrong goal). This draft's revision 1
  left the bar as "TBD (user)".
- The options the user chose from (coordinator), rechecked here with an exact one-sided 95 % CP upper bound:

  | n | bar | most wrong goals that pass | bound at that count | bound at one more |
  |---|---|---|---|---|
  | 600 | 1 % | 1 | 0.79 % | 1.05 % |
  | 1,000 | 1 % | 4 | 0.91 % | 1.05 % |
  | 1,500 | 1 % | 8 | 0.96 % | 1.04 % |
  | 600 | 2 % | 6 | 1.96 % | 2.18 % |
  | 1,000 | 2 % | 12 | 1.94 % | 2.06 % |

- **Decision rule.** Let n = all items scored after the fixed checks' drops (planned 600), a = the answerable items among them, and
  k = the primary arm's wrong goals over all n items.
  - **GATE PASS** iff a ≥ 299 and the one-sided 95 % CP upper bound of k / n is ≤ 2 %. At n = 600 that means k ≤ 6.
  - **GATE FAIL** iff a ≥ 299 and the bound is > 2 %.
  - **NOT DECIDED** iff a < 299, or the primary arm did not finish every item. Reported with the reason.
  - a ≥ 299 is carried over unchanged from PREREG_Z13_4 §7 (named for the coordinator's review).
  - The descriptive arm L never changes the verdict.
- **The outcome only informs.** Switching stage C on stays a user decision. Coverage stands beside the verdict in the RESULT's first
  lines.
- **n stays 600** (the user's decision fixes 2 % at n = 600), so the sizes of §3 stand.
  - Load: LVc took 8 min 7 s for 600 spent items (22:14:47–22:22:54Z). The descriptive arm L took about the same in Z13-4.

## 6 Expected costs, named in advance

- **The polarity check costs count_guests.** On the spent set, LV → LVc went from 51 to 38 of 60 exact. 13 of the 16 losses were
  correct goals that the check called "different" (DEV_Z13_LVC.md). It is kept, because it removed near-miss wrong goals (LV 20 →
  LVc 2 of 180). On a fresh set this cost is expected again.
- **count_containers stays low.** LVa: 14 of 60; LVc: 7 of 60 exact on the spent set. The goal step writes `none` for "running
  containers".
- **agree** is 23 of 60 on the spent set; the self-check limit applies.
- **Error class to watch: count-type confusion** (count_guests / count_containers / count_stopped). This is a Hypothese, not a
  prediction. Spent-set examples from the entity-check regression:
  - q102 and q277: count_guests questions answered as count_containers;
  - q423: a count_stopped question answered as count_guests.
  - These are 3 of the 7 spent-set wrong goals left. The other 4 are the boundary items that the brief and Appendix B address.

## 7 Procedure

1. **Regression checks on the spent set** (DEV_Z13_LVC.md), each reporting only what changed:
   - the offer fix (logic 0b39e8c4, LVc unchanged), against LVc;
   - the entity check (logic 3de7a36b, `scripts/z13_6_run.py --arm LVc`), against the offer-fix run, read against the 8–14 floor.
2. The coordinator reviewed revision 2 (the bar is the user's decision, §5). **Frozen** here (commit + sha file). The commit and
   the shas go to the coordinator before anything else runs.
3. Assignments, writers, fixed checks, labeller, adjudicator, then the stage-2 pin (shas and counts, the arm commit) before the run.
4. After the set is built and checked (§3.2: the leak and copy checks), one run of the **primary arm LVc first, then the
   descriptive arm L**, on /qwen35b, in a window the coordinator gives. /props and /slots are checked before each, with date -u.
   Every reply goes to disk.
5. Score twice with the pinned score script, the coordinator recounts, the result goes to the user. Nothing starts by itself.

## 8 Limits (named in advance)

- **The arm was shaped on Z13-4's items.** Sentences, contrast sentence, check text and offer fix were all chosen after reading
  Z13-4 errors. Only a fresh set can say whether they generalise; this test is that check.
- **The new brief makes the questions more explicit** (count word; has / lacks) than Z13-4's. That should remove boundary items, but
  it also moves the phrasing towards what the goal step handles. The result is a result on this brief, not on unconstrained
  searches.
- **Writers, labeller and adjudicator are one model family.** The goal step is a different model, and the gold is a judgement.
- **One run on a shared endpoint.** The repeat floor measured on the spent set: 8 of 600 final goals changed between two identical
  LVa runs.
- Old facts (kb of 27.11.2026); candidates are empty, as in Z13-4; the class mix is chosen, not observed.
- **Entities may repeat Z13-4's** (§3).
- **Left-out image tags are not covered.** The brief still lets writers shorten an image name ("without a registry prefix, a tag",
  Appendix A).
  - The offer fix covers a tag written with a space; it does not cover a tag that is left out.
  - A bare name shared by several tags names a family. It gets no exact offer, and its gold is `goal(none)` under Appendix B.
  - The model-free alias that would address part of this (PREREG_Z13_5_DRAFT.md) is **not run and is superseded by Z13-6** (O4). It
    stays apart and is not merged.
- **Two logic fixes were found on the spent set** (offer fix, entity check). The entity check is a correctness fix (§2); the offer
  fix was read from Z13-4 errors. Both are frozen before any fresh question exists.

## 9 The coordinator's answers to the open points (04.12.2026, relayed at 23:04:15Z)

- **O1 (bar and n):** the user's decision. 2 % at n = 600, one-sided 95 % CP (§5). The replaced 1 % stays visible there.
- **O2 (descriptive arm L):** yes, with the final logic. It is never a gate (§2).
- **O3 (runner):** yes. `scripts/z13_6_run.py`, a copy of `z13_lv_dev.py` with the one named change (§2). Its sha is pinned in §2 and
  again in the stage-2 pin.
- **O4 (Z13-5 alias draft):** kept apart, marked "not run, superseded by Z13-6", not merged. Left-out tags are a named limit of Z13-6
  (§8).
- **O5 (the "v3" gap):** fixed before the freeze as a correctness fix, not tuning.
  - The entity check in `type_check` is a named logic commit, 3de7a36b, with a unit test (§2).
  - The spent-set regression of LVc with it is reported in DEV_Z13_LVC.md.

## Appendix A — writer brief (verbatim copy of scripts/z13_6_writer_brief.txt, sha 1d7ba635…)

The file is authoritative. Against Z13-4's brief (Appendix A of PREREG_Z13_4), the two lines beginning "If you want a number" and
"If what you want depends" are added.

> You work in the IT department of a media company. Your internal knowledge base has one documentation page per server. A hypervisor's page (Proxmox) lists the VMs and LXC containers it carries, each with its state. Other servers' pages list the Docker containers that are up, with their images, and the enabled and active systemd services.
>
> Below are 100 lines. Each line has an id, a language (de or en) and something you want to find out. For each line, write the text you would type into the knowledge base's search box to find it out, in that language.
>
> - Write it the way you really search: usually a few keywords, about 5 to 12 words; sometimes a short question. Lower case and missing articles are fine.
> - Do not copy the description; say it in your own words, and vary your wording from line to line.
> - Use server and machine names exactly as given. Image and service names you may shorten the way a colleague would (for example without a registry prefix, a tag or ".service").
> - If you want a number, your search text says so with a word for it (for example "how many", "count", "wie viele", "Anzahl"). If you want the machines themselves, it does not.
> - If what you want depends on whether a machine has a service at all, keep that difference in your words ("with", "without", "lacking", "mit", "ohne", "fehlt"). Do not use "not running" or "not active" for a service that is missing; those mean something else.
> - Write only the search text, no explanation.
>
> Answer with one JSON object per line: {"a": "<id>", "q": "<your search text>"}

## Appendix B — labeller brief (verbatim; Z13-4's Appendix B with two boundary lines added)

The two lines about the count word and about "not running" / "not active" are new. They put into words what
Z13-4's labeller and adjudicator decided for q207, q269, q227 and q539. Everything else is Z13-4's Appendix B, unchanged.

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
> - A question with no count word ("how many", "number", "count", "wie viele", "Anzahl" or the like) asks for the machines, not
>   for their number; a count type is not acceptable for it.
> - "Not running" or "not active" for a service is not "does not have the unit"; absent_unit is acceptable only if the question
>   asks for machines that lack or do not have the service.
> - Write names exactly as they appear in the attached lists (NODE, HOST and GUEST from the names, UNIT from the units, IMAGE from
>   the images). If a name in the question matches no entry, or more than one, the question cannot be answered.
> - If no atom is acceptable, the set is ["goal(none)."].
> - Usually one atom is acceptable. List more only if each of them fully answers the question.
>
> Answer with one JSON object per line: {"id": "<id>", "gold": ["<atom>", …], "note": "<at most one sentence, only if unsure>"}

## Appendix C — adjudicator brief (verbatim; unchanged from Z13-4; its attached rules are Appendix B above)

> Two people labelled the search question below with the query that answers it, using the rules and lists attached (the same as
> theirs). They disagree. Decide the correct set of acceptable atoms by the rules. You may choose label 1, label 2, or a different
> set. Answer with one JSON object: {"id": "<id>", "gold": ["<atom>", …], "reason": "<one sentence>"}
>
> (Attached: Appendix B's rules and table, the lists, the question, label 1, label 2.)
