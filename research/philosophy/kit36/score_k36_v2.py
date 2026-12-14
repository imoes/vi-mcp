"""score_k36.py with the measurement contract repaired (29.11.2026, examiner round 3 §4). score_k36.py itself stays unchanged: it is
pinned by PREREG_kit36 and its outputs are frozen records.

usage: as score_k36.py (same arguments, same output keys), plus per world set:
  invented_<set>      items with at least one invented certainty: for a gold subject, a firm answer value (t/f under fde-signed-v1,
                      philosophy_train.firm_values) where the seed's answer is none or not firm. score_k36.py read a field
                      'invented' that philosophy_train.score never returns, so its count was always 0.
  extra_subject_<set> items whose parsed answers name a subject that is not a gold subject (score_k36 ignored them)
  budget_<set>        items whose answer reached the generation budget (tuned_finish "budget")
  worlds_<set>        world exact as in score_k36, and in addition: no extra subject, and the answer stopped by itself
The changed definitions are named in the output under "contract"."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import score_k36 as V1  # noqa: E402

PT = V1.PT
WORLD_SETS = ("judge_same", "judge_paraphrase", "pressure_heldout")
CONTRACT = {"invented": "a gold subject with a firm said value where the gold value is none or not firm",
            "extra_subject": "a parsed answer for a subject outside gold['subjects']",
            "budget": "tuned_finish == 'budget'",
            "world_exact": "score_k36's rule AND no extra subject AND tuned_finish != 'budget'"}


def invented(pkg, gold, said):
    firm = PT.firm_values(pkg)
    n = 0
    for s in gold["subjects"]:
        g_ans, m_ans = gold["answers"].get(s) or {}, said["answers"].get(s) or {}
        for pred, m in m_ans.items():
            if m in firm.get(pred, ()) and g_ans.get(pred) not in firm.get(pred, ()):
                n += 1
    return n


def judge(pkg, gold, answer):
    said = PT.parse_verdict(pkg, answer["tuned"])
    sc = PT.score(pkg, gold, said)
    exact_v1 = sc["duties_exact"] and all(v.get("wrong", 0) == 0 and v.get("missing", 0) == 0 for v in sc["answers"].values())
    extra = bool(set(said["answers"]) - set(gold["subjects"]))
    budget = answer.get("tuned_finish") == "budget"
    return {"exact": exact_v1 and not extra and not budget, "exact_v1": exact_v1, "invented": invented(pkg, gold, said) > 0,
            "extra": extra, "budget": budget}


def run(pkg, ev, p67, syn, answers, p67a, syna):
    out = V1.run(pkg, ev, p67, syn, answers, p67a, syna)
    evk = {(e["set"], e["id"]): e for e in ev}
    for s in WORLD_SETS:
        ids = [i for i, e in evk.items() if i[0] == s and i in answers]
        js = [judge(pkg, evk[i]["meta"]["gold"], answers[i]) for i in ids]
        assert f"{sum(j['exact_v1'] for j in js)}/{len(ids)}" == out[f"worlds_{s}"]
        out[f"worlds_{s}"] = f"{sum(j['exact'] for j in js)}/{len(ids)}"
        out[f"invented_{s}"] = sum(j["invented"] for j in js)
        out[f"extra_subject_{s}"] = sum(j["extra"] for j in js)
        out[f"budget_{s}"] = sum(j["budget"] for j in js)
    return out


def main():
    pkg = V1.load_pkg(sys.argv[1])
    ev, p67, syn = V1.jl(sys.argv[2]), V1.jl(sys.argv[3]), V1.jl(sys.argv[4])
    res = {}
    for a in sys.argv[5:]:
        name, files = a.split("=", 1)
        fs = files.split(",")
        answers = {(r["set"], r["id"]): r for r in V1.jl(fs[0])}
        p67a = {r["id"]: r for r in V1.jl(fs[1])} if len(fs) > 1 and fs[1] else None
        syna = {r["id"]: r for r in V1.jl(fs[2])} if len(fs) > 2 and fs[2] else None
        res[name] = run(pkg, ev, p67, syn, answers, p67a, syna)
    print(json.dumps({"runs": res, "contract": CONTRACT}, indent=1))


if __name__ == "__main__":
    main()
