# PROTOCOL Z1 plan B: hand check of the training rows, and clean rows for the threshold (08.12.2026)

Frozen by commit before any label. No model of ours runs. Asked for by the coordinator.

- **Rows:** 100 of train.jsonl (50 stated, 25 hard, 15 easy, 10 wrong-paragraph negatives) and 300 of held.jsonl at random, seed "z1-planb-check-2026-12-08", shuffled together.
- **Readers:** B and C, both fresh opus agents, both blind: they get question and paragraph only, no label, no kind, not each other's answers. Each half of the rows goes to its own agent, so four agents in
  four directories. Both readers are Claude models.
- **Task:** answer the question from the paragraph alone with the exact words, every correct value if there are several, or "not stated".
- **Agreement:** both "not stated", or a shared value (the words of one contain the other's).
- **Label error,** on rows where the readers agree: our label is "not stated" and theirs is not, or the reverse, or no shared value.

## What follows
- **Training rows:** above 10 % label error on the 100, the rules are repaired before training.
- **Threshold τ:** set only on the held-out rows both readers agree on, against *their* values, not ours: the smallest margin over "no answer" at which at least 98 % of the trained reader's answers are right.
- **If no margin with at least 30 answers reaches 98 %: outcome NO-TAU.** Reported as such. A trained then does not exist, and the gate goes on to S trained.
