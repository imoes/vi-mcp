> Nutzer-Überblick mit Erklärungen (Deutsch): [UEBERBLICK.de.md](UEBERBLICK.de.md)

# Goal catalogue (adopted by the user 22.11.2026 ~10:33 UTC — VI insight:2848f6aa, key goals:catalogue)

Leading goal (restated by the user 2026-12-06): a small, efficient AI (Qwen3-0.6B, with 1.7B admitted as a comparison) that thinks in
clingo objects. It reads text as facts (Z1, Z13), writes and checks clingo programs (Z3, Z12), finds rules by symbolic search (Z2),
picks the useful context for each action with a small router trained on symbols (Z7), judges by stated philosophical principles
(Z4), and states its conclusions in grammatical German and English generated from logic (Z17). Every statement can be checked by
clingo. Training follows the small-model route of Qwen3: solver-checked cold-start traces, then logit distillation from a teacher
(night distillation). The RL pilot with clingo as the verifier was dropped by the user on 2026-12-07. The router also learns from feedback used as
DISTILLATION (a soft usefulness distribution, missing context, symbolic reasons), not only as reward.
Outcome: (a) a better VI, (b) a BabyLM paper. Every experiment serves one goal below; otherwise it is not started.
Previous wording (22.11.): "a small model plus symbolics that answers reliably — the model translates, clingo derives, rules come
from symbolic search."

| # | goal | measure | baseline (source) | target | test set | owner |
|---|---|---|---|---|---|---|
| Z1 | reading: text → clingo facts | official alias EM, 2Wiki Q1 | primary-first merge 75.5 % on fresh4 (PREREG_R3m, 47a6c14, 22.11) | ≥ 80 % (gold-fact ceiling 94 %) | a new unseen set each time | session-60 (corrected 01.12.2026: parked 25.11 until S1, insight:8eb2332a; S1 failed 26.11; resumed by the user 01.12, step-1 plan frozen 605d9940). **06.12:** step 1 NO-GO 02.12 (d7f660cd, best estimated EM 79.28 %); nothing run since; four offline conversion levers wait for the user (insight:8eb2332a) **07.12:** resumed by the user (all four levers). Development on the spent fresh5: levered 8-P0 T-FIRST 79.28 → 81.28 % est. (+8/−0); prereg frozen b1ffcf8d (gate: official alias EM ≥ 80.0 % on fresh6 and harm ≤ 3 per 100). **FAIL: 290 of 400 = 72.5 %** (harm 1.40; RESULT_Z1_levers, z1-levers 50d6dbcd; rerun by the coordinator). Post hoc: the teacher gains 29 and loses 28; a perfect choice between both readers reaches 79.5 %. After step 1 this is the teacher route's second miss. **08.12: the user ends the teacher route; the code levers stay for the 0.6B reader** (z1-levers 4149bce0; 289 of 400 on fresh6). **Z1 stays active (user, 08.12):** a second small model, deberta-v3-base-squad2 trained on the task, answers only where the program is stuck (S1). Development on 1,200 spent questions: 920 right against today's 889 (+31/−0). Test frozen 1b2f33a8, 800 new questions: **better than today's reader, goal missed: 604 of 800 = 75.5 %** (needed 640; L 589, +15/−0, p 3.1e-05; score7.json 40698bb5, recounted). The 196 misses by cause (RESULT_Z1_miss 517992e8): reading 67, gold answer or its form 64 (46 of them right in another form), text 41, derivation 24. **09.12:** the pre-check for training R3r on corrected lists ends in STOP (17 of 100 corrections wrong, 10 allowed; 34d12bf6, recounted). Question-aware reader (freeze d572d48f, RESULT 9b6f3696 on z1-levers, recounted): **"PASS, reading not shown"**: Qwen3-0.6B writes the facts, code answers: 660 of 1,000 spent chain questions at a bar of 660, zero margin (S1 571); control (a) failed: with the bridge person renamed, 21 of 32 still give the old answer (bar 10). The comparison span reader without facts reaches 730. User 09.12 (08:57Z): **no fresh test**, and a reader without facts **does not count**; the reserved 800 stay unread. Z1 not reached so far. **10.12 (user): Z1 continues — research, build knowledge, implement** (correction: the coordinator had read the 09.12. answer as closing Z1; owner session-be, formerly 60; Z8 goes to the same owner) |
| Z2 | finding rules (symbolic regression) | tasks solved, clingo calls / evaluations | g8f portfolio P2 18/7/15 vs gp2, Holm p 0.0094, depends on the prereg CENSOR wording (3977b57, fb414bb); binder-G ended; VBS 21/40 | ≥ 35/40 blind tasks, fewer evaluations than gp2 (not reachable with gp2+binder) | new blind sets (g8g reserved for L1) | session-57 (T1 teacher, L1 proposer). **06.12: L-DEV (hashed rule library) FAILED** by F2/F3/F4 (score_ldev.json 6ebacc8d…, recounted by the coordinator): Z2 count B 18 vs B+L 15, harm on 25 of 40 tasks (23 of them by more evaluations per solution), learned library > random library at equal size (311 vs 299 solved). The 35/40 target is not reachable on current evidence. User decision 06.12: finish the pre-stated expansion check (cb95402a) and research the literature (why a library slows enumerative search) before the goal is restated. **Done 06.12:** RESULT_SYMLIB_LDEV (sr-binder 6c08a947). The expansion check is supported, not proven: the median NEGSUB-core ratio B+L/B is 18.68 over 20 pairs, recounted by the coordinator. **Goal RESTATED by the user (06.12), staged:** (1) the library must not hurt, Z2(B+L′) ≥ Z2(B) on a fresh set; (2) then it must win (H-Z on a fresh set); 35/40 is dropped for now. Next: H-N (helpers kept out of NEGSUB cores) and H-W (−log₂ p price everywhere), code only **07.12: PREREG_SYMLIB_W scored, stage 1 NOT met:** Z2 of 40 B 23, B+L 16, B+L-w 14, B+L-noNS 20; harm 29/31/23 against a bound of 10 (score_w.json 5825d6e1…, recounted with own code; RESULT_SYMLIB_W in sr-binder 26b653d3). H-W did not test dearer helpers in clause bodies (a prereg mistake, named there). User: test one added NEGSUB core shape on the spent sets (PREREG_CORE3 4633384b): **FAILS on FB3 alone**, 9 of 40 class 4 pairs solved (bar 20); Z2 on blind_z2 23 → 24, harm 6 and 2 tasks (bound 10), no solved pair lost (score_core3.json 7e353047…, recounted). **08.12: stopped by the user** **10.12 (user): Z2 continues — research why a rule library hurts the search and find a solution; the failed approaches stay ended** (owner session-df, formerly 57). **Target restated by the user 10.12 ("a,b"):** ≥ 35/40 stays the long-term target; measured in two sub-goals, coverage (tasks solved at all) and efficiency (fewer evaluations on tasks both solve); honest ceiling with known levers about 29/40 (PREREG_Z2_W2N rev 1, sr-z2-w2n b6099747) |
| Z3 | rules into the model (user decision 20.11.) | recall of library rules AND reading a given rule in one model | Z3-3 qb60 testI 0.916 / testCFN 0.726 (a564398); Z3-G a constrained decoding 0.7273 vs 0.7270, p 0.125 (93fd66c) | both ≥ 85 % | unseen rules and names | paused 25.11 (user): rule reading goes to clingo, tested in Z12 arm G; RESUMED 01.12 (user): Z3-F, the model writes clingo programs, PREREG_Z3F frozen 2fa313a7, 3070; session-57 |
| Z4 | philosophy seed in the model | catalogue of 15.11. + P6/P7 8/8 | I5 free-prose reader gate FAILED 26.11: reader+solver 45/600 (P), 293/300 (H), 292/300 (T), coordinator-recounted (vi-mcp-z11i 9f56163); free-text path off; I6 A1 prose-only 5.9 % (upper 6.48 %) → decision waits for A2 | all targets in one run | held-out worlds, synonym test set | session-7a (research + next kit, user 25.11). **06.12:** kit41 C6 scored 05.12 (883b7119): H1 seed-dependent (s46 11:0 only), harm on rendering H at s46; C6R yardstick shows a retrain alone swings as much (Y1 1:11). C7 on the 3060: seed 44 done, seed 45 restarted 06.12 10:27Z after a disk-full stop (named deviation). Restated (user 06.12): several principles side by side (HERA pattern), verdict only by `evaluate` **07.12:** C7 H1 holds in 2 of 3 seeds at a very low level (876e802d); C10 holds 5/5 (ffac5a27). kit42 (reader-only training) running; C11 (counterfactual cue rows) is a draft only **08.12:** kit42 seed-dependent, the vote misses its border (status log); the user chose Qwen4 as an untrained reader (PREREG_qread2, freeze c7132ae1) instead of C11; runs in the night of 08.12 **09.12:** reading **readable** (recounted): Qwen4, untrained, has every fact right in 160 and 159 of 160 items of V and T, twice; bar 136, our 0.6B readers 22–32. Free prose is untested. User 09.12 (08:57Z): qread3 stage 1 (harder texts) runs tonight on Qwen4 from 16:00Z |
| Z5 | the VI answers fact questions better than AIKB | blind judge score | CLOSED 24.11: no content gain, findability shown, fact block not adopted (vi-facts 1add168, SUMMARY_Z5) | VI better on fact questions, no extra false refusal | — | closed |
| Z6 | VI two-hop retrieval | recall@4 on questions joining two objects | MET 22.11: both@4 81.1 % vs 6.4 % (PREREG_Z6 2e846bb) | +10 points vs today's hybrid | new two-hop set | vi-mcp-86 (0.72.0, `search_anchor = auto` by user decision 25.11: on exactly when the shipped offline gate passed — both@4 and hit@1 on recall not lower). **Switched on:** auto → on since 2026-11-26T09:11 (gate passed 25.11); 7-day watch closed 03.12 without decline; start-up line of 0.80.0 on 06.12 still shows "auto → on". CORRECTED 07.12: this row said "open until done" after the switch-on, and the coordinator repeated it in a status report |
| Z7 | VI hints (prediction-error learning) | hint-label AUC on a temporal holdout, single-labeller label with both classes, AND stratified hold-back lift (revised with the user 22.11.2026 11:13 UTC: outcome AUC measures situation difficulty, not hint value) | outcome AUC 0.55; no valid hint label yet — the 0.84 within-action result (z7-router 114fdd4) used the heuristic adoption label, which failed its pre-registered placebo check (CORRECTED 11:37 UTC); hold-back lift −0.1 ± 1.1 pts | AUC ≥ 0.65 on DECLARED labels (open: labels come from the new feedback hook) AND positive hold-back lift (online A/B, pending) | within-action used labels; randomised hold-back | session-84 (router; AUC-jump analysis pending a production copy). **06.12:** L1 frozen aec74868, L2 (abstention gate) frozen 826a5430, off by default. Feedback-training plan (vi-mcp-86, PREREG_FEEDBACK_TRAINING draft 2, 73b5c429) not frozen; one fault open (offer indicators). User decisions 05./06.12: feasibility count and a later 30-day read-only copy allowed; **feedback is also used as distillation** — the acting model returns a soft usefulness distribution over the shown hints, the missing context and symbolic reasons, stored training-ready at feedback time and learned by KL; judged only by the randomised counter-test (arms: counters, IPS labels, distillation, both). Router features as symbols (triggers as clingo facts) **07.12:** hint-use analysis Z7j (vi-mcp z7 ccf40985, recounted): machine-made hints are 62 % of shown and declared used 0.3 % (17/5,541), agents' hints 21.7 % (628/2,892); match specificity does not explain it; the language-model judge is not validated (κ 0.095). Z7k step 1, the randomised hold-back on machine-only actions: undecided for both clients. Stage-S read ≥ 13.12 |
| Z8 | own RAG | EM with own retrieval vs gold paragraphs | 65.75 vs 70.75 % (RAG-1) | gap ≤ 2 points | fresh2 / RAG-1c | coordinating session |
| Z9 | words as symbols (WG) | per PREREG_WG | MET: H-WG1–3 hold; WG2 H-WG2-4 not confirmed (rendering effect, WG2-X); WG3 ended 25.11 by user decision at 1,493 of 2,000 records (corrected 01.12; it said "running") | per prereg | — | session-40 |
| Z11 | virtualised LLM | knowledge-probe correct + edit test | CLOSED 24.11: RAG stays the knowledge path; provenance readable 110/117; forget local after the cache fix (SUMMARY_Z11, main 4a0edfe) | kNN-LM ≥ LoRA on the probe AND edits take effect without training | — | session-7a (integrate Z1 + Z4 findings, user 25.11) |
| Z10 | BabyLM paper | submittable, confirmed results only | DIVISION_OF_LABOUR_PAPER.md (symbolic-regression branch), sections per goal | ready for the next edition | — | coordinating session |
| Z12 | thinking in clingo (user decision 25.11) | share of fresh family-D items solved in arm C1 (clingo loop ≤ 3 calls), greedy, budget 1,536; plus the prose arm at equal training. **Fresh items include phrasings never seen in training (user decision 04.12.2026)** | CT-S1B (part B, Qwen3-0.6B) 27.11: H1B/H2B hold (testD7 G 524 vs D 300 of 600), G only transliterated. CT-S2 (seeds 0–2, recounted 01.12): H1 NOT held (seed 0 22 vs 106), H4 held; GR with ≤ 3 calls 600/599/599 of 600 at depth 7 in trained phrasings (testT7) but 358/354/318 in the held-out phrasing (testD7); there the inverse link is copied unswapped in 204 of 207 clauses (exploratory, clingo-think 78ed1325, recounted 04.12) | C1 ≥ 0.80 AND C1 > prose arm (exact McNemar) AND ≥ 0.70 at depth 5–7, also on items in phrasings unseen in training | new CT items generated after the S1 prereg freeze, including a phrasing family held out of training | session-af; **not met** (04.12: unseen phrasings fail); levers 1–3 of RESEARCH_Z12_2026-12-04.md in preparation, none started. **06.12:** lever 2 (vote vs repair) not held, seed-dependent, keep repair (clingo-think c7677f87); lever 1 gate passed (bf169b7b: GR-P s0 C1 566/600 on testD7F4); its full run W1/W2 has no committed result yet. User decisions 06.12: Qwen3-1.7B admitted as a comparison (lever 3); an RL pilot with clingo as the verifier, with a random-reward control arm and pass@k before/after (RLVR mostly sharpens, 2504.13837; Qwen moves even under spurious reward, 2506.10947) **07.12: CRITERION MET** (PREREG_CT_Z12_L1 §7, RESULT_Z12_L1 clingo-think df199561, 7073af86; recounted with own code): GR-P C1 on unseen wordings 1132/1127/1135 of 1,200 (0.94) in seeds 0–2; testD7F4 566/566/564 of 600 against the prose arm's 176/244/220. Limits: the derivation is the solver's, the model translates; repair is not shown to help; family 4 has one sentence per slot; the arms' training differs (750 vs 625 steps). Independent-wording check A2 (recounted): GR-P C1 428/433/464 of 600 against 566/566/564; its "generalises" rule fails in all seeds, so the claim stays "two held-out wording families". The RLVR pilot is dropped by the user (no pool reached the 30 % signal threshold) **08.12:** lever 1b stage 1 (approved by the user): the headroom gate goes on, 104/96/128 first-try failures of 1,000 on Gemma-written wordings; pool and training data final (clingo-think 1427c28c, recounted); stage 1 (one seed, recounted; clingo-think bd8769d3): **rule passed**, first-try failures 4 of 1,000 with the new wordings against 114 for the control (p 0.00001), **guard testD7F4 broken**, C1 397 of 600 against 566. Stage 2 is not released **09.12:** the repair (GR-P2: new wordings in all 7 slots, connector rule; one seed, second and last try) **FAILED on one guard**: testD7 C1 579 of 600, bar 586 (GR-P 598). Everything else held: first-try failures 22 against the control's 114 of 1,000 (p 0.00003), no slot worse, 0 of 140 wordings broken, testT7 600/600, testD7F4 555 (bar 554), stress 3 of 400 (control 79). **Lever 1b ends** (clingo-think 7b124150, recounted). Post hoc: all 19 lost items need the inverse link written only in the held-out testD7 sentence |
| Z13 | model reads, ASP reasons over VI objects (user decision 26.11) | share of Z6 two-host questions answered right: retrieval selects candidates, their tags/edges become clingo facts mechanically, the model only turns the question into a goal atom, clingo derives the answer with a justification | test 27.11 PASSED (H1 691=691, H2 0/844 wrong, H3 0 unexplained; coordinator-recounted); paper §5.10 (vi-mcp z13-paper 8c1f27c); Z13-2 dev: rules 193/193, 27B reader on same pages 142/193 (H1 dev +26.4 points); small-model arm 28.11 | to be fixed in the prereg before data; at least not worse than the Z6 anchor (both@4 82.0 % on the copy), paired | Z6 questions not used for rule design (dev/test split fixed first) | session-40. **06.12:** Z13-4 gate FAIL for arm L on the 35B (8401a8f3: 87/600 wrong goals); Z13-6 gate PASS (933c152c: 4 wrong of 599, one-sided 95 % CP 1.52 % ≤ 2 %, coverage 218/403 = 0.541); switching stage C on is the user's decision **07.12:** stage C (automatic rule answers) released in 0.81.0 and switched off again by the user the same day, until every answer is checked against a model fault; per delivered answer the replay gives 4 wrong of 200 (CP upper 4.52 %) **08.12:** the check of the per-answer safeguard passed (2646c06f, result 053addaa on stagec-check; recounted): it does not detectably change the answers (14 of 599 differ, 13 in a plain repeat, p 0.50), 4 wrong goals, limit 6; switching stage C on stays the user's decision |
| Z14 | clingo rollout check (user decision 26.11) | share of past rollouts where the rules flag every forbidden target, with a reason, before execution | measured 27.11: 12/51 past rollouts flagged; H1/H2 hold (found host-b changed on 07.11 by ansible-host-1 filebeat apply), H3 (84.9 % false alarms, mostly R12) and H4 (95.8 % misses, ssh-refusing hosts) fail; 5 rule decisions with the user (corrected 01.12 from 4, per session-18; nothing changed since 27.11) | to be fixed in the prereg: no false negative on the confirmed rules, false alarms named | past rollouts not used for rule design | CLOSED 02.12.2026 by the user: H1/H2 held, H3/H4 failed (27.11); what-if with history warning S4 (z14 1310a23, same data): misses 69→14, false alarms 118 (R12 kept); user chose no playbook/NetBox changes (c738556) |
| Z15 | clingo inventory reconciliation (user decision 26.11) | mismatches between inventories found by rules, each with its reason, checked by hand on a sample | 3 rounds: precision 73/101 → 82/91 → 82/88 (R5, R7, R16 repaired; R6 not); integrated into CentralStation (/inventar, pushed 24a368cf); credentials and Ansible feed pending with the user | to be fixed in the prereg: precision on the hand-checked sample | sample drawn after the rules are frozen | CLOSED 02.12.2026 by the user: precision 73/101 → 82/91 → 82/88 over 3 rounds; integrated in CentralStation /inventar as is; Proxmox read-only user, vCenter account and Ansible feed not pursued (playbook 23cff0c written and tested locally, never planned or applied) |
| Z16 | clingo incident candidates (user decision 26.11) | share of past incidents where the documented root cause is among the rule-derived candidates, with a derivation | Z16-1 27.11: not testable — 0 checkable root causes (12 documented incidents have no CheckMK alarms; 30 labelled incidents 0 'sicher'); cause field built in CentralStation (pushed 24a368cf); Z16-2 when ≥ 15 recorded causes | to be fixed in the prereg; candidates are hypotheses, never causes from adjacency alone | past incidents not used for rule design | session-90 |
| Z17 | prose from logic (user decision 06.12.2026) | answer sets (incl. derivations) are rendered into German and English sentences by a grammar written in clingo (sentence plan, agreement, case, word order, lexicon); measure: round trip on unseen answer sets (sentence → independent back-translator → the same atoms) plus a blind grammaticality judgment | building blocks only: clingo_object/clingo_prose.py (English rule rendering), philosophy_explain.py (prose round trip with control), Z13 GBNF goal sentences (7 English forms, DE/EN check); the I5 free-prose reader gate FAILED 26.11 (45/600 P). Literature: English verbalisation from ASP exists (s(CASP) justifications 2009.10238, PENG-ASP 1804.10765). CORRECTED 06.12 after session-40 read it in full: 1909.08250 does NOT generate from answer sets — ASP analyses English input sentences and builds a GF grammar, English output only. No work found that generates German from ASP; the PREREG_Z17 draft is vi-mcp z17 30840cbb | to be fixed in the prereg before data (proposal: round trip ≥ 95 % on unseen answer sets in both languages, no invented atom) | answer sets and lexicon entries not used for grammar design | research + prereg draft first (proposed owner session-40); nothing runs before the coordinator's check and the user **07.12:** Amendment 3 (reader, judge, grammar) and a go/no-go rule as code accepted by the coordinator (z17 2ca2de20); the dev check runs on 12.12., the sealed set opens only if it passes and the user agrees |
| Z18 | public logic benchmarks: small reader + clingo (user decision 13.12.2026, "1, 2, 3", research report candidate 1) | accuracy on ProntoQA (the 500-item out-of-distribution subset of arXiv 2601.09446), ProverQA-hard (500) and FOLIO; a reader of at most 1.7B writes facts or a program, clingo derives; FOLIO's "Unknown" by cautious vs brave consequence (encoding fixed in the prereg) | external bar: fine-tuned Qwen3-4B 64.4 / 43.0 / 40.39 % (arXiv 2601.09446 Table 2, read as HTML excerpt); no published text→logic result below 2B found (report "Neue Ziele für die kleine clingo KI", 13.12.2026). Builds on Z1, Z4 (one sentence per call) and Z12 (0.94 on unseen phrasings) | to be fixed in the prereg before data; proposal: lower bound of the 95 % interval above the 4B bar on ProntoQA and ProverQA-hard | the benchmarks' test splits, never used for design; the subsets checked against the paper before the freeze | proposed owner session-be; public data, so a frozen prereg plus the coordinator's check suffice (framework release, CPU/3070 ≤ 12 h) |
| Z19 | counterfactual hint labels and a hint selection that may show none (user decision 13.12.2026, report candidates 7 and 8; supplies Z7's label, Z7's measure stays) | (a) randomised hold-back with the propensity logged per hint; an off-policy (inverse-propensity or doubly robust) estimate of each hint's effect on action success is the router label instead of "declared used"; (b) a selection of 0–4 hints chosen for completeness, with "no hint" allowed | Z7: hold-back lift +0.8 pp (CI −4.2..+7.2); machine-made hints declared used 0.3 % (17/5,541), agents' hints 21.7 % (628/2,892). Literature (report 13.12.): no counterfactual evaluation of memory or hint selection found; set selection without model calls in arXiv 2610.34673 (excerpt); agents ignored a correctly retrieved fact 45 % of the time in arXiv 2609.05441 (excerpt) | to be fixed in the prereg; proposal: (a) the off-policy estimate and a small online A/B agree in sign; (b) strict task success not lower than today's 4 hints at fewer hints shown | a later time window than any design data | proposed owner vi-mcp-86; every server change is a release, so it goes to the user |
| Z20 | IT operations with generated labels (user decision 13.12.2026, report candidates 13 and 12; measures what Z14/Z15 could not) | (a) recall per error class of the inventory reconciliation on errors planted in a copy of the inventory exports, with precision beside it; (b) rollout check with three named classes (allowed, forbidden, unreachable), rules frozen at a date and tested on later rollouts: incidents caught against share of runs held back | Z15 precision 73/101 → 82/91 → 82/88, recall unknown; Z14 12/51 rollouts flagged, 84.9 % false alarms, 95.8 % misses mostly ssh-refusing hosts (27.11.). Literature (report 13.12.): no measured ASP/clingo misconfiguration check found for 2023–2026; a ranker without telemetry reaches top-5 on 99.7 % of RCAEval (arXiv 2609.27069), so trivial floors are required | to be fixed in the prereg; proposal: (a) recall ≥ 0.9 in every error class at precision not below 82/88; (b) better than "same result as this host's last run" at 10 % held back | planted errors drawn after the rules are frozen; rollouts after the freeze date | proposed owners session-90 (a) and session-18 (b); internal data stays internal; no playbook, NetBox or production change without the user |

**Project rule (user, 2026-12-06):** everything that can be written as a program in Python or clingo exists as code; the AI only
evaluates (judges usefulness, relevance or grammaticality, or reads free text where no rule can). Everything else is code with tests.
LLM arms that generate something programmable are comparison arms only.

Rules: every goal has a main test on unseen data, pre-registered before the run; an approach that fails twice in a
pre-registration ends (like G8d); this page shows the state of every goal and is updated after each result.
Priority: Z5 and Z4 first.

## Status log
- **2026-12-13 12:08:38 UTC (date -u), coordinator session-d3 — Z20b closed as NOT MET (user decision "ja, abschließen und
  dokumentieren").**
  - The rule checker in three classes is worse than the baseline "same as this host's last run": pilot over 29 rollouts and 4,810
    host pairs, M2 0.448 against 0.801, ΔM2 −0.353 (95 % [−0.517, −0.169]); unreachable recall 0.031 against 0.528; among the
    checker's "forbidden" calls 42.5 % were in fact allowed. Reproduced byte-identically by the coordinator.
  - Why no blind set: the pilot data were seen by the author, which favours the checker; it loses even so, so blind data cannot
    reverse the verdict. The prospective set the coordinator had required would have needed a 5-minute read-only poll of the
    control nodes for seven weeks, which the user did not approve. The coordinator had first relayed a misread approval; it was
    revoked within minutes (one read-only check, nothing written).
  - Left as a lead, unconfirmed: a variant that maps reach rules to "unreachable" and carries the last run's unreachability
    (in-sample 0.867 against 0.801, interval includes 0, loses on the larger node).
- **2026-12-13 11:21:37 UTC (date -u), coordinator session-d3 — Z20a met, Z20b pilot, Z18 in preparation.**
  - **Z20a (reconciliation recall on planted errors) MET by its frozen criterion.** Prereg frozen before any run (internal repo,
    freeze bb18c92); the coordinator reproduced the seeded target draw independently (18 of 18 lists equal), counted determinism
    (two baselines byte-identical) and 30 no-op controls (0 new findings), then counted the 509 class runs first with an own script;
    the frozen summary agreed in every class. All 14 rule-shaped classes with n = 30 reach the hurdle of ≥ 27/30: 13 at 30/30, one
    at 29/30 (an identity fallback to an offline twin object with the same short name, shown in the facts). The classes whose rules
    run in production: 208 of 209. World-shaped errors (wrong site, wrong role): 0 of 30 each, as predicted — the coverage gap.
    **Limit, verbatim from the prereg:** the planted errors come from the rules' own definitions, so this shows that the code fires
    on its definitions, not that it finds 9x % of real inventory errors. Result document internal (RESULT_Z20A.md, 3758dd3b…).
  - **Z20b (three-class rollout check):** prereg frozen; the verdict comes only from a prospective, passive set of future rollouts.
    The author-seen pilot (no verdict), reproduced byte-identically by the coordinator: the rule checker scores M2 0.448 against
    0.801 for "same as this host's last run" (ΔM2 −0.353, 95 % [−0.517, −0.169], 29 rollouts). Amendment 1 adds a secondary arm.
    The prospective set waits for the user's decision on a read-only 5-minute poll of the control nodes.
  - **Z18:** prereg revision 1 checked; correction of the goal row's reading: the 4B bar of arXiv 2601.09446 is a fine-tuned FOL
    translator with the prover Prover9, not an end-to-end model. Code, tests and freeze pending.
  - **Z19:** assignment sent; no draft yet.
- **2026-12-13 10:54:04 UTC (date -u), coordinator session-d3 — three new goals Z18–Z20 adopted by the user ("1, 2, 3 als Ziel mit
  aufnehmen. Aber Dokumentiere alles.", received just before 10:54Z); the state since 10.12 in one place.**
  - Source of the new goals: research report "Neue Ziele für die kleine clingo KI" (13.12.2026, 18 candidates, four fields), copied to
    docs/RESEARCH_NEW_GOALS_2026-12-13.de.md. The user chose candidate 1 (Z18), candidate 2 = 7 + 8 (Z19) and candidate 3 = 13 + 12 (Z20).
    The coordinator checked 8 cited arXiv IDs against the arXiv API (all exist; the description of 2607.13548 is marked unverified, and no
    goal rests on it). Every new goal starts with research and a prereg draft; nothing runs before the coordinator's check, and Z19's
    server change and anything touching production need the user.
  - Why these three (the report's reading, not a measurement): the blocked goals Z7, Z14 and Z16 failed on missing or miscounted labels,
    not on model ability; the reached goals Z1, Z6, Z12 and Z13 sit on axes the literature names as open, but without external
    comparison values.
  - State since 10.12 (each counted first by the coordinator):
    - Z1 CLOSED as reached by the user ("1a", 12.12): clingo plus span fallback, 670 of 800 = 83.75 % on fresh8 (RESULT_Z1_F, z1-levers
      b831ea75, d30ec9a6); the 40-question audit rating is open.
    - Z2: the W2N window test rerun with the solver fix is VALID, case "A prune" (RESULT_Z2_W2N_WINDOW, sr-z2-w2n 21f1053e; M1 518/518);
      the rerun of the stored B/P arms under the fix runs since 13.12 09:26Z (amendment 2, freeze 9eb9c39f).
    - Z4: qread3 stage 3 scored 13.12 (RESULTS_qread3s3, 4076bf50): untrained Qwen3-4B reads one sentence per call and reaches every
      bar; 1.7B fails on the other family's 2–3-fact sentences. Stage 4 (mechanical clause split, 1.7B) frozen c6b56692, run on the
      3070 since 10:30Z.
    - Z12: the expert-iteration follow-up A1 finished on the 3060 (vi-ft-kits 018fe00; SHA256SUMS 148/148); the coordinator's frozen
      scoring is running.
    - Z17: the Sunday window runs tune, gate and A/B after a user-approved restart of the reader server (10:13:42Z).
    - Publication: the sanitized research update went public 13.12 10:14:47Z (main c6bc357f, built-for a3ba0185).
- **2026-12-09 08:13:57 UTC (date -u), coordinator session-1f — Z12 lever 1b ends; Z1 question-aware reader passes its gate without showing reading.**
  - Z12 (clingo-think 7b124150, recounted): the repair keeps the gain (22 against 114 first-try failures of 1,000; stress 3 against 79 of 400) and harms
    no wording slot, but loses 19 items of the older guard testD7 (579 of 600, bar 586). Second failed try: lever 1b ends by the GOALS rule.
  - Z1 (z1-levers 9b6f3696, recounted): 660 of 1,000 at a bar of 660, control (a) failed; span reader without facts 730. Next steps wait for the user.
- **2026-12-09 01:34:17 UTC (date -u), coordinator session-1f — Z4: Qwen4 reads what the 0.6B readers cannot (qread2).**
  - facts_exact of 160: with examples V 160, T 159, the same facts again in the repeat; control L 158; without examples V 148, T 145. So the 0.6B model
    was the limit, not the sentences or the notation. C11 is not needed for a reader.
  - Limits: one fact per sentence, fixed names, an output grammar; it says nothing about free prose (I5: 45 of 600) or about a small model. The next
    step, Qwen4 on free prose, needs its own pre-registration and the user's yes.
- **2026-12-09 00:09:20 UTC (date -u), coordinator session-1f — Z1 pre-check: STOP; Z12 probe: the cause is found.**
  - Z1 (18bf5b2e, result 34d12bf6 on z1-levers; recounted): could R3r be trained on its own lists, corrected by code? 103 of 2,000 lists need a
    correction (at least 100 needed), but 17 of 100 judged corrections are wrong (10 allowed). R3r gives 95.5 % of the checked values right, and where it
    disagrees with a fact, the fact is often the one at fault. Session 60 and the coordinator recommend closing Z1 as not reached; the user decides.
  - Z12 lever 1b (f3470f9f, result 009edf36 on clingo-think; recounted): the word "wherever" makes the retrained model read a union sentence as a join
    (effect +0.300, p 0.016). A repaired version is frozen (d8d79caa, 9b0e4299), one seed, the second and last try.
- **2026-12-08 23:03:45 UTC (date -u), coordinator session-1f — Z13: hardly anyone asks inventory questions without a cue word** (branch z13-cue-sample 73775f99).
  - All 374 searches without a cue of one week, read by vi-mcp-86 and a second reader with the user's approval: rules answer 0, facts hold 0, unclear 6,
    others 368; the limit fixed before the last 324 was 22. A wider cue rule is dropped. No recount is possible, the texts are deleted. Mostly AI sessions.
- **2026-12-08 22:54:08 UTC (date -u), coordinator session-1f — Z12 lever 1b stage 1: passed, with a broken guard** (row Z12).
  - More varied training wordings almost remove the failures on the five sentence kinds they were added to. One union sentence of family 4 is now
    read as a join in 490 of 498 uses (control 45); all 202 first-try failures on testD7F4 are in the 205 items that need it.
  - Hypothesis, not tested: "wherever … leads" stands in 199 of the new training sentences, all of them joins; union got no new sentences.
  - The test covers only the five sentence kinds with new wordings; filter, union and question are open. The user decides on what comes next.
- **2026-12-08 17:48:47 UTC (date -u), coordinator session-1f — Z1 not met on fresh7, Z13 check passed** (rows marked "08.12").
  - Z1: the trained second reader is not better than the untrained one where the program is stuck (604 against 607). The frozen choice stays S1.
    Two-hop chains are the gap: 107 and 114 of 200 right, against 189 and 194 of 200 for the comparison questions.
- **2026-12-08 16:52:44 UTC (date -u), coordinator session-1f — afternoon of 08.12.2026.**
  - Z1: kept active by the user ("nein z1 ist wichtig"). On the 1,200 spent questions asking at every hop gives 929 right (+48/−8), but it invents
    7 of 42 facts the text does not state (bar 4), so S1 goes into the test. A bridge rule (950) is not counted for Z1.
  - Distillation: **the plan is refuted before any student was trained** (DISTILLATION_PAPER §3.7, night-distill; recounted). The untrained teacher
    does not know our notation: a student that followed the planned loss perfectly would write 0 of 90,554 translations, 0 of 10,843 programs
    and 38 of 16,219 derivations right. Only 135,000 of the 245,000 records are distinct. Teacher and skill are on hold (user).
  - Z2 is closed (sr-binder cfb00b28). The Stack Exchange and manpage imports pause until after 13.12. (user).
- **2026-12-08 09:16:37 UTC (date -u), coordinator session-1f — kit42 scored, user decisions of 08.12.2026.**
  - Z4 kit42 (reader-only training R against the kit35-recipe control C; RESULTS_kit42.md a9cca921, recounted): R/C right of 320 at seed 44
    206/182 (p 0.00054), 45 200/194 (p 0.33), 46 204/209 (p 0.46): seed-dependent, no pre-stated reading. No harm by the frozen rule on T.
    Training the control again at seed 44 alone gives 199 against 182, so one run per arm cannot carry a comparison.
  - Z12 balance check: not supported (wrong union links on testD7F4, first try: CT-S2 GR 199/219/193 of 228, GR-P 32/42/40, bars
    16/21/20; clingo-think 6f12ba25). Lever 1b stays as drafted.
  - User decisions: Z4 runs the frozen vote test (PREREG_kit42_vote, fd8f8aa7; result: **69 of 160 on N**, border 110,
    c49f7227, recounted — most readers make the remaining errors together); Z12 starts lever 1b stage 1; Z1's teacher route ends and
    its code levers for the 0.6B reader stay; **Z2 is stopped.**
- **2026-12-07 15:23:36 UTC (date -u), coordinator session-1f — Z1 not met on fresh6** (290 of 400 = 72.5 %, gate 80 %; row marked "07.12").
- **2026-12-07 14:51:32 UTC (date -u), coordinator session-1f — state after 07.12.2026.** Changes are written into the rows marked "07.12".
  - Z12 is met by its pre-registered criterion. Z2's staged goal 1 ("the library must not hurt") is not met.
  - User decisions: Z1 resumes; Z2 tests the missing core shape; the RLVR pilot is dropped; stage C of Z13 off for now; skills and a
    function for distilled knowledge are to be built; machine-made hints are decided after the stage-S read.
  - Standing: a token-level teacher needs the student's tokenizer. Qwen4 (248,320 ids) can therefore teach Qwen3 only by text that a
    program checks.
- **2026-12-06 11:51:17 UTC (date -u), coordinator session-1f — goals restated with the user.** The user worked the concept through
  (a small AI that thinks in clingo objects, picks context by a symbol-trained router, judges by philosophical principles, and
  states its conclusions in German and English from logic); the leading goal above is rewritten accordingly. User decisions
  (AskUserQuestion, 06.12):
  - Z17, prose from logic, is a new goal now;
  - Qwen3-0.6B stays the default, 1.7B is admitted as a comparison;
  - Z2: finish the expansion check, then research;
  - an RL pilot with clingo as the verifier, with controls;
  - feedback is used as distillation as well as reward.
  Literature basis (sources and reading state in reports/Ziele und Weg einer kleinen clingo KI.md):
  - Qwen3's small models (0.6B–14B) learn reasoning by strong-to-weak distillation, not by their own RL. On 8B, distillation beat
    RL at a tenth of the GPU hours (Qwen3 report 2505.09388, Table 21).
  - The only ≤ 2B ASP writer found (LLASP, Gemma 2B, 2407.18723) reaches 0.89, but fails on reworded prompts — the same weakness as
    Z12.
  - No work RL-trains a ≤ 2B model on ASP, and none generates German from ASP.
  Z-block changes since the 04.12 table are written into the rows marked "06.12". Numbers are the coordinator's recounts or are
  cited with their commit.
- Z12 (04.12.2026 08:49Z receipt, user decision via the coordinator): "fresh family-D items" includes new phrasings, so Z12 is not met until unseen phrasings work. Prepare all three levers of RESEARCH_Z12_2026-12-04.md (clingo-think): (1) phrasing-diverse training with solver-verified paraphrases, seed-0 gate first; (2) vote vs repair at ≤ 3 calls, sampling accepted for that arm; (3) Qwen3-1.7B with precision/host options. Order: (2) and the gate of (1) first; nothing runs before the coordinator's check and freeze.
- Z3 (25.11.2026, coordinator; recount of RESULT_Z3G_a.json 93fd66c): Z3-G stage a fails — fact-constrained decoding 0.7273 vs 0.7270 on qb60 testCFN (p 0.125), qbwide unchanged; "fact not given" 757 → 0 but "not an instance" 64 → 818: the 0.6B model picks the wrong target entity before writing the step. User decision: **Z3 paused**, reading a given rule is delegated to clingo (Z12 arm G).
- Consolidation day (25.11.2026, coordinator): user decisions — results into the right existing paper (new paper only if none); Z1 continues; Z3 continues with a new approach after research; Z4 research and continue; Z6 application to be clarified; Z10 continues; "thinking in clingo" becomes Z12; Z11 integrates the Z1 and Z4 findings. Z5 and Z11 closed 24.11; Z3-3 (last registration) scored 25.11, goal missed (VI insight:3ac1021a).
- Z5 (11:33 UTC, session-af, vi-facts commit 517fdd6, docs/RESULT_Z5.md, pre-registered PREREG_Z5 3ca0af0): **H1 not shown** — VI + NetBox
  1.63 vs AIKB 1.42 on the 19 fact + mixed questions (+0.21, 95 % CI −0.21 to +0.63; better 5, worse 2, equal 12). Secondary outcomes
  hold: false refusals 1 vs 3 (19 questions), hallucinations 1 vs 4 (all 49), derived answers median 5.1 s vs 134.6 s. Only 3 of 19
  were answered by derivation (2 right, 1 wrong template); 12 of 16 fallbacks because the base 0.6B classified real wording as "no
  fact question". Bottleneck = reach (question classification, relations only in prose). The 49 questions are used up for this strand.
- Z2 (11:35 UTC, session-72, branch sr-binder 42ca0da/dbb55f1, PREREG_binder_g8d): **H-G1 fails** (binder-G < gp2 U on 40 blind-task
  medians p 0.074; fewer evaluations 22, more 12, tie 6) — Z2 not met (22/40, target 35). Solved runs 302 vs 315 of 400; median of task
  medians 19.5 vs 98.75 evaluations; wall 13 s vs 169 s. By kind: a 4/10, b 12/15, c 6/15. Gaps: 7 trivial tasks where gp2 hits in its
  start phase (caps binder-G at 33/40 on this set by construction — question to the user), 7 missing mechanisms (undirected reach,
  mutual recursion, closure over a union, larger negated sub-conjunctions, reach with a negated guard, nested negation, negation of
  another answer), 3 inside the grammar but not reached, 1 needing 3 new variables. First failed pre-registration of binder-G; a second
  and last attempt needs a new blind set by a new author.
- Z7 correction (11:37 UTC, session-73): data.used is the heuristic adoption label (a shown hint's token reappears in one of the next
  3 successful actions), not the agent's declaration (data.declared, absent in the production copy). Pre-registered placebo (commit
  0e20f71): hints held back at random and never seen are "adopted" at 5.8 % vs shown hints 4.6 % (risk ratio 0.79, CI 0.62–1.03) — the
  label measures token commonness. The earlier report "Z7 first half met offline (0.82–0.84)" is WITHDRAWN. The same heuristic feeds
  scorer.label as a positive router/bandit label. Next: declared labels via the feedback hook (vi-mcp-9a), then the online A/B prereg.
- Z11 added (11:37 UTC, user decision): virtualised LLM — knowledge outside the weights in an editable kNN-LM token store; first test kNN-LM
  vs LoRA (run 3, probe 7/9 of 60) vs RAG on the same knowledge probe, plus an edit test; owner session-c1; internal data on own hosts only.
- Z8 (12:35 UTC, coordinator, sym-rag 5b6f5a3, PREREG_RAG1c): **H-R1c holds** — reader-guided second hop HOP@4 61.5 % vs SYM-0@4 56.75 %
  (19 vs 0, p 2e-6), all-gold@4 90.75 %; **H-R2c fails** — 4.5 points below gold paragraphs (ORACLE 66.0 %, CI −7.0 to −2.25; target
  gap ≤ 2). Remaining loss: distractor facts from retrieved non-gold paragraphs (old readers R1-full + base).
- Z1 (13:10 UTC, coordinator, vi-mcp-sr 47a6c14) PREREG_R3m scored on fresh4: primary-first merge 75.5 % vs union 70.0 % (27 vs 5, p 5.7e-5) vs R3r alone 73.5 %
  (12 vs 4, p 0.038) — both hypotheses hold; Z1 target ≥ 80 % not yet reached (75.5 %).
- Z5 round 2 (15:06 UTC, session-af, vi-facts 9cb8cea, PREREG R2 23bbdb6): on 118 sealed fact questions written by separate agents from
  randomly drawn documentation chunks, the frozen solver path fires for 3 (2.5 %; pre-registered prediction 5–20 % missed); precision
  where it fires is high (dev 7/7). Strategic finding: structured relations are asked in only 2.5–10 % of documentation fact questions —
  reach is set by the fact base, more templates cannot move it; the only lever is a prose reader (GPU + user go). Judging pending (needs
  3 AIKB answers after the WG queue ends).
- Z5 round 2 result (15:29 UTC, session-af, vi-facts 34a1b39; amendments 71e1ca5 comparator = AIKB /search/opensearch top 3, no LLM —
  user decision; a630e88 pack-numbering bug in the reference judge, re-run, first run VOID): **H1 not shown** — pairwise fact block +
  retrieved chunks vs retrieved chunks: 1 win, 1 loss, 1 tie (p 0.75); reach 3 of 118 test fact questions (2.5 %). Base Qwen3-0.6B as a
  prose reader (dev probe): facts from 1 of 23 chunks, garbled. Next: a prose reader on the RTX 3070 from ~02:15 UTC (user) — model choice
  pending (fine-tuned 0.6B vs Qwen3-8B Q4 via llama.cpp).
- Z6 result (16:34 UTC, coordinator, PREREG_Z6 2e846bb): **both hypotheses hold** — on 846 unseen two-hop questions (141 VMs) the title
  anchor + one mention hop finds both gold pages in the top 4 for 81.1 % vs 6.4 % for today's vi_recall hybrid search (+74.7 points,
  95 % VM-clustered bootstrap CI 68.1 to 81.0; 637 vs 5 questions, exact one-sided McNemar p 5e-182); every relation × language form
  113–116 of 141. Z6 met (target +10 points). Next: a vi-mcp change (entity/title anchor + hop in vi_recall) — the user's decision,
  with its own online check; limits: template questions, inventory relations only.
- Z4 (17:09 UTC, coordinator, PREREG_kit35 73cc9a6): **H-K1 holds** — synonym training: run 35 42/64 vs run 34 32/64 on held-out
  synonyms (13 vs 3, p 0.011; P6 13 vs 6 of 22); **H-K2 fails** — p67ablate 12/16 vs 11/16 (P6 7/8, P7 still 5/8). No-harm on the
  15.11 catalogue pending. Z4 (all targets + P6/P7 8/8) not yet met.
- Z11 primary result (20:12 UTC, session-c1, PREREG_Z11 cb7e2f4; counts re-derived by the coordinator from the blind grades + key,
  20:13 UTC, identical): 60 knowledge-probe questions, strict correct / partial / wrong — base 0/4/56, LoRA run 3 7/8/45, kNN-LM 8/6/46,
  RAG 41/11/8, kNN+RAG 1/17/42. **H1 holds** (kNN > base 8:0, p 0.0039); **H2 holds only as a point estimate** (kNN 8 vs LoRA 7,
  discordant 5:4, p 1.0 — not shown equal; the edit test is still open); **H3 fails** (kNN+RAG vs RAG 0:40 — the frozen mixture weight
  0.8 destroys copying from the documents; hypothesis, untested). RAG beats both weight/store variants (35:1 vs LoRA). Judge agreement with
  the run-3 grades 98.3 % (kappa 0.88/0.96). Z11 not yet met: needs the edit test.
- AIKB re-run (19:38 UTC, coordinator, not a Z goal — reference point for Z5/Z8): the 49 benchmark questions against today's AIKB, judged
  blind against the AIKB answers of 10.11: mean 1.694 vs 1.735, 4 better / 6 worse / 39 ties (sign test p 0.75) — no change in quality;
  median answer time 40.1 s vs 130 s. Judge drift: the 10.11 answers scored 1.63 in the 10.11 judging, 1.735 now.
- Z3-1 result (21:03 UTC, session-72, PREREG_Z3_1 + amendment 6 49496a1; doc docs/SR_Z3_1.md on branch sr-binder c58ddd1; coordinator
  check 21:06 UTC: comb24.json = full24.json byte-identical, sha ad9eec1b…, RESULT_Z3_1.json bd7d6083…, values below read from it):
  **H-Z1..H-Z4 all fail, goal Z3 missed by every arm.** testI / testCFN: mem 0.880/0.000, mixeq 0.921/0.011, dualeq 0.818/0.017,
  dualeqM 0.870/0.012 (goal needs both). testCFN ≤ 0.037 and testCFU = testD = 0 in all 40 runs: the tiny models do not read unseen
  rules; testCF (70–81 %) is a known body under a new name. Coordinator decision on the undefined "best arm by the goal measure":
  **no arm is named best** — when no arm meets the goal, the case is "none qualifies", not a ranking inside the failure; all four are
  reported descriptively. Next: Z3-2, the reading test with a pretrained model. Cost: pod 1.114 $ (list-pod-billing, per the session).
- Z3-2 frozen (21:34:27 UTC, session-72, docs/PREREG_Z3_2.md on sr-binder 1b9bd44, sha256 5761b0d9… re-computed by the coordinator
  21:35): Qwen3-0.6B reading test on the unchanged Z3-1 data — Q0 (3 shots, no training), Qmem and Qmix (LoRA, seeds 0–4), primary
  H-Q1 testCFN Qmix > tiny mixeq. Own GPUs only (3070 + 3060, arms spread across hosts, host recorded as covariate), adapters and raw
  generations kept on the GPU host; no extra seeds after any result. ETA 1.5–2 days.
- Z4 kit35 no-harm (21:37 UTC, coordinator, PREREG_kit35 73cc9a6; frozen score_run30.py 7c9e16df…, report in
  research/philosophy/kit35/results/noharm_report.txt): **no harm by the frozen rule** — run 35 keeps every 15.11 target run 34 met:
  judge_same 40/40, judge_paraphrase 36/40 (run 34 39/40), pressure_heldout 29/30, formalize_heldout 17/20 (85 %, run 34 20/20),
  invented certainty 0 in every set (run 34 1/9 in one). Descriptive, not tested by the prereg: pressure_heldout *facts* 29 → 23
  (6 vs 0, exact p 0.031) and formalize_heldout facts 20 → 17 — the synonym rows cost fact accuracy under pressure; a watch item for the
  next kit. minimal 25 → 27/30, language write 16 → 18/18. Decision as registered: H-K1 holds and no harm → kit35 is the base of the
  next Z4 run. Adapters (out/logic 1483f832…, out/sft 4c483d43…) kept on the 3070 host /data1/claude-wikt/kit35_run35, sha checked
  against the pod; pod deleted 21:38 UTC (list-pods empty), cost 1.37 $ (list-pod-billing).
- Z11 edit test (21:46 UTC, session-c1; coordinator recount from the answer files 21:47, identical): forgetting the 95 sources of
  14 F questions (3.8 % of the store's entries) changed 0/14 F answers as intended and restored 14/14 exactly, weights unchanged
  (sha 18353784… before = after) — but **locality fails**: only 26 of 46 answers outside F stayed identical (0.565 < 0.9) → **H2 fails
  as registered**. Removing entries shifts neighbour sets beyond the edited documents, and greedy decoding amplifies it. Exploratory
  next: do the 20 changed answers differ in wording or in facts (blind pass); then the secondary set on RunPod. Z11 not met.
- Z11 forget share (21:48 UTC, session-c1; coordinator recount from grades0.jsonl f122ce10… + key 21:49, identical): 11 of 14 edited
  answers graded wrong = 0.786 < 0.8 → the forget criterion also fails (by one answer); 2 partial, 1 correct. The three survivors are
  general knowledge or facts that occur in other, unedited documents (correct behaviour of a per-source forget, hypothesis). Controls
  13/14 wrong (they test judge stability, not a contrast — named limit). **H2 fails on locality and forget share**; restore and
  weights pass. Exploratory locality pass (amendment 3, d035dae) running.
- Z11 amendment 3, exploratory (21:49 UTC, per session-c1, not recounted): the 20 answers outside F that changed were already wrong
  before (19 wrong, 1 partial) — 9 changed wording only, 10 changed which wrong facts were invented, 1 got worse (partial → wrong). The
  locality set held no knowledge to lose, so textual identity measured drift among hallucinations. Design lesson for the next round:
  measure locality on questions the store answers correctly and that are not about the forgotten documents (split K-correct questions
  into forget and keep before the forget). H2 stays failed as registered.
- Z9 result (18:55 UTC runs done, reported 21:5x, session-76, branch llm-from-scratch da839e7 / 5800f84; coordinator check of
  wg_analysis.json: 10/10 positive seed differences in each test, W+ 55, p 0.00098): **H-WG1–3 hold** (arm S, Holm) — English held-out
  4-way 0.453 vs chance 0.25; with symbols permuted at test 0.254; German held-out 0.345. Z9 met as registered. Limits: in English
  words score the same as symbols (S−W +0.0075, 7/10 seeds); German leans to symbols (+0.018, 8/10 — a hypothesis for a new prereg);
  trained senses only 0.50; rule heads 14 % vs 9.9 % for a constant. Exploratory: options alone give 0.279, reading adds +0.174.
  Next (user decision): larger inventory + German inflection, or a prereg on the German S>W hint.
- Z11 secondary set (scored 01:01 UTC 23.11, session-c1; coordinator recount 01:0x from the 15 blind grade blocks + key ee4d2025…,
  identical): 297 questions × 5 arms, every arm merged with all 297 ids exactly once (answer sha256 checked against merged.sha256).
  correct/partial/wrong — B 5/17/275, L 42/41/214, K 44/41/212, R 161/80/56, KR 20/64/213. Strict sign tests: **H1s K > B holds**
  (42:3, p 4.3e-10); **H3s KR > R fails** (3:144); K vs L 26:24 (p 0.89, two-sided). Graded scoring gives the same directions
  (K>B 77:12, KR>R 8:204). The primary pattern replicates at n = 297: the token store adds knowledge to the frozen model about as
  much as LoRA does, documents in the prompt (R) beat both by far, and mixing the store into a document-grounded answer (KR) hurts.
  Invented hosts: K 30, L 26, KR 23, B 4, R 2. **A2 (tuned KR\*) incomplete**: the pod was terminated by the provider at 00:59:46
  UTC when the prepaid credit ran out, two minutes after tune_kr started; every secondary answer had been pulled and hash-checked
  before. Pod cost 2.136 $ (list-pod-billing, coordinator read); no pod left (list-pods). Decision: A2 stays incomplete
  (exploratory). Z11 not met (H2 failed in the edit test).
- Z2 binder-G2 g8e (scored 06:35 UTC 23.11, session-72, PREREG_binder_g8e, sr-binder b58581f; RESULT_G8E.json eb5f0d1e…, frozen
  scripts' hashes checked by the session; coordinator recount 06:3x with scipy.stats.wilcoxon over the 40 task medians, identical):
  **H-G1 fails** — statistic 276, p one-sided 0.589; binder fewer on 14, more on 18, tie on 8 tasks. **Z2 missed** (14/40, needed 35).
  H-G2 fails (more seeds solved on 6 vs 5 tasks, p 0.5). Solved runs 295/400 vs gp2 306/400. 20 runs CENSOR (memory: plumbing_dry_taps
  and translation_pivot s0–9 killed at the registered 6 GB twice), newsroom_publishable s1 unsolved after the rerun (clause limit).
  Descriptive: binder wins by orders of magnitude on some kind-c tasks (watch_gear_train 394 vs 13,170 evaluations; craft_fair_clearance
  4 vs 15,100) and loses every kind-a task to gp2's start phase; 3 tasks binder 0/10 where gp2 solves. **Second failed pre-registration
  of binder-G → binder-G ends under the goal rule** (PREREG_binder_g8e l.147). gp2 stays the rule finder. Next per prereg: reference
  reading of the qualifying tasks, classification (i)–(ix), docs/SR_BINDER_G8E.md.
- **2026-11-30 08:32 UTC (corrected: this line first said "~06:30 UTC", an estimate without date -u; the commit time is 08:32:10Z), coordinator (state across goals; numbers recounted by the coordinator unless marked):**
  - Z4: kit38 scored, all three adapters (scores_kit38.json 01c77367…, byte-identical recount). kit39 (copy or prior for an
    authorless statement): H_copy "runs disagree": run 35 copies (13:2, p 0.0074), run 34 at ceiling (40/40 without a source),
    scores_kit39.json 5fb1f6f8…. kit40, the locked evaluation with an independent sampler over five seeds plus the reader+solver
    arm, frozen 5777576a / items 75c758d1; seed 44 training on the 3060.
  - Z7: infrastructure failures are excluded from the router labels (owner decision 29.11; implementation and release pending).
    Z7f (the selection experiment) waits for the Z7c gate and the owner's approvals.
  - Z12 / logic core: CT-S2 seeds 1–2 running on the 3070 since 06:00:07Z. LC step 2 (the from-scratch translator) frozen
    0c1e2daa, data DATA_LC2 a29a40c5…, 3060 night from 20:00Z. LC step 3 (rule induction) frozen 08f32634, running on cpu-host
    (n = 1,425; deviations D1, D2 named).
  - Z13: Z13-3 frozen 780e1303, scorer 466c54d5. The test runs A_sql on 30.11 and A_page on 01.12 (cap 6,000 calls).
  - Codex review: the VI chapter fails (Z7f missing), division of labour passed with rite (round 6), fine-tuning passed with rite
    (round 3). Rulings are in ~/Dev/data/reviews/codex-thesis-20261129/.
- **2026-12-01 12:26:16 UTC (date -u), coordinator session-1f (since 30.11, user decision); numbers recounted by the coordinator unless marked:**
  - Z13: Z13-3 complete and scored once (vi-mcp-z13 c8fab8de, score_z13_3.json fd24afd1…). C1 S_T − A_sql +28.37 [23.49, 33.26],
    139:0; C2 S_T − A_page +26.82 [20.80, 33.20], 129:0; both "beats". "Right" means agreement with the one parser. Paper §5.10
    (vibench-paper 89963f42). Production copy vi-prodcopy-2311 deleted 11:07:52Z after content-free Z7 rows were kept (c7c378da).
  - Z12 / logic core: CT-S2 seeds 0–2 analysed (analysis_seeds012.json 3bbf8ba8…, byte-identical rerun): H1 NOT HELD (seed 0
    reversed, 22 vs 106; seeds 1–2 174 vs 51 and 229 vs 29, descriptive only), H4 HELD, H2/H3 not tested (AMEND1). G:0
    template-3 observation (drops the asked unary, 503/600) is a hypothesis. LC step 2 (analysis_lc2.json c821e733…,
    byte-identical rerun): all four arms FAIL the feasibility gate; natural benefit not shown; no next-step pattern. LC step 3:
    Q-N N 236 vs S 326, d −0.0632, family bootstrap [−0.0838, −0.0428], adopt false; Q-R no effect. Exploration: in all 120
    n ≥ s tasks a needed predicate lay outside N's stage-0 top-3. Follow-up PREREG_STEP3_TIMECAP (df1859f4, amendment 1
    f78251bc, pilot 2 passed 20/20) is generating its locked set. P3 updated (clingo-think 7c424f81; sr-binder 6177faf3, 626f41fd).
  - Z2: L1S3 H-1 fails (fewer 0, more 2, tie 78, p 0.910; result.json 4efe6206…); L1S2 not re-gated. Research 5a493735; user
    approved PREREG_Z2_HY (frozen 4b82cb1e): teacher nights on the shared server from 02.12 23:00Z after Z1; CPU arms running.
  - Z3: resumed by the user 01.12; PREREG_Z3F frozen 2fa313a7; 3070 after Z1.
  - Z1: resumed by the user 01.12 (it was parked 25.11; the "continues" in the table was out of date, corrected); plan
    605d9940 frozen before fresh5 data; 2×2 {8B, large} × {P0, guideline prompt}.
  - Z4: kit40 seeds 44–46 trained (vi-ft-kits e4529af, 923132c); answer passes running on the 3060 since 11:08:56Z.
    FINETUNING_PAPER updated with kit39 and Z11 (9c270bfc).
  - Z7: infrastructure-failure exclusion from router labels decided 29.11 but NOT implemented (no commit on any branch since
    28.11; vi-mcp-86 silent since 29.11); 84's review cannot run; no release or deploy possible. Rows 14 and 25 of the
    examiner artifact are reproducible (1bbe930f…).
  - vi-bench B10 (VI chapter, no Z block): LoCoMo memory − full context −0.0941 [−0.1127, −0.0757]; LongMemEval 53 vs 54;
    full context sends ~35× the memory's tokens, computes ~1.05× with the prompt cache.
  - Coordinator errors named: the reranker night window 30.11/01.12 lapsed because a relay waited behind a user question
    (re-approved for 01./02.12); several estimated times in VI status titles, corrected there.
- **2026-12-02 00:40:24 UTC (date -u), coordinator session-1f; numbers recounted by the coordinator unless marked:**
  - Z4: kit40 complete. All 10 answer passes on the 3060 exit 0 (vi-ft-kits dc9e5404, SHA256SUMS 4a91b06a…, 23/23).
    Scored with the frozen score_k40.py (4573f6cc…); record run 1 deedb728…. Coordinator recount aa7a1785…: only the 20
    timing leaves differ. A1 literal **seed-dependent** (4 of 5 ≥ 136/160: 139, 158, 159, 119, 159). A2: F2 seed-dependent
    (3/5); F1, F3, F4 show no effect. B1 not decided on L and H; on H one seed is worse with the solver (35-S43 140 vs 128,
    Holm p 0.015). B2 reader+solver cheaper in 5 of 5 (tokens 0.225–0.229, latency 0.235–0.273). RESULTS_kit40 bbb28d0f;
    FINETUNING_PAPER §5.38 / F10 (vi-mcp-router built-for 84654342); UEBERBLICK §7k 31fce4c9. Validity check:
    solver_error = 0 in every cell. Without clingo the scorer exits 0 and scores arm 2 0/160. A refusal in the next scorer
    version is on the open list. Post-result research (RESEARCH_kit40_after) is running. Adapter upload and push wait for
    the user.
  - Z2: CPU arms done. gp2 U: 398 result files, 312 solved, 14.85 h. TB: 399, 328 solved, 6.59 h. Three censored cells as
    reported (exit 137 / 124). Teacher nights from 02.12 23:00Z after strand 60's release.
  - Z3: Z3-F f:2 exit 0 (7,163.8 s); f:3 running since 20:55:26Z.
  - Z1: L cells on /qwen27b since 23:02:34Z, stop 05:30Z.
  - vi-bench B10 (VI chapter): the F3 reranker load test shows load-dependent order changes. Alone: 0/50. Under 2 load loops:
    50/50, top-10 set 25/50. Baseline: 1/5. vi-bench 7eb6e4f. Batch invariance is a hypothesis, not tested for llama.cpp.
    Three follow-up proposals wait for the user.
  - Z13 / sep-guard: arm V attempt 4 on the vector-hash fix 434ee189 PASSED; 0.76.0 with vector-hash waits for the user's
    release OK in the vi-mcp session.
- **2026-12-02 01:47:11 UTC (date -u), coordinator session-1f; recounted by the coordinator:**
  - Z1 step 1: L cells STOP 01:39:10Z, 213/213 each, 0 errors; slot checks busy 829 of 1,323 (L-P0) and 19 of 513 (L-P1).
    Frozen rule: **NO-GO, outcome 4** ("reading gap not closed by size or prompt"): coverage 32.8 / 31.0 / 32.8 / 32.8 %, best
    estimated EM 79.28 % (8-P0) < 80 %. Recount: teacher and result shas match, `eval_step1.py decide` at d7f660cd gives the
    same outcome. Post hoc (one annotator, after the outcome): 28 of the 58 base-set facts are not stated in the text;
    on stated + inferable facts every cell covers 60–63 %, so in substance outcome 3 (conversion, not reading) — the frozen
    outcome stands; step 0b's 16/42 is marked questionable. RESULT_Z1_step1 d7f660cd (symbolic-regression). Three proposals
    (blind second annotation, corrected coverage definition, no-GPU conversion diagnosis) wait for the user.
  - Z3: **Z3-F complete, goal Z3 met** with programs as output. All 5 seeds exit 0 (f:4 STOP 01:35:16Z). H-F1 testCFN 1.0 on
    5/5 vs qb60 0.726, MWU U 25, p 0.0040; H-F2 testI 0.9997 vs 0.916, CI [0.045, 0.148]. Per-seed minima testI 0.9983,
    testCFN 1.0. Coordinator rerun of analyze_z3f.py: sha 72fc18fc… = both peer runs. Limit (hypothesis): the model
    transcribes rule clauses, clingo derives; testD (depth 4–5) weakest, 0.920–0.997. RESULT_Z3F 19ca72b5 (sr-binder).
    Post-result research asked of strand 57.
  - Z2: teacher nights start only after strand 60's direct "B11 done", inside 23:00–05:30Z, one request in flight.
