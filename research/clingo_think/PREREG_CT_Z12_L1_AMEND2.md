# PREREG_CT_Z12_L1 — Amendment 2: an eval-only check with independently written held-out wordings

**Status:** frozen before any new wording exists, before any new wording is scored, and before any full-run result is read.
- Base: PREREG_CT_Z12_L1.md (frozen 221fcf40) and Amendment 1 (dab40af5). Both stay unchanged.
- Approved by the coordinator on 04.12.2026 (message checked 18:49:46Z) as an eval-only amendment with the conditions below.
- **This amendment trains nothing and changes nothing frozen.** The Z12 criterion (§7 of the prereg), the gate and the full run stay as
  they are. The result is reported beside C1, not instead of it.

## 1. Why

- In lever 1, "unseen wordings" rests on 2 held-out families (3 and 4), each with **one sentence per slot**. The gate's 201/207
  inverse clauses (RESULT_Z12_L1_GATE.md) are 207 uses of one sentence. McNemar over items does not see that the effective n over
  wordings is 2 per slot (DIARY 18:49Z, risk R-L1-wording).
- Splits by template show much lower accuracy than splits by question. Finegan-Dollak et al. 2018, arXiv 1806.09029, §5 and Table 3
  (seq2seq + attention, question split → query split): ATIS 46 → 18, GeoQuery 63 → 21.
- Paraphrases inherit the style of their seed: "While the paraphrases are correct, they are biased towards the language style in cc"
  (Herzig & Berant 2019, arXiv 1908.09940, §3.2).
- Until this check has run, the Z12 claim is phrased "two held-out wording families" (coordinator, 04.12.2026).

## 2. Slots, sizes, seeds

- **Slots:** the 8 of z12_pool.SLOTS: plain, join, filter, inv, union, neg, target, question.
- **Sizes:** the author writes N_ASK = 20 sentences per slot. K = 10 are kept per slot.
- **Seeds:**
  - verifier order: "ct-z12-l1:a2:verify-order";
  - wording draw per item: "ct-z12-l1:a2:wording:<item id>".

## 3. Author

- **Who:** a fresh subagent of this session (Agent tool, general-purpose, the session's model). It is shown only the prompt below:
  the reading line that opens every test item, the 8 slot meanings as clingo rules, and the rules of the check. It sees no phrasing
  family, no pool sentence and no test item.
  - Test test_author_prompt_shows_no_family_or_pool_sentence checks that the prompt contains no family 0–4 sentence and no pool
    sentence. Apart from the reading line, it also contains no content bigram of families 3 and 4.
- **No tools:** the prompt forbids tools. The Agent result reports a tool_uses count. If it is above 0, the output is discarded and
  a new fresh author runs once; this is recorded.
- **Second author:** if fewer than K wordings of a slot survive filters and verification, one more fresh author runs with the same
  prompt. Its output is appended after the first author's, and filters and verification run again on everything. If a slot is still
  short, it goes to the coordinator before any build; nothing is scored.
- **Limit, named:** the author is of the same model family as the authors of families 0–4. Herzig & Berant's style-bias point applies
  only partly.
  - An author outside the Claude family is proposed in §9. It is not used without the coordinator's approval and its own amendment.
- **Author prompt (verbatim; sha256 0c4f2485b1d4dc60d6fb00d613404e2ee847c043c1cfce701a415d463323ed14 = z12_l1_a2.AUTHOR_PROMPT):**

```
You are writing English test sentences for a study of how a small language model reads rules. Do not use any tools: do not read, search or list any files and do not search the web. Write from scratch.

Every test item starts with this reading line, which you may rely on:
Reading: a fact R(a,b) is an R link (also: step, arrow) from a to b; a is its start and b its end; a is R-linked to b; R connects a to b and leads from a to b; the arrow points at b. A fact q(a) means a is q.

For each of the 8 rule types below, write 20 different English sentences, each stating exactly the given clingo rule (X, Y, Z are variables; 'not' means the fact is absent). Requirements:
- Keep the placeholders exactly as written ({A}, {B}, {C}, {R}, {T}, {L1}, {L2}); every placeholder of the rule appears at least once. They are replaced later by names such as p1 or s50. No other names, no variables such as X or Y, no brackets, no clingo syntax.
- Plain English using ASCII characters only. One sentence; the target type may use two short sentences.
- Each sentence must mean exactly the rule, no more and no less.
- Make the 20 sentences of a type as different from each other as you can, in words and in structure. A sentence is discarded if it shares two consecutive content words with sentences used in training, which you will not see, so avoid stock phrasings.
- Type 8 (question) must start with "Question:" and end with "?". In type 8, {A} names one thing, while {T} and {C} are relations.

Rule types:
1. plain: {R}(X,Y) :- {A}(X,Y).
2. join: {R}(X,Y) :- {A}(X,Z), {B}(Z,Y).
3. filter: {R}(X,Y) :- {A}(X,Y), {C}(Y).
4. inv: {R}(X,Y) :- {A}(Y,X).
5. union: {R}(X,Y) :- {A}(X,Y).   {R}(X,Y) :- {B}(X,Y).
6. neg: {R}(X,Y) :- {A}(X,Y), not {C}(Y).
7. target: {T}(X,Y) :- {L1}(X,Y).   {T}(X,Y) :- {T}(X,Z), {L2}(Z,Y).
8. question: answer(Y) :- {T}({A},Y), {C}(Y).

Reply with one JSON object only, no other text: {"plain": [...], "join": [...], "filter": [...], "inv": [...], "union": [...], "neg": [...], "target": [...], "question": [...]}.
```

## 4. Filters (z12_l1_a2.filter_slot, in this order; each drop is recorded with its reason)

1. **Script:** z12_pool_a1.script_ok, as in Amendment 1. Only ASCII plus U+2000–U+206F is allowed.
2. **Placeholders and syntax:** z12_pool.placeholders_ok, frozen. A question must start with "Question:" and end with "?".
3. **Duplicates:** after normalising case and whitespace, the sentence repeats an earlier sentence of the slot, a training wording of
   the slot (families 0–2 plus the kept pool sentences of pool.json, sha 33cdd2f8…), or the slot's family-3 or family-4 sentence.
4. **Training bigram:** the sentence shares a content-word bigram (z12_pool.bigrams, frozen) with a training wording **of the same
   slot**.
   - The check is per slot because "link" occurs in 206 of the 835 training bigrams (counted 04.12.2026). A check across all
     slots would mostly drop generic phrases such as a link "going" somewhere, not near-copies of a training wording.
5. **Held-out-family bigram:** the sentence shares a content-word bigram with any family-3 or family-4 sentence, as in the pool
   filter (z12_pool.lexicon()[1]). This keeps the new wordings apart from the two existing held-out families.

The frozen z12_pool.content lower-cases before it removes placeholders, so "{C}" counts as the word "c". This affects every
filter the same way and is kept unchanged.

## 5. Verification (clingo-checked gold per wording)

- **Who:** a second fresh subagent, not the author. It sees the reading line and the sentences filled with fixed names
  (z12_pool.INST and INST_Q). Every sentence that passed the filters is listed, in an order shuffled across slots with the seed
  above, so the verifier sees neither the slots nor the gold.
  - Its prompt head is z12_l1_a2.VERIFIER_PROMPT_HEAD, sha256 c3cfa76c2e4c37bbf1b0dc73e8e612dab91d972dd9051377e3a163e993e4ac62. It
    is followed by the numbered filled sentences (written to verifier_prompt.txt).
  - The same rule on tools as in §3 applies.
- **Check:** z12_pool.equivalent, frozen: the returned rules must give the same extension of the head as the slot's gold clauses on
  20 random fact sets. Given relations must not be redefined. A clingo error or an empty reply rejects the sentence.
- **Stricter for target (a deviation from the pool rule, with reason):** the program must also be recursive, meaning s60 occurs in
  a rule body.
  - Reason: in the pool, 14 of the 21 kept target sentences passed with an unrolled, bounded program. Such a program matches only on
    fact sets without longer chains (DIARY 15:16Z).
- **Kept:** per slot, the first K sentences in the author's order that passed filters and verification. The gold program of a test
  item stays its own gold G. A kept wording states its slot's clause, and that clause is what G contains.

## 6. Test file

- `z12_l1_a2.py build W data dataW` takes the 600 items of data/testD7F4.jsonl (sha 045b8cb9…, DATA_Z12_L1.sha256). In each item,
  every rule, target and question sentence is drawn again from its slot's K kept wordings. The draw uses
  z12_l1_data.reword (frozen) and random.Random("ct-z12-l1:a2:wording:<id>").
  - A recorder logs which wording each sentence got (item field a2_wordings), with the same draw as random.Random.choice. The test
    test_recorder_draws_like_random_choice checks this.
- Facts, gold program, answer, rules and id are unchanged; the tests check this.
- **Output:** dataW/testD7F4W.jsonl, plus a copy of data/audit.json so the arm budgets are S2's. The hashes go in
  dataW/DATA_Z12_L1_A2.sha256, sent to the coordinator before scoring.
- **dataW is not data:** the frozen `s2.py eval` scores every test*.jsonl in its data directory (s2.py:234). A new file in data/
  would enter the full run.

## 7. Scoring

- **Adapters:** the existing ones, GR-P seeds 0–2 and D-P seeds 0–2, after the full run. Runner: run_z12_l1_a2_3070.sh. It runs
  `s2.py eval --arm <arm> --adapter runs/<arm>P_s<S>/adapter --data dataW --files testD7F4W`, with the frozen eval and the arm's
  budget.
  - Outputs go to runs_a2/; the log is runs_a2/queue.log.
  - The vision server is handled as in the main runner. Same 3070 day window rules (06:00–21:30Z); the window is agreed with the
    coordinator.
- **Order:** the outputs go to the coordinator unread for a recount. Only then does `z12_l1_a2.py analyze` run.
- **Metric:** GR-P C1 = "info" (first try plus up to 2 repairs with the item's own report), as in the gate. D-P = trace-valid, as
  in §7 of the prereg.

## 8. Report (descriptive; it tests nothing and changes no frozen criterion)

Per adapter:
- the overall C1 (GR-P) or trace-valid share (D-P) on testD7F4W, next to the same adapter on testD7F4. The fact sets are the same,
  so the comparison is paired by item, with the discordant counts and an exact McNemar p (descriptive);
- per slot and wording: C1 among the items that use the wording;
- per slot: the number of the K wordings at ≥ 0.70;
- per inverse wording: inverse clauses written correctly at the first try, by the gate's rule (z12_l1_gate.py), for the L1/L2
  inverse rules.

**How the claim is worded (fixed now; it is not a Z12 criterion):**
- **"generalises to independently written wordings" (GR-P seed 0, with seeds 1 and 2 the same way)** requires all of:
  - C1 on testD7F4W ≥ 0.70;
  - C1 on testD7F4W at most 0.10 below testD7F4;
  - in every slot, at least 8 of the K wordings at ≥ 0.70.
- **Otherwise:** the claim stays "two held-out wording families", and the weakest slots and wordings are named.

## 9. Proposal, not part of this freeze: an author outside the Claude family

- Candidate: a GPT model through the ChatGPT Codex endpoint (the local skill chatgpt-codex-api, OAuth, no API key). The prompt
  carries only §3's text, which holds no internal data. It is still an external service, so it needs the coordinator's and, through
  them, the user's approval.
- The Qwen4 teacher is not a candidate: the pool is its style.
- If approved, it gets its own amendment (2b) before its wordings are scored. Its set is reported separately, with the same filters
  and verification.

## 10. Limits

- The per-wording C1 is a marginal. An item contains several new wordings, so the wordings confound each other. The inverse clause
  count per wording is the cleaner number.
- Author and verifier are of one model family. A wording the verifier misreads is dropped even when it is right.
- K = 10 per slot is still a small sample of wordings. It is larger than 2, and it is reported per wording.
- The bigram check is per slot (§4). A wording can share a generic phrase with another slot's training wording.

## 11. Compute (Schätzung)

- Authoring and verification run as two subagent calls. There are no GPU or teacher-endpoint calls.
- Eval: one 600-item file per adapter. The gate job's eval took 7,024 s for 7 files, so about 1,000 s per file for GR-P. D-P is
  probably longer: its budget is 926 tokens against 384.
- In total about 2 h on the 3070 for the 6 adapters.

## 12. Code (sha256 in CODE_Z12_L1_A2.sha256)

- z12_l1_a2.py: prompts, filters, verification check, build, analysis.
- test_z12_l1_a2.py: CPU tests, 8 of them. Together with test_z12_pool_a1.py and test_z12_pool.py: 31/31 passed on 04.12.2026.
- run_z12_l1_a2_3070.sh: the eval-only runner, derived from run_z12_l1_3070.sh.
- Unchanged and used: z12_pool.py, z12_pool_a1.py, z12_l1_data.py, z12_l1_gate.py, s2.py.
