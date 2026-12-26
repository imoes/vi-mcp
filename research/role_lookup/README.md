# Compositional VI lookup

Synthetic CPU experiment, no live database. See PAPER §4.21. Run from repository root with Python, PyTorch
and the VI package dependencies. The GPT source comes from the original research branch.
The scripts regenerate JSON files and create three local checkpoints. Use a disposable checkout to rerun.

```sh
d=research/role_lookup
tmp=$(mktemp -d)
git show 777721fd:experiments/llm_from_scratch/gpt.py > "$tmp/gpt.py"
export PYTHONPATH=".:$tmp"
(cd "$d" && sha256sum -c protocol.sha256)
python "$d/study.py"
python "$d/balanced.py"
python "$d/induce.py"
python "$d/counterexample.py"
python "$d/verify.py"
```

The first pilot used the first available decoy. Its new-template counts were 116/136/129 of 144
for role heads and 62/68/62 for bag of words (results.json). Decoy frequency is confounded.
The post-hoc balanced replication (balanced.json) uses the same object universe and seed order.
Every test tuple appears once as target and once as decoy per correction pattern.
New counts include templates 1–3 only. Template 0 is familiar and 4 is an extra stress test.
The new templates contain a total of 144 requests over 48 distinct target combinations.
No p-value is inferred from treating repetitions as independent. The word-count comparator
has a different parameter count and optimizer dynamics. The ID control has no positive labels
for test IDs. It measures the closed-class limitation.

The address rule searches all 16 subsets of four equality tests. The phrase rule (induced.json)
searches first/last occurrence choices conditioned on a single word-position feature.
Each feature is a non-role word before, between or after role mentions. Predictions require
unanimity among shortest minimum-error rules. The dictionary, schema and search space are supplied.
counterexample.json records the post-hoc intervention, with one new training row matching the
stress pattern. Its four rows cover the stress pattern, another placement of bitte and two
uses of stattdessen. These rows test the limits of the toy grammar. No operation is executed.
verify.py checks addresses via vil.parse and memory.recall with fallback off in temporary SQLite.
