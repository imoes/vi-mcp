# kit41 qread: can an untrained Qwen4 read V and T? — WITHDRAWN before any call

**Status: WITHDRAWN on 07.12.2026 by the coordinator, before any call to Qwen4.** The author agrees. The text below is draft 1
(vi-mcp-sr 772ffb5d, sha256 3d3934c3…) from "Question" on, unchanged. The scripts are kept.

**Why: the run could not have changed a decision.**
- Of its readings, only "shared" would hold up C11. "Shared" needs a wording that each of s44–s46 misreads at least half the time.
  Exactly nine qualify, all negative.
- "Shared" would send these wordings to a blind judge. That was done on 02.12.2026, before any answer (PREREG_kit41_c8_ITEMS): 115
  sentences, 0 differences. All nine wordings were in the sample, in 21 sentences (recounted by the author).
- So their gold facts are sound, and a large untrained model has already read them right. The author had recorded that check and
  overlooked it when proposing this run.

**Limits of that reason:** ten worlds; a Claude checker, from the same family as the sampler; and not the readers' exact prompt. But with
that prompt the readers get 96–98 % of all other sentences right, so the prompt is not what fails.

## Question

The trained 0.6B readers get 25–31 of 160 items right on C8's sets V and T. Before about 28 h of training (C11): **can the sentences be
read as they are written, or are the instruction, the wording or the gold facts at fault?**

**What this check cannot do.** If Qwen4 gets 136 or more, that does not raise C11's estimated 5 % chance of a usable reader. It shows that
a much larger model can read the sentences, not that ours can learn to.

## Arms (320 items each: V 160, T 160)

| Arm | Prompt | Role |
|---|---|---|
| **examples** | the item, after five solved training situations | **decides** |
| plain | the item exactly as the 0.6B readers get it | descriptive |

**The five examples** are chosen by code (seed 4114) from 203 eligible stage-B training rows.
- No example sentence has a wording that occurs in V, T or N, once names are masked. No example has the facts of one of their items.
- Together they show every kind of fact, and "unknown".
- Their answers stop after the fact list, as kit42's training targets do.

**A known weakness: the examples carry the cue.** All 6 negative evidence sentences in them contain "against", and none of the 20
positive ones does, as everywhere in the base kit. They could teach Qwen4 the shortcut that C10 found. So the scorer compares negative
sentences in both arms. If significantly fewer items have all of them right with examples, RESULTS adds: "the examples may have taught
the cue". This changes no reading.

## Run

- `run_qread.py` sends one request at a time: temperature 0, thinking off, **no token cap**. A request over 300 s is dropped and counted
  as unfinished.
- **No server setting is changed and nothing is restarted.** As last recorded in the VI on 07.12.2026, the server runs Qwen4-35B-A3B Q8_0
  on llama.cpp b12977 with 4 slots and draft length 2. The script stores the settings before and after. It stops before the first item
  if the model or build differs, and the run is void if they change on the way.
- Afterwards, 20 prompts are asked again to see whether the answers repeat.
- 660 calls, about 45 min (estimate). N is not asked.

## Scoring

**An item is right** if its facts are exactly the gold's, copies removed. Strict counts are reported beside it.

**Each sentence gets one class, by code:** right, copy, polarity flipped, wrong subject or target, wrong predicate, missing, invented,
other; and, kept apart from wrong facts, **format** (no valid fact: unknown predicate, wrong arguments, prose) and unfinished.

The classes are printed by kind of fact and by wording, for Qwen4 beside s44, s45 and s46. The same classes for the stored C8 answers,
3,166 sentences per reader:

| Reader | right | copy | polarity | subject/target | predicate | missing | invented | format |
|---|---|---|---|---|---|---|---|---|
| s44 | 2,495 | 17 | 336 | 24 | 14 | 278 | 0 | 2 |
| s45 | 2,419 | 37 | 465 | 33 | 1 | 197 | 6 | 8 |
| s46 | 2,475 | 15 | 261 | 46 | 1 | 365 | 0 | 3 |

Also printed: how often Qwen4 and the small readers misread the same sentence, and how often with the same wrong fact.

## Readings (examples arm; the first that applies)

| Reading | Rule | Consequence for C11 |
|---|---|---|
| no reading | more than 5 % of answers unfinished | the check is repeated once, another night |
| **readable** | at least 136 of 160 right on V **and** T | C11's question stands: can a 0.6B learn it? |
| **format** | half the items of a set or more have a format error; or, without those items, at least 85 % are right on both sets | says nothing about the sentences; C11 is decided without this check |
| **shared** | at least one wording (5 sentences or more) that Qwen4 and each of s44–s46 misread at least half the time | **C11 waits** until a blind judge has compared these wordings with their gold facts |
| **own errors** | otherwise | no sign that the sets are at fault; C11's question stands |

**"Shared" is a suspicion, not proof.** The wording may simply be hard, or both models may share a weakness of the Qwen family.

**Expectation (the author's estimate):** readable 65 %, format 10 %, shared 10 %, own errors 10 %, no reading 5 %.

## Checked so far, without Qwen4

- The prompts were built twice, byte-identical.
- `test_qread.py` ran twice, all checks OK: every sentence class, the runner against a mock server, and every reading on synthetic
  answers. It found two faults, both fixed: prose answers were read as "shared", and a refused start blocked a later run.
- The scorer reproduces s44's C8 result (26 and 31).

## Limits

- V and T are spent as test sets. That does not matter here: Qwen4 was not trained on them, and nothing is claimed about a trained reader.
- Other users may share the server. Speed is not measured.
- Qwen4 returned corrupted text on 04/05.12.2026. Such text would count as format or wrong facts; the 20 repeats are the only check.

## Files

In `research/philosophy/kit41/qread/`; the prompts and the test output are kept with the kit41 data.

| File | sha256 |
|---|---|
| prompts (640 rows) | 29a85ff8aa99e59c71d5b280cb16fdd122f2ee901ec1e25a519ceccf95e3f06c |
| `make_qread_prompts.py` | ba1bfdd7263040ed44840682dca02e350cc5857e5cb8b7b3e8fe014b72a802f5 |
| `run_qread.py` | 37de006d51e3f9eebb7929d71754e6cc92c13b4295d044782deb339fa996fc97 |
| `score_qread.py` | 3ff427a4d2da41d137c137734974e1c31dbe3846c4fcb089b00bd01400625760 |
| `test_qread.py` | 93c692a217c53f61a4c0b88af23e9d02530c3848cb78d60c9c2e269702b34066 |
