# PREREG kit40, item amendment, addendum 1 (30.11.2026)

This addendum belongs to [PREREG_kit40_ITEMS.md](PREREG_kit40_ITEMS.md) (75c758d1). It changes no rule, item or hash. No kit40
answer exists yet.

**Classification of the sampler's temporary hash file: deviation, no information inflow, items kept.**

- **What happened.** The prereg ("independent sampler", step 3) requires 0 accesses outside the agent's directory. The sampler
  agent ran three commands on one file in the session scratchpad, outside its directory: it wrote the file, read it, then deleted
  it. The file held only the sha256 of the agent's own four outputs, and the agent used it to compare two runs. It reported this
  itself.
- **Classification.** The coordinator made it on 30.11.2026, after recounting the amendment.
  - The rule is broken literally. The count of accesses outside the directory is 3, not 0.
  - Nothing from outside the directory entered the agent: the file did not exist before the agent wrote it, and it held only the
    agent's own hashes.
  - The items are kept, unchanged.
- **Where it is recorded.** RESULTS_kit40 repeats this classification in its run record, in the same words.
