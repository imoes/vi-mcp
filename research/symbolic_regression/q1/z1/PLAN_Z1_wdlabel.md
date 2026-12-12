# PLAN Z1 lever A, stage 0: answer as the English Wikidata label (10.12.2026, CPU, spent gate, selection only)

**Status: frozen** by its own commit and PLAN_Z1_wdlabel.sha256 / DATA_Z1_wdlabel.sha256, before any Wikidata request for a gate answer. Written 16:42 UTC (date -u).
- **Asked for by the coordinator** after RESULT_Z1_miss_gate.md (db167fc2): "Yes, write the stage-0 prereg for A".
- **Covered by the framework release** (VI insight:60bb7b4a8d831f6c0a6b04f1): CPU, spent data, a public service read-only. fresh8 stays unread.
- **This stage only selects.** The spent gate has now served several levers: the bridge check, the distractor training and the miss classification. Whatever this stage shows, a claim needs fresh data, and a fresh test stays with the user.

## 1. Question and mechanism (hypothesis)
RESULT_Z1_miss_gate.md §6, post hoc: 132 of the system's 145 "gold" misses are answer form only. The judge calls 97 of them the same thing written differently, mostly titles and name scope ("Sofía of Spain" for gold "Queen Sofía of Spain").
- The official script accepts only the gold string plus the aliases and demonyms of answer_id (2wikimultihop_evaluate_v1.1.py, read in the source).
- Ho et al. 2020 built the data from the Wikidata dump of 31.12.2019 (Appendix A.1).
- **Hypothesis:** the gold answer string is the entity's English Wikidata label. If so, replacing the system's answer by the label of the entity it names wins those questions. This is an inference from §3.2 of the paper, not stated there.
- **Difference to RESULT_Z1_form.md** (a form rule gained 1 of 1,600): that rule chose among the forms in the paragraph. This one takes the form from the source the data was built from.

## 2. The system and the change
- **System:** A1 + OWN+A, with S1 where N gives no answer: 658 of 1,000. The scripts stop otherwise.
- **The change:** every final answer goes through wd_resolve.py, which knows no gold. Its search contract is frozen in its docstring:
  1. **Skip** empty answers, date answers and date questions.
  2. **Search:** wbsearchentities with search = the answer, language en, uselang en, type item, limit 7, strictlanguage 1.
  3. **Candidates:** hits whose matched label or alias equals the answer after the official normalisation.
  4. **Entities:** wbgetentities for them, giving the English label and the P31 values.
  5. **Type constraint** from the question's words, by a frozen table (first match wins):
     - DATE: when, the date, date of, which/what year, how old. These are skipped.
     - HUMAN: the question starts with who, whom or whose. P31 must contain Q5.
     - NONHUMAN: every other question. P31 must not contain Q5.
     - A candidate is also dropped if it is a disambiguation page or has no English label.
  6. **Decision:**
     - if the answer already is the label of a passing candidate: keep it ("same label");
     - else, if the passing candidates have exactly one distinct label: replace the answer by it ("replaced");
     - if none pass ("no candidate") or they have several labels ("tie"): keep the answer.
- **No gold anywhere in the resolution path.** wd_stage0.py answers writes only {id: {question, answer}}. wd_resolve.py imports only the standard library and names no gold, alias, id or dev file. test_wd_resolve.py checks its source and imports. answer_id is not used at all in this stage.

## 3. Access to Wikidata
- Read-only, through the public API.
- Generic User-Agent "research-label-lookup/0.1 (batch, read-only)", with no person, company or address.
- One request in flight, at least 1 s between requests. Backoff on 429, 503 and maxlag; any other API error stops the run. *(Amended by §9: at least 2 s; backoff also on cirrussearch-too-busy-error, at most 6 retries.)*
- Every request is logged with its UTC time (LOG.txt), and every response is cached (CACHE.jsonl). A rerun asks nothing again.
- Both files are pinned by sha256 after the run.
- Expected: about 950 searches plus a few hundred entity batches, about 30 min (estimate). *(Wrong, see §9: the first run did 58 requests in about 5 min, so the full run takes a few hours.)*
- **Pre-freeze smoke** (16:41Z): four requests for three made-up strings, none from the gate. It found the tie problem of common names: "Douglas Adams" matched aliases of several people. Rule 6's "same label" first was added before the freeze. The smoke cache is in the scratchpad and is not reused.

## 4. Bars (on the 1,000; base 658)
- gains = right after and not before; losses = right before and not after.

| outcome | rule |
|---|---|
| **PASS** | net ≥ +20 **and** losses ≤ 6 (1 per 100 of the 658) |
| **FALSIFIED** | net ≤ +5 |
| INCONCLUSIVE | otherwise |

- **Mechanism check, which decides the claim and not the outcome:**
  - Base: the questions the miss classification's judge called "same" (form only) for A1, where the resolver replaced the answer.
  - With ≥ 10 such questions, fewer than half right after the replacement means "gold forms follow today's English Wikidata labels" is **not supported**, even if the net passes.
  - With fewer than 10 it is undetermined.
- **Diagnosis after the count**, deciding nothing:
  - a seeded sample of up to 20 losses (seed z1-wdlabel-2026-12-10), read by hand and classified as wrong namesake, label drift since 2019, or other;
  - reasons per answer; gains by type.

## 5. Prediction (estimate)
- About 100 of the roughly 940 non-empty, non-date answers get "replaced". The rest are "same label", "no candidate" or "tie".
- Gains about 30, losses about 8, so net about +22. PASS about 1 in 3, INCONCLUSIVE about 1 in 2.
- Mechanism: about 40 % of the replaced "same" questions right, so not supported. Many gold forms will differ from today's label (drift since 2019, or from the label altogether).

## 6. Order of the count
1. `wd_stage0.py answers` (must give 658) → ANSWERS.json.
2. `wd_resolve.py` → RESOLVED.json, CACHE.jsonl and LOG.txt, all pinned.
3. RESOLVED.json goes unread to the coordinator with sha256. The coordinator runs `wd_stage0.py score` first; I recount, and the hashes are compared (canonical hash if needed).
4. Then I read the result and the loss sample.

## 7. Limits
- One system and spent questions, used before.
- Today's Wikidata, not that of 2019.
- The type table is coarse: a place question accepts any non-human entity.
- The tie rule keeps many common names unchanged, which limits gains and losses alike.
- The "same" base of the mechanism check comes from one judge pass.

## 8. Files
| file | role |
|---|---|
| wd_resolve.py | the gold-free resolver and the client |
| wd_stage0.py | answers, score, bars, mechanism check |
| test_wd_resolve.py | gold-free check of the source, rules, client cache, pause and log, retry codes and cap, no cached error (§9), bars (passes) |
| miss_gate.py | used for final_answer and labels_for, unchanged since d717d46f |

## 9. Amendment 1 (2026-12-10, after a stop of the resolver; approved by the coordinator before any output was read)
- **The stop.**
  - §6 step 1 ran as frozen at 16:44Z: 658 asserted, answers.json sha256 06fbda91f500ae4c0b19dcdfd674d985e2c85302ad0e453b411904d680c7913b.
  - Step 2 (wd_resolve.py, frozen in 98cd6d54) stopped at **16:49:02Z** on the API error code `cirrussearch-too-busy-error`. That code was not among the frozen backoff codes, so the stop followed the frozen rule. Exit 1 at wd_resolve.py:128; no RESOLVED.json was written.
- **What the code means.** One read-only request at **16:49:24Z** asked the API for the code's message text:
  `api.php?action=query&meta=allmessages&ammessages=cirrussearch-too-busy-error&amlang=en`
  It returned "Search is currently too busy. Please try again later.", a transient overload of the search backend.
- **No output read.**
  - Of the stopped run I saw only the traceback, plus line counts and error-marker counts.
  - I did not read the log or the cache.
  - Partial state: cache.jsonl, 52 responses, sha256 b20c3b99200e12efa8484480bf6d8d29b59b0bfe5c6a5d7d1781e6408c2a1ee5. log.txt, 58 lines, sha256 f66fc3104e2579ea7cf3c2fbbf886eb9e0536b8db331eea67c5edfa029d850b5.
- **The change (client only, wd_resolve.py):**
  1. `RETRY_CODES = {"maxlag", "cirrussearch-too-busy-error"}`; HTTP 429 and 503 as before.
  2. The backoff cap is explicit: `BACKOFF * 2**k` with BACKOFF 30 s. At most `RETRIES = 6` retries per request, waiting 30, 60, 120, 240, 480 and 960 s. After that the request fails and the run stops as frozen, so a lasting overload ends the run instead of hammering the API. Any other error code still stops at once.
  3. `PAUSE` changes from 1.0 to **2.0 s** between requests, to be kinder to a busy backend.
  4. An error response is never written to CACHE.jsonl. This was already so in 98cd6d54, because the write comes after the error check. test_wd_resolve.py §7b now checks it, along with the retry sequence, the cap and the immediate stop on other codes. Without this guarantee, a replay would turn a transient error into a cached "no candidate".
- **Resume.** The run continues from the same cache and log, appending. The cache key is the request's parameters, so a cached response is replayed as is. Result: RESOLVED.json equals what one uninterrupted run would give, for the same Wikidata responses.
- **Unchanged:** the search contract (§2 and the docstring of wd_resolve.py), the type table, the decision rule, the bars (§4), the mechanism check, the loss sample, wd_stage0.py, the answers and the data pins.
- **Duration (correction of §3).**
  - The 30 min estimate was wrong. The stopped run made 58 requests in about 5 min (16:44:09Z to 16:49:02Z), about 5 s per request; the entity responses are large.
  - Estimate: with 2 s spacing, a few hours.
