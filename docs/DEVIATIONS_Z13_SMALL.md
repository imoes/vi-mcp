# Z13 small — deviations from the frozen prereg

The prereg is `docs/PREREG_Z13_SMALL.md` (frozen at 4ba9c913). Each deviation below is listed with its cause and when it was decided.
All of them were decided before any dev result.

## D1 — row filter on the teacher rows (decided 2026-12-15 by the coordinator)

**What happened.** The teacher run of 2026-12-15 (16:40:03–17:58:56Z) used `scripts/z13small_teacher.py` at eb1c7799,
qwen4-35b-a3b, build b12977-1579b0254. It wrote 4585 rows to `rows.jsonl` (sha256 8fd29f0b…). Some of these rows are not questions:
- empty or whitespace-only strings;
- strings with up to 20 questions glued by newlines;
- JSON fragments such as `contrasts]:`;
- contrasts with unfilled template placeholders such as `{node}`, `{image}`, `{guest}`;
- two texts that are both a labelled phrasing and a contrast labelled `none`.

**Cause.**
- The llama.cpp `json_schema` constrains only the JSON structure. Inside a string the model can go on writing anything.
- In the teacher, lines 247–260 check a phrasing only for its verbatim names, so a glued string that contains the names passes.
- The same lines do not check contrasts at all.

**What changes.** `scripts/z13small_filter.py` writes `rows_clean.jsonl` next to `rows.jsonl`. `rows.jsonl` is left untouched.
The rules apply in this order. Every dropped row is counted once, under its first reason, by split and source.

| rule | drops a row when |
|---|---|
| a | the text is empty or whitespace-only |
| b | the text contains a newline (`\n` or `\r`) |
| c | the text contains a brace token matching `\{[A-Za-z_]+\}` (an unfilled placeholder) |
| d | the text is a JSON or markup fragment: it contains no Unicode letter (`str.isalpha` on no character), or its stripped text ends in `]:` or `[` |
| e | the text is longer than 300 characters |
| f | its NORM_V1 text carries two different labels among the rows left after a–e. Both sides are dropped. |
| g | it is an exact duplicate within its split under NORM_V1. The first row by file order is kept. |
| h | it is a fresh-set near-duplicate found by the holder: rows.jsonl index 951 and 1484 (0-based line numbers) |

- **NORM_V1:** NFKC, then `casefold`, then every whitespace run collapsed to one blank and the ends trimmed. The prereg does not
  define "normalised" (§3.1, line 52). NORM_V1 was fixed after the freeze, for the §3.1 duplicate check (`scripts/z13small_dupcheck.py`,
  7ca8b374). Against Z13-6 and the Z13-2 test it gives the same result as the raw text: 0 duplicates.
- **Rule h is the prereg's own rule, not a deviation.** §3.1 says fresh-set duplicates "are dropped and counted". The holder ran
  7ca8b374 against the fresh set and found two rows by character 5-gram Jaccard: 0.8333 and 0.8158.
- **Stop rule.** If any family is left with 0 phrasings, it is reported and nothing is trained.

**Status.** A pipeline change after the freeze. It comes before any dev result and touches only synthetic training and dev rows,
never a test or blind set. Under the framework release the coordinator decides it. It goes on the user's decision sheet as
information.

## D2 — contrast leak read (decided 2026-12-15 by the coordinator, fixed before anything is read)

A contrast is labelled `none`, but it may still ask one of the seven in-scope types. Fixed rules cannot see this, so a person reads a sample.
- **Sample:** 100 contrasts drawn from `rows_clean.jsonl` with `random.Random(20261215)`, stratified by split in proportion
  (largest-remainder rounding). Within each split the rows are sorted by their `rows.jsonl` index before the draw.
- **Label:** each sampled contrast is labelled as one of `count_guests`, `count_stopped`, `count_containers`, `node_os`, `with_image`,
  `absent_unit`, `agree`, or `none`.
- **Threshold:** if 5 or more of the 100 are in-scope, stop. There is no dev run, and the coordinator gets a report. Regeneration with a
  stricter parser then becomes a decision for the coordinator and the user.
- If 4 or fewer are in-scope, the count is reported with a Wilson 95 % interval, and the work goes on to the gate.

No dev run comes before three things: the filter report, the leak read, and the holder's rerun of the fresh check on `rows_clean.jsonl`.

## D3 — regeneration of 20 families with a stricter teacher (decided 2026-12-15 by the coordinator)

**Why.** After D1, 17 families had 0 phrasings, and 13 of them already had 0 in `rows.jsonl`. In those 13 the model returned the
template placeholder (`{guest}`, `{image}`, …) instead of the given names, and the name check then dropped all 20 phrasings. Three
more families wrapped the real names in braces (`{node=edge43.lab.example}`, `{corp/queue:1.4.0}`), which gives 73 rows.
Training without the empty families would skew the stratified family design: 6 of the 24 with_image families would be missing.

**The 20 families.**
- The 17 empty ones: absent_unit.en.0.indirect, agree.de.2.plain, agree.de.2.terse, agree.en.1.colloquial, agree.en.2.terse,
  count_guests.en.2.indirect, count_stopped.de.1.terse, node_os.de.2.colloquial, node_os.en.0.colloquial,
  none.extra_filter.colloquial, none.extra_filter.plain, with_image.de.1.terse, with_image.en.1.colloquial,
  with_image.en.1.indirect, with_image.en.2.colloquial, with_image.en.2.plain, with_image.en.2.terse.
- The 3 brace-name ones: count_stopped.en.1.terse, count_stopped.en.1.colloquial, node_os.en.1.indirect.

**The stricter teacher** is `scripts/z13small_teacher_v2.py`. It imports `prompt`, `names_for`, `call_real`, `PER_FAMILY` and
`CONTRASTS` from `z13small_teacher.py` at eb1c7799. The prompts, the temperature (0.8), the schema, the name sets, the pin check and the
deadline are therefore unchanged by construction. The families and their splits come from the first run's `families.json`.
- **String rule, for phrasings and contrasts alike.** A string is rejected when it:
  - contains `{` or `}`;
  - contains `\n` or `\r`;
  - contains no Unicode letter;
  - or is longer than 300 characters.
  A phrasing must also contain every name of its set verbatim, as before.
- **Re-asks.** A family is re-asked when fewer than PER_FAMILY (20) phrasings survive, at most 3 times, so at most 4 calls. A failed call
  counts as one of the 4.
  - The kept attempt is the one with the most surviving phrasings; a tie goes to the earlier attempt. Its surviving contrasts come with it.
  - Re-ask seeds are `sha256(family id)[:8] + 1000 + k` for k = 0..3. The first run used the base seed and the base seed + 1,
    so a regeneration never repeats a first-run sample.
- **Output.** A new directory holds `raw.jsonl` (every call), `rows_regen.jsonl` and `report.json`. Nothing of the first run is changed.
- **Merge into `rows_v2.jsonl`.** Every row of a family that was not regenerated is kept in its original order, with
  `src_row` = its index in `rows.jsonl`. Every row of a regenerated family is replaced by its new rows, which are appended with
  `src_row` = null and `regen` = true; each family keeps its split. `rows.jsonl` and `rows_clean.jsonl` stay untouched.

## D1b — rule c widened (decided 2026-12-15 by the coordinator)

Rule c drops a row whose text matches `\{[^{}\s]{1,40}\}`. That covers every brace token, including `{node=…}` and
`{image:tag}`. It is only a safety net, because the brace families are regenerated.
- Rule h refers to `src_row`, the index in `rows.jsonl`, so it still drops rows 951 and 1484. Both are in families that are not regenerated.
- **New report rule:** a regenerated family that keeps fewer than 10 phrasings after the filter is reported to the coordinator and
  not trained around. The stop rule for 0 phrasings stays.
- Order afterwards, unchanged:
  1. the §3.1 check on `rows_clean_v2.jsonl` against Z13-6 and the Z13-2 test;
  2. the holder's fresh check;
  3. the D2 leak read on `rows_clean_v2.jsonl`.

## D3b — filled prompt example for with_image.en.2.terse (decided 2026-12-15 by the coordinator)

**Why.** Under D3, all 4 attempts for with_image.en.2.terse (dev) lost all 20 phrasings and all 5 contrasts to the brace rule.
- The prompt example of this family is its own template, "On {node}, which virtual machines have a running container of {image}?", followed by "(the braces are placeholders)".
- In terse style the model copied the placeholder form every time. Question 1 was the template verbatim in all 4 attempts.

**The change: this family only, and only the prompt example.**
- The example becomes "On kx13x.corp.example, which virtual machines have a running container of orbit/quill:3.1?". The note
  "(the braces are placeholders)" is removed. Nothing else in the prompt changes: the name sets, style, contrast instructions and schema stay.
  The code is `example_prompt` in `z13small_teacher_v2.py`. It replaces exactly one occurrence and refuses otherwise.
- **The node** kx13x.corp.example comes from `names_for("z13small-d3b-example|with_image.en.2.terse", ("node",), 50)`, index 1.
  That id is not among the 200 families. Index 0 was skipped because it occurs in a row's text.
  The node is checked against:
  - the family's own 20 name sets;
  - every label value of `rows_v2.jsonl`;
  - every question text there, casefolded;
  - the fresh set, checked by its holder by counts only: 0 hits.
- **The image is hand-chosen outside the `names_for` pool.** This is a named deviation. The pool has 7 bases × 4 tags = 28 images, and all 28
  occur as labels in `rows_v2.jsonl`, so no pool image is disjoint.
  - orbit/quill:3.1, "orbit/quill", "orbit" and "quill" occur in no question text and in no label of `rows_v2.jsonl`.
  - The holder found 0 fresh-set hits for "orbit/quill:3.1" and for "quill".
  - The coordinator's first candidate, orbit/ingest:3.1, was rejected because "ingest" occurs in 4 fresh items.
- **Rule example_copy, for this family's output.** A row, phrasing or contrast, is dropped when its casefolded text contains
  "kx13x.corp.example" or "orbit/quill:3.1". It is counted separately as `example_copy`. Without it, a contrast that copies the filled
  example would be an in-scope question labelled `none`.
- **Budget.** At most 4 calls, with seeds base + 1000 + k as in D3. The prompt differs from D3, so the samples differ too.
- **If it still fails.** If the family ends below 10 phrasings, option (b) applies: the family is dropped from dev and recorded as a waived
  stop for this one family, here and in the paper. The coordinator granted this waiver for with_image.en.2.terse only, and only after D3b has been tried.
- **Afterwards.** Merge into `rows_v3.jsonl` and re-filter into `rows_clean_v3.jsonl` with `--families-json`. Then, in order: the §3.1 check,
  the holder's fresh check, and the D2 read on the final clean rows.

## Rule i — §3.1 duplicates found after D3b (the prereg's own rule, not a deviation)

The §3.1 check on `rows_clean_v3.jsonl` (sha afd01c60…, `scripts/z13small_dupcheck.py` 7ca8b374) found 1 row at character 5-gram
Jaccard 0.8172 against the Z13-2 test item test-agree-0069. The row is in agree.de.2.plain, regenerated under D3. It is the family's
template from the prompt example, filled with its own guest name. §3.1 says such rows "are dropped and counted".
- `z13small_filter.py --extra-drop` drops listed input indices under a reason starting with `i_`, after rules a–h.
- The list is built from the check's hits, mapped through `rows_clean_v3.jsonl`'s `row` field to indices of `rows_v3.jsonl`.
- The result is `rows_clean_v4.jsonl`. It gets the §3.1 check again, then the holder's fresh check, then the D2 read.

## Rule i, second entry, and stable keys (decided 2026-12-15 by the coordinator)

The holder's fresh check on `rows_clean_v4.jsonl` (holder report sha 291e2fff…, counts and ids only) found 1 row at Jaccard exactly
0.8000, which counts as ≥ 0.8: rows_v3 index 4573, count_stopped.de.1.terse, regenerated in D3, train, phrasing. It is dropped under
rule i, the prereg's §3.1 rule.
- Rule-i entries are now keyed by family plus exact question text, `{family, question}`. Indices shift with every merge.
- An entry that matches no input row stops the filter.
- The list is `extra/extra_drop_v5.json` and holds 4443 and 4573 of `rows_v3.jsonl`.

## D3c — regenerate the 4 run-1 families with fewer than 10 phrasings (decided 2026-12-15 by the coordinator)

The < 10 rule must not depend on which run produced a family. D3c therefore regenerates the 4 families with `z13small_teacher_v2.py`
(sha 28080a2c…), without an example override, at most 4 calls each, each keeping its split:
- absent_unit.en.1.plain (dev, 1 phrasing);
- count_containers.en.2.terse (train, 1);
- node_os.de.0.colloquial (train, 7);
- node_os.de.1.terse (train, 2).

Each family replaces all its rows, as in D3. Merge `rows_v3.jsonl` with the D3c rows into `rows_v4.jsonl`. Filter into `rows_clean_v5.jsonl`
with `--families-json`, `--regen-report` for D3 and for D3c, and rule i.

**Rule from now on.** The filter reports every family with fewer than 10 phrasings, whatever run produced it (`families_below_10_phrasings`,
exit 5).
- A dev family below 10 is dropped from dev under the coordinator's waiver.
- A train family below 10 goes to the coordinator.

**Template-verbatim phrasings stay.** Some phrasings are their family's template with its names filled in. The prereg allows template
sentences, and dropping them now would be a rule made after seeing the data. The filter counts them by split
(`template_verbatim_kept`). The paper reports that count next to the number of rows whose highest similarity to a test item lies in [0.7, 0.8).

Order afterwards:
1. the §3.1 check on v5;
2. the holder's fresh check on v5;
3. the holder's GO for the D2 draw from v5.

## D1c — rule j, language (decided 2026-12-15 by the coordinator, fixed before any count)

A row of a `de` or `en` family fails when it contains at least one stop word of the other language and none of its own. A row with no stop
word of either language passes, because names and terse fragments often have none. Rows of `de+en` families (out of scope) are exempt.
Words are runs of letters (`[^\W\d_]+`), casefolded. Rule j runs after a–i and counts by family, split and source.
- STOP_EN (17): the of how many which what are is does do have has with and not any there
- STOP_DE (18): der das den dem wie viele welche welcher auf mit sind ist hat und nicht keine gibt von

The lists hold only words that do not occur as function words in the other language. Ambiguous words such as die, was, in, an, will, so
and also are left out.

**Precision check.** A person reads up to 20 flagged rows, drawn with `random.Random(20261215)` when more than 20 are flagged, and counts
the false flags. If 3 or more of 20 are false (15 %), the coordinator gets a report before `rows_clean_v5.jsonl` is used. The word lists are
never tuned after the flags have been seen. Families that fall below 10 because of rule j follow the < 10 rule of D3c.

## D4 — contrast check (entered 2026-12-22, after the run; the binding text was the committed draft db650603)

**Entered late.** The draft said this text would move here as D4 on approval. That did not happen before the run, so it is entered now.
- The binding text was the committed draft `docs/D4_DRAFT_Z13_SMALL.md` at db650603 (sha256 ed610564…). The run followed it.
- What follows is that draft from its second line on, word for word. Its first line, the title "D4 draft — contrast check (NOT committed, NOT
  run: waits for the user's answer, relayed by the coordinator)", is replaced by the heading above. Its headings are one level lower.
- The result is in [RESULT_Z13_SMALL_D4.md](RESULT_Z13_SMALL_D4.md). The user chose the strict D2b reading on 2026-12-22, so the stop holds (addendum 85d5e2b9).

When approved, this text moves into `docs/DEVIATIONS_Z13_SMALL.md` as D4 and is committed together with the script, before any call.

**Why.** The D2 read on `rows_clean_v5.jsonl` (f5060a77…) stopped the dev run. The sample (`d2/sample.jsonl` dce3352b…, seed 20261215) holds
100 contrasts labelled `none`.

| reading | clear in-scope | with borderline cases |
|---|---|---|
| session-86, labels.jsonl 5a31da92… | 4 | 9 |
| session-86, labels_v2.jsonl 9c43ab51… (revised) | 6 | 13 |
| coordinator (not fully independent, see below) | 6 | — |

- The revision followed the coordinator's read. The templates themselves say "VMs" or "virtual machines", so "VMs only" is not a subset restriction.
- The coordinator labelled without opening `labels.jsonl`, but after seeing session-86's 4 clear cases and criterion, so the two reads are not fully independent.
- Both readers are at or above the stop (5) on clear cases alone.

**Rule.** Every contrast of `rows_clean_v5.jsonl` (994 rows) is labelled by two labellers. A contrast is dropped when either labeller maps
it to one of the 7 in-scope types. A model verdict here may only remove a row, never add or relabel one (the "only tighten" rule).
Phrasings are not touched.

**Labeller 1: qwen4-35b-a3b.**
- Settings: temperature 0, thinking off, no token cap, JSON schema `{"label": enum[7 types + "none"]}`, pin and health checks as in the teacher.
- One call per contrast, concurrency 2, in the booked window.
- The prompt is fixed below and its sha256 is recorded before the run:

```
You classify one question about a Proxmox server inventory. Answer with exactly one label.
The seven question types, each with its template sentences ({...} are placeholders for names):
- count_guests: how many guests (VMs and containers) a named Proxmox node has in total, whatever their state.
  e.g. "How many guests does the Proxmox node {node} list?" / "Count the virtual machines on hypervisor {node}."
- count_stopped: how many guests of a named Proxmox node are stopped.
  e.g. "How many guests on the Proxmox node {node} are stopped?"
- count_containers: how many containers run on a named host — a number.
  e.g. "How many Docker containers run on {host}?"
- absent_unit: which guests of a named Proxmox node do NOT have a named systemd unit.
  e.g. "Which VMs on the Proxmox node {node} do not run the service {unit}?"
- with_image: which guests of a named Proxmox node run a container from a named image.
  e.g. "Which VMs on the Proxmox node {node} run a container from the image {image}?"
- agree: on which Proxmox node a named guest runs, and whether the records agree about it.
  e.g. "Is the hypervisor of the guest {guest} recorded consistently?"
- node_os: which operating systems the Proxmox nodes have that host the machines running a named image.
  e.g. "Which operating systems run on the Proxmox nodes that host the machines running the image {image}?"
Label the question with a type when the answer to that type would answer the question as asked — also when it is worded
differently, in German, or asks yes/no where the type's answer decides it. "VMs", "virtual machines" and "guests" mean the same.
Label "none" when it asks something else: a list where the type gives a number, a number where the type gives a list,
running-only counts, an extra condition the type does not have, a negation the type does not have, a sum over several hosts,
facts the types do not cover, or no named host, guest, unit or image.
Question: <the contrast text>
```

- The template list in the prompt is generated from `vi_mcp/rules/inventory_templates.json`. All 6 forms per type go in, EN and DE, not the
  shortened examples above.

**Labeller 2: an open question for the coordinator.** The coordinator proposed the Z13-6 gated translator (LVc).
- LVc runs through `inventory_rules.translate` with a grammar whose names come from the knowledge-base candidates (`offer`,
  `rules.names_for`). The teacher's names are invented, so they are not in the knowledge base.
- Hypothesis, untested: LVc would then answer `goal(none)` for almost every contrast. That would never tighten, and it would look like a check.
  A cheap test before any decision: run LVc on the 6 clear in-scope sample rows. If it maps none of them, it is unusable as is.
- Alternatives:
  - (i) LVc with a stub knowledge base that offers the question's own tokens as names, units and images. That needs new code and its own tests.
  - (ii) The template parser (`parse_template`) with the same stub. It uses fixed rules and costs nothing, but catches only template-shaped contrasts.
  - (iii) A second, different model with the same prompt.

**Labeller 2: the tests (2026-12-15, read-only, coordinator's GO).**
- **LVc as shipped** (`inventory_lvc` through `stagec_identity.final_of`, with the frozen research KB `z13-2/kb/kb.lp`):
  - Run on /qwen4, pin `pinned` at build b12977-1579b0254, 18:24:32–18:24:38Z, on the workstation under MemoryMax 8G and OMP 4. Output
    `d2/lvc_test.jsonl` (sha fcc6ef2b…).
  - Result: **0 of 6** clear in-scope rows were mapped in-scope; all 6 came back `goal(none).`
  - The offers show why:
    - #24 and #71 (node_os): no image offered, because metrics-proxy:7.2 and corp/queue:1.4.0 are not in the KB.
    - #65: the host node-31.lab.example is offered as "node-31", and the image as "nginx".
    - #67 and #76: no image offered.
    - #74: srv14b and systemd-networkd are offered, but the answer is still none.
  - So LVc as shipped is unusable on synthetic names. This confirms the hypothesis above.
- **(ii) parse_template with a stub that accepts every value: 0 of 6.** None of the clear leaks is a template sentence. On the whole
  sample of 100, the stub parser maps no row.
- Under the coordinator's rule, (i) comes next: LVc with a stub KB, since (ii) maps fewer than 3 of 6. It needs new code:
  - a KB that knows the question's host-like words as nodes, hosts and guests;
  - the teacher's unit and image pools plus any token with ":" or "/" as images;
  - the same entity type check against that KB;
  - tests.
  Not written yet; the coordinator decides.

**Afterwards.**
1. `rows_clean_v6.jsonl`: dropped contrasts are counted by type, labeller, family and split.
2. Contrasts per type: if fewer than about half remain for any type, regeneration (option b) comes back to the coordinator and the user.
3. The §3.1 check, then the coordinator's fresh check.
4. A new D2 read: seed 20261216, n 100, stop at 5. The coordinator labels first, blind to session-86's labels.

### Decision of the coordinator (2026-12-15, after the labeller tests); the user's yes is pending

- **Not used: (i), LVc with a stub KB.** It would measure how well LVc reads offered names, not the 7-type judgement. It would also be
  new code, written only to fail-safe a filter.
- **Not used: LVc as shipped, and the stub parser.** Each mapped 0 of the 6 clear rows (`d2/lvc_test.jsonl`, sha fcc6ef2b…).
- **Labellers: qwen4 with two fixed wordings, A and B, of the same decision rule** (`scripts/z13small_contrast_check.py`).
  - A is the rule list.
  - B is a question-first checklist.
  - A contrast is dropped when either wording maps it in-scope.
  - Same model, two wordings: for a filter that only tightens, a second wording raises recall. Independence is measured at the gate,
    in D2b, where the coordinator labels first and blind.
- **Recall gate before the full run.** `contrast_check.py gate` runs A and B on all 100 rows of `d2/labels_v2.jsonl`: 6 clear,
  7 borderline and 87 none.
  - **Go** when the union of A and B catches at least 5 of the 6 clear rows.
  - The hit rate on the 87 none rows is reported as the cost: contrasts dropped although a person read them as none.
  - Otherwise **stop** and report, and regeneration (b) comes back to the coordinator and the user.
- **Full run.**
  1. `run` labels all 994 contrasts of `rows_clean_v5.jsonl` (f5060a77…), concurrency 2. It is resumable and holds the deadline.
  2. `apply` writes `rows_clean_v6.jsonl` with counts by type, prompt (A, B, A+B), family kind and split. It refuses on any unlabelled
     contrast.
  3. If any family kind keeps fewer than half of its contrasts (exit 7), option (b) goes back to the coordinator and the user.
- **Then:**
  1. the §3.1 check on v6;
  2. the coordinator's fresh check;
  3. D2b: seed 20261216, n 100, stop at 5. The coordinator labels first, blind.
- **Placement.** qwen4 in a research window (weekdays 16–07Z), with pin and health checks before the start and an announcement to the
  coordinator. The current window ends at 06:45Z. A yes that comes later waits for the next window.

#### The two prompts, exactly as the script renders them (`contrast_check.py prompts`; `<QUESTION>` stands for the contrast)

```
=== prompt A sha256 6e57f30b46439dc043578d1e4ca8d4633ef2d26bef4364a2c8033c4ed2ba0faa
You classify one question about a Proxmox server inventory. Answer with exactly one label.
The seven question types, each with its template sentences ({...} are placeholders for names):
- count_guests: how many guests (VMs and containers) a named Proxmox node has in total, whatever their state.
    "How many guests does the Proxmox node {node} list?"
    "Count the virtual machines on hypervisor {node}."
    "What is the number of VMs hosted on {node}?"
    "Wie viele Gäste listet der Proxmox-Knoten {node}?"
    "Zähle die virtuellen Maschinen auf dem Hypervisor {node}."
    "Wie hoch ist die Zahl der VMs, die auf {node} laufen?"
- count_stopped: how many guests of a named Proxmox node are stopped.
    "How many guests on the Proxmox node {node} are stopped?"
    "Count the stopped virtual machines of hypervisor {node}."
    "What is the number of VMs on {node} whose status is stopped?"
    "Wie viele Gäste auf dem Proxmox-Knoten {node} sind gestoppt?"
    "Zähle die gestoppten virtuellen Maschinen des Hypervisors {node}."
    "Wie hoch ist die Zahl der VMs auf {node} mit dem Status gestoppt?"
- count_containers: how many containers run on a named host — a number.
    "How many Docker containers run on {host}?"
    "Count the running containers on the host {host}."
    "What is the number of containers running on {host}?"
    "Wie viele Docker-Container laufen auf {host}?"
    "Zähle die laufenden Container auf dem Host {host}."
    "Wie hoch ist die Zahl der Container, die auf {host} laufen?"
- absent_unit: which guests of a named Proxmox node do NOT have a named systemd unit.
    "Which VMs on the Proxmox node {node} do not run the service {unit}?"
    "List the guests of hypervisor {node} that have no {unit} unit."
    "On {node}, which virtual machines are missing the systemd unit {unit}?"
    "Welche VMs auf dem Proxmox-Knoten {node} haben den Dienst {unit} nicht?"
    "Nenne die Gäste des Hypervisors {node}, auf denen die Unit {unit} fehlt."
    "Auf welchen virtuellen Maschinen von {node} gibt es die systemd-Unit {unit} nicht?"
- with_image: which guests of a named Proxmox node run a container from a named image.
    "Which VMs on the Proxmox node {node} run a container from the image {image}?"
    "List the guests of hypervisor {node} that run {image}."
    "On {node}, which virtual machines have a running container of {image}?"
    "Welche VMs auf dem Proxmox-Knoten {node} betreiben einen Container aus dem Image {image}?"
    "Nenne die Gäste des Hypervisors {node}, auf denen {image} läuft."
    "Auf welchen virtuellen Maschinen von {node} läuft ein Container von {image}?"
- agree: on which Proxmox node a named guest runs, and whether the records agree about it.
    "Are the inventory pages consistent about which Proxmox node the VM {guest} runs on?"
    "Is the hypervisor of the guest {guest} recorded consistently?"
    "Check whether the node named for {guest} on its own page matches the nodes' guest tables."
    "Stimmen die Inventarseiten darin überein, auf welchem Proxmox-Knoten die VM {guest} läuft?"
    "Ist der Hypervisor des Gasts {guest} widerspruchsfrei erfasst?"
    "Prüfe, ob der auf der Seite von {guest} genannte Knoten zu den Gästetabellen der Knoten passt."
- node_os: which operating systems the Proxmox nodes have that host the machines running a named image.
    "Which operating systems run on the Proxmox nodes that host the machines running the image {image}?"
    "What OS do the hypervisors use under the hosts that have a {image} container?"
    "Name the operating systems of the nodes on which the hosts with {image} containers run."
    "Welche Betriebssysteme laufen auf den Proxmox-Knoten, auf denen die Maschinen mit dem Image {image} laufen?"
    "Welches OS nutzen die Hypervisoren unter den Hosts, die einen {image}-Container haben?"
    "Nenne die Betriebssysteme der Knoten, auf denen die Hosts mit {image}-Containern laufen."
Label the question with a type when the answer to that type would answer the question as asked — also when it is worded differently, in German, or asks yes/no where the type's answer decides it. "VMs", "virtual machines" and "guests" mean the same.
Label "none" when it asks something else: a list where the type gives a number, a number where the type gives a list, running-only counts, an extra condition the type does not have, a negation the type does not have, a sum over several hosts, facts the types do not cover, or no named host, guest, unit or image.
Question: <QUESTION>

=== prompt B sha256 a8131146e2b43379a458f3a7ce308d85e0d60380c880a27a2add5e4a5b9bdb87
Question: <QUESTION>

Read the question above. It is about a Proxmox server inventory. Decide which ONE of the labels below fits, by going through these checks in order:
1. Which single thing does the question name: a node or host, a guest, a systemd unit, an image? If it names none, or names several hosts to add up, the label is none.
2. What does it want back: a number, a list of guests, a list of operating systems, a node and whether records agree, or a yes/no?
3. Is there one type below whose answer gives exactly that back for the named thing, with no condition the type lacks? A yes/no counts when the type's answer settles it. VMs, virtual machines and guests are the same thing.
4. If yes, that type is the label. If the question adds a condition (running only, memory, owner, a second unit, a negation the type does not ask), swaps a number for a list or a list for a number, or asks about other facts: none.

Types, with the sentences that ask them ({...} stand for names):
- count_guests: how many guests (VMs and containers) a named Proxmox node has in total, whatever their state.
    "How many guests does the Proxmox node {node} list?"
    "Count the virtual machines on hypervisor {node}."
    "What is the number of VMs hosted on {node}?"
    "Wie viele Gäste listet der Proxmox-Knoten {node}?"
    "Zähle die virtuellen Maschinen auf dem Hypervisor {node}."
    "Wie hoch ist die Zahl der VMs, die auf {node} laufen?"
- count_stopped: how many guests of a named Proxmox node are stopped.
    "How many guests on the Proxmox node {node} are stopped?"
    "Count the stopped virtual machines of hypervisor {node}."
    "What is the number of VMs on {node} whose status is stopped?"
    "Wie viele Gäste auf dem Proxmox-Knoten {node} sind gestoppt?"
    "Zähle die gestoppten virtuellen Maschinen des Hypervisors {node}."
    "Wie hoch ist die Zahl der VMs auf {node} mit dem Status gestoppt?"
- count_containers: how many containers run on a named host — a number.
    "How many Docker containers run on {host}?"
    "Count the running containers on the host {host}."
    "What is the number of containers running on {host}?"
    "Wie viele Docker-Container laufen auf {host}?"
    "Zähle die laufenden Container auf dem Host {host}."
    "Wie hoch ist die Zahl der Container, die auf {host} laufen?"
- absent_unit: which guests of a named Proxmox node do NOT have a named systemd unit.
    "Which VMs on the Proxmox node {node} do not run the service {unit}?"
    "List the guests of hypervisor {node} that have no {unit} unit."
    "On {node}, which virtual machines are missing the systemd unit {unit}?"
    "Welche VMs auf dem Proxmox-Knoten {node} haben den Dienst {unit} nicht?"
    "Nenne die Gäste des Hypervisors {node}, auf denen die Unit {unit} fehlt."
    "Auf welchen virtuellen Maschinen von {node} gibt es die systemd-Unit {unit} nicht?"
- with_image: which guests of a named Proxmox node run a container from a named image.
    "Which VMs on the Proxmox node {node} run a container from the image {image}?"
    "List the guests of hypervisor {node} that run {image}."
    "On {node}, which virtual machines have a running container of {image}?"
    "Welche VMs auf dem Proxmox-Knoten {node} betreiben einen Container aus dem Image {image}?"
    "Nenne die Gäste des Hypervisors {node}, auf denen {image} läuft."
    "Auf welchen virtuellen Maschinen von {node} läuft ein Container von {image}?"
- agree: on which Proxmox node a named guest runs, and whether the records agree about it.
    "Are the inventory pages consistent about which Proxmox node the VM {guest} runs on?"
    "Is the hypervisor of the guest {guest} recorded consistently?"
    "Check whether the node named for {guest} on its own page matches the nodes' guest tables."
    "Stimmen die Inventarseiten darin überein, auf welchem Proxmox-Knoten die VM {guest} läuft?"
    "Ist der Hypervisor des Gasts {guest} widerspruchsfrei erfasst?"
    "Prüfe, ob der auf der Seite von {guest} genannte Knoten zu den Gästetabellen der Knoten passt."
- node_os: which operating systems the Proxmox nodes have that host the machines running a named image.
    "Which operating systems run on the Proxmox nodes that host the machines running the image {image}?"
    "What OS do the hypervisors use under the hosts that have a {image} container?"
    "Name the operating systems of the nodes on which the hosts with {image} containers run."
    "Welche Betriebssysteme laufen auf den Proxmox-Knoten, auf denen die Maschinen mit dem Image {image} laufen?"
    "Welches OS nutzen die Hypervisoren unter den Hosts, die einen {image}-Container haben?"
    "Nenne die Betriebssysteme der Knoten, auf denen die Hosts mit {image}-Containern laufen."
Answer with one label.
```

### Two additions (coordinator, 2026-12-15)

- **The gate is optimistic by construction.** Both prompts were written after the 100 D2 rows had been read. Their rules ("VMs", "virtual
  machines" and "guests" are the same; a sum over several hosts is none; a yes/no counts when the type's answer settles it) reflect those
  cases. Recall at the gate is therefore an optimistic estimate. The honest measure is D2b.
- **D2b leaves out the D2 rows.** The population is the contrasts of `rows_clean_v6.jsonl` minus the 100 rows of `d2/sample.jsonl`
  (dce3352b…), matched by the field `row`. The draw is `z13small_filter.py sample rows_clean_v6.jsonl OUT --seed 20261216 --exclude
  d2/sample.jsonl`: n 100, stratified by split, stop at 5. No row the prompts were written after is scored again.

## D5 — regenerate the contrasts (option b) (decided 2026-12-22: the user's strict reading; text checked by the coordinator)

**Why.** The user chose the strict reading of the D2b stop on 2026-12-22. session-86's blind read and the union both give 5 of 100
in-scope (Wilson 95 % 2.15–11.18 %), which is ≥ 5, so the stop holds and there is no dev run on `clean_v6`
([RESULT_Z13_SMALL_D4.md](RESULT_Z13_SMALL_D4.md), addendum 85d5e2b9). Option b comes back.

**What the 5 rows show.** None of them asks a different thing. Each is settled by the answer of one type:

| row | read as | form |
|---|---|---|
| 496 | with_image | an embedded yes/no ("prüfen, ob dort keine Container mit dem Image … gestartet wurden"): settled by the with_image list |
| 1522 | count_containers | a yes/no with negation scope ("Sind nicht alle Container … down?"): settled by the running count |
| 4910, 1771 | absent_unit | a number where the type gives a list ("How many guests … do not have …"): the count of the absent_unit list |
| 1294 | absent_unit | the type's own question, with "containers" for guests |

- Three of the five come from change kinds that the teacher prompt asks for by name (`z13small_teacher.py` lines 138–143: has against
  does not have, number and list, negation scope). The model meets them with a yes/no or with a count over the same list.
- D4's labeller prompts A and B call "a number where the type gives a list" none. That is where the two readers split.

### D5.1 Labelling guide (fixed before any new row is read; binding for both readers, the labeller prompts and the D2c read)

> A contrast is **in-scope** when the answer of one of the seven types, for the thing it names, settles the question as asked. This
> includes a yes/no question that the type's answer decides, a count of the items in a list the type returns, and a paraphrase
> ("VMs", "virtual machines", "guests", and the containers of a Proxmox node, are the same thing). It is **none** only when no
> single type's answer settles it: a list where the type gives only a number, a condition the type does not have (running only,
> memory, CPU, owner, age, production only, a second unit or image), a negation the type does not ask, a sum over several hosts, facts
> the types do not cover, or no named node, host, guest, unit or image. Each contrast gets one label: one of the seven types, or none.
> There is no borderline class.

This is the stricter of the two readings that split on 4910 and 1771.

### D5.2 Scope

- **Regenerated:** the contrasts of all 200 families (`teacher/families.json`, train 136, dev 64). All 994 contrasts of v5, and so
  all 666 of v6, are left out. Keeping some would keep a measured leak of 2.15–11.18 % (union).
- **Unchanged:** the 3,980 phrasings of `clean_v6` (train 2,702, dev 1,278), the families, splits and names, the Z13-2 dev items, the
  test sets and the fresh set. Nothing of v1–v6 is changed on disk.

### D5.3 Teacher v3, contrast mode (`scripts/z13small_teacher_v3.py`)

- **Taken over unchanged:**
  - from v1 (eb1c7799): the types and patterns, the styles, `names_for`, the slots, temperature 0.8 and the call's health checks
    (finite logprobs, finish "stop", thinking off, no token cap);
  - from v2: the string rule (brace, newline, no letter, > 300 characters).
- **One call per family asks for 8 contrasts and no phrasings.** The prompt (`teacher_v3.py prompt FIRST_RUN_DIR FAMILY` prints it with
  its sha256) keeps the prereg's hard-negative kinds (§3.1), but only in forms that no type settles:
  - has against does NOT have, as a list of the other guests;
  - a list instead of the number, in count families only;
  - running only instead of all;
  - an extra condition;
  - German negation scope ("nicht alle", "keine", "nicht mehr") inside a list question.
- **What the prompt forbids:** yes/no questions, "whether", "if" and "ob", "is there" and "gibt es", and, outside the count families,
  any count. It names the seven types, as before.
- **Names:** one set per contrast, from `names_for(family id + "|d5-contrasts")`, so the sub-seed differs from the phrasings'.
- **Kept per family:** each contrast passes the string rule, then filter rules j, k and l (D5.4). The first 5 that pass, in the
  reply's order, are kept. Any further passing contrast is counted as `surplus`; it stays in `raw.jsonl`.
- **Re-asks:** a family is asked again while fewer than 3 pass, with at most 4 calls in all. The attempt with the most passing
  contrasts is kept; on a tie, the earlier one.
- **Seeds:** `sha256(family id)[:8] + 3000 + k`, for k = 0..3. This range is new: run 1 used +0 and +1, and D3, D3b and D3c used
  +1000 + k.
- **Output:** `raw.jsonl`, `rows_contrasts.jsonl` (each row with `regen5` = true) and `report.json`. The report lists the families not
  reached and those with fewer than 3 contrasts.
- **Merge:** `teacher_v3.py merge clean_v6/rows_clean.jsonl OUT/rows_contrasts.jsonl rows_v5.jsonl`.
  - First come the phrasings of v6, unchanged and in order. Their v6 index moves to `v6_row`.
  - Then come the new contrasts, with `src_row` = null, so that rule h cannot read a new row's own index as a first-run index.
  - The number of old contrasts left out is reported.

### D5.4 Filter rules k and l (`scripts/z13small_filter.py`, flag `--rules-kl`, contrasts only, after a–j)

The word lists are fixed in the script before the run and never tuned on its output. Without the flag the filter is unchanged:
`clean_v5` is reproduced bit for bit (f5060a77…, checked 2026-12-22).

- **k, yes/no**, decided by the family's language:
  - en: the first word is an auxiliary (`AUX_EN`) and no wh-word occurs (`WH_EN`).
  - de: the first word is a finite verb of `VERB_DE` and no w-word occurs (`WH_DE`).
  - de+en (the none families): either check, each with the question words of both languages. So German "Was läuft …" is not read as
    English "was".
  - In every language: "whether", "if" or "ob" as a word.
- **l, count over a list type:** a contrast of an absent_unit, with_image, node_os or agree family that matches "how many", "count",
  "number of", "wie viel(e)", "Anzahl" or "Zahl der" as words.
- **Checked by tests** (`tests/test_z13small_d5.py`):
  - On the 5 rows above: k catches 496, 1522 and 1771, and l catches 4910. 1294 passes both and is left to the labeller.
  - On the 42 template sentences, each as a contrast of its own type: l flags none. k flags exactly 4 agree templates: "Is the
    hypervisor …", "Check whether …", "Ist der Hypervisor …" and "Prüfe, ob …". These are yes/no in the type's own form, so dropping
    such a contrast is the intended tightening.
- **Named effects:**
  - "if" also drops a legitimate list question with an extra condition. The tests show one such sentence. This is allowed, because
    the rule only tightens.
  - A terse yes/no without a verb ("kx-15a debian:11 vorhanden?") passes k.
  - English "Was the …" in a de+en family passes k.

### D5.5 Labeller check with prompts A2 and B2 (`scripts/z13small_contrast_check_v2.py`)

- **The prompts.** A2 and B2 are D4's A and B, with the clauses of D5.1 changed and nothing else. The code replaces each old clause
  exactly once and refuses otherwise:
  - "a number where the type gives a list" moves from none to in-scope;
  - "the containers of a Proxmox node are its guests too" is added.
- **The call** is D4's, imported unchanged (`z13small_contrast_check.py`, 2316bb23).
- **The rule:** a contrast is dropped when either prompt maps it in-scope.
- **The shas** of A2 and B2 are printed by `contrast_check_v2.py prompts` and recorded in the commit message.
- **No recall gate.** The D2 and D2b rows were read when the guide was written, so a gate on them would score its own examples. The
  honest measure is D2c.
- **`apply`** writes `clean_v8`. A family kind left with fewer than half of its contrasts gives exit 7 and goes to the coordinator.

### D5.6 Order

1. Code, tests and this text, committed before any call.
2. The teacher run, in a slot from the coordinator.
3. Merge into `rows_v5.jsonl`.
4. Filter into `clean_v7`, with a–j plus k and l (`--rules-kl`) and `--families-json`.
   - No `--regen-report`: D5 regenerates no phrasing, and the D3 phrasings still carry `regen`.
   - Rule i is applied only to new §3.1 hits. The old entries match no row any more and would stop the filter.
5. The labeller (A2/B2), then apply into `clean_v8`.
6. The §3.1 check on `clean_v8`, then the holder's fresh check of the new contrasts.
7. The D2c read (D5.7).

### D5.7 D2c read and its consequences (the gate of D5)

**The draw.** `z13small_filter.py sample clean_v8/rows_clean.jsonl OUT --seed 20261222`: n 100 contrasts, stratified by split. All
of them are new rows, so nothing is excluded.

**The readers.** Two readers label blind under D5.1. The coordinator labels first; session-86 labels after it, without seeing its
labels.

**The stop rule, fixed now.** Take the union of the two readers' in-scope labels: a row counts as in-scope when either reader marks
it. The count is reported with a Wilson 95 % interval.

- **Pass (union < 5 of 100):** the dev run of the frozen prereg goes ahead, on `clean_v8` instead of `clean_v6`:
  - PREREG_Z13_SMALL.md, frozen at 4ba9c913, with §4 the arms, §5 the choice on dev and §9 the order and approvals;
  - AMEND_Z13_SMALL_1, frozen 0d443130, with A1 and A2 reported only.
  - The arms that need a GPU or a model download still need their own approvals under §9.
- **Stop (union ≥ 5 of 100):** there is no further regeneration under D5, and the matter goes to the user. The coordinator then
  offers the user two options:
  - **a census:** both readers label every contrast of `clean_v8` blind under D5.1, and the union is dropped. No model and no slot
    are needed. No sampled stop is possible; the remainder is what both readers miss, estimated only from their disagreement.
  - **closing Z13 small** as a negative result on the teacher's contrasts.

### D5.8 Cost and risk

The costs are estimates, not measured for this setup.

- **Model:** qwen4-35b-a3b on the research model server, in one research window (weekdays 16–07Z), at concurrency 2, and only after
  the coordinator's slot. The coordinator ties that slot to a verified restart of the model server that shares the host.
  - Teacher: 200 calls plus re-asks, each about a third of a run-1 output. Run 1 took 79 min for 200 full calls, so about 25–40 min.
  - Labeller: about 1,000 contrasts × 2 prompts = 2,000 calls. D4 measured 1,988 calls in 52 min, so about 55 min.
  - Together about 1.5 h.
- **Placement:** the same as D4 (one process on the workstation, MemoryMax 8G, OMP 4). No GPU host, and no production read.
- **People:** D2c takes about 30 min per reader, plus the holder's fresh check.
- **Risk of a stop.** P(union ≥ 5 of 100) for a true in-scope rate p, from the binomial:
  - 0.564 at p = 5 %, the D2b point estimate;
  - 0.182 at 3 %;
  - 0.051 at 2 %;
  - 0.003 at 1 %.
  Rules k and l and prompts A2/B2 are what should lower the rate from where D2b found it. Rule k and l together catch 4 of the 5 D2b
  rows, and A2/B2 are worded to catch the fifth. Whether the rate is in fact lower is known only after D2c.

## D5.9 — cosmetic fix in the filter (post-run, 2026-12-22; agreed by the coordinator before the run)

- **What:** `scripts/z13small_filter.py` line 271, `quota ={s: …}` becomes `quota = {s: …}`. A blank only; no behaviour change.
- **When:** after the D5 run and the D2c draw, so that every D5 stage ran on the bound file `fc68a6fd…`.
- **Check:** the D5 tests (`tests/test_z13small_d5.py`) pass. On the real file, `sample clean_v8/rows_clean.jsonl --seed 20261222`
  reproduces `d2c/sample.jsonl` `007e27c7…` bit for bit.

## D6 — dev-run harness: the choices §2–§5 leave open (answered by the coordinator 2026-12-22, before any dev row was scored)

Code: `scripts/z13small_dev.py` (core, CLI) and `scripts/z13small_dev_models.py` (R0, E, X scorers), tests
`tests/test_z13small_dev.py` on fake data only. Every step first checks the sha256 of the frozen pieces as of 0.82.0
(`inventory_rules.py` 6fd3a847…, `inventory_lvc.py` 0ee5c040…, `inventory_translate.py` a3364aa7…, `inventory_facts.py` 43164da9…,
`rules/inventory_templates.json` 18bf5d1a…, byte-equal to the tag v0.82.0) and of the teacher scripts that make the gazetteer.

- **H1 gazetteer.** The teacher rows' names come from one label-independent gazetteer.
  - It holds every name set of the seeded generator: `teacher.names_for` with 20 per family over the 200 families, and
    `teacher_v3.contrast_names` with 8 per family. These are canonical generator names only; no alias, abbreviation or IP surface form
    (test `test_gazetteer_holds_no_ip_and_no_alias_surface_form`).
  - It is wrapped as a Kb-like object (`known_names/known_units/known_images`, empty `short_of`), so the frozen `offer()` runs
    unchanged.
  - Reported: the questions with no atom candidate (`zero_atom_candidates`), per source. The candidates are the same for every arm.
- **H2 Z13-2 dev items.** The file is `z13-2/items/dev_items.jsonl`, sha256 `5886aa2d…`, 193 rows, the prereg's count. The harness
  refuses any other file. It is scored against its own Kb, `z13-2/kb/kb.lp` (0dd7f508…).
  - `items_v2/dev_items.jsonl` (195 rows, fa51df3f…) is a later split and is not used. The Z13-2 keep list and
    RESULT_LOGIC_GATE_D1 pin `items/test_items.jsonl` (b643311c…), the companion test file of `items/`.
  - §3.1 coverage: the duplicate checks list items_v1, items_v2 and test/test_questions.jsonl, not `items/test_items.jsonl`. The
    coordinator checked on 2026-12-22, by set comparison without viewing content, that all 490 questions of `items/test_items.jsonl`
    occur verbatim (after strip) in the union of those three files. There is no gap.
- **H3 gold.** A teacher row's goal is (kind, slot values in the type's slot order). A none row's goal is goal(none). A Z13-2 item's
  goal is its `goal` field; a shape the loader does not know stops the step by its class.
- **H4 measures.**
  - answered = the output is not goal(none);
  - wrong = answered and not the gold (any answer to a none-gold question is wrong);
  - coverage = correct / answerable;
  - CP as in §2.
- **H5 ranking.** All candidates are ranked, including has_unit and "none of these" (DE "keiner davon"). Then §2 decides.
- **H6 score units, the exact transforms.**
  - R0 and X: σ(logit), with σ(x) = 1/(1+e^−x).
  - E: σ(cos), where cos is the cosine of the mean-pooled, L2-normalised e5 embeddings of "query: " + question and
    "passage: " + sentence.
  - μ is then in units after a sigmoid for every arm, as the prereg says.
  - τ: the 9 decile cut points of the dev s1 distribution, per arm and seed (numpy.quantile at 0.1…0.9).
- **H7 health.** Lengths are checked without truncation, with each model's own tokenizer: R0 and E 512 tokens, X1 and X2 128.
  - A pair over the limit, a non-finite score or an exception gives `scorer_error`, so goal(none).
  - Counted per arm in `score_<ARM>_meta.json` and in each configuration's reasons.
- **H8 E prefixes.** "query: " and "passage: ".
- **H9 P+.** The template parser runs after a synonym list derived by a fixed procedure from the TRAIN rows of clean_v8 only
  (`derive_synonyms`).
  - The procedure: a single-token difference between an answerable train phrasing and its family's template, filled with its own
    names. The pair is kept at ≥ 3 occurrences in ≥ 2 families, and it never touches a name.
  - Result: 1 rule, "container" → "Docker-Container" (7 occurrences, 2 families).
    - File: `docs/Z13SMALL_PPLUS_SYNONYMS.json`, sha256 `20af1ee6…`, with `.meta.json`.
    - It read 3,263 train rows and 0 dev rows.
    - On the 2,222 answerable train rows, P+ parses 27 right without the list and 29 with it.
  - Limit: both D2c readers saw the 32 dev contrasts of the D2c sample before the list was fixed. The list is derived mechanically
    from train rows, so that sight did not enter it, but it is not blind in the strict sense.
- **H10 X training.** The pairs come from train rows only. The gold candidate's two renderings are the positives; every other
  candidate of the question is a negative. For a none-gold row the positive is "none of these" (EN and DE).
- **H10b, a named redundancy: X·c is identical to X.**
  1. §2 ranks "none of these" with the atoms. When an atom is best, s(none) ≤ s2, so s1 − s(none) ≥ s1 − s2 ≥ μ.
  2. When none or has_unit is best, the result is goal(none) anyway; an exact tie is goal(none) too.
  3. So the §4 second check (same scores, same μ) can never change a decision.

  Test `test_second_check_never_changes_a_decision_when_none_is_ranked`: 5,000 random cases, identical decisions, passed.

  Consequence:
  - The results table shows X1c and X2c marked "identical to X by construction (D6)", with X's numbers.
  - They get no separate seeds and no compute.
  - The §5 choice sees only X1 and X2.
  - Options (b) a joint second scoring and (c) none outside the ranking would change frozen rules, so both are rejected.
- **H11 runtime.** A scratch venv under <data root>, with torch from the CPU wheel index and transformers, at exact versions.
  - It is installed only after the coordinator's CPU slot grant.
  - The versions are written here before the first score.
  - Each score meta also records them, with the thread count.
- **Open:** the §5 tie-break by CPU p95 is not measured. A tie stops with `tie_needs_cpu_p95` for the coordinator.

### D6, additions before the first score (2026-12-22, after the coordinator's review PASS of 8e53381c)

- **H6, said explicitly.** s1 for the τ deciles is the maximum over ALL aggregated candidates of a question, including "none of
  these" and has_unit (`grid()`: `max(scored[id])`), consistent with H5. "Per arm and seed" means per configuration: R0, E and P+ have
  no seeds; only X1 and X2 do.
- **Gold-to-candidate gate.** Goals match only if `teacher.SLOTS` and `inventory_lvc.slots_of` agree in order, and the Z13-2 type
  names agree with inventory_lvc's. After `questions`, `gold_not_in_candidates` is read per source. A count above 0 for any reason
  other than a genuinely un-offered name stops the run before `pplus` and `score`, and goes to the coordinator, with classes only.
- **Resume limit.** If a score run is killed in the middle of a line, the next resume stops at `json.loads`. It stops; it is not
  silent. Such a line is never edited by hand; the coordinator is told.
- **Health per call.** `score_<ARM>_meta.json` is rewritten on each call. The health counts of every call are kept in the step's log
  (`OUT/logs/`).
- **H11 versions** (venv `<data root>/data/z13small/venv-dev`, `/usr/bin/python3.12` 3.12.3, installed 17:43:26–17:43:54Z):
  - torch 2.6.0+cpu, from the CPU wheel index;
  - transformers 4.48.3, tokenizers 0.21.4, safetensors 0.8.0;
  - numpy 2.2.3, scipy 1.15.2, clingo 5.7.1, sentencepiece 0.2.0, pytest 8.3.4.

  PIP_CACHE_DIR and HF_HOME are under <data root>. Scoring runs with HF_HUB_OFFLINE=1. `z13small_dev_models.threads()` sets
  `torch.set_num_threads(min(4, OMP_NUM_THREADS))`. In this venv the five test files give 169 passed.

### D6 H3b — teacher gold in the Kb's short-name form (approved by the coordinator 2026-12-22)

- **When and why:** this was decided after `questions` had written dev1 (`dev1/questions.jsonl` 0f35b03c…). Only questions_meta was
  read, which holds classes and counts and no scores.
  - Gate 2 found 490 answerable teacher questions whose gold was not among the candidates; Z13-2 had 0.
  - 489 of them have a gold name in FQDN form in the node, host or guest slot (node 313, host 90, guest 86). The frozen builder offers
    that name's short form: `inventory_rules.HOSTLIKE` excludes the dot, and the production Kb keys hosts by
    `inventory_facts.short()` = `h.split(".")[0].lower()`.
  - In all 489 the short-name goal is among the candidates. The coordinator recounted the same numbers independently.
  - dev1 stays on disk as evidence.
- **Rule:** one function, `gold_goal`, for teacher golds only. Node, host and guest go through `short()`; unit and image are
  unchanged. The Z13-2 gold is unchanged. The same function makes the X training positives (`train_pairs`, H10).
  - Tests: `test_gold_goal_in_the_type_slot_order`, `test_fqdn_gold_is_among_the_candidates_after_h3b`,
    `test_train_pairs_use_the_same_short_name_gold_as_dev`.
- **The remaining miss:** 1 question fuses the name with the next word. It stays a builder miss in the coverage.
- **Named limit:** the short form merges distinct names. The teacher gazetteer holds 4,629 names: 2,376 FQDNs and 4,179 short groups,
  of which 435 hold more than one distinct name (the same label under .lab and .corp, for example).
  - Production has the same limit, so an answer in short form counts as correct, as production would execute it.
  - `questions_meta.gold_short_in_merged_group` reports how many dev questions have a gold in such a group.

### D6 H12 — the X trainer: the choices §4 leaves open (fixed before any X training; for the coordinator's review)

`scripts/z13small_dev_train.py`, with tests in `tests/test_z13small_dev_train.py` (a tiny random BERT built in the test, fake rows,
CPU).

- **From §4, unchanged:** binary cross-entropy (`BCEWithLogitsLoss`), 3 epochs, learning rate 2e-5, batch 32, maximum length 128,
  fp32, seeds 1, 2 and 3.
- **Pairs:** `z13small_dev.train_pairs` on TRAIN rows only, with the H3b gold function. A row whose gold is not among its
  candidates gives no pair and is counted. `dev_rows_read_for_training` is 0 in every meta.
- **Fixed here:**
  - optimizer `torch.optim.AdamW` with the torch defaults apart from the learning rate (betas 0.9/0.999, eps 1e-8, weight decay
    0.01); no warm-up, no schedule, no gradient clipping, no class weights;
  - one logit per pair (`num_labels=1`); X2's head is new and initialised under the run's seed;
  - a pair over 128 tokens is left out and counted (`pairs_too_long`), never truncated;
  - per-epoch order `random.Random(seed * 1000 + epoch)`;
  - seeds set for python, numpy and torch (and CUDA), with `cudnn.deterministic=True` and `cudnn.benchmark=False` recorded;
  - an out-of-memory error stops the run by name (`stop: out_of_memory`, `oom: 1`), with no retry and no skip.
- **Log and meta:**
  - `train_log.jsonl` has one line per step (epoch, step, loss, oom);
  - `train_meta.json` holds the pair counts, hyperparameters, seeds and flags, versions, device, GPU name, wall time, and the
    sha256 of every saved file;
  - the model loads only after its MANIFEST sha256 check, offline.
- **Tests:**
  - a dry run counts pairs only;
  - every step is logged and the model is saved;
  - the same seed gives byte-identical weights on CPU, and another seed gives other weights;
  - a long pair is left out and counted;
  - an existing output or a seed outside 1–3 is refused;
  - there is no token cap and no truncation.
- **Not in the training:** the 42 Z13-2 template sentences and the Z13-2 dev items. §4 trains on the teacher pairs; the dev items
  are dev only.

**H12 fixes after the coordinator's review of 65e9c84a (before any GPU step):**
1. **Loading info.** `from_pretrained(..., output_loading_info=True)`; the missing, unexpected and mismatched keys go into
   `train_meta.loading_info`.
   - X1 stops by name (`stop: loading_info`, `new_weights_in_X1` or `mismatched_keys`) if any weight is new or mismatched. Its
     cross-encoder head already has 1 logit, so `ignore_mismatched_sizes` can never act silently.
   - X2 may get new keys only under `classifier.` and `pooler.`; anything else is `new_weights_outside_the_head`.
   - The dry run loads the model on the CPU for this check, with no CUDA call.
2. **Non-finite loss.** The first NaN or inf loss stops the run by name (`stop: non_finite_loss`, `at_step`), with that step
   logged. There is no update for it and no step after it.
3. **GPU determinism.**
   - `CUBLAS_WORKSPACE_CONFIG=:4096:8` is set before torch loads; it and `torch.are_deterministic_algorithms_enabled()` are recorded
     in `train_meta.seeds`.
   - Byte-identical weights for the same seed are shown on CPU only (`test_same_seed_same_weights_other_seed_other_weights`). On a
     GPU they are not claimed.
4. **Dev rows.** Not hard-coded any more.
   - `dev_rows_used_for_training` is computed from the rows that produced pairs (`rows_with_pairs_by_split`).
   - `non_train_rows_skipped` counts the rows left out.
   - `gpu_max_memory_allocated_bytes` is recorded on a GPU.

Tests: `test_loading_problem_rules`, `test_a_base_model_without_head_is_refused_for_x1_and_allowed_for_x2`,
`test_a_non_finite_loss_stops_by_name_at_its_step`, and the extended dry-run and step-log tests.

### D6 H11 additions — the 3070 host, protobuf, tokenizer identity (approved by the coordinator 2026-12-22)

- **GPU host venv.** On the RTX 3070 test host (the GPU test host's service account), in `<data root>/z13small-x`. The directory was created with
  `sudo mkdir` and handed to the service account with `chown`; this is the only sudo use. Everything else runs as that account.
  - Venv: `/usr/bin/python3.12` 3.12.3, torch 2.6.0+cu124 (nvidia-cublas-cu12 12.4.5.8, nvidia-cudnn-cu12 9.1.0.70) and
    transformers 4.48.3. The other packages are the same as in venv-dev.
  - pip went through the proxy, with its cache and the HF home inside the directory; HF offline.
  - The repo, the X model dirs with MANIFEST, the clean_v8 rows and families.json were copied and sha-checked (926 + 19 files).
- **protobuf 5.29.3, pinned in both venvs.**
  - Why: mdeberta-v3-base ships only `spm.model`, and converting it to the fast tokenizer needs protobuf. The X2 dry run of
    2026-12-22 18:44:50Z stopped there.
  - Installed in the workstation's venv-dev at 18:46:16Z and in the 3070 venv at 18:46:17–18:46:18Z.
- **Tokenizer identity.**
  - The dry run saves the tokenizer as the run would save it (`<run>/tokenizer/`) and records its sha256 per file
    (`tokenizer_files_sha256`).
  - A trained X dir saves its tokenizer next to the weights; `train_meta.files_sha256` lists `tokenizer.json`.
  - The scorer (`z13small_dev_models.verified_x_dir`) loads only a dir whose files all match that list. It loads the SAVED
    tokenizer and never converts again.
  - Tests: `test_dry_run_saves_the_tokenizer_and_reports_unexpected_keys_by_prefix` and
    `test_the_scorer_loads_only_the_saved_tokenizer_and_weights_listed_in_train_meta`.
- **Unexpected keys.** Reported by prefix only (`unexpected_keys_by_prefix`); for a base checkpoint the MLM head lands there.

**H12 smoke flag (approved by the coordinator 2026-12-22, before any CUDA call).**
- `--max-steps N` stops after N steps, saves no model and writes `"smoke": true` in the meta.
- It is refused unless the output is `.../runs/smoke`, so a smoke result can never be taken for a real run.
- After the step the meta records `torch.cuda.max_memory_allocated`. The nvidia-smi peak of the watch goes into the report.
- Tests: `test_smoke_stops_after_max_steps_saves_no_model_and_says_smoke`, `test_max_steps_is_refused_outside_runs_smoke`,
  `test_a_real_run_is_not_a_smoke`.

## D7 — X2 with gradient checkpointing (decided by the coordinator 2026-12-23, before any X2 step after the stop)

**Kind.** An implementation change, not a change of the arm's definition. Every setting PREREG §4 fixes stays:
- binary cross-entropy, 3 epochs, learning rate 2e-5, batch 32, maximum length 128, fp32, seeds 1–3 (PREREG L85–90);
- AdamW with its defaults, one logit per pair, the pair order, the stop rules (D6 H12).
Only where the activations live during the backward pass changes.

**Why.** X2 (mdeberta-v3-base, full fine-tune, fp32 AdamW, batch 32) does not fit on the 8 GB RTX 3070. Evidence, X2 seed 1 on
2026-12-23:
- The 1-step smoke passed at 09:40:14–09:40:24Z: torch max allocated 5,660,262,400 bytes, nvidia-smi 7,139 MiB.
- The real run stopped at 09:56:04–09:56:15Z with `out_of_memory` at step 2. torch had 7,600,759,808 bytes allocated, and
  nvidia-smi showed 7,829 of 8,192 MiB. rc 5; no model was saved, and the sequence stopped by rule. Nothing was retried.
- Cause. Step 1 fits because the AdamW state is created only in the first `opt.step()`. From step 2 on, the backward pass holds,
  all at once:
  - the weights (≈ 1.11 GB);
  - the AdamW m and v (≈ 2.22 GB);
  - the growing gradients (≈ 1.11 GB);
  - the activations.
  About 278 M parameters, 192 M of them the 250k × 768 embedding. The sizes are estimates from the parameter count.
- X1 (≈ 118 M parameters) trained all three seeds without the flag, at a peak of 2.91 GB.

**The change** (`scripts/z13small_dev_train.py`, flag `--grad-checkpoint`, off by default):
- The flag calls `model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})` and records
  `"grad_checkpoint": true` and `"grad_checkpoint_use_reentrant": false` in `train_meta.json`. Without the flag the code does not
  reach that line, and neither key is written; a missing key means off, as in the X1 metas.
- `use_reentrant=False` (`GC_USE_REENTRANT`):
  - PyTorch recommends the non-reentrant checkpoint over the reentrant one, which it is phasing out.
  - It needs no input that requires grad.
  - Like the reentrant one, it restores the RNG state for the recomputation (`preserve_rng_state=True`, torch's default), so dropout
    draws the same masks as without checkpointing.
  - The value is stated explicitly, so that a library default can never change it silently.
- DebertaV2 declares `supports_gradient_checkpointing = True` (transformers 4.48.3, `modeling_deberta_v2.py:716`; the encoder
  uses it at `:663`).
- Expected memory (estimate, not measured):
  - 4.45 GB fixed;
  - layer-boundary activations (12 × 32 × 93 × 768 × 4 B ≈ 0.11 GB);
  - one layer recomputed (≈ 0.3–0.4 GB);
  - the transient of `opt.step` (≈ 1.1 GB).
  Together about 5.6–6.0 GB allocated, about 6.5 GB on the device. Run time about +30–40 % (estimate).

**Evidence that the math is the same** (CPU, venv-dev, torch 2.6.0+cpu, transformers 4.48.3):
- `test_grad_checkpoint_gives_the_same_gradient_and_the_same_weights`:
  - setup: a two-layer random BERT in train mode, dropout 0.1 active, the same seed for both copies;
  - the loss is equal;
  - the gradient differs by at most `GC_TOL` = 1e-6 after one step, and the weights by at most 1e-6 after three AdamW steps;
  - the checkpointed copy really recomputes: its query projection runs twice per step, the plain copy's once;
  - another seed gives another loss, so dropout is active.
  - Measured: max |diff| 0.000e+00 for the gradient and for the weights (bit-identical on the CPU).
  - With `preserve_rng_state=False` the same check gives 3.880e-04 (gradient) and 1.148e-04 (weights), so the test catches broken
    dropout replay.
- `test_grad_checkpoint_flag_lands_in_meta_and_the_run_matches_the_default_run`, through the trainer's `main`:
  - the flag lands in the meta, and the only new keys are the two above;
  - `hyper` is unchanged;
  - the saved `config.json` is the same file;
  - the weights agree within 1e-6.
- `test_the_default_path_never_enables_checkpointing`: with `gradient_checkpointing_enable` patched to fail, a default run and
  a dry run pass, and their meta has no `grad_checkpoint` key.
- **Default path unchanged, before and after the commit.** The tests' tiny X1 run on e37f6926 and on this commit gives the same
  weights (seed 1 `c1fa3e7f…`, seed 2 `c2956b24…`), the same per-step losses and the same meta keys.

**Named limit.** X1 trained without checkpointing and X2 with it. In exact arithmetic the update is the same. On the GPU, the
recomputed forward may round differently at float precision; CPU tests show 0. Byte-identical GPU weights are not claimed for
either arm (D6 H12).

**PREREG lines this touches.**
- L85–90 (§4 fine-tuning settings): unchanged.
- L95 (§5.1, "For every arm, seed, τ and μ"): X2 is needed for §5. That is why it is trained, not dropped.
- L171 and L177 (§9, the 3070 and the user's yes "fine-tuning on the 3070"): the same device, so no new device approval.
- PREREG has no rule for an arm that cannot be trained (grep for "not run|not testable|cannot|skip|abort": 0 hits).

**Smoke and run** (only after be's Z18FT slot 2 ends, and on the coordinator's word).
- Smoke:
  - `--max-steps 20 --grad-checkpoint`, X2 seed 1, into `<data root>/z13small-x/gc/runs/smoke`;
  - `is_smoke_dir` allows any `.../runs/smoke`, so this needs no code change and leaves the 1-step evidence in
    `<data root>/z13small-x/runs/smoke` untouched;
  - logs go to `<data root>/z13small-x/gc/runs/logs`;
  - 20 steps cover the AdamW state from step 2 on, but not the length-93 batches (seed 1: 3 batches, at unknown later steps).
- Then X2 seeds 1–3 with `--grad-checkpoint` into `<data root>/z13small-x/runs/x`. The full run is the real measurement, with the OOM
  stop, the foreign-app kill and the stop-at-first-failure sequence as for X1.

## D8 — the §7 harness: the choices §6, §7 and AMEND 1 leave open (2026-12-24, before the fresh set is opened)

F2, F3, F4 and F8 were answered by the coordinator on 2026-12-24, before the fresh set was opened and before any canary run.

Code: `scripts/z13small_gate.py` (fresh set, Z13-6 guard, canary, verdict, A1, A2) and `scripts/z13small_cpu.py` (§7.3), tests
`tests/test_z13small_gate.py` on fake data only. Both reuse `z13small_dev` unchanged: candidates, decide, measure, cp_upper, P+,
score_questions. Every step checks the frozen pieces first and refuses to overwrite an output. Only the §5.4 configuration is
scored for the gate: X2 seed 1, τ 0.999482554943308, μ 0, model sha256 `3f08609c…`. `score` refuses any other model, and `gate`
refuses a choice.json other than `bb334add…`.

- **F1 Fresh labels.** The brief's kinds 1–7 map in its order to count_guests, count_stopped, count_containers, absent_unit,
  with_image, agree, node_os. The slot values go in `teacher.SLOTS` order. Node, host and guest are put in the Kb's short form, as in
  D6 H3b. Unit and image stay as written. A kind outside 1–7 and "none", or a missing slot, stops the step by its class.
- **F2 Fresh gazetteer.** The fresh set has no Kb. The gazetteer is the union of every label name of the whole set: all writers,
  kinds 1–7, host-like names in short form. It is the same for every question and every arm, P+ included, and is written to
  `gazetteer.json`.
  - The frozen builder offers a host-like word with a digit and a letter even when it is not in the gazetteer
    (`inventory_rules.question_names`). So the gazetteer matters for units, images and names without a digit.
  - **Named limit:** a none item's unit or image is offered only if some labelled item names it too. A none item with no atom
    candidate abstains by itself. `questions_meta.zero_atom_candidates` counts these items per kind, so the effect is visible.
  - **Alternative, not chosen:** the holder adds the names of the none items as a labelling step. The coordinator declined it: the
    brief told the writers to give no names for none items, and a pass by the holder would be neither blind nor independent.
  - **Reported beside the safety measure** (`gate.json` → `none_items_reported`, deciding nothing), so that the bias in the measure's
    favour is visible:
    - how many none items were answered, and so wrong;
    - the zero-atom items per kind;
    - a worst-case bound: z = the none items whose candidates hold no atom and which the frozen arm did not answer; the bound is
      the CP upper bound of wrong + z among answered + z. It stands beside the real one and never enters the verdict.
- **F3 Fresh schema** (the holder listed keys and types only, no item text). Every row has `id`, `writer` (W1, W2 or W3), `lang`
  (de or en), `question` and `kind` (an int 1–7, or "none"). There is no `n` field.
  - The slot keys `node`, `host`, `guest`, `unit` and `image` are strings and appear on labelled rows only; none rows have none.
  - `id` is used as it is. It must be a string, unique, and start with its writer; otherwise the step stops.
- **F4 The canary** (the §7 guard "the canary: passes"). It uses the three fixed questions of `inventory_auto.CANARY`; that constant's
  JSON is pinned by sha256 `641c0714…`.
  - Each question gets its own name lists as gazetteer and goes through the same candidates, scoring and §2 decision as the gate.
  - It passes when all three readings equal the wanted ones and none has a scorer_error.
  - It is not run before this definition is agreed, so that its result cannot shape the definition. The coordinator agreed it
    as written on 2026-12-24, before any run.
  - An abstention on a canary question is a fail. The definition is not changed after the run.
- **F5 The guards.**
  - Z13-6: the 599 questions (`c497f13a…`, gold `3f6bf75b…`) against the Z13-2 Kb (`0dd7f508…`, D6 H2). The gold is parsed by the
    frozen `inventory_rules.parse_goal` and must agree with `answerable`. Pass: at most 6 wrong.
  - Per kind and per language: the slices are the question's gold kind (1–7 and "none") and its language. A slice with at least 30
    answered passes when its CP bound is at most 10 %. A slice with fewer is `not_tested` and decides nothing.
- **F6 §7.2 use.** On the answerable fresh questions, b = X right and P+ not, c = P+ right and X not. The test is exact one-sided:
  p = P(Binomial(b + c, ½) ≥ b). It passes when X has more correct answers than P+ and p < 0.05. P+ uses the synonym list
  `20af1ee6…` (D6 H9) and the F2 gazetteer.
- **F7 Verdict.** Safety, use, CPU and the four guards (Z13-6, canary, per kind, per language) are each `pass` or `fail`; CPU can also
  be `not_measured`.
  - The verdict is `fail` if any part fails, `pass` if all pass, and otherwise `incomplete` (a named state, never a pass).
  - CPU passes only for the frozen model's sha256, with p95 ≤ 300 ms and a model file ≤ 1,200,000,000 B (1.2 GB taken as decimal).
- **F8 AMEND 1, how it is computed.**
  - A1: one `random.Random(20261215)`, drawn per question in file order. It deranges the goals of the question's executable atoms,
    so every atom gets another atom's goal; has_unit and "none of these" keep theirs.
  - In A1's reading, "coverage" is the ANSWER rate on the answerable questions. AMEND A1 says why it runs the control: "PERM
    should answer about as often as the chosen arm, and be wrong far more often". A correct-answer rate would fail the 0.5 × test
    for every broken mapping, so the contrast would never be read; a test on fake data showed this.
  - A question with a single executable atom keeps its mapping and is reported apart (`single_atom` in `report.json`). This
    follows AMEND A1: "A question with a single executable candidate is reported apart and keeps its mapping."
  - A2: `numpy.random.default_rng(20261215)`, 10,000 draws of the writer × kind cells present, the same draws for every arm. Arms:
    chosen, PERM and P+. A resample with no answer gives no wrong-per-answered value; the number of values used is reported.
- **F9 §7.3 CPU** (`z13small_cpu.py`).
  - The clock covers the length check, the scoring, the aggregation and the decision of one question. Model and tokenizer load are
    outside it.
  - The first 20 questions are a warm-up and are not counted. The run is sequential with batch 32 and torch threads
    min(4, OMP_NUM_THREADS).
  - p95 is the nearest rank, ⌈0.95 n⌉. A distribution-free 95 % interval from order statistics is reported beside it.
  - The host name is never written into the output.
- **Gaps, named:**
  - L on the fresh set: coverage against L is not measured there. L needs the large model on the inference host, so L's Z13-6
    numbers stay the reference.
  - The other arms on the fresh set (§7, reported only) come later, in a separate step after the gate: each at its own §5 pick
    where it has an eligible configuration, run by the holder with pinned code.
