"""python test_miss_count.py: the plan's rule on made-up labels"""
import miss_count as M

k = lambda fin, pred="x", missed=True: {"id": "q", "type": "compositional", "missed": missed, "pred": pred, "gold": "g", "gold_facts_answer": True, "in_final": fin, "in_either": fin}  # noqa: E731
j = lambda facts, given="different": {"facts": facts, "given": given}  # noqa: E731
two = ["read", "read"]
assert M.classify(k(two), j(["stated", "not_stated"], "same")) == "text"            # the text comes first
assert M.classify(k(two), j(["stated", "other"])) == "gold"
assert M.classify(k(two), j(["stated", "stated"], "part")) == "gold"
assert M.classify(k(two, ""), j(["stated", "stated"], "same")) == "derivation"       # no answer is never "another form"
assert M.classify(k(["read", "missing"]), j(["stated", "inferable"])) == "read"
assert M.classify(k(two), j(["stated"])) == M.classify(k(two), None) == M.classify(k(two), j(["stated", "maybe"])) == "unclear"
K = {"n1": k(two), "n2": k(["read", "other value"]), "n3": k(two, missed=False)}
res, _ = M.summary(K, {"n1": "g", "n2": ""}, {"n1": j(["stated", "stated"]), "n2": j(["stated", "not_stated"]), "n3": j(["stated", "stated"], "same")}, lambda i, a: a == "g")
assert res["missed"] == 2 and res["classes"] == {"derivation": 1, "text": 1} and res["ceilings"]["C1 blind strong reader"] == 605 and res["ceilings"]["C2 text states or implies every fact"] == 605
assert res["controls"]["n"] == 1
print("ok")
