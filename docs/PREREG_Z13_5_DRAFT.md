# PREREG Z13-5 (DRAFT, not frozen): a model-free image alias in the goal step's offer

**Status: NOT RUN, SUPERSEDED BY Z13-6** (coordinator, relayed 04.12.2026 23:04:15Z date -u: keep apart, do not merge; left-out
image tags are a named limit of Z13-6, PREREG_Z13_6_DRAFT.md §8). The text below is unchanged.

**Former status: DRAFT, revision 2** (coordinator's answers to O1–O4 worked in, 04.12.2026 after 08:49:15Z date -u). Written 04.12.2026 by the Z13 strand (40) on the user's decision "alias als eigenen test vorbereiten", relayed by
the coordinator (received 08:43:05Z date -u). The coordinator checks before any freeze. Nothing has run except the gazetteer count in
§2 (no question data). Z13-4's questions, labels and outputs are not used for this design and will not be: the only thing taken from
Z13-4 is the reason for this test (stage-2 part 4: image names in fresh questions are shortened; counts only).

## 1 Question

Does a model-free alias for Docker image names in the goal step's offer let the stage-A translator write the right atom for
questions that name an image in a shortened form, **without** adding wrong goals?

## 2 The gazetteer, counted (scripts/z13_5_alias_count.py on the frozen Z13 kb 0dd7f508…, no questions)

553 images. Alias forms of an image (each only when it differs from the full name): `full_no_tag` (tag removed), `last_tag` (last
path segment with tag), `last_no_tag` (last path segment without tag).

| form | images whose form is unique | family sizes (images sharing one form) |
|---|---|---|
| full_no_tag | 253 | 1: 253, 2: 21, 3: 29, 4: 33, up to 11 |
| last_tag | 534 | 1: 534, 2: 8, 3: 1 |
| last_no_tag | 214 | 1: 214, 2: 27, 3: 16, 4: 46, up to 17 |

- Alias candidates over all forms: 891. Kept by the rule of §3: 707. Dropped: ambiguous 170, colliding with a unit or host/guest name
  8, equal to another image's full name 3, shorter than 4 characters 3.
- Images reachable through at least one kept alias: **435 of 553**; 53 images have no form other than their full name.
- **The central point:** the most natural short form (`last_no_tag`, e.g. a bare image name) is unique for only 214 images. Many
  images exist in several tags; a question naming the bare name then names a *family*, not one image.

## 3 The alias rule (fixed before any question exists)

- For every gazetteer image, the three forms of §2. An alias is kept iff it names exactly one image (case-insensitive, over all forms
  of all images), has at least 4 characters, is not a unit or host/guest name, and is not another image's full name.
- **Offer:** where the pinned offer (`inventory_rules.mentioned`) finds a whole gazetteer image in the question, nothing changes.
  Additionally, a kept alias that occurs in the question as a whole word (the same word rule as `mentioned`, case-insensitive) offers
  its one full image name. The grammar still writes only full gazetteer names, so every atom stays checkable by the type check.
- **Families are not offered.** A bare name shared by several tags offers nothing (as today). Whether a family should map to a
  family-level goal is a different change to the rules (a new atom or an image-family relation in rules/inventory.lp) and is **out of
  scope** here (open point O1).
- Code: in vi-logic-path by session-86, with tests, pinned before any arm runs; the default offer of stage A stays unchanged unless
  the user decides otherwise after this test.

## 4 Questions (new set; never Z13-4's)

- Writers, brief and checks as in PREREG_Z13_4 §3.2 and Appendix A (fresh subagents, no template, no Z13 item or output), new seeds
  `z13-5/…`. The brief is unchanged: it does not ask writers to shorten names, so shortening stays the writers' own choice.
- Classes (sized by O4, see §6): **test** with_image 200, node_os 200, near8 (image-like near misses) 60, and 60 control items of the
  other five types (12 each), so that a spurious alias match elsewhere can show up: 520 items. **Dev** in the same proportions, 130
  items. 650 items in all, half de and half en in every class.
- Expected answerable test items (Schätzung from Z13-4's image classes, 106 of 120 answerable, and the controls): about 380; family
  names that the labeller sends to `goal(none)` lower it. If the frozen gold has fewer than 299 answerable test items, the result is
  NOT DECIDED (§6), never re-sized after the gold is seen.
- Image draw: stratified by the image's alias situation (unique `last_no_tag`; unique only in a longer form; family-only; no alias),
  so the result can be reported per stratum.
- **Split:** images are split 20 / 80 into dev and test before writing (seed `z13-5/split`), so dev and test share no image. Dev
  (130 items) may be read, to debug the alias code; test (520 items) is not opened before its run. The decision uses test only.
- Gold: labeller and adjudicator exactly as in PREREG_Z13_4 §3.3 and Appendices B–C; they do not see the alias rule. Under Appendix B a
  name that matches more than one gazetteer entry gets `goal(none)`; whether a shortened name "matches" is the labeller's judgement,
  not the alias rule's (so the gold does not confirm the rule by construction).

## 5 Arms (paired, same questions, same model, same day)

| arm | offer | role |
|---|---|---|
| L0 | pinned stage-A offer (as Z13-4 arm L, c7f0bfd5 or its successor without the alias) | baseline |
| LA | L0 + the alias of §3 | treatment |
| P0 / PA | the template parser with each offer | descriptive |

Same runner as Z13-4 (GBNF per question, ≤ 3 rounds, temperature 0, thinking off, no max_tokens / n_predict, 1 request in flight,
/slots logged). **Model and window: set after the Z13-4 arm-L result (O3, coordinator)**, because that result informs the arm choice.
Estimate (Schätzung): 2 × 520 test + 2 × 130 dev items, ≤ 3 calls each, about 1,300–3,900 calls.

## 6 Measures and decision (test split)

- **Primary:** exact share on answerable test items, LA vs L0, exact one-sided McNemar on the discordant pairs (α 0.05).
- **Safety condition (O4: the test carries its own bound):** LA's one-sided 95 % Clopper–Pearson upper bound of the wrong-goal rate
  over **all** test items is ≤ 1 %, as in Z13-4. At n = 520: 0 wrong → 0.57 %, 1 → 0.91 %, 2 → 1.21 %; so at most one wrong goal.
- **Decision:** ALIAS PASSES iff a ≥ 299 answerable test items, the McNemar test holds, and LA's bound is ≤ 1 %. ALIAS FAILS iff
  a ≥ 299 and either does not hold. NOT DECIDED iff a < 299 or an arm is incomplete. The outcome only informs; changing stage A's
  offer stays a user decision.
- Descriptive: per stratum of §4, per language; wrong goals of LA that come from an alias match; P0 vs PA.

## 7 Limits (named in advance)

- **Families are out of scope (O1, coordinator).** A bare name shared by several tags gets no offer, and its gold is `goal(none)` under
  Appendix B; a family goal would be a separate change to the rules and its own test. The gain is bounded by the share of shortened
  names that are unique.
- Writers are models; whether real searches shorten names the same way is not known.
- Old facts (kb of 27.11.2026); a new image or tag can turn a unique alias into a family.
- Collisions are checked against this kb's units and names only, not against ordinary words of a question.

## 8 Answers to the open points (coordinator, 04.12.2026)

- **O1** families: out of scope, named as a limit (§7).
- **O2** follows from O4: 520 test + 130 dev items (§4).
- **O3** model and window: after the Z13-4 arm-L result.
- **O4** yes: the test is sized for its own ≤ 1 % bound with a ≥ 299 answerable test items (§6).

Freeze only after the coordinator has checked this revision.
