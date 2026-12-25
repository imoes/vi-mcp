# Company query weights

This optional server extension applies a frozen affine map to the normalized query embedding. It scores eligible slots in the first 20 admitted cosine hits by cosine with the normalized transformed query. Equal scores use the object ID. It preserves the other slots and original cosine values. Rank fusion, the cross-encoder, anchors and project priority still run afterwards. This is a retrieval change. It does not update language model parameters or reproduce the offline question set in production.

### Evidence and limitations

V4–V6 measured ranks within a cosine top 20. Production keeps ineligible slots in place and breaks ties by ID instead of the offline family order. The production pipeline can change the order again after this step. The 100 synthetic checks used all 20 slots eligible and compared against the direct matrix formula. They tested implementation consistency. Daily opens measure usage only. Neither result establishes the live effect on answer quality.

## Enable and disable

Install a trusted, read-only NumPy archive outside the repository. It must contain finite arrays W (1024 × 1024) and b (1024). An administrator must confirm the listed indexes were built with this encoder. Historical rows only carry model name, dimension and text hash. None of those identifies the historical weights by itself.

The switch is the presence of a valid /etc/vi-mcp/company-adapter.json. By default the file is absent. Supply these fields in a protected pins file. Only install the candidate generated from it after checking the parity report.

| Field | Value |
|---|---|
| file | absolute archive path |
| sha | SHA-256 of archive bytes |
| model | stored embedding model name, default embed |
| url_sha | SHA-256 of the UTF-8 bytes of the configured embedding URL |
| props_sha | SHA-256 of the encoder's /props as canonical JSON (`company_adapter.props_digest`) |
| indexes | list of verified company index names |

The props pin is computed over canonical JSON: keys sorted, compact separators, and the keys in
`company_adapter.VOLATILE_PROPS` removed. Only `media_marker` is removed. llama.cpp draws it at random on every
process start, so a pin over the raw bytes would disable the adapter after each restart of the embedding service.
Any other change of /props, such as the model path or the context size, still disables it. Compute the value
from the live service with the same function:

```sh
curl -s "$EMBED_BASE/props" | python3 -c 'import sys; from vi_mcp.company_adapter import props_digest; print(props_digest(sys.stdin.buffer.read()))'
```

Run the following from the checked-out release or with the package installed. Use a private staging directory. The script opens SQLite read-only and sends one text at a time to the pinned embedding service. It takes the first 50 eligible objects by SHA-256 of seed 25418, index and ID. It checks cosine at least 0.999 and exact text hash. No query logs enter this sample.

```sh
umask 077
python3 -m scripts.company_parity "$DB" "$SERVER_CONFIG" "$PINS" "$CANDIDATE"
```

Exit 2 means at least one index failed. Only indexes with 50 passing objects can be ranked. Missing or invalid parity reports disable ranking. Failed objects are recognized by ID and vector digests in the private candidate. On their next feedback they are eligible for repair even in a blocked index. Repeat parity with a fresh candidate before admitting the index. A successful sample does not certify every historical vector.

Initialize the baseline below and install the candidate by atomic rename into the switch path. It must remain administrator-controlled and service-readable. Remove or rename the switch to disable future ranking and maintenance without restarting. Work already in progress may finish. The next request checks for the switch. Successful encoder checks are cached for five minutes and failed checks for one minute. A cold check can add a two-second socket timeout to a search. The existing query adapter takes precedence when enabled. A scored search carries +company in search_log. No query text or vector is added to the counters.

## Feedback

Every vi_after with shown hints and every valid vi_feedback use the shown IDs of the action, or accepted IDs for unbound legacy feedback. A single background worker deduplicates pending jobs per object and viewer. Its queue holds 256 jobs. Full queues and failures are counted. There is no retry loop, and a later feedback event can retry. Shutdown cancels queued jobs, counts them and joins the worker within the shared server deadline. Late embedding responses are discarded before accessing storage. Warnings use the server log shutdown guard.

Only active shared or internal knowledge in allowed unrestricted indexes is eligible. Private, code and external-index objects stay out. Skills are eligible for maintenance only. Current class and pair versions and documentation triggers govern qualification. The existing local student and prioritized sleep queues handle missing labels and pairs. No generative endpoint is called by the worker. A missing, invalid or stale vector requires one request for the object text to the pinned embedding service with the search socket timeout (8 seconds). Visibility, eligibility, text and vector state are checked again before saving. vi_stats reports cumulative process counters, reset on restart.

## Aggregate comparison on SQLite

Run the following as the database reader. Use a protected directory and an absent baseline path. Run the first command immediately before enabling, then schedule the second daily after a full day. Retain its JSON output and alert the operator on failure.

```sh
python3 scripts/company_daily.py "$DB" "$BASELINE" --init "$CANDIDATE"
python3 scripts/company_daily.py "$DB" "$BASELINE"
```

The fixed seven-day baseline is compared with the most recent complete 24-hour window measured from activation. Only SQL aggregates are returned. The monitor never selects query texts, object identifiers, individual grades or individual result rows. Opening at least one result is a usage proxy. It cannot prove relevance or causality. Changes in traffic mix, tag queries, repeated searches and delayed opens can affect the comparison.

Suggested operator rule pending production review. Exit 2 means pause and inspect the named metric, disabling the switch on confirmed degradation. With at least 100 calls in each period, flag a rise of at least one percentage point in recall errors or more than 50% in mean recall latency. With at least 100 hybrid searches in each period, flag a fall of at least ten percentage points in the share opened or zero scored searches. Below those counts the corresponding rule makes no decision. The monitor is read-only and never changes production settings.
