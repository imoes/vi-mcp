"""Z13 stage C: does asking for the tokens' log probabilities change what the model answers? (docs/CHECK_Z13_STAGEC.md)

Runs the shipped LVc flow (inventory_lvc, as inventory_auto runs it) over a set of spent questions three times, in this order:
  A1  the request as it passed the gate (inventory_shadow.model_client)
  B   the same request plus logprobs (inventory_auto._post, every reply checked)
  A2  as A1 again — how much the model differs from itself (the repeat floor)
A whole pass lies between two requests of one question, so no reply comes from a warm prefix cache. One request in flight; waits while
the server's slots are busy. In every pass a health probe (a fixed question with logprobs, no item) runs at the start, every PROBE_EVERY
questions and at the end: the plain passes carry no other check, and a faulty repeat would hide a difference. Any unhealthy reply or
failed call makes the run void. Nothing is written to a memory; the questions and the output stay where --out says.

  python -I scripts/stagec_identity.py run --kb KB.lp --questions Q.jsonl --url URL --expect MODEL_ID --out DIR
  python -I scripts/stagec_identity.py compare --out DIR --gold GOLD.jsonl
  python -I scripts/stagec_identity.py power [--floor 8]      what the sign test would miss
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
PROBE_EVERY = 25       # questions between two health probes of a pass
FLOOR_MAX = 20         # more items than this differing in the plain repeat: the run is too noisy to say anything (two runs on the set: 8)
WRONG_MAX = 6          # Z13-6's bar, on its 599 items
ALPHA = 0.05


def probe_ok(A, L, cfg: dict) -> bool:
    """One fixed yes/no request under the check grammar, with logprobs: the model is healthy and answers it right."""
    msgs = [{"role": "system", "content": L.SYSTEM_CHECK_C},
            {"role": "user", "content": "Question: How many guests does Proxmox node alpha7 list in total?\n"
                                        f"Sentence (EN): {L.render(('count_guests', 'alpha7', None), 0)}\n"
                                        f"Satz (DE): {L.render(('count_guests', 'alpha7', None), 1)}"}]
    try:
        r = A._post(cfg, msgs, L.CHECK_GBNF)
    except Exception:  # noqa: BLE001 — no answer is not a healthy answer
        return False
    return A.healthy(r) and r["text"] == "same"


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
    """The runner's final (None = the goal stayed wrong after three rounds — an outcome, "outcome:<error>", not a failed call)."""
    names = R.names_for(kb, [], q)
    units, images = R.mentioned(q, kb.known_units()), R.mentioned(q, kb.known_images())
    rounds, ok = L.goal_step(R, kb, pages, every, q, names, units, images, call, contrast=True)
    if not ok:
        return None, f"outcome:{rounds[-1].get('error')}"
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
    raw = S.model_client(cfg)

    def plain(m, gr):  # model_client answers HTTP 400 to the grammar with a second try without it: outside the passed state, void
        r = raw(m, gr)
        if gr and r.get("grammar") is False:
            raise A.GrammarOff()
        return r

    def checked(m, gr):
        return A._checked(A._post(cfg, m, gr), gr)
    for name in PASSES:
        pin = A.pin(force=True)
        if pin["state"] != "pinned":
            print(f"pass {name}: model check {pin['state']} — stopped")
            return 2
        call = checked if name == "B" else plain
        with (out / f"{name}.jsonl").open("x", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "meta", "pass": name, "t": time.time(), "pin": {k: pin[k] for k in ("state", "build", "speculative")},
                                "questions_sha256": hashlib.sha256(Path(a.questions).read_bytes()).hexdigest(), "n": len(qs)}) + "\n")
            for k, it in enumerate(qs):
                _wait(base)
                if k % PROBE_EVERY == 0 and not probe_ok(A, L, cfg):
                    print(f"pass {name}: health probe failed before question {k + 1} — void")
                    return 2
                try:
                    final, err = final_of(A, R, L, kb, every, pages, it["q"], call)
                except Exception as e:  # noqa: BLE001 — unhealthy, HTTP, timeout: recorded, and the run is void
                    final, err = None, f"call:{type(e).__name__}"
                f.write(json.dumps({"id": it["id"], "final": final, "error": err}) + "\n")
                f.flush()
                if err and err.startswith("call:"):
                    print(f"pass {name}: failed call ({err[5:]}) at question {k + 1} — void")
                    return 2
            if not probe_ok(A, L, cfg):
                print(f"pass {name}: health probe failed at the end — void")
                return 2
        print(f"pass {name}: done")
    return 0


def _rows(p: Path) -> tuple[dict, dict]:
    rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    return rows[0], {r["id"]: r for r in rows[1:]}


def _sign_p(x: int, y: int) -> float:
    n = x + y
    return sum(comb(n, k) for k in range(x, n + 1)) / 2 ** n if n else 1.0


def failed(r: dict) -> bool:
    """A technical failure (unhealthy, HTTP, timeout) — not a goal that stayed wrong after three rounds."""
    return bool(r["error"]) and not r["error"].startswith("outcome:")  # anything not named an outcome counts as a failure


def decide(a1: dict, b: dict, a2: dict, gold: dict) -> dict:
    """The rule of docs/CHECK_Z13_STAGEC.md. Pure. gold: id → the accepted final atoms."""
    ids = list(a1)
    if not (ids and set(a1) == set(b) == set(a2) and set(ids) <= set(gold)):
        return {"items": len(ids), "valid": False, "same": False, "why": "the passes or the gold do not cover the same questions"}
    db = {i for i in ids if a1[i]["final"] != b[i]["final"]}
    da = {i for i in ids if a1[i]["final"] != a2[i]["final"]}
    x, y = len(db - da), len(da - db)  # only with logprobs different / only in the plain repeat different
    p = _sign_p(x, y)
    out = {"items": len(ids), "b_differs": len(db), "repeat_differs": len(da), "only_b": x, "only_repeat": y, "p_one_sided": round(p, 4),
           "failed_calls": {k: sum(map(failed, d.values())) for k, d in (("A1", a1), ("B", b), ("A2", a2))},
           "wrong_b": sum(1 for i in ids if b[i]["final"] not in (None, NONE) and b[i]["final"] not in gold[i])}
    why = []
    if any(out["failed_calls"].values()):
        why.append("a failed or unhealthy call")
    if len(da) > FLOOR_MAX:
        why.append(f"the plain repeat differs in {len(da)} > {FLOOR_MAX} items")
    out["valid"] = not why
    out["same"] = out["valid"] and p >= ALPHA and out["wrong_b"] <= WRONG_MAX
    out["why"] = "; ".join(why) or ("" if out["same"] else "; ".join(
        ([f"p {p:.4f} < {ALPHA}"] if p < ALPHA else []) + ([f"{out['wrong_b']} wrong goals > {WRONG_MAX}"] if out["wrong_b"] > WRONG_MAX else [])))
    return out


def power(floor: float, excess: float) -> float:
    """The chance that the sign test rejects when B differs in `excess` more items than the repeat floor does (both counts Poisson)."""
    from math import exp

    def pois(lam, n=80):
        out, t = [], exp(-lam)
        for k in range(n):
            out.append(t)
            t *= lam / (k + 1)
        return out
    px, py = pois(floor + excess), pois(floor)
    return sum(a * b for x, a in enumerate(px) for y, b in enumerate(py) if _sign_p(x, y) < ALPHA)


def detectable(floor: float, at: float = 0.80) -> int:
    """The smallest excess (items) the test finds with probability ≥ `at`."""
    e = 0
    while power(floor, e) < at:
        e += 1
    return e


def read_gold(path) -> dict:
    out = {}
    for x in Path(path).read_text().splitlines():
        if x.strip():
            r = json.loads(x)
            out[r["id"]] = [NONE] if r.get("gold") in (None, "none") else r["gold"] if isinstance(r["gold"], list) else [r["gold"]]
    return out


def compare(a) -> int:
    d = Path(a.out)
    m = {k: _rows(d / f"{k}.jsonl") for k in PASSES}
    res = decide(*(m[k][1] for k in PASSES), read_gold(a.gold))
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
    c.add_argument("--gold", required=True)  # without it the condition that protects users would silently drop out
    w = sub.add_parser("power")
    w.add_argument("--floor", type=float, default=8)
    o = ap.parse_args()
    if o.cmd == "power":
        e = detectable(o.floor)
        print(json.dumps({"floor": o.floor, "excess_found_with_80_percent": e, "power_at_half_of_it": round(power(o.floor, e / 2), 2)}))
        sys.exit(0)
    sys.exit(run(o) if o.cmd == "run" else compare(o))
