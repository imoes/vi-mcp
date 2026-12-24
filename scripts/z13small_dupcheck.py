#!/usr/bin/env python3
"""Z13 small, prereg section 3.1: duplicate check of the teacher rows against held-out test sets.

A row is a duplicate when its normalised text equals a test item's normalised text, or when the
Jaccard similarity of their character 5-gram sets is at least 0.8. The prereg does not define
"normalised"; this script uses NFKC, casefold, whitespace collapsed to one blank and trimmed (named
NORM_V1 in the report). The check also runs on the raw text, so a reader sees whether the choice matters.

The fresh set is not read here: its holder checks it at the gate.

Usage: z13small_dupcheck.py ROWS.jsonl OUT.json --test NAME=FILE:FIELD [--test ...]
Reads only; writes OUT.json. Changes no row.
"""
import argparse
import collections
import hashlib
import json
import re
import unicodedata

THRESHOLD = 0.8
N = 5


def norm(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"\s+", " ", text).strip()


def grams(text):
    if len(text) < N:
        return {text}
    return {text[i:i + N] for i in range(len(text) - N + 1)}


def jaccard(a, b):
    inter = len(a & b)
    return inter / (len(a) + len(b) - inter)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def load_tests(specs):
    tests = []
    files = {}
    for spec in specs:
        name, rest = spec.split("=", 1)
        path, field = rest.rsplit(":", 1)
        files[name] = {"path": path, "sha256": sha256(path), "field": field}
        with open(path) as f:
            for line in f:
                obj = json.loads(line)
                tests.append((name, obj.get("id"), obj[field]))
    return tests, files


def check(rows, tests, fold):
    prep = [(name, tid, fold(t), grams(fold(t))) for name, tid, t in tests]
    exact_index = collections.defaultdict(list)
    for name, tid, t, _ in prep:
        exact_index[t].append((name, tid))
    # inverted index on 5-grams to find candidates
    inv = collections.defaultdict(set)
    for i, (_, _, _, g) in enumerate(prep):
        for gram in g:
            inv[gram].add(i)
    hits = []
    max_sim = []
    for r_i, row in enumerate(rows):
        t = fold(row["question"])
        g = grams(t)
        best = (0.0, None)
        found = []
        if t in exact_index:
            found = [{"set": n, "id": tid, "how": "exact", "jaccard": 1.0} for n, tid in exact_index[t]]
            best = (1.0, exact_index[t][0])
        cand = collections.Counter()
        for gram in g:
            for j in inv.get(gram, ()):
                cand[j] += 1
        for j, inter in cand.items():
            tg = prep[j][3]
            sim = inter / (len(g) + len(tg) - inter)
            if sim > best[0]:
                best = (sim, (prep[j][0], prep[j][1]))
            if sim >= THRESHOLD and t != prep[j][2]:
                found.append({"set": prep[j][0], "id": prep[j][1], "how": "5gram", "jaccard": round(sim, 4)})
        max_sim.append(best[0])
        if found:
            hits.append({"row": r_i, "family": row["family"], "split": row["split"], "source": row["source"],
                         "matches": found})
    return hits, max_sim


def histogram(values):
    edges = [0.0, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0001]
    out = {}
    for lo, hi in zip(edges, edges[1:]):
        out[f"[{lo:.1f},{min(hi, 1.0):.1f}{']' if hi > 1 else ')'}"] = sum(lo <= v < hi for v in values)
    return out


def internal_duplicates(rows):
    by_text = collections.defaultdict(list)
    for i, row in enumerate(rows):
        by_text[norm(row["question"])].append(i)
    groups = []
    for idx in by_text.values():
        if len(idx) < 2:
            continue
        splits = sorted({rows[i]["split"] for i in idx})
        fams = sorted({rows[i]["family"] for i in idx})
        srcs = collections.Counter(rows[i]["source"] for i in idx)
        labels = {json.dumps(rows[i]["label"], sort_keys=True) for i in idx}
        groups.append({"rows": idx, "splits": splits, "families": fams, "sources": dict(srcs),
                       "labels_agree": len(labels) == 1})
    return groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rows")
    ap.add_argument("out")
    ap.add_argument("--test", action="append", required=True)
    a = ap.parse_args()
    with open(a.rows) as f:
        rows = [json.loads(line) for line in f]
    tests, files = load_tests(a.test)
    report = {"rows": {"path": a.rows, "sha256": sha256(a.rows), "n": len(rows)}, "tests": files,
              "test_items": collections.Counter(n for n, _, _ in tests), "threshold": THRESHOLD, "n": N,
              "normalisation": "NORM_V1: NFKC, casefold, whitespace collapsed and trimmed"}
    for label, fold in (("normalised", norm), ("raw", lambda s: s)):
        hits, max_sim = check(rows, tests, fold)
        report[label] = {
            "duplicate_rows": len(hits),
            "by_how": dict(collections.Counter(m["how"] for h in hits for m in h["matches"])),
            "by_set": dict(collections.Counter(m["set"] for h in hits for m in h["matches"])),
            "by_split": dict(collections.Counter(h["split"] for h in hits)),
            "max_similarity_histogram": histogram(max_sim),
            "max_similarity_overall": round(max(max_sim), 4) if max_sim else None,
            "hits": hits,
        }
    groups = internal_duplicates(rows)
    report["internal_exact_duplicates"] = {
        "groups": len(groups), "surplus_rows": sum(len(g["rows"]) - 1 for g in groups),
        "cross_split": sum(len(g["splits"]) > 1 for g in groups),
        "cross_family": sum(len(g["families"]) > 1 for g in groups),
        "labels_disagree": sum(not g["labels_agree"] for g in groups), "detail": groups}
    with open(a.out, "w") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    summary = {k: report[k] for k in ("rows", "test_items")}
    for label in ("normalised", "raw"):
        summary[label] = {k: v for k, v in report[label].items() if k != "hits"}
    ie = dict(report["internal_exact_duplicates"])
    ie.pop("detail")
    summary["internal_exact_duplicates"] = ie
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
