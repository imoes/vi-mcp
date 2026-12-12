# PLAN Z1: where the chain questions still fail once S is in (08.12.2026, CPU)

Committed before the count on fresh4 to fresh6. Asked for by the coordinator. A count by code on spent sets; chain_errors.py was developed on fresh3 only.

- **Questions:** every compositional and inference question that configuration S gets wrong or leaves empty: 150 and 107 of 300 each.
- **Classes:** exactly one per question, the first that applies, as listed in chain_errors.py: unsupported (SAFE's noise list), goal, shape, form, hop1 none, hop1 wrong, hop2 none,
  hop2 wrong, join, several.
- **The coordinator's four questions:** wrong first hop = hop1 none + hop1 wrong; wrong second hop = hop2 none + hop2 wrong; a name that does not join = join; unsupported gold =
  unsupported. SAFE's list undercounts (on fresh6 it has 17 of the 36 the hand read calls "not in the text"), so fresh6's hand labels are tabulated inside each class.
- **Beside each class:** empty answers; second fact read right although hop 1 fails; plan B's cached answer to the failing hop.

**Seen before:** fresh3, 91 questions: hop2 wrong 28, form 20, hop1 wrong 14, unsupported 13, join 5, several 4, hop2 none 3, hop1 none 2, goal 2.

**Prediction (estimate, of 257):** second hop 90, form 55, first hop 45, unsupported 45, join 10, several 8, goal 4. In most first-hop failures the second fact is read right.

**Use:** the next idea goes to the largest class in which the text supports the answer and a reader that is not ours already gets it right. If no class has at least 25 such
questions (2 points of 1,200), no single further idea can matter much, and I say so.
