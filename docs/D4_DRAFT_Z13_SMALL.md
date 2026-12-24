# D4 draft — contrast check (NOT committed, NOT run: waits for the user's answer, relayed by the coordinator)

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

## Decision of the coordinator (2026-12-15, after the labeller tests); the user's yes is pending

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

### The two prompts, exactly as the script renders them (`contrast_check.py prompts`; `<QUESTION>` stands for the contrast)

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

## Two additions (coordinator, 2026-12-15)

- **The gate is optimistic by construction.** Both prompts were written after the 100 D2 rows had been read. Their rules ("VMs", "virtual
  machines" and "guests" are the same; a sum over several hosts is none; a yes/no counts when the type's answer settles it) reflect those
  cases. Recall at the gate is therefore an optimistic estimate. The honest measure is D2b.
- **D2b leaves out the D2 rows.** The population is the contrasts of `rows_clean_v6.jsonl` minus the 100 rows of `d2/sample.jsonl`
  (dce3352b…), matched by the field `row`. The draw is `z13small_filter.py sample rows_clean_v6.jsonl OUT --seed 20261216 --exclude
  d2/sample.jsonl`: n 100, stratified by split, stop at 5. No row the prompts were written after is scored again.

