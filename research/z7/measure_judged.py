"""Z7 measurement on judged searches (PREREG_Z7_QA_PAIRS): cosine (C), pairwise query model (Q), pointwise adapter (P), each over
the FULL eligible pool. Reads a read-only memory copy with plain sqlite3; writes one JSON with aggregates (no query text, no ids).

Usage: python3 -I measure_judged.py DB_PATH EXPECTED_SHA256 OUT.json [--dry-split]
  --dry-split: build the eligible set, the split, the search-log linkage and the design counts; fit nothing and score nothing.

Revision 2 (Codex review, VI question:1b4d3e1393745d74ee4b4d38):
- one canonical input path for every arm: raw vector -> checked -> unit length in float64 -> float32 once (`canon`);
- every used vector is checked (dimension, byte length, finite, positive finite norm); every score is checked for finiteness;
  an invalid input stops the run with a named reason and no measured value (`StopRun`);
- every fit (Q and P) treats a ConvergenceWarning as an error; a missing fit stops the run (P is never cosine under another name);
- the judgments sent to `Adapter.fit_pairs` are checked first (disjoint, in the pool, unique keys, one revision mark);
- the split is ordered by (search time, search id), keeps identical search times on one side of each boundary, removes TEST texts
  from TRAIN and DEV texts from the inner fit; labels judged at or after a boundary are not used by a fit before that boundary;
- `relevance.search_key` is rebuilt from `search_log` to link judged searches to conversations; TEST is resampled by clusters
  (connected components of shared conversation or shared text); the search-level bootstrap is a reported sensitivity.
Revision 3 (Codex, question:d29206bfc9ba282b06caaee1): DEV is scored only with labels judged before the TEST start (choice of c,
DEV MRR, DEV floor); the judged set excludes rows without a grade; the pool is the model at dimension DIM, other dimensions counted.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
import warnings
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.exceptions import ConvergenceWarning

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vi_mcp import query_adapter  # noqa: E402  (features and the pointwise fit; never its gate or tables)
from research.z7.query_pairs import Adapter, Judgment, Request, TIE_TOL  # noqa: E402

MODEL, DIM = "embed", 1024
TRAIN_SHARE, DEV_SHARE = 0.7, 0.2
C_GRID = (0.01, 0.1, 1.0)  # ascending: on an exact tie of the unrounded DEV MRR the smallest c wins
MIN_TEST = 60
MIN_GAIN = 0.02
BOOT, SEED = 10_000, 20261216
REV = "copy"  # a snapshot mark for every object of the copy; it does not prove equality with the revision a past search saw
SCOPE, ENCODER = "prodcopy", "embed/1024/cached"
SOURCE = "independent_review"  # a separate LLM grade of shown objects (relevance.py), not human-confirmed relevance


class StopRun(Exception):
    """A named reason to stop; the output then carries design counts only, no measured value."""


def norm(q: str) -> str:
    return " ".join(str(q or "").split())


def search_key(when: str, instance: str, query: str) -> str:
    """Byte copy of vi_mcp.relevance.search_key (relevance.py:60-61)."""
    return hashlib.sha256(f"{when}|{instance}|{query}".encode()).hexdigest()[:24]


def parse_ts(s: str | None) -> datetime | None:
    if not s:
        return None
    t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ---- canonical vectors ------------------------------------------------------------------------------------------------
def vector_problem(raw: bytes, dim: int) -> str | None:
    """None if the stored vector is usable, else the named reason."""
    if dim != DIM:
        return "wrong_dimension"
    if raw is None or len(raw) != 4 * DIM:
        return "wrong_byte_length"
    v = np.frombuffer(raw, dtype=np.float32, count=DIM).astype(np.float64)
    if not np.isfinite(v).all():
        return "nonfinite_value"
    n = float(np.linalg.norm(v))
    if not np.isfinite(n) or n <= 0.0:
        return "nonpositive_or_nonfinite_norm"
    return None


def canon(rows) -> np.ndarray:
    """The one input path of every arm: float64 unit length (as query_pairs._unit), then float32 once."""
    a = np.asarray(rows, dtype=np.float64)
    a = a / np.linalg.norm(a, axis=-1, keepdims=True)
    return a.astype(np.float32)


# ---- data -----------------------------------------------------------------------------------------------------------
def load(path: str):
    c = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
    obj_ts = {}
    for oid, ts in c.execute("SELECT id, ts FROM object WHERE mode = 'active' AND visibility != 'private'"):
        obj_ts[oid] = ts
    ids, raws, vts, invalid, other_dim = [], [], {}, Counter(), Counter()
    # The pool is defined by the model AND the dimension DIM; rows of the model with another dimension are counted apart, not invalid.
    for oid, dim, raw, ts in c.execute("SELECT id, dim, raw, ts FROM vector WHERE model = ? ORDER BY rowid", (MODEL,)):
        if oid not in obj_ts:
            continue
        if dim != DIM:
            other_dim["vector"] += 1
            continue
        bad = vector_problem(raw, dim)
        if bad:
            invalid[bad] += 1
            continue
        ids.append(oid)
        raws.append(np.frombuffer(raw, dtype=np.float32, count=DIM))
        vts[oid] = ts
    if len(set(ids)) != len(ids):
        invalid["duplicate_pool_id"] = len(ids) - len(set(ids))
    m = canon(np.vstack(raws)) if raws else np.empty((0, DIM), dtype=np.float32)
    pos = {oid: i for i, oid in enumerate(ids)}
    qcache, qinvalid = {}, Counter()
    for sha, dim, raw in c.execute("SELECT sha, dim, raw FROM query_vector WHERE model = ?", (MODEL,)):
        if dim != DIM:
            other_dim["query_vector"] += 1
            continue
        bad = vector_problem(raw, dim)
        if bad:
            qinvalid[bad] += 1
            continue
        qcache[sha] = np.frombuffer(raw, dtype=np.float32, count=DIM)
    per = defaultdict(lambda: {"labels": [], "sts": set(), "query": set(), "raw_query": set()})
    for search, ts, sts, query, oid, grade, version in c.execute(
            "SELECT search, ts, search_ts, query, object_id, grade, version FROM relevance_judgment"):
        e = per[search]
        e["sts"].add(sts or ts)
        e["query"].add(norm(query))
        e["labels"].append((oid, grade, ts, version))
    logmap = defaultdict(list)
    for ts, inst, conv, query in c.execute("SELECT ts, instance, conversation, query FROM search_log"):
        logmap[search_key(ts, inst, query)].append(conv)
    c.close()
    meta = {"obj_ts": obj_ts, "vec_ts": vts, "invalid_pool_vectors": dict(invalid),
            "invalid_query_vectors": dict(qinvalid), "other_dimension_rows": dict(other_dim), "logmap": logmap}
    return ids, pos, m, qcache, dict(per), meta


def eligible(pos, qcache, per):
    why = Counter()
    out = []
    for s in sorted(per):
        e = per[s]
        if len(e["sts"]) != 1 or len(e["query"]) != 1:
            why["inconsistent_fields_per_search"] += 1
            continue
        sts, query = next(iter(e["sts"])), next(iter(e["query"]))
        pos_l = {o: t for o, g, t, _ in e["labels"] if g is not None and g >= 2}
        neg_l = {o: t for o, g, t, _ in e["labels"] if g == 0}
        if pos_l.keys() & neg_l.keys():
            why["object_both_positive_and_negative"] += 1
            continue
        if not pos_l or not neg_l:
            why["no_pos_and_neg"] += 1
            continue
        p = {o: t for o, t in pos_l.items() if o in pos}
        n = {o: t for o, t in neg_l.items() if o in pos}
        if not p or not n:
            why["no_pool_vector_on_a_side"] += 1
            continue
        if len(p) < len(pos_l):
            why["positives_outside_pool_dropped"] += 1  # counted; the search stays with its in-pool positives
        k = hashlib.sha256(f"{MODEL}\n{query}".encode()).hexdigest()
        if k not in qcache:
            why["no_cached_query_vector"] += 1
            continue
        out.append({"search": s, "ts": sts, "t": parse_ts(sts), "query": query, "pos_l": p, "neg_l": n,
                    "pos": set(p), "neg": set(n), "all_pos": set(pos_l), "judged": {o for o, g, *_ in e["labels"] if g is not None},
                    "versions": {v for *_, v in e["labels"]}, "q": canon(qcache[k])})
    out.sort(key=lambda r: (r["t"], r["search"]))
    return out, dict(why)


def _block_start(rows, i):
    """Move a cut back to the first row of its identical-search-time block, so the block stays on one side."""
    while 0 < i < len(rows) and rows[i - 1]["t"] == rows[i]["t"]:
        i -= 1
    return i


def split(rows):
    """TRAIN / DEV / TEST in time order. TEST texts leave TRAIN (TRAIN = inner + DEV); DEV texts leave the inner fit only."""
    cut = _block_start(rows, int(len(rows) * TRAIN_SHARE))
    train, test = rows[:cut], rows[cut:]
    test_q = {r["query"] for r in test}
    removed_test = sum(1 for r in train if r["query"] in test_q)
    train = [r for r in train if r["query"] not in test_q]
    d = _block_start(train, int(len(train) * (1 - DEV_SHARE)))
    inner, dev = train[:d], train[d:]
    dev_q = {r["query"] for r in dev}
    removed_dev = sum(1 for r in inner if r["query"] in dev_q)
    inner_fit = [r for r in inner if r["query"] not in dev_q]
    return {"inner": inner, "inner_fit": inner_fit, "dev": dev, "train": train, "test": test,
            "removed_same_text_as_test": removed_test, "removed_same_text_as_dev": removed_dev,
            "dev_start": dev[0]["ts"] if dev else None, "test_start": test[0]["ts"] if test else None}


def before(rows, boundary):
    """Time-faithful labels: only labels judged strictly before `boundary`; a search left without a side drops out."""
    b = parse_ts(boundary)
    out, late, dropped = [], 0, 0
    for r in rows:
        p = {o for o, t in r["pos_l"].items() if parse_ts(t) < b}
        n = {o for o, t in r["neg_l"].items() if parse_ts(t) < b}
        late += (len(r["pos_l"]) - len(p)) + (len(r["neg_l"]) - len(n))
        if p and n:
            out.append({**r, "pos": p, "neg": n})
        else:
            dropped += 1
    return out, late, dropped


# ---- linkage and clusters -----------------------------------------------------------------------------------------------
def linkage(rows, logmap):
    c = Counter()
    conv = {}
    for r in rows:
        hits = logmap.get(r["search"], [])
        if not hits:
            c["missing"] += 1
        elif len(hits) > 1:
            c["ambiguous"] += 1
        else:
            c["unique"] += 1
            if hits[0]:
                c["unique_with_conversation"] += 1
                conv[r["search"]] = hits[0]
    return dict(c), conv


def clusters(rows, conv):
    """Connected components of TEST searches that share a linked conversation or a normalised text."""
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    first = {}
    for i, r in enumerate(rows):
        for key in [("t", r["query"])] + ([("c", conv[r["search"]])] if r["search"] in conv else []):
            if key in first:
                parent[find(i)] = find(first[key])
            else:
                first[key] = i
    return [find(i) for i in range(len(rows))]


# ---- arms -----------------------------------------------------------------------------------------------------------
def judgments(rows, m, pos):
    out = []
    for r in rows:
        if r["pos"] & r["neg"]:
            raise StopRun("judgment check: positive and negative sets overlap")
        keys = [(o, REV) for o in sorted(r["pos"] | r["neg"])]
        if any(o not in pos for o, _ in keys):
            raise StopRun("judgment check: a judged object is outside the pool")
        if len({o for o, _ in keys}) != len(keys) or {v for _, v in keys} != {REV}:
            raise StopRun("judgment check: keys not unique or revision mark not uniform")
        req = Request(SCOPE, ENCODER, 1, tuple(r["q"].tolist()), {o: REV for o, _ in keys},
                      {k: tuple(m[pos[k[0]]].tolist()) for k in keys}, tuple(keys))
        out.append(Judgment(req, frozenset((o, REV) for o in r["pos"]), frozenset((o, REV) for o in r["neg"]), SOURCE))
    return out


def scale_q(model: Adapter) -> np.ndarray:
    """The query-only adapter's scale, as in query_pairs._scores (float32): q ⊙ (w0 + D·w)."""
    w = np.asarray(model.coefficients, dtype=np.float32)
    return w[0] + np.float32(model.dimension) * w[1:model.dimension + 1]


def scale_p(w: dict) -> np.ndarray:
    return np.float32(w["cos"]) + np.float32(DIM) * np.asarray(w["dims"], dtype=np.float32)


def fit_q(rows, m, pos, c):
    try:
        model = Adapter.cosine(SCOPE, ENCODER, DIM).fit_pairs(judgments(rows, m, pos), c=c)
    except ConvergenceWarning:
        raise StopRun(f"Q fit did not converge (c={c})") from None
    except ValueError as e:
        raise StopRun(f"Q fit refused its input: {e}") from None
    s = scale_q(model)
    if not np.isfinite(s).all():
        raise StopRun(f"Q fit gave nonfinite weights (c={c})")
    return s


def fit_p(rows, m, pos, c):
    ex = [{"query": r["query"], "positives": set(r["pos"]), "negatives": set(r["neg"])} for r in rows]
    qv = {r["query"]: r["q"] for r in rows}
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        try:
            w = query_adapter._fit(ex, qv, pos, m, c)
        except ConvergenceWarning:
            raise StopRun(f"P fit did not converge (c={c})") from None
    if w is None:
        raise StopRun(f"P fit missing (c={c})")
    s = scale_p(w)
    if not np.isfinite(s).all():
        raise StopRun(f"P fit gave nonfinite weights (c={c})")
    return s


def ranks(rows, m, pos, s):
    """1-based rank of the best positive in the full pool (stable: ties keep matrix order), the stable top-50-cosine view, the top two
    scores, and the stable top-4 rows. Scores are m @ (q * s) on the canonical float32 arrays, equal to Adapter._scores(m, [q])."""
    full, short, top, top4 = [], [], [], []
    for r in rows:
        q = r["q"] if s is None else r["q"] * s
        sc = m @ q
        cos = m @ r["q"]
        if not (np.isfinite(sc).all() and np.isfinite(cos).all()):
            raise StopRun("nonfinite score")
        prow = np.array(sorted(pos[o] for o in r["pos"]))
        best = prow[np.argmax(sc[prow])]
        b = sc[best]
        rank = int((sc > b).sum() + (sc[:best] == b).sum() + 1)
        full.append(rank)
        cand = np.argsort(-cos, kind="stable")[:query_adapter.CANDIDATES]
        order = cand[np.argsort(-sc[cand], kind="stable")]
        hit = [i for i, x in enumerate(order) if int(x) in set(prow.tolist())]
        short.append(hit[0] + 1 if hit else None)
        o4 = np.argsort(-sc, kind="stable")[:4]
        top4.append([int(x) for x in o4])
        top.append((float(sc[o4[0]]), float(sc[o4[1]]) if len(o4) > 1 else float("-inf")))
    return full, short, top, top4


def rr(rs):
    return np.array([0.0 if r is None else 1.0 / r for r in rs])


def boot(diff, seed=SEED, n=BOOT):
    """Search-level percentile bootstrap (reported sensitivity)."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(diff), size=(n, len(diff)))
    means = diff[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def boot_cluster(diff, groups, seed=SEED, n=BOOT):
    """Cluster bootstrap: whole clusters drawn with replacement, the statistic stays the mean over searches."""
    labels = sorted(set(groups))
    ix = {g: i for i, g in enumerate(labels)}
    sums, counts = np.zeros(len(labels)), np.zeros(len(labels))
    for d, g in zip(diff, groups):
        sums[ix[g]] += d
        counts[ix[g]] += 1
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(labels), size=(n, len(labels)))
    means = sums[idx].sum(axis=1) / counts[idx].sum(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def choose_c(fit_rows, dev, m, pos, fit):
    """c with the maximal UNROUNDED full-pool MRR on DEV; on an exact tie the smallest c (C_GRID ascending, strict >)."""
    best, table = None, {}
    for c in C_GRID:
        v = float(rr(ranks(dev, m, pos, fit(fit_rows, c))[0]).mean())
        table[str(c)] = v
        if best is None or v > best[1]:
            best = (c, v)
    return best[0], table


def design(sp, meta, link_conv, pos, train_fit):
    """Counts fixed before any fit or score."""
    test = sp["test"]
    groups = clusters(test, link_conv)
    size = Counter(Counter(groups).values())
    train_pos = set().union(*(r["pos"] for r in train_fit)) if train_fit else set()  # targets the final fit learns (after the time filter)
    test_pos = [o for r in test for o in r["pos"]]
    all_pos = sum(len(r["all_pos"]) for r in test)
    in_pool = sum(len(r["pos"]) for r in test)
    vts, ots = meta["vec_ts"], meta["obj_ts"]
    later_vec = sum(1 for r in test for o in r["pos"] if parse_ts(vts.get(o)) and parse_ts(vts[o]) > r["t"])
    later_obj = sum(1 for r in test for o in r["pos"] if parse_ts(ots.get(o)) and parse_ts(ots[o]) > r["t"])
    t0 = parse_ts(sp["test_start"]) if sp["test_start"] else None
    pool_after = sum(1 for o in pos if t0 and parse_ts(ots.get(o)) and parse_ts(ots[o]) >= t0)
    return {
        "test_unique_texts": len({r["query"] for r in test}),
        "test_linked_conversations": len({link_conv[r["search"]] for r in test if r["search"] in link_conv}),
        "test_clusters": len(set(groups)), "test_cluster_sizes": {str(k): v for k, v in sorted(size.items())},
        "test_judge_versions": len(set().union(*(r["versions"] for r in test))) if test else 0,
        "test_positive_coverage_in_pool": round(in_pool / all_pos, 5) if all_pos else None,
        "test_positives_also_train_fit_positive_share": round(sum(o in train_pos for o in test_pos) / len(test_pos), 5) if test_pos else None,
        "test_positives_vector_newer_than_search": later_vec, "test_positives_object_newer_than_search": later_obj,
        "test_positives": len(test_pos), "pool_objects_born_at_or_after_test_start": pool_after,
    }, groups


def main(argv):
    db, want, out = argv[1], argv[2], Path(argv[3])
    dry = "--dry-split" in argv
    got = sha256(db)
    if got != want:
        out.write_text(json.dumps({"stop": "copy sha256 differs", "got": got}, indent=1) + "\n")
        return 2
    ids, pos, m, qcache, per, meta = load(db)
    rows, why = eligible(pos, qcache, per)
    sp = split(rows)
    link_all, _ = linkage([{"search": s} for s in per], meta["logmap"])
    link_elig, link_conv = linkage(rows, meta["logmap"])
    inner_fit, late_inner, drop_inner = before(sp["inner_fit"], sp["dev_start"]) if sp["dev_start"] else (sp["inner_fit"], 0, 0)
    train_fit, late_train, drop_train = before(sp["train"], sp["test_start"]) if sp["test_start"] else (sp["train"], 0, 0)
    # DEV is scored for choosing c and for the DEV floor: only labels judged before the TEST start (Codex, question:d29206bf)
    dev_eval, late_dev, drop_dev = before(sp["dev"], sp["test_start"]) if sp["test_start"] else (sp["dev"], 0, 0)
    dsg, groups = design(sp, meta, link_conv, pos, train_fit)
    res = {"copy_sha256": got, "pool": len(ids), "eligible": len(rows), "excluded": why,
           "invalid_pool_vectors": meta["invalid_pool_vectors"], "invalid_query_vectors": meta["invalid_query_vectors"],
           "inner": len(sp["inner"]), "inner_fit": len(inner_fit), "dev": len(sp["dev"]), "dev_eval": len(dev_eval), "train": len(sp["train"]),
           "train_fit": len(train_fit), "test": len(sp["test"]),
           "train_removed_same_text_as_test": sp["removed_same_text_as_test"],
           "inner_removed_same_text_as_dev": sp["removed_same_text_as_dev"],
           "labels_judged_at_or_after_dev_start_in_inner": late_inner, "inner_searches_dropped_by_label_time": drop_inner,
           "labels_judged_at_or_after_test_start_in_dev": late_dev, "dev_searches_dropped_by_label_time": drop_dev,
           "other_dimension_rows": meta["other_dimension_rows"],
           "labels_judged_at_or_after_test_start_in_train": late_train, "train_searches_dropped_by_label_time": drop_train,
           "dev_start_ts": sp["dev_start"], "cutoff_ts": sp["test_start"],
           "linkage_all_judged": link_all, "linkage_eligible": link_elig, "design_test": dsg,
           "arm_H": "not tested: H is outside this pre-registration (see PREREG section 4)"}
    if dry:
        out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
        return 0
    try:
        if meta["invalid_pool_vectors"] or meta["invalid_query_vectors"]:
            raise StopRun("invalid stored vectors (counts in invalid_*_vectors)")
        if len(sp["test"]) < MIN_TEST:
            raise StopRun(f"not measurable: {len(sp['test'])} test searches < {MIN_TEST}")
        if not dev_eval:
            raise StopRun("no usable DEV search after the label-time filter")
        dev, test = dev_eval, sp["test"]
        fq = lambda rws, c: fit_q(rws, m, pos, c)  # noqa: E731
        fp = lambda rws, c: fit_p(rws, m, pos, c)  # noqa: E731
        cq, tq = choose_c(inner_fit, dev, m, pos, fq)
        cp, tp = choose_c(inner_fit, dev, m, pos, fp)
        dev_c = float(rr(ranks(dev, m, pos, None)[0]).mean())
        sq, sp_ = fq(train_fit, cq), fp(train_fit, cp)
        # abstention thresholds from DEV (descriptive only: the floor comes from the inner fit, TEST is scored by the final fit)
        dev_top = ranks(dev, m, pos, fq(inner_fit, cq))[2]
        floor = float(np.percentile([t[0] for t in dev_top], 10))
        arms = {"C": None, "Q": sq, "P": sp_}
        R = {a: ranks(test, m, pos, s) for a, s in arms.items()}
    except StopRun as e:
        res["stop"] = str(e)
        out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
        return 0
    rrs = {a: rr(R[a][0]) for a in arms}
    dq, dp = rrs["Q"] - rrs["C"], rrs["P"] - rrs["C"]
    lo, hi = boot_cluster(dq, groups)
    mean = float(dq.mean())
    decision = "Q better" if (lo > 0 and mean >= MIN_GAIN) else ("Q worse" if hi < 0 else "undecided")
    stops = [t[0] < floor or (t[0] - t[1]) <= TIE_TOL * max(1.0, abs(t[0]), abs(t[1])) for t in R["Q"][2]]
    hard = [i for i in range(len(test)) if min(R[a][0][i] for a in arms) > 4]
    inv = {i: o for o, i in pos.items()}

    def unjudged(a, k):
        return round(float(np.mean([sum(inv[x] not in r["judged"] for x in R[a][3][i][:k]) / k for i, r in enumerate(test)])), 5)
    res.update({
        "c_Q": cq, "c_P": cp, "dev_mrr_Q_by_c": {k: round(v, 5) for k, v in tq.items()},
        "dev_mrr_P_by_c": {k: round(v, 5) for k, v in tp.items()}, "dev_mrr_C": round(dev_c, 5),
        "mrr_full": {a: round(float(rrs[a].mean()), 5) for a in arms},
        "mrr_cosine_top50_stable": {a: round(float(rr(R[a][1]).mean()), 5) for a in arms},
        "hit1": {a: round(float(np.mean([r == 1 for r in R[a][0]])), 5) for a in arms},
        "hit4": {a: round(float(np.mean([r <= 4 for r in R[a][0]])), 5) for a in arms},
        "unjudged_share_top1": {a: unjudged(a, 1) for a in arms}, "unjudged_share_top4": {a: unjudged(a, 4) for a in arms},
        "primary_Q_minus_C": {"mean": round(mean, 5), "ci95_cluster": [round(lo, 5), round(hi, 5)], "decision": decision,
                              "ci95_search_level_sensitivity": [round(x, 5) for x in boot(dq)]},
        "P_minus_C": {"mean": round(float(dp.mean()), 5), "ci95_cluster": [round(x, 5) for x in boot_cluster(dp, groups)]},
        "harm_count_Q_below_C": int(sum(R["Q"][0][i] > R["C"][0][i] for i in range(len(test)))),
        "gain_count_Q_above_C": int(sum(R["Q"][0][i] < R["C"][0][i] for i in range(len(test)))),
        "abstention_Q_descriptive": {"floor_dev_p10": floor, "stop_rate_all": round(float(np.mean(stops)), 5),
                                     "stop_rate_hard": (round(float(np.mean([stops[i] for i in hard])), 5) if hard else None),
                                     "hard_n": len(hard)},
    })
    out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
