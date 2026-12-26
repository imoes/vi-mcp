# Selecting four pages with Qwen4

This is an offline replay of historical search results. The server never calls this module.
The main comparison was specified in [PLAN.md](PLAN.md) before the model run.
[Paper §4.24](../../../docs/PAPER.md#qwen4-page-selection) gives the interpretation.

## Observed results

| Policy | First hit | Top-four hits | Gains / losses at four |
|---|---:|---:|---:|
| Historical order | 101 | 124 | — |
| Qwen4 | 90 | 114 | 4 / 14 |
| Preserve three | 101 | 125 | 3 / 2 |

Across 139 requests we supplied 7,427 excerpts and used 363,482 tokens.
All choices were distinct and in range. The second policy reuses the first response.
The baseline is the corrected §4.23 page ranking. No live behavior changed.

## How to recount

From the repository root, run the following commands. The first two need no model or private files.
The tests use pytest.

```sh
sha256sum -c research/vi_candidates/qwen/protocol.sha256
python research/vi_candidates/qwen/score.py
python -m pytest -q research/vi_candidates/qwen/test_selection.py
```

[Counts](counts.json) are shuffled per-query measurements. A local group number associates
requests for the same target in the paired test. A rank of 999 marks an absent target.
The fields baseline and eligible give the historical and merged ranks respectively.
The fields selected and keep3 give the ranks in the two outputs. Only the local model received
the query and excerpts. The recount needs no question text, source IDs, model weights or credentials.

The paired test flips each target page's total change in top-four hits as a unit.
It counts sign assignments with absolute total at least as large as observed.
This permits multiple phrasings per page. Independence between pages is an assumption.
Both the page mapping and the development set have been examined in earlier experiments.

## Replay with an authorized snapshot

Use [replay.py](replay.py) with lists of (page, object) pairs in historical, lexical and symbolic order.
The caller supplies a map from eligible object IDs to text and a previously recorded response.
Replay reads that record locally. It opens no connection and invokes no model.
The recorded run used Qwen4-35B-A3B, temperature zero, seed 42, thinking disabled and no tools.
A local label denotes one excerpt. No label carries a database identifier.
Keep unauthorized text out of the replay. Keep reference mapping in the scorer.

The first eligible chunk represents a page. An excerpt contains at most 144 characters after whitespace
normalization. A stable merge puts the eligible historical pages first and adds up to 30 distinct pages
from alternating symbolic and lexical lists. The grammar restricts each of the four positions to the
visible range. Repeated positions are counted and filled from the front of the supplied list.
An invalid or incomplete response raises an error. The second policy retains three leading eligible
pages and picks the first model suggestion outside them. It reuses the same model response.

The budget covers reported input and output tokens. Building the index and the cost of the original
search are excluded. The short excerpts and supplied order may affect the choices. No free-text answers
were generated. Recounting the supplied measurements cannot establish performance on fresh searches.
