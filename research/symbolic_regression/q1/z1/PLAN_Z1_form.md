# PLAN Z1: choose the answer's written form, learned from TRAIN (08.12.2026, CPU)

Committed before the rule is applied to any spent set. Asked for by the coordinator. The largest error class code could still fix: 23 of fresh6's 111 errors name the
right entity in another form.

- **Idea:** among the forms of a name that stand letter for letter in the paragraph, take the one the gold answers usually have. Nothing is rewritten.
- **Forms:** with or without leading titles ("Prince"), with the first 0, 1, 2 … tails ("of X", ", X"). Nothing is split inside a name (form_choice.family).
- **Learned from 2Wiki TRAIN only,** without any DEV or TEST paragraph: 4,219 mentions with more than one form, a fifth of the paragraphs held out. Label:
  would the official scorer accept the form (gold or Wikidata alias)? Logistic regression over the relation, the words cut off or kept, and the neighbours.
- **On the 834 held-out TRAIN mentions:** the chosen form is accepted in 86.3 %; always the shortest 60.9 %, always the longest 51.0 %.
- **Threshold:** the smallest at which at most 1 % of accepted forms would be spoiled: 0.55 (0.55 % spoiled, 47.8 % of unaccepted ones repaired).
- **Applied to** compositional and inference answers, not dates, countries or occupations.

## Stop rule, for configuration S on fresh3 to fresh6 (1,600 spent questions)
| result | decision |
|---|---|
| net gain ≥ 12 **and** at most one third as many lost as gained | the form rule goes into the fresh test as a further line |
| otherwise | dropped; no second version is tuned on these sets |

Reported for L too. Nothing is changed after the count.

**Prediction (estimate):** 20 gained, 5 lost. The TRAIN figures will not carry over fully: there the mention is the gold's own, here it is whatever the readers wrote.

**Seen before:** I have read fresh6's form errors and some of fresh5's, so the kinds of tails and titles in the code are informed by them; the weights are not.
59a7cd9e3b1e2f3b12a652cbdcec3a974b1779ac434d338748fecf6aa1fb8560  form_choice.py
d905cd92deb40808087da0b32356df61ded54cba658246968c92f7b288e7c75f  form_apply.py
071d7fe901bba5f391d9af75ded68dfc4eb287369b7a74d778fa929db699512e  form.pt

Technical fix before any count: form_apply.py crashed on the first comparison question (it looked up a last relation there); those questions now return unchanged, as the
plan says. New sha256: 9506bd6fbc5b03413969e353f2f0b7eaa3e82c8b0e0844cdbe39a2539456ef60
