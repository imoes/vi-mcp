# RESEARCH Z1: checking the bridge person between two hops (10.12.2026)

Mandate: the user's decision for Z1, "recherchieren, Wissen aufbauen und umsetzen", relayed by the coordinator on 10.12.2026. **The open gap:** the question-aware reader passes its gate, but control (a) fails (RESULT_Z1_qread.md §3). When the bridge person is renamed in paragraph 1, 21 of 32 questions keep the old answer.

## Sources and reading depth
- **The literature** was read by a research agent (opus) on 10.12.2026. Its full note, with every source, is kept outside the repository in the user's research notes under "Brückenperson prüfen" (bridge_identity.md).
- **Reading depth:**
  - [T] = read in the paper's own table or section;
  - [T†] = read in full text by a helper agent of that agent, not re-read;
  - [M] = the agent's own count on 2Wiki dev with bridge_research/chk*.py (not checked by hand).
  Everything below that I did not count myself is quoted from that note.
- **My counts** are in RESULT_Z1_bridge_dev.md: plan 97883077, code qread_own.py and qread_own_alias.py.

## 1. What published systems do
- **Nobody lets the model decide the bridge identity alone. Where it is guarded, structure guards it:**
  - **Link families:** a hyperlink or title lookup fixes the hop-2 candidates. Examples: PathRetriever https://arxiv.org/abs/1911.10470 §3.1.1 [T†]; HGN https://arxiv.org/abs/1911.03631 §3.1 [T†]; Cognitive Graph https://arxiv.org/abs/1905.05460 Alg. 1 [T†].
  - **Substitution families:** the hop-1 answer is written into the hop-2 question. Examples: DecompRC https://arxiv.org/abs/1906.02916 Alg. 1 [T†]; Self-Ask https://arxiv.org/abs/2210.03350 [T†].
  - **Concatenation readers** have no guard. Examples: Beam Retrieval, BiDAF-type readers.
- **No LLM-to-logic pipeline that was read checks identity.** Examples: Logic-LM, STAR, Yang et al. 2023 https://arxiv.org/abs/2307.07696 [T†]. Constants are the strings the model writes, and the join is string equality. **That is our design, and it has our hole.**
- **The one published broken-bridge test** is Jiang & Bansal 2019, https://arxiv.org/abs/1906.07132, Tables 1–3 [T]. It is on HotpotQA, with LSTM readers.
  - They add a copy of paragraph 2 with a fake answer and cut its link to paragraph 1.
  - Readers trained normally lose 9 to 16 EM points.
  - Adversarial training wins back 6 to 15 points on the attacked set, at −2.0 to +0.7 on the normal set.
- **Decomposition closes most of that gap without adversarial training.** RoBERTa-large baseline 77.0 → 65.2 F1 on the attacked set; ONUS 76.2, DecompRC 76.3. Source: https://arxiv.org/abs/2002.09758 Table 1 [T].
- **Why our reader copies.** Guo et al. 2025, https://arxiv.org/abs/2502.13913 Table 1 [T]: *(Correction 10.12.2026: the models in Table 1 are pretrained base models evaluated in context, and the values are first-token probabilities of the end entity, not accuracies; §2.2, full text re-read. The paper says nothing about models trained on single chains. The link to our reader below is our inference.)*
  - With one distracting chain in context, Llama2-7B is at chance on the right end entity (0.41 at K = 2).
  - After 1,000 fine-tuning prompts with one distractor it reaches 1.00.

  Our reader trained only with the one hop-2 paragraph (K = 1), where taking the only birthplace paragraph is always right. **Inference:** it never had to compare names.
- **Gaps of the literature:**
  - no broken-bridge test on 2Wiki;
  - no bridge-verification step with its own ablation;
  - no generative model at or below 1B measured on such a test.

## 2. What 2Wiki itself allows ([M], 5,236 dev compositional questions)
- Paragraph 2's title (normalised) stands in paragraph 1's text in 93.6 %. With 2Wiki's Wikidata aliases it is 99.7 %; only the surname is there in 0.2 %.
- The bridge string of the evidence triple equals paragraph 2's title in 82.5 %. After normalising it is 90.2 %; with aliases 99.2 %.
- **So an identity check through titles is almost free on the data side, if names of the same entity are known.** Without aliases, 6 to 10 % of links would not be recognised.

## 3. What I measured on our reader (spent sets, development; RESULT_Z1_bridge_dev.md)
| rule | right of 1,000 spent chain questions | control (a) old answer | control (c) old answer |
|---|---|---|---|
| N today | 660 | 21 of 32 | 22 of 47 |
| **OWN**: a fact counts only if its subject binds to exactly one paragraph title and its object stands in that paragraph | 641 | **0 of 32** | **0 of 46** |
| OWN, binding without string similarity (post hoc) | 639 | 0 of 30 | 0 of 44 |
| OWN + 2Wiki aliases (**oracle**: the title-to-entity map is answer metadata) | **653** | 0 of 32 | 0 of 46 |

- **The check does what the link families do, and it removes the failure completely.**
- **Its price is names, not identities.** The model writes "Charles Vane" where the title says "Charles Vane, 3rd Marquess of Londonderry", or "Prince Albert of Saxe-Coburg and Gotha" for "Albert, Prince Consort".
- **Real aliases would win back about 12 of the 19 lost answers** (oracle bound).

## 4. Levers, ranked
| rank | lever | cost | evidence |
|---|---|---|---|
| **1** | **OWN + an alias table from Wikidata by paragraph title** (input side: titles only, no answers). Aliases only bind and ground; they never become answers. Single-word aliases never ground (surname guard). | code; one table built once | mechanism: link families [T†]; data side 99.2–99.7 % [M]; our counts: 641 → bound 653 |
| 2 | Text-link guard: paragraph 2's title or alias must stand in paragraph 1 (no surname fallback) | code | [M] 99.7 % with aliases; tests the text, not the reader |
| 3 | Training rows with a broken bridge or a rival paragraph 2 (K = 2) | training | Jiang & Bansal [T], Guo et al. [T]; nothing at ≤ 1B generative |
| 4 | Ask hop 2 with the bound name (per-fact extractive reader with "not stated") | code + existing reader | decomposition 65.2 → 76 F1 [T]; still needs rank 1 |

**Recommendation:** rank 1 first, under the project rule "code before model". Rank 3 only if rank 1 fails on new material, or for text without titles (Z8, real documents).

## 5. Z8 (own RAG on 2Wiki): does the lever serve it, and what is its next step?
- **Z8's gap is the same failure class.** RAG-1c (sym-rag 5b6f5a3) has the reader-guided hop at 61.5 % against 66.0 % with the gold paragraphs (fresh2, 400 questions). On 22.11. the loss was traced to true facts about *other* entities in retrieved non-gold paragraphs competing in the solver (sym-rag PLAN.md, "Next lever for Z8").
  - Earlier, RAG-1 had 65.75 % against 70.75 % with gold paragraphs on its own set.
- **The lever serves Z8 by its mechanism.** In a retrieved pool, a chain may go from fact 1 to a paragraph only through a unique, identity-checked binding (title or alias, never surname alone). That is the symbolic form of a link constraint, and it is exactly the "connectedness filter" planned for Z8 on 22.11., made stricter.
  - Z8's reader is question-blind and reads per paragraph, so every fact already knows its paragraph. Only the binding between hops is new.
- **Z8's next step (proposal, not run):** count the identity-checked filter on the spent RAG-1c pool reads, by code on the CPU, with a plan frozen first. Arms: HOP@4 against HOP@4 + filter, with ORACLE as reference. If it closes part of the 4.5 points, pre-register it on a new pool, which needs GPU reads of the pool.
  - **The rival-paragraph control** of the Z1 draft (DRAFT_PREREG_Z1_bridge.md, control d2) is Z8's situation in miniature. Its result is the first evidence for Z8 too.

## 6. Gaps
- No real (non-oracle) alias table exists yet. The pipeline's lexicon holds places only.
- It is not checked whether Wikidata gives aliases by English Wikipedia title for these paragraphs. **Hypothesis**, to be counted in the draft's stage 0.
- All numbers here are on spent sets or on 2Wiki dev without our reader. Nothing is confirmed on new material.
