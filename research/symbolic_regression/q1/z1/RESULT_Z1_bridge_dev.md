# RESULT Z1: the identity check for the bridge person, counted by code on spent sets (10.12.2026)

Plan: PLAN_Z1_bridge_dev.md, frozen in 97883077 before the count. Code: qread_own.py. Inputs: the Qwen arm's recounted reads (gate.jsonl 5b0e50fa…, a/b/c.jsonl), nothing new read. CPU, 27 s per run, one process, OMP 4. **Development only:** all sets are spent, and control (a) motivated the rule.

## In short
- **The rule does what it is for.** With it, no control question keeps the old answer:
  - (a) 0 of 32, before 21;
  - (c) 0 of 46, before 22.
- **It costs 19 answers:** N 641 instead of 660 on the 1,000 spent chain questions. That is 2.2 % fewer than N without the rule, but still 70 above S1's 571.
- **By the drop rules fixed before counting it survives, by one answer:** the plan drops it below 640. So it goes into a draft prereg, which must test it on new material.

## 1. Numbers (official alias EM; z1_gate_own.json sha256 6e3a0b67…)
| line | N today (recounted) | N with OWN |
|---|---|---|
| right of 1,000 | 660 | **641** |
| without S1 | 631 | 594 |
| gained / lost against S1 | 140 / 51 | 118 / 48 |
| facts kept (of 1,990) | 1,947 | 1,839 |
| two facts kept | 948 | 869 |
| answer from S1 | 101 | 156 |
| control (a): old answer | 21 of 32 | **0 of 32** |
| control (b): right without paragraphs | 0 of 100 | 0 of 100 (unchanged: no paragraphs, so no filter) |
| control (c): old answer | 22 of 47 | **0 of 46** |

Against N: 22 questions lost, 3 gained.

## 2. Why the 22 are lost (post hoc, qread_own_why.py; the facts of the lost questions whose object stands in some gold paragraph)
| fact | kept | no title binds | two titles bind | object not in the own paragraph |
|---|---|---|---|---|
| fact 1 | 14 | 2 | 2 | 4 |
| fact 2 | 5 | **15** | 2 | 0 |

**Almost all losses are name forms, not wrong identities:**
- The model writes the short name, the title has the full one: "Charles Vane" against "Charles Vane, 3rd Marquess of Londonderry". The pipeline's rule `marks` refuses the match because only one side has an ordinal.
- Another name of the same person: "Prince Albert of Saxe-Coburg and Gotha" against the title "Albert, Prince Consort".
- Two titles bind: "Joe Jackson" binds to "Joe Jackson (musician)" and to the song "Stranger than Fiction (Joe Jackson song)". "King Qing of Zhou" binds to "King Ding of Zhou" as well, because `alias_match` accepts a string similarity of 0.9.
- The model shortens or re-spells the object, so it no longer stands letter for letter in its own paragraph (4 cases).

## 3. A second binding rule, post hoc: no gain
After reading §2, I tried a binding rule without string similarity (`--bind=names` in qread_own.py):
- exact title or main title first;
- else a name subset with compatible ordinals.

It gives **639** (controls 0, 0, 0). That is no better than OWN, and it was designed after seeing the losses. **OWN as frozen stays the candidate.** The remaining losses need real aliases ("Albert, Prince Consort"), which string rules cannot supply.

## 3b. How much real aliases could win back: an oracle bound (qread_own_alias.py; z1_gate_alias_oracle.json sha256 a772e2fc…)
This variant is OWN plus 2Wiki's Wikidata aliases of each gold paragraph's entity:
- **Binding:** the subject may also be an alias of the paragraph's entity.
- **Grounding:** fact 1's object may also stand in its paragraph under a name of at least two words.

The title-to-entity map comes from 2Wiki's `entity_ids`. That is answer-side metadata, so **no system may use it.** The number only bounds what a real alias table (Wikidata by title) could do.

| | N | OWN | OWN + oracle aliases |
|---|---|---|---|
| right of 1,000 | 660 | 641 | **653** |
| without S1 | 631 | 594 | 608 |
| lost / gained against N | – | 22 / 3 | **10 / 3** |
| control (a): old answer | 21 of 32 | 0 of 32 | 0 of 32 |
| control (c): old answer | 22 of 47 | 0 of 46 | 0 of 46 |

**Aliases win back 12 of OWN's 19 lost answers, and the controls stay at 0.** The remaining 7 are forms that no alias table holds, for example a shortened object.

## 4. What this means for Z1
- On the 2,000 spent questions with the comparison types at 953:

  | line | right | share |
  |---|---|---|
  | today (N) | 660 | 80.65 % |
  | with OWN | 641 | **79.7 %** |
  | with OWN and oracle aliases | 653 | 80.3 % |
  | S1 | 571 | 76.2 % |

  This is development on spent sets and says nothing yet about a fresh set.
- What the rule buys: the reader's answers now depend on the text connecting. In the control a broken link gives no answer instead of the old answer. That is what "reading shown" needed.
- What it costs: about 2 points of chain answers, mainly names written in another form.

## 5. Limits
- Spent sets only. The rule was designed after reading control (a) failures, so (a) and (c) here cannot confirm it.
- Only gold paragraphs. With all ten paragraphs, or retrieved ones (Z8), a same-surname distractor can bind as well. That is not counted here.
- One reader (the Qwen arm's reads). The span arm writes no facts, so the rule does not apply to it.
