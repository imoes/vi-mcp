"""Z7R-S private stages. Only the messages in blind/tasks.jsonl may cross to the rater."""
from __future__ import annotations

import hashlib
import secrets
import sys
from collections import Counter

import numpy as np

from . import blind_client as client, direction as d, offline as io, teacher as t
from .offline import array, check, lines, put, read, require, rows, sha


def embedding(send, pin, query):
    require(pin["dimension"] == io.DIM and pin["api_id"] and pin["pooling"], "unresolved encoder")
    payload = {"input": [query]}
    if pin["request_model"] is not None:
        require(isinstance(pin["request_model"], str) and pin["request_model"], "empty model")
        payload["model"] = pin["request_model"]
    reply = send(payload)
    require(reply.get("model", pin["api_id"]) == pin["api_id"], "wrong encoder")
    data = reply["data"]
    require(isinstance(data, list) and len(data) == 1 and data[0].get("index", 0) == 0,
            "ambiguous embedding")
    v = data[0]["embedding"]
    require(type(v) is list and all(type(x) in (float, int) for x in v), "non-numeric embedding")
    return io.unit(v)


def generate(root, phase, call):
    i = t.PHASES.index(phase)
    seen = {t.digest(r["query"].casefold()) for prior in t.PHASES[:i]
            for r in rows(root / prior / "generation.jsonl") if "query" in r}
    audit, accepted, counts = [], [], Counter()
    for n, source in enumerate(io.pool(root, phase, True)):
        obj, errors = call(str(n), t.generate_messages(source), True)
        row = dict(index=n, errors=errors, reply=obj)
        audit.append(row)
        try:
            q = t.accept_query(source, obj, seen)
        except ValueError as exc:
            row["excluded"] = str(exc)
            counts[str(exc)] += 1
            continue
        row["query"] = q
        accepted.append(dict(index=n, query=q))
    path = root / phase
    lines(path / "generation.jsonl", audit)
    use = accepted if i == 0 else accepted[:t.TARGETS[i]]
    lines(path / "queries.jsonl", use)
    put(path / "yield.json", dict(accepted=len(accepted), used=len(use),
                                  beyond_target=len(accepted)-len(use), excluded=counts))
    require(len(use) >= t.MINIMUM[i], "insufficient queries")


def embed(path, call):
    vectors = [call(str(r["index"]), r["query"]) for r in rows(path / "queries.jsonl")]
    array(path / "vectors.npy", np.stack(vectors))


def cases(path):
    vectors = np.load(path / "vectors.npy", allow_pickle=False)
    return zip(rows(path / "queries.jsonl"), vectors, strict=True)


def supervise(root, call):
    path = root / "train"
    sources, matrix = io.pool(root, "train")
    rng = np.random.default_rng(20261218)
    audit, counts = [], Counter()
    for row, q in cases(path):
        n = row["index"]
        order = t.train_candidates(matrix, q, n, rng)
        replies, errors = [], []
        for j, indices in enumerate((order, order[::-1])):
            messages = t.grade_messages(row["query"], [sources[k] for k in indices])
            obj, faults = call(f"{n}-{j}", messages, False)
            replies.append(obj)
            errors.append(faults)
        entry = dict(index=n, order=order, replies=replies, errors=errors)
        audit.append(entry)
        if all(replies):
            counts["graded_candidates"] += 5
            counts["disagree"] += sum(a != b for a, b in zip(
                replies[0]["grades"], reversed(replies[1]["grades"])))
        try:
            pos, neg = t.training_pair(n, order, *replies)
        except ValueError as exc:
            entry["excluded"] = str(exc)
            counts[str(exc)] += 1
            continue
        entry.update(positive=sorted(pos), negative=sorted(neg))
        counts["uncertain_in_agreed"] += 5 - len(pos) - len(neg)
        counts["agreed"] += 1
    counts["used"] = min(counts["agreed"], t.TARGETS[0])
    counts["beyond_target"] = counts["agreed"] - counts["used"]
    lines(path / "supervision.jsonl", audit)
    put(path / "agreement.json", counts)
    require(counts["used"] >= t.MINIMUM[0], "insufficient agreed pairs")


def fit(root, encoder):
    """Observe the sole fit_pairs return from the frozen routine in this private process."""
    path = root / "train"
    sources, matrix = io.pool(root, "train")
    agreed = []
    for (row, q), item in zip(cases(path), rows(path / "supervision.jsonl"), strict=True):
        require(row["index"] == item["index"], "unaligned judgments")
        if "excluded" in item or len(agreed) >= t.TARGETS[0]:
            continue
        positive, negative = t.training_pair(item["index"], item["order"], *item["replies"])
        agreed.append((q, positive, negative))
    require(len(agreed) >= t.MINIMUM[0], "insufficient judgments")
    # fit_direction returns only u. Observe the coefficients without modifying
    # either pinned function or invoking the optimizer twice.
    captured = []
    code = t.Adapter.fit_pairs.__code__

    def observe(frame, event, result):
        if event == "return" and frame.f_code is code and isinstance(result, t.Adapter):
            captured.append(result.coefficients)

    require(sys.getprofile() is None, "profile hook already installed")
    put(path / "fit-start.json", dict(n=len(agreed), encoder=encoder))
    sys.setprofile(observe)
    try:
        u = t.fit_direction(sources, matrix, agreed, encoder)
    finally:
        sys.setprofile(None)
    require(len(captured) == 1, "expected exactly one fitted adapter")
    coefficients = np.asarray(captured[0], dtype=np.float64)
    w = coefficients.astype(np.float32)
    require(np.array_equal(u, d.direction(w[0] + np.float32(matrix.shape[1]) * w[1:])),
            "coefficient reconstruction mismatch")
    array(path / "coefficients.npy", coefficients)
    array(path / "direction.npy", u)
    put(path / "fit.json", dict(coefficients=sha(path / "coefficients.npy"),
                                direction=sha(path / "direction.npy"), zero=not bool(u.any())))
    require(u.any(), "zero direction, stop at alpha zero")


def blind(root, phase, alpha=None):
    path = root / phase
    sources, matrix = io.pool(root, phase)
    u = np.load(root / "train/direction.npy", allow_pickle=False)
    seed = secrets.token_bytes(32)
    put(path / "seed-lock.json", dict(sha256=hashlib.sha256(seed).hexdigest()))
    put(path / "sealed/seed.json", seed.hex())
    rng = np.random.default_rng(int.from_bytes(seed, "big"))
    key, jobs = [], []
    for row, q in cases(path):
        msg, (arms, order) = t.blind_task(phase, row["query"], q, sources, matrix, u, rng,
                                         locked_alpha=alpha)
        ticket = secrets.token_hex(16)
        entry = dict(ticket=ticket, group=row["index"], arms=arms, order=order)
        key.append(entry)
        try:
            client.validate(msg, 20 if phase == "dev" else 8)
            io.canonical(msg).encode("utf-8")
        except (ValueError, UnicodeError):
            entry["unknown"] = "unrenderable"
            continue
        jobs.append(dict(ticket=ticket, messages=msg))
    require(len({k["ticket"] for k in key}) == len(key), "ticket collision")
    lines(path / "sealed/key.jsonl", key)
    lines(path / "blind/tasks.jsonl", (jobs[i] for i in rng.permutation(len(jobs))))
    put(path / "pool-size.json", dict(objects=len(sources), tasks=len(jobs), cases=len(key)))


def grades(path, expected):
    """Validate all returned rows against the actual blind bytes, before opening the key."""
    file = path / "blind/grades.jsonl"
    check(file, expected)
    complete = {}
    with (path / "blind/tasks.jsonl").open("rb") as f:
        for line, result in zip(f, rows(file), strict=True):
            task = io.parse(line)
            ticket = task["ticket"]
            require(set(result) == {"ticket", "task_sha", "grades", "errors"} and
                    result["ticket"] == ticket and ticket not in complete and
                    result["task_sha"] == hashlib.sha256(line).hexdigest(), "wrong blind response")
            count = client.validate(task["messages"], 20 if path.name == "dev" else 8)
            g, errors = result["grades"], result["errors"]
            require(type(errors) is list and all(x in ("context", "invalid") for x in errors)
                    and (len(errors) == 2 if g is None else len(errors) < 2), "retry history")
            complete[ticket] = ([None] * count if g is None else t.grade_vector({"grades": g}, count))
    check(file, expected)
    put(path / "grade-lock.json", dict(grades=expected, tasks=sha(path / "blind/tasks.jsonl")))
    return complete


def join(root, phase, expected, alpha=None):
    path = root / phase
    complete = grades(path, expected)
    pairs, groups, per_arm, union = [], [], [], 0
    for key in rows(path / "sealed/key.jsonl"):
        order, arms = key["order"], key["arms"]
        values = [None] * len(order) if "unknown" in key else complete.pop(key["ticket"])
        by_id = dict(zip(order, values, strict=True))
        hits, bounds, missing = d.hit_bounds(arms, by_id)
        union += missing
        per_arm.append([[int(by_id[a[0]] is None), sum(by_id[i] is None for i in a)] for a in arms])
        pairs.append(dict(group=key["group"], hits=hits, bounds=bounds, unknown=missing))
        groups.append(key["group"])
    require(not complete and len(groups) == len(set(groups)) == read(path / "pool-size.json")["cases"],
            "incomplete join")
    lines(path / "sealed/paired.jsonl", pairs)
    bounds = [r["bounds"] for r in pairs]
    if phase == "dev":
        result = dict(alpha=d.choose(bounds, groups), mean_lower=np.mean(bounds, axis=0)[:, 0].tolist())
    else:
        result = d.decide([b[0] for b in bounds], groups)
        result["alpha"] = alpha
    result.update(cases=len(groups), unknown_union=union,
                  unknown_rank1_top4=np.sum(per_arm, axis=0).tolist(),
                  hit4_bounds=np.mean([r["hits"] for r in pairs], axis=0).tolist(),
                  direction=sha(root / "train/direction.npy"), queries=sha(path / "queries.jsonl"),
                  grades=expected, paired=sha(path / "sealed/paired.jsonl"))
    put(path / "decision.json", result)
