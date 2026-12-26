# Applying role features to historical VI results

**Correction.** Development page keys below are historical. See [the aligned recount](../vi_candidates/README.md) and PAPER §4.22 for corrected scores.

Offline only. Run `python research/vi_roles/check.py` from the repository root with PYTHONPATH set
to the repository root and the VI dependencies including clingo installed. The check uses temporary
SQLite, validates all 29 policies over 128 binary inputs, the object dialect and the preview.

In an isolated VI with a database already open, initialize once and pass only already authorized hits.

```python
from research.vi_roles.preview import previewer
from vi_mcp.evaluation import group_of

preview = previewer()
by_object = preview(query, visible_objects)
by_page = preview(query, visible_objects, group_of)
```

Features come from existing tags and text. No raw text is interpolated into a program. Clingo derives
the truth table for the chosen conjunction. Python applies that table to the hit list. In page mode,
any chunk in the supplied results can supply evidence for its page. Only the first four distinct pages
can be promoted, with the original first chunk representing each page. This preserves the first four
distinct pages but may change the first four raw chunks. There is no live hook.

## Counts

Of 415 logged search groups, 131 had missing grades, 1 was a singleton, 50 had unavailable or ineligible
objects, and 5 repeated a normalized query. The 228 retained groups were sorted by search time.
A hit means a list-judge grade of 2 or 3. Development queries instead use exact source page identity.
Two invalid development rows are excluded. Existing recorded page groups supply the scoring keys.
Feature extraction covered 3,666 distinct active internal or shared objects across both evaluations
and screening. Eight objects in development rankings lacked eligible features and participated
as ordinary unmarked candidates. Rankings and snapshot dates differ. No historical text consistency
or independence of the two collections is assumed.

| Group | n | Baseline 1/4 | Learned 1/4 | Raw overlap 1/4 | Restricted preview 1/4 |
|---|---:|---:|---:|---:|---:|
| Fit | 152 | 58/96 | 68/95 | 70/95 | unmeasured |
| Later | 76 | 28/38 | 31/38 | 31/36 | 31/38 |
| Questions | 70 | 32/36 | 32/36 | 22/30 | 32/36 |
| Keywords | 69 | 26/35 | 27/34 | 25/33 | 28/35 |

Restricted preview first-place transitions, in order both wrong, both right, gain, loss:
later 45/28/3/0, questions 38/32/0/0, keywords 41/26/2/0. First position changed 13/0/8 times.
Semantic-only policy selected entity overlap on fit and reached 23/37 on later and 34/65 on development.
The preview and semantic-only ablation were added after seeing the primary results.
The raw overlap control sorts by descending shared distinct word count with stable ties.
No private text, query, object identifier, or database is part of this directory.

Local evidence SHA-256

```text
23b36b5a074e8cc280f2dbf849a51497efed204421443d0140a91f546223150f  results.json
5a53a2ba4aa35fae842c37ab34c44d69172c3a1d3399ed0bd86e6176b2f881f2  eval_roles.py
6ab0232f4a515b1da940b256f10cf0c7f2ff364ded62d3d8edbb564c8a4a1817  control.py
faa8e72aee921e1239f025c1247256fadf9038c0e93b2c3c23f799b7c791155c  replay.py
652ba331a82c849a70caa7800d450545088228e9e11afef88b583a0a6e408f5b  replay.log
```
