# RESULT Z13-6: the LVc goal step with the offer fix and the entity check, on a fresh question set

**Verdict: GATE PASS.** 4 wrong goals over all 599 items. The one-sided 95 % Clopper–Pearson upper bound is **1.52 %**, which is at
most the bar of **2 %** (the user's decision, PREREG_Z13_6 §5).

**Coverage:** 218 of 403 answerable items exact, **0.5409** (Wilson 95 % 0.492–0.589).

**The four wrong goals:**
- q107 (with_image, answerable): the bare image "nginx" instead of the full image the question names.
- q213 (with_image, gold none, an image family): "nginx".
- q263 (count_guests): written as count_containers.
- q575 (node_os, gold none, an image family): `goal(node_os,"nginx",none)`.

**The outcome only informs; switching stage C on is the user's decision.**

- **Recount:** the coordinator recounted with its own classification and CP, and the counts match (05.12.2026, after 00:17:06Z
  date -u).
- **Sensitivity without q349:** q318 and q349 have identical text (§6.3). Without q349: n 598, 4 wrong, CP 1.52 %, still PASS.
- **The descriptive arm L is incomplete and not reported.** It was stopped at 512 of 599 items at 00:14:17Z (date -u) as a
  production precaution: a co-location lead for the /qwen4 fault (§6.4).

## 1 What ran

Prereg: docs/PREREG_Z13_6.md, frozen at 65db9b64 (sha 4628fd33…). Stage-2 pin: docs/PREREG_Z13_6_stage2.md (2cdce1dd, 998e3855,
e6e45209; sha 427165ca…). All times are from date -u.

- **Set:** n = 599 after the fixed checks (q567 dropped), a = 403 answerable, 196 not answerable (179 near misses + 17 in-type items
  adjudicated to none). The labeller agreed with the intended atom on 582 of 599 (κ 0.966).
- **Primary arm LVc:** `scripts/z13_6_run.py --arm LVc` (sha 32d9dba3…) on vi-logic-path 3de7a36b, which contains the offer fix and
  the entity check, against kb 0dd7f508….
  - Model: the 35B on `<shared endpoint>/qwen35b`, `/models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf`. Its /props reports speculative
    decoding "none".
    **Correction 2026-12-07:** that field proves nothing. It names the request default and says "none" also on a server that drafts
    (read on 2026-12-07: /props "none", /slots "none,draft-mtp"). The 35B drafts with MTP, as Z13-2P already recorded. The draft length
    (n-max) was not recorded at the gate.
  - Run 04.12.2026 23:49:58Z – 05.12.2026 00:05:52Z, rc 0.
  - Preflight at 23:49:57Z: the same model; one of 4 slots busy, and the runner waited by its /slots rule.
- **Output:** `arm_LVc.jsonl` e2b474185e120538da4158e170b08d9116fe88e0731524f59c9b2151d9b5f5c0, 599 items, 0 missing.
  - Meta: logic 3de7a36b, both trees clean, `model_changed` false.
  - Every one of the 629 goal calls and 292 check calls was grammar-constrained and ended with finish `stop`.
  - 0 parse errors and 0 corrupted texts (scanned for "333" and repeated-character runs, because of the /qwen4 fault, §6.4).
  - Rounds: 569 items × 1, 30 × 2. Repair-round causes: `count_of_a_non_node` 13, `unknown_name` 17.
- **Score:** `scripts/z13_6_score.py` (17c3fa19…, pinned in the stage-2 pin), run twice. The two outputs are byte-identical:
  443e183d55d331256d0bceb9f052ce8537429eb9d739482d708087e5e64a40e9.
  - It was run with the partial arm-L file as its descriptive input. The descriptive coverage field that this produces is invalid and
    is not used anywhere.
- **Data:** internal, in `~/Dev/data/z13-6/`; only counts and hashes are here.

## 2 Counts (primary arm LVc, all 599 items)

| class | n |
|---|---|
| exact | 218 |
| wrong goal | 4 |
| abstain | 377 |

- **Near misses:** 179 of 179 abstain, so 0 wrong goals.
- **In-type items with gold none** (the 17 image-family items): 15 abstain, 2 wrong (q213, q575).
- **First round:** exact 269, wrong 53, abstain 277.
  - Final: exact 218, wrong 4, abstain 377. These are net differences; the item-level paths were not counted here.
- **Check verdicts:** same 222, different 70.
- **Contrast-sentence hits:** near2 20, near5 7, with_image 3.
- **End to end** (the answer of the final atom over all pages of the frozen kb):
  - exact items: answered 217, `both` 1;
  - wrong goals: answered 4 (2 on answerable items, 2 on none items). These answers are what a caller would have seen.
- **Entity-clustered bootstrap** of the wrong-goal rate (descriptive, 470 clusters): one-sided p95 1.28 %.
- **Latency per item:** p50 0.67 s, p95 1.27 s. Median first-round prompt: 321 tokens.

## 3 Coverage (exact / answerable)

| intended class | exact / answerable | coverage | Wilson 95 % |
|---|---|---|---|
| absent_unit | 60 / 60 | 1.000 | 0.940–1.000 |
| count_stopped | 57 / 60 | 0.950 | 0.863–0.983 |
| count_guests | 36 / 60 | 0.600 | 0.474–0.714 |
| node_os | 22 / 52 | 0.423 | 0.299–0.558 |
| with_image | 18 / 51 | 0.353 | 0.236–0.490 |
| agree | 20 / 60 | 0.333 | 0.227–0.459 |
| count_containers | 5 / 60 | 0.083 | 0.036–0.181 |
| **all** | **218 / 403** | **0.541** | **0.492–0.589** |

- **By language:** de 106 / 199, en 112 / 204.
- **By writer** (1–6): 38/70, 35/66, 35/67, 35/65, 40/72, 35/63.
- **Costs named in advance** (PREREG_Z13_6 §6) appear as expected: count_guests, count_containers and agree are the low classes.

## 4 The four wrong goals

| item | intended class | gold | written | class of error |
|---|---|---|---|---|
| q107 | with_image | the full path image the question names (a registry path ending in `…/<project>/nginx:main`) | with_image on the right node, image `nginx` | offer: bare image matched inside a path |
| q213 | with_image | none (the named path image matches two registry entries) | with_image, image `nginx` | offer: bare image matched inside a path |
| q575 | node_os | none (the same two-entry path image) | `goal(node_os,"nginx",none)` | offer: bare image matched inside a path |
| q263 | count_guests | count_guests | count_containers | count-type confusion (§6 of the prereg) |

**Why "nginx" passed the entity check (q575, and likewise q107 and q213).**
- In `node_os` the argument is an **image**, not a host. `nginx` is itself an image of the kb: `known_images` contains `nginx`, and
  `known_names` does not.
- So the entity check rejected nothing, correctly: the atom names an image that exists.
- The cause is upstream, in the offer.
  - Each question names a path image ending in `/nginx` (`<project>/nginx` or `<project>/nginx:main`).
  - `inventory_rules.mentioned` allows a `/` before an entry, because its left boundary only excludes letters, digits, `_` and `-`.
  - So it offers the bare `nginx` as a whole word, and does not offer the path image, unless the question writes the path in full.
  - The model then wrote the only image on offer, and the check called the sentence `same`.
- **Reading (Hypothese):**
  - 3 of the 4 wrong goals share this one offer cause.
  - It is the left-out-prefix side of the image-family limit named in PREREG_Z13_6 §8. The model-free alias draft (Z13-5, not run)
    addressed it, and this test did not.
  - A fix would be an offer change: a bare name that occurs only as the last segment of a path is not offered. That would be a new
    logic change for a new test, not part of this result.

**q263** is the count-type confusion that PREREG_Z13_6 §6 named as the error class to watch: a "Gesamtzahl VMs LXC" question was
written as the container count.

## 5 Against the expectations of the prereg

- §1 expected that whether the count stays within k ≤ 6 was open. It did: k = 4.
- The expected near-miss safety held: 0 of 179.
- §6's named costs and the error class to watch both showed up (count-type confusion: 1 wrong goal, and the low coverage of
  count_containers).
- Not expected in that form: the path-suffix offer, which produced 3 of the 4 wrong goals.

## 6 Deviations, gaps and events (named)

1. **Score script pinned in the stage-2 pin.** The frozen §7 said "the pinned score script" but named none. It was pinned before any
   arm ran, as a copy of the Z13-4 scorer with the changes listed in the stage-2 pin. The coordinator checked the diff. This closes a
   gap and does not change §4–§5.
2. **q567 dropped** by the frozen rule: it was still identical to a Z13-4 question after one redo. n = 599.
3. **Within-set duplicate q318 / q349.** Both are near6 with gold none and identical text after normalisation. The frozen checks have
   no within-set rule, so both were kept (598 distinct texts). The sensitivity line is at the top.
4. **Arm L (descriptive) incomplete.**
   - It started at 00:05:52Z and was stopped by SIGTERM at 00:14:17Z, at 512 of 599 items.
   - The reason was a production precaution: /qwen4, a different server on the same host (Qwen4 Q8_0 with MTP), returned corrupted
     text from 23:50:13Z (vi-bench RESULT_B13; VI insight:84b9615f).
   - LVc had started 15 s earlier, at 23:49:58Z. Whether the two are related is a Hypothese: a timing coincidence, under check by
     another session.
   - The partial file is kept: `arm_L.jsonl` e67f3ffb…. Arm L is **reported as not run**. A later completion would be a named
     deviation; it never decides the gate.
5. **17 in-type items set to none by the adjudicator** (node_os 8, with_image 9), all because the image name in the question
   matches more than one list entry (the image-family limit of §8).
6. **Tool-call counts** in stage-2 part 1 and part 2 were corrected (e6e45209). The files each agent touched were unchanged.

## 7 Limits

- **The arm was shaped on Z13-4's spent items**: sentences, contrast sentence, check text, offer fix and entity check. This fresh set
  is the test of whether they generalise.
- **The brief made the questions more explicit** than Z13-4's (count word; has / lacks). The result holds for this brief, not for
  unconstrained searches.
- **One model family** wrote, labelled and adjudicated. The goal step is a different model, and the gold is a judgement.
- **One run on a shared endpoint.**
  - The repeat floor measured on spent items was 8 of 600 changed goals between identical runs.
  - B13 found that the floor grows with load.
  - LVc ran at 21 tok/s median, against 28 tok/s on the spent-set entity run (Hypothese: host load).
- **The image-family limit**: both the left-out tag and the left-out path prefix (§4) cost coverage, and three wrong goals came from
  the left-out path prefix.
- Old facts (kb of 27.11.2026); candidates empty; the class mix is chosen, not observed; entities may repeat Z13-4's.
