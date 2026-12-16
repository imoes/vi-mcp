#!/usr/bin/env python3
"""Z19 Phase 0 (PREREG_Z19_DRAFT.md with AMEND_Z19_1, _2, _3): hint labels from withheld hints, offline on the logged data.

  python3 -I scripts/z19_phase0.py COPY.db OUT_DIR [--design-only]

COPY.db is opened only as file:COPY.db?mode=ro&immutable=1; its sha256 is checked before and after (a mismatch stops). Nothing of
vi_mcp is imported (the server code would run its migration on the copy). Every implementation choice the pre-registration leaves
open is fixed in docs/AMEND_Z19_3.md; the section numbers below refer to it (C1 ...).

--design-only reads no outcome (no ok tag) and writes design_summary.json: the counts that need no outcome.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import random
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

COPY_SHA = "213009354f1a1d8e3b4c5e3a1d39bca57cb864bbfed80cdc741cabc180ba3e69"
WINDOW = ("2026-11-16T00:00:00Z", "2026-12-16T00:00:00Z")
SEED = 20261215
EPSILON, BUDGET, TAU, OVERLAP, ESS_LABEL, ESS_ARM = 0.1, 4, 0.05, 0.01, 200, 1000
BOOT = 10_000
NEW_DAYS = 7  # vi_mcp/metrics.py NEW_DAYS (hint_features age:new)
TRIGGER_KINDS = ("tool:", "skill:", "host:", "topic:", "error:")  # vi_mcp/learning.py TRIGGER_KINDS
KINDS = {"erfahrung": "experience", "antwort": "answer", "erkenntnis": "insight", "regel": "rule", "reflex": "reflex",
         "gespraech": "conversation", "suche": "search", "frage": "question", "selbst": "self", "schlaf": "sleep", "modell": "model",
         "skill": "skill", "bewertung": "rating", "bild": "image", "seite": "page", "vorschlag": "proposal", "maschine": "machine"}
# §7 restarts inside the window (and 0.83.2 before the cutoff): the release blocks of the stability check
RESTARTS = ["2026-12-08T14:31:00Z", "2026-12-10T10:18:23Z", "2026-12-10T12:18:14Z", "2026-12-10T15:33:29Z", "2026-12-12T06:51:33Z",
            "2026-12-15T16:00:24Z"]


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def connect(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
    try:
        con.execute("CREATE TABLE main.z19_write_probe(x)")
        raise SystemExit("STOP: the copy accepted a write")
    except sqlite3.OperationalError:
        pass
    return con


def parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


# ---------------------------------------------------------------- loading (design) ---------------------------------------------------

def load_actions(con) -> tuple[list[dict], collections.Counter]:
    """Eligible actions of the window (§3 Phase 0, the same filter as z19_count.sql), gate arm 'gate' left out and counted."""
    skipped = collections.Counter()
    out = []
    q = ("SELECT id, conversation, ts, json_extract(data, '$.before') FROM object WHERE kind = 'experience' AND mode = 'active' "
         "AND ts >= ? AND ts < ? AND json_extract(data, '$.before.offer') IS NOT NULL "
         "AND json_extract(data, '$.before.hold_probability') IS NOT NULL ORDER BY ts, id")
    for oid, conv, ts, before in con.execute(q, WINDOW):
        b = json.loads(before)
        gate = b.get("gate")
        if isinstance(gate, str):
            gate = json.loads(gate)
        if isinstance(gate, dict) and gate.get("arm") == "gate":
            skipped["gate_arm"] += 1
            continue
        order = b.get("order") if isinstance(b.get("order"), dict) else None
        held = list(b.get("held_back") or [])
        out.append({"id": oid, "conv": conv or f"none:{oid}", "ts": ts, "triggers": list(b.get("triggers") or []),
                    "offer": {h: float(p) for h, p in b["offer"].items()}, "q": float(b["hold_probability"]),
                    "shown": list(b.get("shown") or []), "held": held, "router": b.get("router") or "none",
                    "order": (order or {}).get("arm") or "none", "n_slate": len(held) if held else len(b.get("shown") or [])})
    return out, skipped


def hint_meta(con, ids: set[str]) -> dict[str, dict]:
    """Per hint: born ts, author instance, content cluster (C3)."""
    meta = {h: {"born": None, "instance": None, "cluster": None} for h in ids}
    lst = sorted(ids)
    for i in range(0, len(lst), 900):
        chunk = lst[i:i + 900]
        ph = ",".join("?" * len(chunk))
        for oid, ts, inst in con.execute(f"SELECT id, ts, instance FROM object WHERE id IN ({ph})", chunk):
            meta[oid].update(born=ts, instance=inst)
        for oid, cl in con.execute(f"SELECT id, cluster FROM content_cluster WHERE id IN ({ph})", chunk):
            meta[oid]["cluster"] = int(cl)
    return meta


def hint_kind(h: str) -> str:
    p = h.split(":", 1)[0]
    return KINDS.get(p, p)


def made_by(meta: dict) -> str:
    """C3: machine-made = written by the memory itself (instance 'vi', the hint line's 'from vi'); else agent-written."""
    return "machine" if meta.get("instance") == "vi" else "agent"


def action_feats(a: dict) -> dict:
    m = {t: 1.0 for t in a["triggers"] if t.startswith(TRIGGER_KINDS)}
    m[f"hour:{a['ts'][11:13]}"] = 1.0
    return m


def hint_feats(h: str, a: dict, meta: dict) -> dict:
    """C2: learning.hint_features as far as it is a function of the copy: hint id, kind, age:new, content group."""
    m = {f"hint:{h}": 1.0, f"hint_kind:{hint_kind(h)}": 1.0}
    born = meta[h]["born"]
    if born and (parse_ts(a["ts"]) - parse_ts(born)) <= timedelta(days=NEW_DAYS):
        m["age:new"] = 1.0
    if meta[h]["cluster"] is not None:
        m[f"content:{meta[h]['cluster']}"] = 1.0
    return m


def logging_support(offer: dict, q: float) -> tuple[list[tuple[float, frozenset]], str]:
    """C8a (AMEND_Z19_3 rev. 2): the exact joint distribution of the shown set, rebuilt from the logged offer and q as
    intuition.py at 5bfd1b57 draws it (propensities 266-277, the epsilon draw 416-420, the hold-back coin 431-433):
      places = the ranking's top (offer 1.0, and the last place 1 - eps when the budget is full); rest = the others (eps / |rest|);
      with prob eps (rest non-empty) one uniform rest candidate replaces the last place (full) or is added (not full);
      then the coin q hides the whole set. The coin is drawn only for an eligible action (places non-empty or exploration), and
      only eligible actions log hold_probability: with no places, a logged action is one whose epsilon draw fired.
    Returns (support [(p, set of candidate ids)], case)."""
    top = [h for h, p in offer.items() if p >= 1.0 or abs(p - (1.0 - EPSILON)) < 1e-9]
    last = [h for h, p in offer.items() if abs(p - (1.0 - EPSILON)) < 1e-9]
    rest = [h for h in offer if h not in top]
    sup = [(q, frozenset())]
    if not rest:
        return sup + [(1.0 - q, frozenset(top))], "no_rest"
    if not top:  # conditional on being logged: the epsilon draw fired
        return sup + [((1.0 - q) / len(rest), frozenset([r])) for r in rest], "no_places_conditional"
    full = bool(last)
    base = [h for h in top if h not in last] if full else list(top)
    sup.append(((1.0 - q) * (1.0 - EPSILON), frozenset(top)))
    sup += [((1.0 - q) * EPSILON / len(rest), frozenset(base + [r])) for r in rest]
    return sup, "full" if full else "not_full"


def pairs_of(a: dict) -> list[dict]:
    """§3.1 per candidate: x (shown), p_shown from the exact joint distribution (C8a), p_not, the side(s) that can hide it.
    C1: q is the logged one. The marginal is checked against (1 - q) * offer; a mismatch is counted (a['marginal_mismatch'])."""
    shown = set(a["shown"])
    sup, case = logging_support(a["offer"], a["q"])
    a["support"], a["case"] = sup, case
    a["marginal_mismatch"] = False
    out = []
    for h, off in a["offer"].items():
        ps = sum(p for p, S in sup if h in S)
        if abs(ps - (1.0 - a["q"]) * off) > 1e-6:
            a["marginal_mismatch"] = True
        pn = 1.0 - ps
        src = "hold" if off >= 1.0 else ("both" if abs(off - (1.0 - EPSILON)) < 1e-9 else "eps")
        out.append({"h": h, "x": 1 if h in shown else 0, "ps": ps, "pn": pn, "src": src,
                    "overlap": ps >= OVERLAP and pn >= OVERLAP})
    a["x_in_support"] = frozenset(h for h in a["offer"] if h in shown) in {S for _, S in sup}
    return out


def z_vec(cands: list[str], S) -> np.ndarray:
    v = np.zeros(len(cands) + 1)
    v[0] = 1.0
    for i, h in enumerate(cands):
        if h in S:
            v[1 + i] = 1.0
    return v


def pi_weight(a: dict, S_pi) -> tuple[float, bool]:
    """C8b: the general pseudoinverse weight w = z_pi^T Gamma^+ z_x, z = [1; x], Gamma = E_mu[z z^T] over the exact support
    (Swaminathan et al. 1605.04812); identifiable iff P z_pi = z_pi with P = Gamma Gamma^+ (within 1e-9)."""
    cands = list(a["offer"])
    if not cands:
        return 1.0, True
    if "_pi" not in a:  # Gamma, its pseudoinverse and the projector depend on the action only, not on the policy
        G = sum(p * np.outer(z_vec(cands, S), z_vec(cands, S)) for p, S in a["support"])
        Gp = np.linalg.pinv(G, rcond=1e-12)
        a["_pi"] = (Gp, G @ Gp, z_vec(cands, {p["h"] for p in a["pairs"] if p["x"] == 1}))
    Gp, P, zx = a["_pi"]
    zp = z_vec(cands, S_pi)
    ident = bool(np.max(np.abs(P @ zp - zp)) <= 1e-9)
    return float(zp @ Gp @ zx), ident


def w_product(a: dict, S_pi) -> float:
    """The product-form weight of the first version (rev. 1), kept only for the unit test that shows its bias here."""
    if not a["pairs"]:
        return 1.0
    w = sum((1.0 / p["ps"] if p["x"] == 1 else 1.0 / p["pn"]) for p in a["pairs"] if (p["h"] in S_pi) == (p["x"] == 1))
    return w - (len(a["pairs"]) - 1)


def split_of(actions: list[dict]) -> dict[str, str]:
    convs = sorted({a["conv"] for a in actions})
    random.Random(SEED).shuffle(convs)
    n = len(convs)
    a, b = int(round(0.6 * n)), int(round(0.8 * n))
    return {c: ("train" if i < a else "dev" if i < b else "test") for i, c in enumerate(convs)}


def release_block(ts: str) -> str:
    k = sum(1 for r in RESTARTS if ts >= r)
    return f"block{k}"


def mde_pp(n: int, q: float, p: float = 0.9) -> float:
    """§5: two-proportion MDE, two-sided 5 %, 80 % power."""
    if n <= 0 or q <= 0 or q >= 1:
        return float("nan")
    return 100 * (1.959964 + 0.841621) * math.sqrt(p * (1 - p) * (1 / (n * q) + 1 / (n * (1 - q))))


def design_summary(actions, skipped, meta, split) -> dict:
    src_by_hint = collections.defaultdict(set)
    n_pairs = collections.Counter()
    for a in actions:
        for p in a["pairs"]:
            n_pairs["all"] += 1
            if not p["overlap"]:
                n_pairs["left_out_overlap"] += 1
                continue
            n_pairs["overlap"] += 1
            src_by_hint[p["h"]] |= {"hold", "eps"} if p["src"] == "both" else {p["src"]}
    label_side = collections.Counter("both" if s == {"hold", "eps"} else ("hold_back_only" if s == {"hold"} else "eps_only")
                                     for s in src_by_hint.values())
    qs = collections.Counter(a["q"] for a in actions)
    q_main = max(qs, key=qs.get)
    return {"actions_eligible": len(actions), "skipped": dict(skipped), "hold_probability": {str(k): v for k, v in qs.items()},
            "logging_case": dict(collections.Counter(a["case"] for a in actions)),
            "marginal_mismatch_actions": dict(collections.Counter(a["case"] for a in actions if a["marginal_mismatch"])),
            "logged_set_not_in_support": dict(collections.Counter(a["case"] for a in actions if not a["x_in_support"])),
            "held_back_actions": sum(1 for a in actions if a["held"]),
            "conversations": len({a["conv"] for a in actions}),
            "split_conversations": dict(collections.Counter(split.values())),
            "split_actions": dict(collections.Counter(split[a["conv"]] for a in actions)),
            "pairs": dict(n_pairs), "candidates_with_overlap": len(src_by_hint), "candidates_by_label_side": dict(label_side),
            "hints_made_by": dict(collections.Counter(made_by(meta[h]) for h in src_by_hint)),
            "hints_with_content_group": sum(1 for h in src_by_hint if meta[h]["cluster"] is not None),
            "router": dict(collections.Counter(a["router"] for a in actions)),
            "order_arm": dict(collections.Counter(a["order"] for a in actions)),
            "release_block": dict(collections.Counter(release_block(a["ts"]) for a in actions)),
            "mde_pp_whole_set_hold_back": {"n": len(actions), "q": q_main, "mde_pp": round(mde_pp(len(actions), q_main), 2)}}


# ---------------------------------------------------------------- outcome part --------------------------------------------------------

def load_ok(con, ids: list[str]) -> dict[str, int]:
    ok = {}
    for i in range(0, len(ids), 900):
        chunk = ids[i:i + 900]
        ph = ",".join("?" * len(chunk))
        for oid, tag in con.execute(f"SELECT object_id, tag FROM tag WHERE object_id IN ({ph}) AND tag IN ('ok:yes', 'ok:no')", chunk):
            if oid in ok and ok[oid] != (tag == "ok:yes"):
                ok[oid] = None  # both tags: no label (C5)
            elif oid not in ok:
                ok[oid] = 1 if tag == "ok:yes" else 0
    return {k: v for k, v in ok.items() if v is not None}


def clip_at_fifth(w: np.ndarray) -> np.ndarray:
    """Bottou et al. Sec. 4.4 as fixed in §3.2: clip at the fifth-largest weight (no clip with fewer than 5 weights)."""
    if len(w) < 5:
        return w
    c = np.sort(w)[-5]
    return np.minimum(w, c)


def ess(w: np.ndarray) -> float:
    s2 = float(np.sum(w * w))
    return float(np.sum(w) ** 2 / s2) if s2 > 0 else 0.0


def dr_contrast(rows: list[tuple]) -> dict:
    """rows: (x, ps, pn, r, m1, m0). DR of P(ok|shown) - P(ok|not shown) with per-side clipping (C6)."""
    x = np.array([r[0] for r in rows], float)
    ws = np.where(x == 1, 1.0 / np.array([r[1] for r in rows]), 0.0)
    wn = np.where(x == 0, 1.0 / np.array([r[2] for r in rows]), 0.0)
    ws[x == 1] = clip_at_fifth(ws[x == 1])
    wn[x == 0] = clip_at_fifth(wn[x == 0])
    r = np.array([t[3] for t in rows], float)
    m1 = np.array([t[4] for t in rows], float)
    m0 = np.array([t[5] for t in rows], float)
    psi = m1 - m0 + ws * (r - m1) - wn * (r - m0)
    return {"L": float(psi.mean()), "n": len(rows), "ess_shown": ess(ws[x == 1]), "ess_not": ess(wn[x == 0]), "psi": psi}


def cluster_boot(values_by_cluster: list[np.ndarray], stat, n=BOOT, seed=SEED) -> np.ndarray:
    """Paired cluster bootstrap: resample clusters with replacement; stat(sums, counts) -> per-resample statistic vectors."""
    rng = np.random.default_rng(seed)
    k = len(values_by_cluster)
    out = []
    for start in range(0, n, 500):
        m = min(500, n - start)
        idx = rng.integers(0, k, size=(m, k))
        cnt = np.zeros((m, k))
        for j in range(m):
            cnt[j] = np.bincount(idx[j], minlength=k)
        out.append(stat(cnt))
    return np.concatenate(out, axis=0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("copy")
    ap.add_argument("out")
    ap.add_argument("--design-only", action="store_true")
    ap.add_argument("--dry-outcome", action="store_true", help="synthetic ok (no ok tag read); writes phase0_DRY.json")
    a_ = ap.parse_args()
    out = Path(a_.out)
    out.mkdir(parents=True, exist_ok=True)
    before = sha256(a_.copy)
    if before != COPY_SHA:
        raise SystemExit(f"STOP: copy sha256 {before} != {COPY_SHA}")
    con = connect(a_.copy)
    actions, skipped = load_actions(con)
    for a in actions:
        a["pairs"] = pairs_of(a)
    meta = hint_meta(con, {p["h"] for a in actions for p in a["pairs"]})
    split = split_of(actions)
    design = design_summary(actions, skipped, meta, split)
    design["copy_sha256_before"] = before
    if a_.design_only:
        design["copy_sha256_after"] = sha256(a_.copy)
        (out / "design_summary.json").write_text(json.dumps(design, indent=1) + "\n")
        print(json.dumps(design, indent=1))
        return 0 if design["copy_sha256_after"] == COPY_SHA else 3

    # ------------------------------------------------------------ outcomes (C5) ------------------------------------------------------
    if a_.dry_outcome:  # a synthetic outcome (Bernoulli 0.9, seed) to test the code path; the real ok tags are not read
        rng = random.Random(SEED)
        ok = {a["id"]: int(rng.random() < 0.9) for a in actions}
    else:
        ok = load_ok(con, [a["id"] for a in actions])
    unlabelled = sum(1 for a in actions if a["id"] not in ok)
    actions = [a for a in actions if a["id"] in ok]
    for a in actions:
        a["r"] = ok[a["id"]]
        a["split"] = split[a["conv"]]

    from scipy.optimize import minimize
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.linear_model import LogisticRegression

    # reward model (§3.4): pairs of train actions that pass the overlap rule; features action + hint + shown
    def pair_x(a, p, shown):
        f = dict(action_feats(a))
        f.update(hint_feats(p["h"], a, meta))
        f["shown"] = float(shown)
        return f
    train_pairs = [(a, p) for a in actions if a["split"] == "train" for p in a["pairs"] if p["overlap"]]
    dv = DictVectorizer()
    Xtr = dv.fit_transform([pair_x(a, p, p["x"]) for a, p in train_pairs])
    ytr = np.array([a["r"] for a, _ in train_pairs])
    rm = LogisticRegression(C=1.0, max_iter=2000).fit(Xtr, ytr)
    for a in actions:
        if not a["pairs"]:
            continue
        f1 = dv.transform([pair_x(a, p, 1) for p in a["pairs"]])
        f0 = dv.transform([pair_x(a, p, 0) for p in a["pairs"]])
        for p, m1, m0 in zip(a["pairs"], rm.predict_proba(f1)[:, 1], rm.predict_proba(f0)[:, 1]):
            p["m1"], p["m0"] = float(m1), float(m0)

    # labels (§3.2, C6): on train pairs; hint level, else (content group, made by), else made by; else no label
    by_hint = collections.defaultdict(list)
    for a, p in train_pairs:
        by_hint[p["h"]].append((p["x"], p["ps"], p["pn"], a["r"], p["m1"], p["m0"]))
    def key2(h):
        return (meta[h]["cluster"], made_by(meta[h]))
    by_g2, by_g3 = collections.defaultdict(list), collections.defaultdict(list)
    for h, rows in by_hint.items():
        by_g2[key2(h)] += rows
        by_g3[made_by(meta[h])] += rows
    cache2, cache3 = {}, {}
    label, level = {}, collections.Counter()
    for h, rows in by_hint.items():
        d = dr_contrast(rows)
        if d["ess_shown"] >= ESS_LABEL and d["ess_not"] >= ESS_LABEL:
            label[h] = d["L"]; level["hint"] += 1; continue
        k2 = key2(h)
        if k2[0] is not None:
            d2 = cache2.setdefault(k2, dr_contrast(by_g2[k2]))
            if d2["ess_shown"] >= ESS_LABEL and d2["ess_not"] >= ESS_LABEL:
                label[h] = d2["L"]; level["content_group_and_made_by"] += 1; continue
        k3 = made_by(meta[h])
        d3 = cache3.setdefault(k3, dr_contrast(by_g3[k3]))
        if d3["ess_shown"] >= ESS_LABEL and d3["ess_not"] >= ESS_LABEL:
            label[h] = d3["L"]; level["made_by"] += 1; continue
        level["no_label"] += 1

    # R-DR and R-rand (§3.3, C7): linear score on hint features, softmax-KL to softmax(L / tau) per train action
    hv = DictVectorizer()
    hv.fit([hint_feats(p["h"], a, meta) for a in actions for p in a["pairs"]])
    def fit_router(target_of) -> np.ndarray:
        groups = []
        for a in actions:
            if a["split"] != "train":
                continue
            hs = [p["h"] for p in a["pairs"] if p["h"] in label]
            if len(hs) < 2:
                continue
            t = np.array(target_of(a, hs)) / TAU
            t = np.exp(t - t.max()); t /= t.sum()
            groups.append((hv.transform([hint_feats(h, a, meta) for h in hs]), t))
        dim = len(hv.feature_names_)
        def f(w):
            loss, grad = 0.5 * float(w @ w), w.copy()
            for X, t in groups:
                s = X @ w
                s = s - s.max()
                pr = np.exp(s); pr /= pr.sum()
                loss += float(np.sum(t * (np.log(t + 1e-300) - np.log(pr + 1e-300))))
                grad += X.T @ (pr - t)
            return loss, grad
        res = minimize(f, np.zeros(dim), jac=True, method="L-BFGS-B", options={"maxiter": 500})
        return res.x, len(groups), bool(res.success)
    w_dr, n_dr, conv_dr = fit_router(lambda a, hs: [label[h] for h in hs])
    perm_rng = random.Random(SEED)
    def permuted(a, hs):
        v = [label[h] for h in hs]
        perm_rng.shuffle(v)
        return v
    w_rand, n_rand, conv_rand = fit_router(permuted)

    def scores(a, w):
        if not a["pairs"]:
            return np.zeros(0)
        return hv.transform([hint_feats(p["h"], a, meta) for p in a["pairs"]]) @ w

    def top_k(a, w, k=BUDGET):
        s = scores(a, w)
        order = np.argsort(-s, kind="stable")[:k]
        return {a["pairs"][i]["h"] for i in order}

    def selector(a, w, theta):
        s = scores(a, w) * TAU
        order = [i for i in np.argsort(-s, kind="stable") if s[i] > theta][:BUDGET]
        return {a["pairs"][i]["h"] for i in order}

    # policy value (§3.4, C8): additive DR with the pseudoinverse weight, clipped at the arm's fifth-largest weight; SNIPS as check
    def m_hat(a, S):
        if not a["pairs"]:
            return float(a["r"])
        base = float(np.mean([p["m0"] for p in a["pairs"]]))
        return min(1.0, max(0.0, base + sum(p["m1"] - p["m0"] for p in a["pairs"] if p["h"] in S)))

    def arm_terms(acts, policy, with_ident=False):
        w, mpi, mlog, r, ident = [], [], [], [], []
        for a in acts:
            S = policy(a)
            logged = {p["h"] for p in a["pairs"] if p["x"] == 1}
            wi, idf = pi_weight(a, S)
            w.append(wi); ident.append(idf); mpi.append(m_hat(a, S)); mlog.append(m_hat(a, logged)); r.append(a["r"])
        w = np.array(w)
        w = np.minimum(w, np.sort(w)[-5]) if len(w) >= 5 else w
        t = (w, np.array(mpi), np.array(mlog), np.array(r, float))
        return (t, np.array(ident)) if with_ident else t

    def value(terms):
        w, mpi, mlog, r = terms
        psi = mpi + w * (r - mlog)
        snips = float(np.sum(w * r) / np.sum(w)) if np.sum(w) != 0 else float("nan")
        return float(psi.mean()), snips, ess(w), psi

    dev = [a for a in actions if a["split"] == "dev"]
    test = [a for a in actions if a["split"] == "test"]
    # selector threshold on dev (C9): candidate thresholds = the 0, 5, ..., 100 % quantiles of dev scores, and +inf (show none)
    dev_s = np.concatenate([scores(a, w_dr) * TAU for a in dev if a["pairs"]] or [np.zeros(1)])
    grid = sorted(set(np.quantile(dev_s, np.linspace(0, 1, 21)).tolist())) + [float("inf")]
    dev_vals = [(value(arm_terms(dev, lambda a, t=t: selector(a, w_dr, t)))[0], t) for t in grid]
    best_v, theta = max(dev_vals, key=lambda x: x[0])  # the first maximum in grid order (lowest threshold) on a tie

    arms = {"R-DR": lambda a: top_k(a, w_dr), "R-rand": lambda a: top_k(a, w_rand),
            "selector": lambda a: selector(a, w_dr, theta), "R-none": lambda a: set()}
    res, psis = {}, {}
    for name, pol in arms.items():
        terms, ident = arm_terms(test, pol, with_ident=True)
        v, sn, e, psi = value(terms)
        n_id = int(ident.sum())
        res[name] = {"V_DR": v, "V_SNIPS": sn, "ESS": e, "w_min": float(terms[0].min()), "w_max_clipped": float(terms[0].max()),
                     "identifiable_actions": n_id, "test_actions": len(test),
                     "identifiable_share": n_id / len(test) if test else None,
                     "supported": bool(e >= ESS_ARM and n_id == len(test))}
        if 0 < n_id < len(test):  # descriptive only: the identifiable subset, with its own clip
            sub = [a for a, i in zip(test, ident) if i]
            vs, sns, es, _ = value(arm_terms(sub, pol))
            res[name]["identifiable_subset_descriptive"] = {"V_DR": vs, "V_SNIPS": sns, "ESS": es, "n": len(sub)}
        psis[name] = psi
    res["selector"]["mean_hints_shown"] = float(np.mean([len(selector(a, w_dr, theta)) for a in test]))
    rnow = np.array([a["r"] for a in test], float)
    res["R-now"] = {"V": float(rnow.mean()), "n": len(test), "note": "plain mean of ok, no weights (§3.3)"}
    held = np.array([a["r"] for a in test if a["held"]], float)
    res["R-none_holdback_mean"] = {"V": float(held.mean()) if len(held) else None, "n": int(len(held)),
                                   "note": "mean ok of the test hold-back actions (§3.3 R-none); the DR row 'R-none' is its check"}

    # cluster bootstrap on test (§3.4): per-cluster sums of the per-action terms, paired across arms
    convs = sorted({a["conv"] for a in test})
    ci = {c: i for i, c in enumerate(convs)}
    cidx = np.array([ci[a["conv"]] for a in test])
    k = len(convs)
    def csum(v):
        return np.bincount(cidx, weights=v, minlength=k)
    n_c = np.bincount(cidx, minlength=k).astype(float)
    S = {name: csum(psis[name]) for name in psis}
    S["R-now"] = csum(rnow)
    def stat(cnt):
        nn = cnt @ n_c
        cols = [cnt @ S["R-DR"] / nn, cnt @ S["R-rand"] / nn, cnt @ S["selector"] / nn, cnt @ S["R-now"] / nn]
        return np.stack(cols, axis=1)
    bs = cluster_boot([None] * k, stat)
    d_main = bs[:, 0] - bs[:, 1]
    q05 = float(np.quantile(d_main, 0.05))
    point = res["R-DR"]["V_DR"] - res["R-rand"]["V_DR"]
    snips_d = res["R-DR"]["V_SNIPS"] - res["R-rand"]["V_SNIPS"]
    both_ess = res["R-DR"]["supported"] and res["R-rand"]["supported"]
    if not res["R-DR"]["supported"]:
        why = []
        if res["R-DR"]["ESS"] < ESS_ARM:
            why.append("ESS below 1,000")
        if res["R-DR"]["identifiable_actions"] < len(test):
            why.append("not identifiable on every test action")
        decision = f"no decision (R-DR unsupported: {', '.join(why)})"
    elif not both_ess:
        decision = "no decision (R-rand unsupported)"
    elif np.sign(point) != np.sign(snips_d):
        decision = "no decision (DR and SNIPS disagree in sign)"
    elif q05 > 0:
        decision = "the withheld-hint labels carry signal"
    else:
        decision = "not shown: V(R-DR) is not above V(R-rand) at q.05"
    desc = {"R-DR_minus_R-now": {"point": res["R-DR"]["V_DR"] - res["R-now"]["V"],
                                 "q025": float(np.quantile(bs[:, 0] - bs[:, 3], 0.025)),
                                 "q975": float(np.quantile(bs[:, 0] - bs[:, 3], 0.975))},
            "selector_minus_R-now": {"point": res["selector"]["V_DR"] - res["R-now"]["V"],
                                     "q025": float(np.quantile(bs[:, 2] - bs[:, 3], 0.025)),
                                     "q975": float(np.quantile(bs[:, 2] - bs[:, 3], 0.975))}}

    # report-only splits (§3.2 slate size, §7 release block and router, AMEND_2 order arm): the overall DR contrast over all pairs
    def overall(acts):
        rows = [(p["x"], p["ps"], p["pn"], a["r"], p["m1"], p["m0"]) for a in acts for p in a["pairs"] if p["overlap"]]
        if not rows:
            return None
        cl = [a["conv"] for a in acts for p in a["pairs"] if p["overlap"]]
        d = dr_contrast(rows)
        cs = sorted(set(cl)); m = {c: i for i, c in enumerate(cs)}
        idx = np.array([m[c] for c in cl])
        s_c = np.bincount(idx, weights=d["psi"], minlength=len(cs))
        n_pc = np.bincount(idx, minlength=len(cs)).astype(float)
        b = cluster_boot([None] * len(cs), lambda cnt: ((cnt @ s_c) / (cnt @ n_pc))[:, None], seed=SEED)[:, 0]
        return {"L": d["L"], "pairs": d["n"], "actions": len(acts), "ess_shown": round(d["ess_shown"], 1),
                "ess_not": round(d["ess_not"], 1), "q025": float(np.quantile(b, 0.025)), "q975": float(np.quantile(b, 0.975))}
    splits = {}
    for name, keyf in [("slate_size", lambda a: str(min(a["n_slate"], 4)) if a["n_slate"] else "0"),
                       ("release_block", lambda a: release_block(a["ts"])), ("router", lambda a: a["router"]),
                       ("order_arm", lambda a: a["order"])]:
        cells = collections.defaultdict(list)
        for a in actions:
            cells[keyf(a)].append(a)
        splits[name] = {c: overall(v) for c, v in sorted(cells.items())}

    after = sha256(a_.copy)
    result = {"design": design, "unlabelled_actions_left_out": unlabelled, "labelled_actions": len(actions),
              "labelled_by_split": dict(collections.Counter(a["split"] for a in actions)),
              "reward_model": {"train_pairs": len(train_pairs), "features": len(dv.feature_names_)},
              "labels": {"level": dict(level), "hints_labelled": len(label)},
              "router_fit": {"R-DR": {"train_actions": n_dr, "converged": conv_dr},
                             "R-rand": {"train_actions": n_rand, "converged": conv_rand}},
              "selector_threshold": {"theta": theta, "dev_value": best_v, "grid_size": len(grid)},
              "arms_test": res, "decision_contrast": {"point_DR": point, "point_SNIPS": snips_d, "q05_DR": q05,
                                                      "bootstrap": BOOT, "seed": SEED},
              "decision": decision, "descriptive": desc, "splits_report_only": splits,
              "copy_sha256_before": before, "copy_sha256_after": after}
    result["dry_outcome"] = bool(a_.dry_outcome)
    name = "phase0_DRY.json" if a_.dry_outcome else "phase0_result.json"
    (out / name).write_text(json.dumps(result, indent=1, default=float) + "\n")
    print(json.dumps({k: result[k] for k in ("decision", "decision_contrast", "arms_test", "labels")}, indent=1, default=float))
    return 0 if after == COPY_SHA else 3


if __name__ == "__main__":
    sys.exit(main())
