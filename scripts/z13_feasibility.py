"""Z13 development feasibility (PREREG_Z13 §8): how far mechanical facts from the retrieved candidates carry a two-host question when
the goal is given (oracle goal from the question record, no model, no solver yet — plain set logic standing in for the rules).

Inputs (development data only; they stay on the analysis host, internal names inside):
  --questions  z6_dev.jsonl   {"id", "vm", "node", "relation" in os|gateway|ip, "gold": [vm page, node page]}
  --searches   gate_z6.jsonl  {"id", "valid", "ranked": hybrid list, "plan": anchor plan} (anchor_eval.py search)
  --kb         kb.lp          inventory facts of the same snapshot (vi-facts kb_pages): kb/3, kb_src/3, kb_ip/2, kb_guest/5
Output: counts only (no host or object names) + the sha256 of every input, as JSON.

Per question and cut K of the placed list (vi_mcp.anchor.place with HOPS 1, AT 1):
  hosts(K)   = hosts whose inventory page (kb_src) is among the first K candidates
  node links = (a) the VM's page is a candidate and its "pve_host" short name names a candidate host with pve_role "host";
               (b) a candidate host's guest table lists the VM's short name
  states     = contradiction (> 1 distinct node), unknown_host (no node), unknown_attr (one node, no value for the relation),
               right (one node = the record's node, value = the reference), wrong (anything else answered)
  reference  = the relation's value(s) of the record's node in the WHOLE kb.lp (os/gateway: the value set; ip: the address set)
usage: python3 scripts/z13_feasibility.py --questions Q --searches S --kb KB --out OUT.json
"""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

FACT = re.compile(r'^(kb|kb_src|kb_ip|kb_guest)\((.*)\)\.$')
HOPS, AT = 1, 1  # the release-0.72.0 anchor constants


def place(ranked, plan, hops=HOPS, at=AT):
    """Same as vi_mcp.anchor.place (copied so the script runs without the package; tests/test_z13_feasibility.py checks equality)."""
    group = []
    for p in plan:
        for i in [p["anchor"], *p["hops"][:hops]]:
            if i not in group:
                group.append(i)
    if not group:
        return list(ranked)
    head = list(ranked[:at])
    group = [i for i in group if i not in head]
    return head + group + [i for i in ranked[at:] if i not in group]


def load_kb(path):
    attr, page_host, ips, guests = defaultdict(lambda: defaultdict(set)), {}, defaultdict(set), defaultdict(set)
    for line in Path(path).read_text().splitlines():
        m = FACT.match(line.strip())
        if not m:
            continue
        a = json.loads("[" + m.group(2) + "]")
        kind = m.group(1)
        if kind == "kb":
            attr[a[0]][a[1]].add(a[2])
        elif kind == "kb_src":
            page_host[a[1]] = a[0]
        elif kind == "kb_ip":
            ips[a[0]].add(a[1])
        else:
            guests[a[0]].add(a[3])
    return attr, page_host, ips, guests


def classify(q, cand, kb):
    attr, page_host, ips, guests = kb
    hosts = {page_host[o] for o in cand if o in page_host}
    vm, short, rel = q["vm"], q["vm"].split(".")[0], q["relation"]
    nodes = set()
    if vm in hosts:
        for s in attr[vm].get("pve_host", ()):
            nodes |= {h for h in hosts if h.split(".")[0] == s and "host" in attr[h].get("pve_role", ())}
    nodes |= {h for h in hosts if short in guests[h]}

    def value(n):
        return ips[n] if rel == "ip" else attr[n].get(rel, set())
    if len(nodes) > 1:
        return "contradiction"
    if not nodes:
        return "unknown_host"
    n = next(iter(nodes))
    if not value(n):
        return "unknown_attr"
    return "right" if n == q["node"] and value(n) == value(q["node"]) else "wrong"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", required=True)
    ap.add_argument("--searches", required=True)
    ap.add_argument("--kb", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    kb = load_kb(a.kb)
    qs = {r["id"]: r for r in map(json.loads, open(a.questions))}
    rows = [r for r in map(json.loads, open(a.searches)) if r.get("valid")]
    cuts = {"k4": 4, "k10": 10, "all": None}
    res = {c: Counter() for c in cuts}
    sizes = Counter()
    for r in rows:
        q = qs[r["id"]]
        on = place(r["ranked"], r["plan"])
        sizes[len(on)] += 1
        for c, k in cuts.items():
            cand = on[:k] if k else on
            res[c][classify(q, cand, kb)] += 1
            res[c]["both_gold_in_cut"] += all(g in cand for g in q["gold"])
            res[c]["n"] += 1
    out = {"inputs": {"questions": sha(a.questions), "searches": sha(a.searches), "kb": sha(a.kb), "script": sha(__file__)},
           "valid_rows": len(rows), "placed_list_sizes": dict(sorted(sizes.items())),
           "cuts": {c: dict(sorted(v.items())) for c, v in res.items()}}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
