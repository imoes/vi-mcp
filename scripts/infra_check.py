"""0.74.0: the count and the arm check for the provider-failure rule (vi_mcp/infra_labels.py) on a database COPY — read only
(sqlite mode=ro&immutable=1, never memory.open_db, which may migrate). Prints JSON:
- training: the router's observations as learning.weighted_observations builds them (one per shown hint, one if none was shown), and
  the failed ones per class and instance — what router_infra_classes would leave out;
- arm_check: infra_labels.arm_check over every randomised action (all outcomes): per class and randomisation the share difference with
  its simultaneous 95 % interval, passed = within ±1 percentage point for every randomisation;
- the database's sha256 when --sha is given (verify the copy before every run).

usage: python3 scripts/infra_check.py COPY.db [--sha EXPECTED] [--out FILE.json]"""
import argparse
import hashlib
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vi_mcp import infra_labels, names  # noqa: E402


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def run(db: str) -> dict:
    con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
    ok_yes = {r[0] for r in con.execute("SELECT object_id FROM tag WHERE tag = 'ok:yes'")}
    tool = {r[0]: r[1][5:] for r in con.execute("SELECT object_id, tag FROM tag WHERE tag LIKE 'tool:%'")}
    labeled = {r[0] for r in con.execute("SELECT DISTINCT object_id FROM tag WHERE tag IN ('ok:yes', 'ok:no')")}
    obs, exp = Counter(), Counter()
    per_inst: dict = defaultdict(Counter)
    arm_rows = []
    for oid, data, inst in con.execute("SELECT id, data, instance FROM object WHERE kind = 'experience' AND mode = 'active'"):
        if oid not in labeled:
            continue
        d = json.loads(data)
        v = d.get("before") or {}
        if v.get("from_memory"):
            continue
        shown = [h for h in v.get("shown", v.get("found", [])) if not names.id_has_kind(h, "answer")]
        n = max(1, len(shown))
        cls = "ok" if oid in ok_yes else infra_labels.classify(d.get("error"))
        obs[cls] += n
        exp[cls] += 1
        if cls != "ok":
            per_inst[cls][inst or "?"] += n
        if any(f in v for f in ("held_back", "exploration", "use_rate_arm", "arm")):
            arm_rows.append((cls, v, (inst or "?", tool.get(oid, "?"))))
    return {"rule": infra_labels.RULE_VERSION,
            "training": {"observations": sum(obs.values()), "experiences": sum(exp.values()),
                         "observations_by_class": dict(obs.most_common()), "experiences_by_class": dict(exp.most_common()),
                         "observations_by_class_and_instance": {c: dict(x.most_common()) for c, x in per_inst.items()}},
            "arm_check": infra_labels.arm_check(arm_rows), "randomised_actions": len(arm_rows)}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("db"), a.add_argument("--sha"), a.add_argument("--out")
    o = a.parse_args()
    got = sha256(o.db) if o.sha else None
    if o.sha and got != o.sha:
        print(f"sha mismatch: {got} != {o.sha}", file=sys.stderr)
        return 2
    r = {"db_sha256": got, **run(o.db)}
    text = json.dumps(r, indent=1, ensure_ascii=False)
    if o.out:
        Path(o.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
