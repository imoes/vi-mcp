# PREREG_CT_Z12_L1 — Amendment 2b withdrawn

**Written:** 2026-12-04 21:01:42 UTC (date -u). **Withdraws:** PREREG_CT_Z12_L1_AMEND2B.md (sha a677c0287c75648f1e2989b5d15d8c9d7d9fd44867be4da96b8fc0023b52c966,
commit f1b7aef9).

- **Decision:** the user declined the external GPT author. The coordinator relayed it (user decision at 21:01:09Z date -u, in the
  coordinator's window), quoted verbatim: "Passt schon du hast genug Fragen. Du brauchst kein Codex".
- **State at withdrawal:**
  - no GPT wording was generated;
  - no Codex sign-in was started; no token exists on this host (checked at 2026-12-04 21:01:42 UTC: the token file is absent);
  - the chatgpt-codex-api skill was not called for Z12;
  - no a2b/ work directory exists.
- **Consequences:**
  - dataW/testD7F4G.jsonl will not exist. dataW holds only testD7F4W.jsonl (DATA_Z12_L1_A2.sha256 unchanged).
  - The A2 check (Amendment 2, with the 2a filter fix) is the Claude set only: testD7F4W, built from a2/kept.json
    (sha 9ae38732100e61b2c9ffd8ceda7bce93f196f414b1a8b52b159a276b9c58ab28).
  - The 2b claim rule ("generalises to independently written wordings" needs both sets) falls away. Amendment 2 §8 applies to the
    Claude set alone.
  - z12_l1_a2b_gpt.py and the --set gpt branch of z12_l1_a2.py stay in the repository, unused, so the frozen hashes stay valid.
  - The A2 eval runs as confirmed: Sun 06.12, after the coordinator's recount of the full run, order GR:0 GR:1 GR:2 D:0 D:1 D:2.
- **Named limit for the result:** one model family wrote, filtered and verified the wordings. One blind verifier passed 189/189; 30
  were hand-checked. A Claude-written wording that a Claude adapter reads well may share phrasing habits that an independent author
  would not; this check cannot rule that out.
