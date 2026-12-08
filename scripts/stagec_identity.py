"""Z13 stage C: does asking for the tokens' log probabilities change what the model answers? (docs/CHECK_Z13_STAGEC.md)

Runs the shipped LVc flow (inventory_lvc, as inventory_auto runs it) over a set of spent questions three times, in this order:
  A1  the request as it passed the gate (inventory_shadow.model_client)
  B   the same request plus logprobs (inventory_auto._post, every reply checked)
  A2  as A1 again — how much the model differs from itself (the repeat floor)
A whole pass lies between two requests of one question, so no reply comes from a warm prefix cache. One request in flight; waits while
the server's slots are busy. Nothing is written to a memory; the questions and the output stay where --out says.

  python -I scripts/stagec_identity.py run --kb KB.lp --questions Q.jsonl --url URL --expect MODEL_ID --out DIR
  python -I scripts/stagec_identity.py compare --out DIR [--gold GOLD.jsonl]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.request
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
PASSES = ("A1", "B", "A2")
NONE = "goal(none)."


def _get(url: str):
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=15) as r:
        return json.load(r)


def _wait(base: str, max_s: float = 900.0) -> bool:
    t = time.monotonic()
    while time.monotonic() - t < max_s:
        try:
            if not any(s.get("is_processing") for s in _get(base + "/slots")):
                return True
        except Exception:  # noqa: BLE001 — no /slots: no waiting
            return True
        time.sleep(2)
    return False


def final_of(A, R, L, kb, every, pages, q: str, call) -> tuple[str | None, str | None]:
    """The runner's final (None = no round parsed) and the error class, as RESULT_Z13_6 counts them."""
    names = R.names_for(kb, [], q)
    units, images = R.mentioned(q, kb.known_units()), R.mentioned(q, kb.known_images())
    rounds, ok = L.goal_step(R, kb, pages, every, q, names, units, images, call, contrast=True)
    if not ok:
        return None, rounds[-1].get("error")
    goal = R.parse_goal(rounds[-1]["atom"])[0]
    if goal is None:
        return NONE, None
    return (L.atom_str(goal) if L.check_step(q, goal, call, L.SYSTEM_CHECK_C)["verdict"] == "same" else NONE), None


def run(a) -> int:
    from vi_mcp import inventory_auto as A, inventory_facts as F, inventory_lvc as L, inventory_rules as R, inventory_shadow as S
    kb = F.Kb(sorted({x.strip() for x in Path(a.kb).read_text().splitlines() if x.strip()}))
    every, pages = list(kb.by_page), F.Pages({})
    qs = [json.loads(x) for x in Path(a.questions).read_text().splitlines() if x.strip()]
    cfg = {"url": a.url, "token": "", "model": ""}
    base = A._base(a.url)
    A.MODEL = {**cfg, "expect": a.expect}
    out = Path(a.out)
    out.mkdir(parents=True)
    plain = S.model_client(cfg)

    def checked(m, gr):
        return A._checked(A._post(cfg, m, gr), gr)
    for name in PASSES:
        pin = A.pin(force=True)
        if pin["state"] != "pinned":
            print(f"pass {name}: model check {pin['state']} — stopped")
            return 2
        call = checked if name == "B" else plain
        unhealthy = 0
        with (out / f"{name}.jsonl").open("x", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "meta", "pass": name, "t": time.time(), "pin": {k: pin[k] for k in ("state", "build", "speculative")},
                                "questions_sha256": hashlib.sha256(Path(a.questions).read_bytes()).hexdigest(), "n": len(qs)}) + "\n")
            for it in qs:
                _wait(base)
                try:
                    final, err = final_of(A, R, L, kb, every, pages, it["q"], call)
                except A.Unhealthy:
                    final, err, unhealthy = None, "unhealthy", unhealthy + 1
                except Exception as e:  # noqa: BLE001 — recorded, the run goes on
                    final, err = None, f"{type(e).__name__}"
                f.write(json.dumps({"id": it["id"], "final": final, "error": err}) + "\n")
                f.flush()
                if unhealthy > 5:
                    print("more than five unhealthy replies: the model is faulty — stopped, the run says nothing")
                    return 2
        print(f"pass {name}: done")
    return 0


def _rows(p: Path) -> tuple[dict, dict]:
    rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    return rows[0], {r["id"]: r for r in rows[1:]}


def decide(a1: dict, b: dict, a2: dict, gold: dict | None = None) -> dict:
    """The rule of docs/CHECK_Z13_STAGEC.md. Pure."""
    ids = list(a1)
    db = {i for i in ids if a1[i]["final"] != b[i]["final"]}
    da = {i for i in ids if a1[i]["final"] != a2[i]["final"]}
    x, y = len(db - da), len(da - db)  # only with logprobs different / only in the plain repeat different
    n = x + y
    p = sum(comb(n, k) for k in range(x, n + 1)) / 2 ** n if n else 1.0
    out = {"items": len(ids), "b_differs": len(db), "repeat_differs": len(da), "only_b": x, "only_repeat": y, "p_one_sided": round(p, 4),
           "failed_calls": {k: sum(1 for r in d.values() if r["error"]) for k, d in (("A1", a1), ("B", b), ("A2", a2))},
           "unhealthy_b": sum(1 for r in b.values() if r["error"] == "unhealthy")}
    if gold is not None:
        out["wrong_b"] = sum(1 for i in ids if b[i]["final"] not in (None, NONE) and b[i]["final"] not in gold.get(i, []))
    out["valid"] = len(a1) == len(b) == len(a2) > 0 and out["unhealthy_b"] == 0
    out["same"] = out["valid"] and p >= 0.05 and (gold is None or out["wrong_b"] <= 6)
    return out


def compare(a) -> int:
    d = Path(a.out)
    m = {k: _rows(d / f"{k}.jsonl") for k in PASSES}
    gold = None
    if a.gold:
        gold = {}
        for x in Path(a.gold).read_text().splitlines():
            if x.strip():
                r = json.loads(x)
                gold[r["id"]] = [NONE] if r.get("gold") in (None, "none") else r["gold"] if isinstance(r["gold"], list) else [r["gold"]]
    res = decide(*(m[k][1] for k in PASSES), gold)
    res["pins"] = {k: m[k][0]["pin"] for k in PASSES}
    print(json.dumps(res))
    return 0 if res["same"] else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    for k in ("--kb", "--questions", "--url", "--expect", "--out"):
        r.add_argument(k, required=True)
    c = sub.add_parser("compare")
    c.add_argument("--out", required=True)
    c.add_argument("--gold")
    o = ap.parse_args()
    sys.exit(run(o) if o.cmd == "run" else compare(o))
