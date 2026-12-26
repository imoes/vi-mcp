# Compositional address pilot

Freeze before measurement. Synthetic German requests only. 8 resources × 6 operations × 3 environments.
Hold out all requests for one third of the tuples by (resource + operation + environment) mod 3 = 0.
The other 96 tuples supply six templates including corrections. Distractor triples must also be training tuples.
Test the 48 unseen tuples on one familiar and three new templates, including two corrections with reversed order.
Primary measure is exact ID on the three new templates. Report each seed separately. No tuning.
Compare a single-ID head (structurally disadvantaged on unseen classes), three role heads, literal matching,
and a count-based word classifier. Same tiny GPT blocks as §4.20, 3 layers, d64, 4 heads, seeds 0–2,
AdamW .002, 30 epochs, 48 examples per batch. Only the marker state is scored.
Search conjunctions of matching categorical fields including one nuisance field. Minimize false positives plus
false negatives on training pairs, then number of tests. Check all query-object pairs in the small universe,
plus deletion, duplicate and reordered catalog. No claims of unconstrained discovery or live retrieval.
