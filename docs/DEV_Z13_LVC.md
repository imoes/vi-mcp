# Z13 dev arm LVc: positive contrast sentence and a polarity-naming check (spent items, development only, never a gate)

Written 04.12.2026 after 22:08:18Z (date -u) by the Z13 strand (40), at the coordinator's request (~22:03Z). The request followed the
LV dev result in [DEV_Z13_LV_RESULT.md](DEV_Z13_LV_RESULT.md). Everything here was fixed and committed **before any LVc call**.

## What changes against LV

LVc is LV with exactly two changes. Both target the near2 polarity error: positive "vms with unit U" questions are mapped to
`absent_unit` 17–20 of 20 times in every arm.

1. **One positive contrast sentence in the goal step.** It maps to `goal(none)` with no type check, because the vocabulary has no
   "guests that have unit U" goal. It is offered under the same condition as `absent_unit` (an offered name and an offered unit) and
   is listed directly after it:

   > list the guests of Proxmox node {N} that DO have the systemd unit {U}

   The system prompt's capitalised-word line changes from "do NOT have or DO run" to "do NOT have or DO have a unit; DO run". The
   other seven sentences, the "none of these" line and the repair rounds are unchanged.
2. **The check prompt names the polarity.** This sentence is appended after the LV check text:

   > Polarity matters: a question about guests that HAVE, RUN or are WITH a unit or service is "different" from a sentence about
   > guests that do NOT have it, and a question about guests WITHOUT a unit is "different" from a sentence about guests that DO have
   > it.

   The grammar is the same as before: `same` | `different`. As in LV, a goal of `none` (including a contrast hit) gets no check.

**Named tension with the earlier decision.** On the agree loss the coordinator said "do not tune the checker on these items". The
coordinator's later request asks for this check change on the same spent items. It is recorded here as a deliberate dev-only change.
Its result says nothing about fresh items.

## Fixed before the run

- **Runner:** `scripts/z13_lv_dev.py`, sha 97afa616837b1d50aed47e5e19d1ab61c6183a46baa948800220f7455d4b8243. The commit is the one
  that adds this file.
  - New constants: `CONTRAST`, `CONTRAST_SLOTS`, `ORDER_C`, `SYSTEM_GOAL_C`, `SYSTEM_CHECK_C`.
  - Their sha (meta field `lvc_sha256`): 04fa92a8f2a1d36b47a1c79cbaac985d58ffdb6fb63134f6afc9dc2754907248.
- **LVa, LVb and LV are unchanged:**
  - their `sentences_sha256` is still d91bd7d19a0db4b86f6929d0e91ac42e45b06b44caba93b3e9bcb07389e0f1f2;
  - the dry runs of LV and LVc give the same counts as the LV dry run (the fake model always writes the first sentence).
- **Selftest:** 600 items, at 22:05:27–22:08:18Z.

  | mode | sentences checked | grammar/parser disagreements | round-trip failures | gold round-trip failures |
  |---|---|---|---|---|
  | plain | 3,089 | 0 | 0 | 0 |
  | contrast | 3,337 | 0 | 0 | 0 |

  `gold_not_offered` is 95 in both modes, the same as before.
- **Contrast path, unit check** with a scripted fake model, on one near2 item and one absent_unit item:
  - Writing the contrast sentence gives `goal(none)` with `contrast: true` and no type check.
  - Writing the absent_unit sentence gives the absent_unit atom.
  - The goal-step call received `SYSTEM_GOAL_C` and a grammar that contains the contrast rule.
  - In plain mode, the contrast sentence does not parse (`parse_error`).

## Run and report

- **Run:** one LVc run on the same model and endpoint as LV, written into a new file `~/Dev/data/z13-lv/LVc.jsonl`, after the
  `/props` and `/slots` preflight. No max_tokens or n_predict, thinking off.
- **Report:**
  - the table as before (exact, wrong, abstain, CP upper, coverage, Wilson);
  - near2 and agree;
  - the number of items whose final goal changed against LV, read against the repeat floor of 8–14 changed items.
- **Stop rule (coordinator):** if LVc does not bring near2 below about 10 of 20, tuning of that class stops. It is then recorded as a
  named limit.

## Result (added after the run; nothing above was changed)

### Run record

- **Run:** 22:14:47–22:22:54Z (date -u), rc 0. Preflight at 22:14:40Z: `/props` showed the same 35B; `/slots` showed 4 slots idle.
- **Pinning:** meta commit 2808d897, tree clean, script 97afa616, `lvc_sha256` 04fa92a8, `model_changed` false.
- **Calls:** 621 goal rounds (579 items × 1, 21 × 2) and 283 check calls. Every call had grammar on and finish `stop`.
- **Scoring:** `scripts/z13_4_score.py`. Score file: [z13_lv/SCORE_LVc.json](z13_lv/SCORE_LVc.json), with the endpoint redacted.

### Counts

| arm | exact | wrong goal | abstain | one-sided 95 % CP upper | coverage (of 402) | Wilson 95 % |
|---|---|---|---|---|---|---|
| LV | 197 | 33 | 370 | 0.0729 | 0.4900 | 0.442–0.539 |
| LVc | 192 | 14 | 394 | 0.0362 | 0.4776 | 0.429–0.526 |

### near2 and agree

- **near2:** `none` 20 of 20, so 0 wrong (LV: absent_unit 19). All 20 came through the contrast sentence.
- **agree:** 23 of 60 exact (LV: 4; L: 13; LVa: 51).
- **Other near-miss classes:** near1 `none` 19, count_guests 1; near5 `none` 20; near8 `none` 19, with_image 1.
- **Wrong goals on all 180 near-miss items:** 2 (LV: 20).

### Changes against LV

- **Final goals:** 75 of 600 changed.
- **Pre-check goals:** 53 changed against LV, 55 against LVa and 54 against the LVa repeat.
- **Reading:** this is far above the repeat floor of 8–14 changed items, so the change is readable.

### Costs

- **Contrast-sentence hits by intended class:** near2 20, near5 8, with_image 5, near8 1.
- **count_guests:** 51 → 38 of 60 exact.
- **count_containers:** 17 → 7 of 60 exact.
- **Unchanged:** with_image 9 of 55, node_os 1 of 51, absent_unit 58 of 58.

### Remaining 14 wrong goals, by the item's intended class

- **Answerable items (8):** with_image 5, count_guests 2, count_stopped 1.
- **None-gold items (6):** absent_unit 2, count_stopped 2, near1 1, near8 1.

### Stop rule and bar

- **Stop rule:** near2 is below about 10 of 20 (it is 0), so the class is **not** recorded as a limit.
- **Bar:** LVc's 14 wrong goals are still above the coordinator's re-entry mark of about 5. Its coverage, 0.4776, is above 0.45.
- **Caveat:** all of this is on spent items, which the contrast sentence was written for. Only fresh items can show whether it
  generalises (Hypothese).

## Reading after the result (read only, coordinator request 22:24:33Z; no new arm, no gold change)

### 1. The 4 none-gold items that are wrong in all five arms (L, LVb, LVa, LV, LVc)

| id | question (internal names left out) | writer's intended goal | gold | every arm wrote |
|---|---|---|---|---|
| q207 | "<node> gestoppte vms und lxc" | count_stopped | none | count_stopped |
| q269 | "<node> ausgeschaltete vms und container" | count_stopped | none | count_stopped |
| q227 | "<node> vms where systemd-journald is not active" | absent_unit | none | absent_unit |
| q539 | "vms on <node> not running chrony" | absent_unit | none | absent_unit |

**How the gold came about.** In all four, the labeller **and** the independent adjudicator chose `none` against the writer's
intended goal (`~/Dev/data/z13-4-label/out.jsonl`, `~/Dev/data/z13-4-adj/out.jsonl`):
- q207, q269: "No count word; reads as a request for the list of stopped guests."
- q227, q539: "Not active / not running is not the same as not having the unit."

**Reading.** Both readings follow the frozen labelling rules (`rules.txt`):
- count_stopped is "the number of … guests that are stopped";
- absent_unit is "guests … that do not have the systemd unit";
- "without answering a different quantity".

**So the gold is not wrong under the rules, and nothing is named as a gold error.** These are boundary items:
- the writer's question dropped the count word (q207, q269), or used "not active" / "not running" for "lacks the unit" (q227, q539);
- the model sides with the writer in all five arms.

`gold.jsonl` is unchanged. Hypothese for a fresh set: the writer brief should keep the count word and the has/lacks wording, or the
rules should state these two boundaries explicitly. Otherwise such items measure the brief, not the parser.

### 2. The 5 answerable with_image wrong goals in LVc (q022, q176, q332, q420, q497; also wrong in all five arms)

**Class: wrong argument (the image string), caused upstream of the model.** It is not a wrong type and not polarity.
- **The questions** write the tag with a space: "nginx alpine", "nginx latest", "haproxy latest".
- **The offer** comes from `inventory_rules.mentioned` in the frozen logic tree c7f0bfd5. It offers only `nginx` / `haproxy`, which
  are known images in the kb themselves.
- **So the gold image** (`nginx:alpine`, `nginx:latest`, `haproxy:latest`, all known in the kb) **is never offered**. The grammar
  cannot write it, and the bare name passes the type check.
- **No sentence or check change can fix this.** A fix belongs to the mention matching in the logic tree (space ↔ colon tag), outside
  the dev arms.

### 3. The cost side: count_guests 51 → 38, count_containers 17 → 7 (LV → LVc)

None of the losses goes through the contrast sentence (0 of 26).

| class | lost | gained | where the losses go |
|---|---|---|---|
| count_guests | 16 | 3 | 13: correct goal-step goal rejected by the new check ("different"); 2: goal step → none; 1: goal step → count_containers |
| count_containers | 10 | 0 | all 10: goal step → none ("wie viele docker container laufen auf …", "number of running containers") |

**Reading (Hypothese):**
- The polarity sentence of the check (HAVE / RUN / WITH) also makes it reject plain total counts ("how many vms and containers in
  total").
- count_containers loses on "running containers", which already failed in LVa (60 → 14). The 10 further losses are goal-step shifts.
  They are near the repeat floor in size, but all go the same way.

## Regression check of the offer fix (LVc unchanged, logic tree 0b39e8c4; coordinator request ~22:27Z)

This is a regression check, not a tuning round.

### The fix

vi-logic-path **0b39e8c4**, parent c7f0bfd5:
- `inventory_rules.mentioned` also matches a `name:tag` gazetteer entry when the question writes spaces or tabs instead of its
  **last** colon. The colon form and bare names are unchanged.
- inventory_rules.py sha 3e56dfba…; the other logic files are unchanged.
- **Unit test:** new positive and negative cases in `tests/test_inventory_rules.py`.
  - Negatives: a bare name; separated words; a partial tag; a newline; a multi-colon entry with a space at an earlier colon; a
    unit.
  - The inventory tests pass: 85 before the change and 85 after.
  - The new positive cases fail on the old function, which was checked by running the c7f0bfd5 version.
- **Offers on the 600 spent questions:**
  - units: 0 changed;
  - images: 17 changed: with_image 12 (the 5 expected and 7 more), node_os 3, near8 2 (q193, q214).

### Run

- 22:31:21–22:39:03Z (date -u), rc 0. Preflight at 22:31:14Z: same 35B, 4 slots idle.
- Meta: logic 0b39e8c4 with a clean tree; z13 8afde65e with a clean tree; `model_changed` false.
- Output: `~/Dev/data/z13-lv/LVc_offerfix.jsonl`. Score: [z13_lv/SCORE_LVc_offerfix.json](z13_lv/SCORE_LVc_offerfix.json), with the
  endpoint redacted.

### What changed against LVc: 22 final goals

**On the 17 items whose offer changed: 14 changed.**

| change | items |
|---|---|
| wrong → exact | 5: q022, q176, q332, q420, q497 (the expected with_image items; the tagged image is now offered and chosen) |
| abstain → exact | 8: q066, q289, q319, q595, q600 (with_image) and q080, q133, q189 (node_os) |
| abstain → **wrong** | 1: **q193** (near8, "server mit traefik v3.7 container", gold none) → `goal(with_image,"v3","traefik:v3.7")`; the check said `same` |
| unchanged | 3: q214, q240, q249 |

**Why q193 went wrong.** It is a new wrong goal that the fix makes possible, through an older gap:
- `question_names` offers the token "v3" (from the tag "v3.7") as a host-like name, because it contains a digit and a letter.
- "v3" is not in the kb, and the type check does not reject an unknown entity.
- Proposal (Hypothese, not done): the goal step's type check also rejects a first argument that names no kb entity. Alternatively,
  `question_names` skips a token that is part of an offered image string.

**On the 583 items whose offer did not change: 8 changed.**
- abstain → exact: q054, q168, q422, q547;
- exact → abstain: q186, q364, q582;
- wrong → abstain: q102.
- This is the size of the repeat floor (8 of 600 between two identical LVa runs), so it is read as run-to-run noise. Hypothese: it
  was not measured for LVc itself.

### Counts

| run | exact | wrong | abstain | CP upper | coverage | Wilson 95 % |
|---|---|---|---|---|---|---|
| LVc (c7f0bfd5) | 192 | 14 | 394 | 0.0362 | 0.4776 | 0.429–0.526 |
| LVc + offer fix (0b39e8c4) | 206 | 9 | 385 | 0.0260 | 0.5124 | 0.464–0.561 |

**The 9 wrong goals left:**
- the 4 none-gold boundary items (absent_unit 2, count_stopped 2);
- near8 2 (the old one plus q193);
- near1 1;
- count_guests 1;
- count_stopped 1.

## Regression check of the entity check (O5; Z13-6 runner, logic 3de7a36b; coordinator request 23:04:15Z)

This is a correctness fix, not a tuning round.

### The fix

vi-logic-path **3de7a36b**:
- `inventory_rules.type_check` = the solver's type errors over the check pages, plus `entity_errors`. A machine name, unit or image
  that the kb does not know gives `unknown_name`, `unknown_unit` or `unknown_image`.
- `run()` is unchanged; the research parity test still passes. `translate()` uses `type_check`.
- Unit test: 86 inventory tests pass.

### Runner and run

- **Runner:** `scripts/z13_6_run.py` (z13 1a12744a, sha 32d9dba3…). It is a copy of `z13_lv_dev.py` with one change: the goal step
  calls `type_check`. `lvc_sha256` is unchanged (04fa92a8).
- **Run:** 23:09:19–23:27:31Z (date -u), rc 0. Preflight at 23:09:12Z: same 35B, 4 slots idle. `model_changed` false; both trees
  clean.
- **Calls:** round errors were `count_of_a_non_node` 21 and `unknown_name` 9. After each of the 9 entity rejections, the repair
  round wrote `goal(none)`.

### What changed against the offer-fix run: 13 final goals

**Through the entity check (2):**
- **q193** (near8), `with_image "v3" "traefik:v3.7"` → none: wrong → abstain.
- **q507** (near8), `with_image "b81bc5d7a750" "b81bc5d7a750"` → none: wrong → abstain. This was LVc's remaining near8 wrong goal; a
  hash-like token was offered as a name and as an image.
- The other 7 entity rejections gave `none` in both runs: 6 node_os items (q027, q130, q187, q382, q392, q398) and 1 near8 item
  (q062).

**Without any entity error (11): q008, q102, q136, q240, q259, q305, q328, q422, q458, q547, q582.**
- abstain → exact: 5;
- exact → abstain: 4;
- abstain → wrong: 1 (q102, the count_containers / count_guests flip already seen between earlier runs);
- wrong → abstain: 1 (q305, near1).
- This is inside the 8–14 repeat floor, so it is read as run-to-run noise (Hypothese).

### Counts

| run | exact | wrong | abstain | CP upper | coverage | Wilson 95 % |
|---|---|---|---|---|---|---|
| LVc (c7f0bfd5) | 192 | 14 | 394 | 0.0362 | 0.4776 | 0.429–0.526 |
| LVc + offer fix (0b39e8c4) | 206 | 9 | 385 | 0.0260 | 0.5124 | 0.464–0.561 |
| LVc + offer fix + entity check (3de7a36b, z13_6_run.py) | 207 | 7 | 386 | 0.0218 | 0.5149 | 0.466–0.563 |

### The 7 wrong goals left (spent set; never a gate)

| item | intended class | wrote | gold |
|---|---|---|---|
| q207, q269 | count_stopped | count_stopped | none (boundary: no count word) |
| q227, q539 | absent_unit | absent_unit | none (boundary: "not active" / "not running") |
| q102, q277 | count_guests | count_containers | count_guests |
| q423 | count_stopped | count_guests | count_stopped |

**Near-miss wrong goals: 0 of 180.**

**Against the user's Z13-6 bar.** The bar is 2 % at n = 600, which passes at most 6 wrong goals. The spent set shows 7.
- This is not a forecast for the fresh set: the spent set is tuned-on, and the new brief targets the 4 boundary items.
- Hypothese: on the fresh set, the count-type confusions (count_guests vs count_containers, count_stopped vs count_guests) are the
  error class left to watch.
