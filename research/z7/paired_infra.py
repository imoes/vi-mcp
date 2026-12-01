"""Z7 paired offline test (docs/PLAN_Z7_ROUTER_INFRA_PAIRED.md, vi-mcp-z7 1c0c71b6, sha256 c784991b…): how much of the router's
AUC came from outage labels. Runs the v0.74.0 product code (this worktree, tag 1d2448d8) on a WORK COPY of the production copy:
memory.open_db may migrate the schema, so the frozen copy itself is only read (sha before and after) and copied.

Two fits per evaluation, differing only in the label filter: U (infra_labels.EXCLUDE = ()) and F (("quota", "method")). Product
features (learning.weighted_observations), kept-feature rule (MIN_PER_FEATURE on the training part), C rule (fit_calibrated), IPS
choice (_off_policy); lbfgs is deterministic, so "the same seed" holds by construction.

usage: python3 research/z7/paired_infra.py COPY.db EXPECTED_SHA WORK_DIR OUT.json"""
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np  # noqa: E402
from sklearn.feature_extraction import DictVectorizer  # noqa: E402
from sklearn.metrics import log_loss, roc_auc_score  # noqa: E402

from vi_mcp import infra_labels as il  # noqa: E402
from vi_mcp import learning  # noqa: E402
from vi_mcp import memory as g  # noqa: E402

E2_TRAIN_END = "2026-11-24T00:00:00"
E2_WINDOW = ("2026-11-24T00:00:00", "2026-11-25T12:00:00")
BOOT, SEED = 2000, 1122026
OUTAGE = ("quota", "method")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def stream(exclude):
    il.MODE, il.EXCLUDE = "on", tuple(exclude)
    ips: list = []
    obs = learning.weighted_observations(ips_out=ips)
    return obs, ips


def meta():
    """experience id → (ts, conversation, instance, class)."""
    out = {}
    with g.reading() as con:
        rows = con.execute("SELECT id, ts, conversation, instance, data FROM object WHERE kind = 'experience' AND mode = 'active'").fetchall()
        ok_yes = {r[0] for r in con.execute("SELECT object_id FROM tag WHERE tag = 'ok:yes'")}
    for oid, ts, conv, inst, data in rows:
        d = json.loads(data) if isinstance(data, str) else data
        cls = "ok" if oid in ok_yes else il.classify((d or {}).get("error"))
        out[oid] = (ts, conv or oid, inst or "?", cls)
    return out


def fit(train, ips, no_host=False):
    """train: [(features, y, oid, w)] in time order — as learning.train builds the model on its training part."""
    if no_host:
        train = [({k: v for k, v in f.items() if not k.startswith("host:")}, y, o, w) for f, y, o, w in train]
    tally = Counter(k for f, _y, _o, _w in train for k in f)
    kept = {k for k, n in tally.items() if n >= learning.MIN_PER_FEATURE}
    vec = DictVectorizer(sparse=True)
    X = vec.fit_transform([{k: v for k, v in f.items() if k in kept} for f, _y, _o, _w in train])
    y = np.array([yy for _f, yy, _o, _w in train])
    w = np.array([ww for _f, _y, _o, ww in train])
    groups = [o for _f, _y, o, _w in train]
    clf, rep = learning.fit_calibrated(X, y, w, groups)
    clf, off = learning._off_policy(clf, X, y, w, np.array(ips), None, None, groups)
    rep.update(off.pop("fit", {}))
    weights = {n: float(c) for n, c in zip(vec.get_feature_names_out(), clf.coef_[0]) if abs(c) > 1e-6}
    return {"clf": clf, "vec": vec, "kept": kept, "no_host": no_host, "C": rep.get("C"), "off_policy": off.get("zustand"),
            "weights": weights, "intercept": float(clf.intercept_[0]), "train": train, "n_train": len(train)}


def score(m, rows):
    feats = [({k: v for k, v in f.items() if not k.startswith("host:")} if m["no_host"] else f) for f, _y, _o, _w in rows]
    X = m["vec"].transform([{k: v for k, v in f.items() if k in m["kept"]} for f in feats])
    return m["clf"].predict_proba(X)[:, 1]


def auc(y, p):
    return float(roc_auc_score(y, p)) if len(set(y.tolist())) == 2 else None


def boot(groups, fn, n=BOOT, seed=SEED):
    """Percentile bootstrap over conversations: fn(index array) -> value; returns (2.5 %, 97.5 %)."""
    rng = np.random.default_rng(seed)
    by = defaultdict(list)
    for i, c in enumerate(groups):
        by[c].append(i)
    keys = list(by)
    vals = []
    for _ in range(n):
        pick = rng.integers(0, len(keys), len(keys))
        idx = np.fromiter((i for k in pick for i in by[keys[k]]), dtype=int)
        v = fn(idx)
        if v is not None:
            vals.append(v)
    return [round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4)] if vals else None, len(vals)


def secondary(m, rows, p, md):
    y = np.array([yy for _f, yy, _o, _w in rows])
    inst = [md[o][2] for _f, _y, o, _w in rows]
    per = defaultdict(list)
    for i, s in enumerate(inst):
        per[s].append(i)
    within_num = within_den = 0
    per_counts = {}
    for s, idx in per.items():
        ys = y[idx]
        per_counts[s] = {"rows": len(idx), "failures": int(len(idx) - ys.sum())}
        a = auc(ys, p[idx])
        if a is not None:
            within_num += a * len(idx)
            within_den += len(idx)
    tr = defaultdict(lambda: [0, 0])  # the instance indicator alone: the instance's success rate in the model's training part
    for _f, yy, o, _w in m["train"]:
        c = tr[md[o][2]]
        c[0] += yy
        c[1] += 1
    ind = np.array([(tr[s][0] + 1) / (tr[s][1] + 2) for s in inst])
    trip = lambda r: [(f, yy, o) for f, yy, o, _w in r]  # noqa: E731
    util = learning.utility(m["weights"], m["intercept"], trip(rows), trip(m["train"]))
    return {"within_instance_auc": round(within_num / within_den, 4) if within_den else None,
            "instance_indicator_auc": None if auc(y, ind) is None else round(auc(y, ind), 4),
            "ranking_utility": {k: util.get(k) for k in ("zustand", "urteil", "grund") if util.get(k) is not None},
            "log_loss": round(float(log_loss(y, np.clip(p, 1e-12, 1 - 1e-12), labels=[0, 1])), 4),
            "per_instance": per_counts}


def counts(rows, md):
    y = [yy for _f, yy, _o, _w in rows]
    return {"rows": len(rows), "failures": len(y) - sum(y), "conversations": len({md[o][1] for _f, _y, o, _w in rows}),
            "actions": len({o for _f, _y, o, _w in rows})}


def main():
    copy, expected, work_dir, out = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
    t0 = time.time()
    res = {"plan": "docs/PLAN_Z7_ROUTER_INFRA_PAIRED.md vi-mcp-z7 1c0c71b6 sha256 c784991b918ae22980343e85ceb4389954b9e03c53314e96330c586fb8a9c0dd",
           "code_commit": subprocess.run(["git", "-C", str(Path(__file__).resolve().parents[2]), "rev-parse", "HEAD"], capture_output=True,
                                         text=True).stdout.strip(), "copy": copy}
    res["copy_sha_before"] = sha256(copy)
    assert res["copy_sha_before"] == expected, "copy sha mismatch"
    work_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(work_dir, 0o700)
    work = work_dir / "vi.db"
    shutil.copy2(copy, work)
    os.chmod(work, 0o600)
    res["work_copy_sha_at_start"] = sha256(work)
    g.open_db(work)
    try:
        md = meta()
        U, ips_u = stream(())
        F, ips_f = stream(OUTAGE)
        ts = lambda r: md[r[2]][0]  # noqa: E731
        # E1: the product's holdout rule on the filtered stream
        n_test = learning._holdout_size([yy for _f, yy, _o, _w in F], [o for _f, _y, o, _w in F])
        t_h = ts(F[-n_test])
        res["t_h"] = t_h
        res["holdout_rule"] = {"filtered_stream": len(F), "n_test": n_test, "unfiltered_stream": len(U)}
        trU = [(r, i) for r, i in zip(U, ips_u) if ts(r) < t_h]
        trF = [(r, i) for r, i in zip(F, ips_f) if ts(r) < t_h]
        rows = [r for r in U if ts(r) >= t_h]
        rows_f = [r for r in F if ts(r) >= t_h]
        res["E1"] = {"window": [t_h, "end of copy"], "rows_unfiltered": len(rows), "rows_filtered": len(rows_f),
                     "outage_rows_in_window": sum(1 for r in rows if md[r[2]][3] in OUTAGE),
                     "identical_rows": [(o, yy) for _f, yy, o, _w in rows] == [(o, yy) for _f, yy, o, _w in rows_f]}
        e1 = {}
        for name, tr, nh in (("U", trU, False), ("F", trF, False), ("U_no_host", trU, True), ("F_no_host", trF, True)):
            m = fit([r for r, _ in tr], [i for _, i in tr], no_host=nh)
            p = score(m, rows)
            e1[name] = {"model": m, "p": p}
            res["E1"][name] = {"n_train": m["n_train"], "C": m["C"], "off_policy": m["off_policy"],
                               "auc": round(auc(np.array([yy for _f, yy, _o, _w in rows]), p), 4), **secondary(m, rows, p, md)}
        y1 = np.array([yy for _f, yy, _o, _w in rows])
        groups = [md[o][1] for _f, _y, o, _w in rows]
        res["E1"]["counts"] = counts(rows, md)
        for a, b in (("U", "F"), ("U_no_host", "F_no_host")):
            pa, pb = e1[a]["p"], e1[b]["p"]
            ci, nb = boot(groups, lambda idx: (None if len(set(y1[idx].tolist())) < 2 else
                                               roc_auc_score(y1[idx], pa[idx]) - roc_auc_score(y1[idx], pb[idx])))
            res["E1"][f"diff_{a}_minus_{b}"] = {"value": round(res["E1"][a]["auc"] - res["E1"][b]["auc"], 4), "ci95": ci, "resamples_used": nb}
        for k in ("U", "F"):
            ci, nb = boot(groups, lambda idx, k=k: None if len(set(y1[idx].tolist())) < 2 else roc_auc_score(y1[idx], e1[k]["p"][idx]))
            res["E1"][k]["auc_ci95"] = ci
        # E2: the outage window
        trU2 = [(r, i) for r, i in zip(U, ips_u) if ts(r) < E2_TRAIN_END]
        trF2 = [(r, i) for r, i in zip(F, ips_f) if ts(r) < E2_TRAIN_END]
        win = [r for r in U if E2_WINDOW[0] <= ts(r) < E2_WINDOW[1]]
        clean_mask = np.array([md[r[2]][3] not in OUTAGE for r in win])
        y2 = np.array([yy for _f, yy, _o, _w in win])
        g2 = [md[o][1] for _f, _y, o, _w in win]
        res["E2"] = {"train_end": E2_TRAIN_END, "window": list(E2_WINDOW), "counts_all": counts(win, md),
                     "counts_clean": counts([r for r, keep in zip(win, clean_mask) if keep], md),
                     "outage_rows": int((~clean_mask).sum()),
                     "outage_rows_by_class": dict(Counter(md[r[2]][3] for r in win if md[r[2]][3] in OUTAGE))}
        e2 = {}
        for name, tr in (("U", trU2), ("F", trF2)):
            m = fit([r for r, _ in tr], [i for _, i in tr])
            p = score(m, win)
            e2[name] = p
            clean_rows = [r for r, keep in zip(win, clean_mask) if keep]
            res["E2"][name] = {"n_train": m["n_train"], "C": m["C"], "off_policy": m["off_policy"],
                               "auc_all": round(auc(y2, p), 4), "auc_clean": round(auc(y2[clean_mask], p[clean_mask]), 4),
                               "secondary_all": secondary(m, win, p, md), "secondary_clean": secondary(m, clean_rows, p[clean_mask], md)}

        def auc_on(idx, p, clean):
            sel = idx[clean_mask[idx]] if clean else idx
            return None if len(set(y2[sel].tolist())) < 2 else roc_auc_score(y2[sel], p[sel])
        for name in ("U", "F"):
            p = e2[name]
            for which, clean in (("all", False), ("clean", True)):
                ci, _nb = boot(g2, lambda idx, p=p, clean=clean: auc_on(idx, p, clean))
                res["E2"][name][f"auc_{which}_ci95"] = ci
            ci, nb = boot(g2, lambda idx, p=p: (lambda a, b: None if a is None or b is None else a - b)(auc_on(idx, p, False), auc_on(idx, p, True)))
            res["E2"][f"{name}_all_minus_clean"] = {"value": round(res["E2"][name]["auc_all"] - res["E2"][name]["auc_clean"], 4), "ci95": ci,
                                                    "resamples_used": nb}
        for which, clean in (("all", False), ("clean", True)):
            ci, nb = boot(g2, lambda idx, clean=clean: (lambda a, b: None if a is None or b is None else a - b)(auc_on(idx, e2["U"], clean),
                                                                                                                auc_on(idx, e2["F"], clean)))
            res["E2"][f"U_minus_F_{which}"] = {"value": round(res["E2"]["U"][f"auc_{which}"] - res["E2"]["F"][f"auc_{which}"], 4), "ci95": ci,
                                               "resamples_used": nb}
        d1 = res["E2"]["U_all_minus_clean"]
        d2 = res["E1"]["diff_U_minus_F"]
        res["decisions"] = {
            "D1_auc_came_from_outage": {"holds": bool(d1["value"] >= 0.10 and d1["ci95"] and d1["ci95"][0] > 0),
                                        "U_all_minus_clean": d1["value"], "ci95": d1["ci95"]},
            "D2_outage_labels_inflate_later_discrimination": {"holds": bool(d2["ci95"] and d2["ci95"][0] > 0), "U_minus_F": d2["value"],
                                                              "ci95": d2["ci95"]},
            "D3_description": {name: {"within_instance_auc": res["E1"][name]["within_instance_auc"],
                                      "instance_indicator_auc": res["E1"][name]["instance_indicator_auc"], "pooled_auc": res["E1"][name]["auc"],
                                      "consistent": bool((res["E1"][name]["within_instance_auc"] or 1) <= 0.60 and
                                                         res["E1"][name]["instance_indicator_auc"] is not None and
                                                         abs(res["E1"][name]["instance_indicator_auc"] - res["E1"][name]["auc"]) <= 0.05)}
                               for name in ("U", "F")}}
    finally:
        g.close_db()
        for x in list(work_dir.iterdir()):
            x.unlink()
        work_dir.rmdir()
        res["work_copy_deleted_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    res["copy_sha_after"] = sha256(copy)
    res["seconds"] = round(time.time() - t0, 1)
    out.write_text(json.dumps(res, indent=1, default=str) + "\n")
    os.chmod(out, 0o600)
    print(json.dumps(res["decisions"], indent=1))


if __name__ == "__main__":
    main()
