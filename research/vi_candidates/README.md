# Full-catalog candidate replay

Use the repository root on PYTHONPATH with Clingo installed. Run
`python research/vi_candidates/check.py` and `sha256sum -c research/vi_candidates/plan.sha256`.
Initialize VI logic with an isolated database. Pass only already authorized, active rows to
`index.retrieve`, which builds batch-specific postings for the question vocabulary.
The generator returns BM25 and symbolic (page, object) lists per query.
The symbolic score adds field matches and multipliers for action agreement and the Clingo-derived
coverage plus first-line conjunction. No query labels or generated questions are indexed.
`extra.supplement` accepts original page IDs and these two lists. It returns new hits in alternating
order, symbolic first. The additional list is separate from the original output.
The retrospective evaluation uses `identity.align` only for grading. It requires the complete numeric
page token, the same page and space tags and one unambiguous active page. It does not infer content equality.

## Development evidence

197,322 active shared/internal insights, rules and images, 196,056 page groups. Original lists have
30 objects, possibly fewer distinct pages. Grade first occurrence of a page. Two invalid rows excluded.
139 requests represent 68 targets. Original keys missed 65 requests from 31 pages. All 31 have
unambiguous successors under the matching rule. 56 of those 65 requests already retrieved that page.
The 139 aliases were checked against a second implementation. Historical rankings, development
references and snapshot are from different dates. This is exploratory and has no independent test.

| Method | First | Four | First 30 | Available |
|---|---:|---:|---:|---:|
| Original keys, historical search | 58 | 71 | 74 | 74 |
| Aligned historical search | 101 | 124 | 130 | 130 |
| Full text | 79 | 101 | 118 | 118 |
| Symbolic and text | 81 | 99 | 122 | 122 |
| Historical + symbolic rank fusion | 91 | 121 | 133 | 135 |
| Historical + text rank fusion | 93 | 122 | 131 | 134 |

The main comparison gained one and lost four at four. The symbolic list alone found five
of the nine missing targets (ranks 2, 6, 28, 3, 1). The text list found four (2, 21, 23, 23).
The post-hoc supplement reached the seven additional targets at extra positions 1, 1, 2, 9, 17, 18, 19.
At 2, 8, 16 and 30 extra slots the available counts were 133, 133, 134 and 137.
Neither the original first four nor the original first hit changes in this variant.
No benefit to answer quality was tested.

Private replay evidence SHA-256

```text
6e12157c26e5afd52cfb8cda79a881899298d267e7a01dcf43d82baaf23c35f6  new.json
dedd01ea40c67bc98d28ea85d96d1e6b6956a1fa4c2bd956645482aab3533231  ranks.json
a2883b6f12b6b616113fd5a45b4bfa5ea6d3bdfa6b3f99c4579257ca40e6e382  align.py
fd6230cd1706743b2f6ef872b86f5a4f339ed8d3ced669a33321522abd3aaab9  measure_new.py
a27686976ef3cbf54e779ec5ee230c2cdb1852e62d2f5ff0c576f409dc21ee78  supplement.py
36168035266a4120489e4883fae6d7faeea51b7d7440054ecdae5868802a458c  search.py
24745992e28752084a51618025df52d3224bb57a3a674b992308afa0763703d9  dump.py
3650ae8368384c4071effc74041d09acecb1bbe973480fdaf304ca702b7f58d8  validate.py
```
