"""Numbers of the Z13 / Z13-2 results text that the frozen scorers do not print, recomputed from the pseudonymised rows of the
examiner artifact (analysis outside the frozen code; counts only). Standard library only.

  python3 z13_artifact_extra.py RESULTS_DIR > extra.json
"""
import json
import sys
from collections import defaultdict
from math import comb
from pathlib import Path


def jl(p):
    return [json.loads(x) for x in open(p)]


def sign_two_sided(a, b):
    n, k = a + b, min(a, b)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def cp_upper_zero(n, alpha=0.05):
    return 1 - alpha ** (1 / n)


R = Path(sys.argv[1])
out = {}
# Z13: Zall − Z4 by VM (disputation P1 §5), H2 bound by question and by VM
z = [r for r in jl(R / "z13/z.jsonl") if r.get("valid")]
gain, loss = defaultdict(int), defaultdict(int)
for r in z:
    vm = r["id"].split(":")[1]
    k4, al = r["k4"]["score"] == "right", r["all"]["score"] == "right"
    gain[vm] += al and not k4
    loss[vm] += k4 and not al
vms = {r["id"].split(":")[1] for r in z}
up = sum(1 for v in vms if gain[v] > loss[v])
down = sum(1 for v in vms if loss[v] > gain[v])
wrong_k4 = sum(1 for r in z if r["k4"]["score"] == "wrong")
out["z13"] = {"valid": len(z), "vms": len(vms), "zall_only_questions": sum(gain.values()), "z4_only_questions": sum(loss.values()),
              "vms_net_gain": up, "vms_net_loss": down, "vm_sign_test_two_sided_p": sign_two_sided(up, down),
              "h2_wrong_k4": wrong_k4, "h2_cp_upper_by_question": round(cp_upper_zero(len(z)), 6) if wrong_k4 == 0 else None,
              "h2_cp_upper_by_vm": round(cp_upper_zero(len(vms)), 6) if wrong_k4 == 0 else None}
# Z13-2: reader rows — finish reasons (H-b), retries, page truncation, invalid rows per arm; H2 cluster rule of three
z2 = {}
for f in sorted([*(R / "z13_2").glob("test_rf*.jsonl"), *(R / "z13_2").glob("test_rk*.jsonl")]):
    rows = jl(f)
    rounds = [x for r in rows for x in r.get("rounds") or []]
    z2[f.stem] = {"rows": len(rows), "invalid": sum(1 for r in rows if not r.get("valid")),
                  "rounds": len(rounds), "finish_length": sum(1 for x in rounds if x.get("finish") == "length"),
                  "retried_rows": sum(1 for r in rows if len(r.get("rounds") or []) > 1),
                  "page_truncated_rows": sum(1 for r in rows if r.get("truncated"))}
for f in sorted((R / "z13_2").glob("test_s*.jsonl")) + [R / "z13_2/test_o.jsonl", R / "z13_2/test_omin.jsonl"]:
    rows = jl(f)
    z2[f.stem] = {"rows": len(rows), "invalid": sum(1 for r in rows if not r.get("valid"))}
items = jl(R / "z13_2/test_items.jsonl")
CLUSTER = {"count_guests": "node", "count_stopped": "node", "absent_unit": "node", "with_image": "node",
           "count_containers": "host", "agree": "guest", "node_os": "image"}
clusters = {f'{it["type"]}:{it["args"][CLUSTER[it["type"]]]}' for it in items if "state" not in it["reference"]}
out["z13_2"] = {"arms": z2, "anchor_clusters": len(clusters),
                "h2_cluster_rule_of_three": round(3 / len(clusters), 6),
                "h2_cp_upper_by_cluster": round(cp_upper_zero(len(clusters)), 6)}
print(json.dumps(out, indent=1, sort_keys=True))
