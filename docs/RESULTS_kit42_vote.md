# kit42 vote: results

**Decision by the frozen rule: the eight readers' vote gets 69 of 160 items of N exactly right (95 % interval 56.5–81.9). That is below 110:
"most readers make the remaining errors together: C11, with the run-level rule".**

**What this does not say:** that C11 repairs these errors. The vote shows that they are largely shared, not why.

Prereg: `PREREG_kit42_vote.md` (18d19779…, frozen in fd8f8aa7). The user's yes was passed on by the coordinator on 2026-12-08.

## Run

- `vote_k42.py` (a5084035…), twice, 2026-12-08, 09:16:20–09:16:24Z (date -u): identical (c1350e95…), exit 0, empty stderr. Output:
  `research/philosophy/kit42/vote/vote_k42_N.json` (c49f7227).
- **Recount:** the coordinator's own parser and vote agree with every count. Two further checks of theirs: all 1,280 answers are finished,
  and voting per item instead of per line also gives 69.

## Counts

| Vote | facts_exact of 160 | Right verdicts |
|---|---|---|
| **all eight, 5 needed (decides)** | **69** | 83 |
| kit35 recipe, four readers / seeds 44–46 | 67 / 67 | 81 / 82 |
| R, four readers / seeds 44–46 | 65 / 69 | 82 / 85 |

The single readers have 82, 63, 66, 81 (kit35 recipe) and 40, 92, 70, 85 (R), on average 72. **No vote beats that average.**

| Readers right on an item | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| Items | 52 | 12 | 7 | 10 | 12 | 6 | 10 | 23 | 28 |

- **Shared errors:** 52 items are wrong in all eight readers, and 81 in at least five.
- **Run noise is there too:** on 80 items the readers disagree. But the majority is not right often enough to help.
- Picking the best reader for each item, if one could, would reach 108. **This bounds picking, not voting:** a vote can combine right lines
  of different readers.

## The author's estimate

About 95, range 80–112. **It was too high.** The chance given to this reading was 85 %.

## Limits

- The border of 110 was set with the single results known.
- A vote is not weight averaging, which was not tested.
- N stays unread. This was one more use of it before C11.
