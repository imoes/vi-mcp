"""Tests for stoprule_s5.py (Amendment 3 addendum 2). No model, no network. Ends with "ALL n PASSED" or exits at the first failure.
usage: test_stoprule_s5.py"""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402
import stoprule_s5 as SR  # noqa: E402

N = 0


def check(name, got, want):
    global N
    if got != want:
        print(f"FAIL {name}: got {got!r}, want {want!r}")
        sys.exit(1)
    N += 1
    print("ok", name)


def run(argv):
    out, err, code = io.StringIO(), io.StringIO(), 0
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        old = sys.argv
        sys.argv = ["stoprule_s5.py"] + argv
        try:
            SR.main()
        except SystemExit as e:
            code = e.code
        finally:
            sys.argv = old
    return code, out.getvalue()


def lines():
    check("topic: 'regarding' is borderline", SR.line_class('line(s2, pos, fam_b, y) is misstated: fam_b ... only as a topic ("regarding fam_b")'), "topic")
    check("topic: 'concerning' is borderline", SR.line_class('fam_d given as ("concerning fam_d")'), "topic")
    check("checked: half-stated verified() is borderline",
          SR.line_class("verified(doc_a, s1) incomplete — checked against doc_a does not state that the passage was found there"), "checked")
    check("checked: a reversed verified() is strict",
          SR.line_class("verified(doc_b, s1) is reversed: doc_b was checked against s1 with the passage found there (in s1)"), "strict")
    check("a swap mentioning 'regarding' is strict", SR.line_class("roles swapped: regarding fam_a is made the target"), "strict")
    check("swapped line() roles are strict", SR.line_class("line(s1, pos, fam_c, x): origin fam_c made the target ('evidence for fam_c')"), "strict")
    check("reversed authorship is strict", SR.line_class("author(s1, v) reversed: 'v was made by s1'"), "strict")
    check("wrong polarity is strict", SR.line_class("says for s1, the fact is against s1"), "strict")
    check("an omission other than the passage is strict", SR.line_class("no for/against stated for y's evidence"), "strict")
    check("'passage' without 'checked' is strict", SR.line_class("verified(url_a, s2): passage not mentioned"), "strict")


def worlds():
    check("world: Claude passes", SR.world_class("[1] yes\n[2] yes", 2)[0], "pass")
    check("world: one strict line among borderline -> strict",
          SR.world_class("[1] no: regarding fam_a\n[2] no: v was made by s1", 2)[0], "strict")
    check("world: only borderline lines -> borderline",
          SR.world_class("[1] no: only as a topic (\"regarding fam_b\")\n[2] no: checked against doc_a, not that the passage was found", 2),
          ("borderline", ["topic", "checked"]))
    check("world: unreadable reply", SR.world_class("I think it is fine.", 2)[0], "unreadable")


def wilson():
    check("wilson: 0/10 upper bound", SR.wilson_upper(0, 10), 0.2775)
    check("wilson: 10/100 upper bound", SR.wilson_upper(10, 100), 0.1744)
    check("wilson: n = 0 has no bound", SR.wilson_upper(0, 0), None)


def files(tmp):
    w = tmp / "w"
    (w / "claude_audit").mkdir(parents=True)
    ids = [f"s5t:L10:{k}" for k in range(120)]
    (w / "sample.txt").write_text("".join(i + "\n" for i in ids))
    (w / "texts_Q.jsonl").write_bytes(S5.dump([{"id": i, "rung": "L10", "sentences": [{"text": "a", "facts": []}] * 2} for i in ids]))
    reps = []
    for k, i in enumerate(ids):
        reply = ("[1] no: author(s1, v) reversed\n[2] yes" if k < 20 else
                 "[1] no: only as a topic (\"regarding fam_b\")\n[2] yes" if k < 30 else
                 "garbled" if k == 30 else "[1] yes\n[2] yes")
        reps.append({"key": f"Q|{i}", "reply": reply})
    (w / "claude_audit" / "replies.jsonl").write_bytes(S5.dump(reps))
    code, out = run(["classify", str(w), str(tmp / "classes.json")])
    check("classify: counts by class", (code, json.loads(out)["counts"]), (0, {"borderline": 10, "pass": 89, "strict": 20, "unreadable": 1}))

    def audit(passed):
        (w / "audit_Q.jsonl").write_bytes(S5.dump([{"id": i, "writer": "Q", "audit": "pass" if i in passed else "fail"} for i in ids]))
    # Qwen4 passes 10 strict + 1 unreadable + 10 borderline + 89 Claude-passes = 110: r = 11/110 = 0.10 -> no stop
    audit(set(ids[10:]))
    code, out = run(["decide", str(tmp / "classes.json"), str(w)])
    r = json.loads(out)
    check("decide: r = 11/110 exactly the limit -> no stop; borderline not counted; unreadable counted",
          (code, r["qwen4_pass"], r["claude_strict_among_qwen4_pass"], r["claude_borderline_among_qwen4_pass"], r["r"], r["stop"]),
          (0, 110, 11, 10, 0.1, False))
    audit(set(ids[9:]))
    r = json.loads(run(["decide", str(tmp / "classes.json"), str(w)])[1])
    check("decide: r = 12/111 above the limit -> stop with the verdict",
          (r["stop"], r["verdict"]), (True, "training source invalid: role errors not caught by the writer's own audit"))
    audit(set())
    r = json.loads(run(["decide", str(tmp / "classes.json"), str(w)])[1])
    check("decide: Qwen4 passes no sample world -> r cannot be computed, no stop", (r["r"], r["stop"]), (None, False))
    code, _ = run(["classify", str(w), str(tmp / "c2.json")])
    check("classify: refused once audit_Q exists", code, 3)
    (w / "sample.txt").write_text("".join(i + "\n" for i in ids[1:]))
    code, _ = run(["decide", str(tmp / "classes.json"), str(w)])
    check("decide: refused when the classes are not of this sample", code, 3)
    check("usage: exit 2", run(["x"])[0], 2)


def main():
    lines()
    worlds()
    wilson()
    with tempfile.TemporaryDirectory() as tmp:
        files(Path(tmp))
    print(f"ALL {N} PASSED")


if __name__ == "__main__":
    main()
