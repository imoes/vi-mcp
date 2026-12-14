"""qread3 stage 5 (PREREG_qread3_stage5): Claude's check sample, its report, and the two training kits. Calls no model.

usage:
  build_kit_s5.py sample WORLDS_DIR WRITER_DIR N_BATCHES
  build_kit_s5.py audit-report WRITER_DIR REPLIES.jsonl...
  build_kit_s5.py build PKG_1_2_0.py CALLS_QREAD3.jsonl WORLDS_DIR WRITER_DIR S2_TEXTS_DIR S2_AUDIT S3_TEXTS_DIR S4_TEXTS_DIR RUNTIME_DIR
                        REVISION OUT_DIR

sample: draws SAMPLE_N worlds with SAMPLE_SEED from the Q worlds that passed the code check (texts_Q.jsonl), once every training world
  is decided in Q, and only while no audit verdict of Q exists (refused otherwise). WRITER_DIR/sample.txt (ids), sample.sha256, and
  Claude's blind audit batches WRITER_DIR/claude_audit/audit_batch_<i>.jsonl {key "Q|<id>", prompt} (stage 2's audit prompt).
audit-report: Claude's replies {key, reply} read as stage 2 reads them (texts_s2.read_audit, AUDIT_ASKS); against Qwen4's audit_Q.jsonl:
  the miss rate (Claude fails among the sample worlds Qwen4 kept) and the agreement (Claude fails among those Qwen4 failed). Nothing is
  removed after the fact. WRITER_DIR/claude_audit/report.json.
build: training rows, one per sentence, from
  Q, Q3  WRITER_DIR/texts_{Q,Q3}.jsonl, kept if Qwen4's audit_{Q,Q3}.jsonl says pass
  K      stage 2's texts_K, kept if stage 2's audit says pass
  Wspent the W texts of stages 2, 3 and 4 that passed their audit (arm Tw only)
  Every text is checked again against its world (stage 2's check_text). Deduplication over an arm's rows: identical sentence strings
  (white space collapsed) with identical gold (as a multiset) are kept once (the first in source order Q, Q3, K, Wspent); a sentence
  string with two different golds is removed with every copy and counted. In both arms the multi-fact shares must be at least the test's
  (s5_common.shares_hold).
  OUT_DIR/kit_Tq and kit_Tw: split/train.jsonl, run.json (base, revision, hyper, seeds, counts, input shas), train.py,
  training_runtime.py, requirements-train.txt (copied unchanged from RUNTIME_DIR, shas recorded), train_s5.py (the stage-5 wrapper).
  OUT_DIR/build_report.json.
Refused (exit 3): an input not its pin, a text failing its check, a text without an audit verdict, the shares not held (the numbers are
printed: write more Q3), a sample or audit order broken. Exit 2: usage."""
import json
import random
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402
import texts_s2 as TX  # noqa: E402

C = S5.C
SOURCES = ("Q", "Q3", "K", "Wspent")
RUNTIME_FILES = ("train.py", "training_runtime.py", "requirements-train.txt")


def refuse(why):
    print(f"refused: {why}", file=sys.stderr)
    sys.exit(3)


def sample(worlds_dir, writer_dir, n_batches):
    tr = {w["id"] for w in S5.rows(worlds_dir / "worlds_train.jsonl")}
    texts = {t["id"]: t for t in S5.rows(writer_dir / "texts_Q.jsonl")}
    failed = {f["id"] for f in S5.rows(writer_dir / "failed_Q.jsonl")} if (writer_dir / "failed_Q.jsonl").exists() else set()
    if set(texts) | failed != tr:
        refuse(f"Q is not decided for every training world ({len(tr - set(texts) - failed)} open)")
    if any((writer_dir / f).exists() for f in ("audit_Q.jsonl", "audit_replies_Q.jsonl")):
        refuse("an audit verdict of Q exists already: the sample must be drawn before it")
    if (writer_dir / "sample.txt").exists():
        refuse("the sample exists already")
    ids = random.Random(S5.SAMPLE_SEED).sample(sorted(texts), S5.SAMPLE_N)
    data = "".join(x + "\n" for x in ids).encode()
    (writer_dir / "sample.txt").write_bytes(data)
    (writer_dir / "sample.sha256").write_text(S5.sha256_bytes(data) + "  sample.txt\n")
    out = writer_dir / "claude_audit"
    out.mkdir(parents=True, exist_ok=True)
    items = [{"key": f"Q|{i}", "prompt": TX.audit_prompt(texts[i]["sentences"])} for i in ids]
    for i, b in enumerate(TX.split(items, n_batches)):
        (out / f"audit_batch_{i}.jsonl").write_bytes(S5.dump(b))
    return {"sample": len(ids), "seed": S5.SAMPLE_SEED, "sha256": S5.sha256_bytes(data), "batches": n_batches,
            "rungs": dict(Counter(texts[i]["rung"] for i in ids))}


def audit_report(writer_dir, replies):
    ids = (writer_dir / "sample.txt").read_text().split()
    texts = {t["id"]: t for t in S5.rows(writer_dir / "texts_Q.jsonl")}
    qwen = {a["id"]: a["audit"] for a in S5.rows(writer_dir / "audit_Q.jsonl")}
    asked = {}
    for p in replies:
        for r in S5.rows(p):
            asked.setdefault(r["key"], []).append(r["reply"])
    claude, open_ = {}, []
    for i in ids:
        v = None
        for reply in asked.get(f"Q|{i}", [])[:TX.AUDIT_ASKS]:
            v = TX.read_audit(reply, len(texts[i]["sentences"]))
            if v:
                break
        if v is None and len(asked.get(f"Q|{i}", [])) < TX.AUDIT_ASKS:
            open_.append(i)
        claude[i] = v or "unreadable"
    if open_:
        refuse(f"{len(open_)} sample worlds need another ask of Claude (the replies are unreadable)")
    if any(i not in qwen for i in ids):
        refuse("a sample world has no Qwen4 verdict")
    kept = [i for i in ids if qwen[i] == "pass"]
    dropped = [i for i in ids if qwen[i] != "pass"]
    res = {"sample": len(ids), "qwen4_kept": len(kept), "qwen4_dropped": len(dropped),
           "claude_fails_among_kept": sum(claude[i] != "pass" for i in kept),
           "claude_fails_among_dropped": sum(claude[i] != "pass" for i in dropped),
           "claude_counts": dict(sorted(Counter(claude.values()).items())),
           "miss_rate": (round(sum(claude[i] != "pass" for i in kept) / len(kept), 4) if kept else None),
           "agreement_on_dropped": (round(sum(claude[i] != "pass" for i in dropped) / len(dropped), 4) if dropped else None),
           "note": "nothing is removed after the fact"}
    out = writer_dir / "claude_audit" / "report.json"
    out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    return res


def checked(texts, worlds, audit, tag):
    """[(source, world id, sentence index, text, facts)] of the texts that pass their check and their audit; counts"""
    out, cnt = [], Counter()
    for t in texts:
        w = worlds.get(t["id"])
        if w is None or C.check_text(w, t["sentences"]) is not None:
            refuse(f"{tag} text of {t['id']} is not a checked text of its world")
        if audit is not None:
            if t["id"] not in audit:
                refuse(f"{tag} text of {t['id']} has no audit verdict")
            if audit[t["id"]] != "pass":
                cnt["audit " + audit[t["id"]]] += 1
                continue
        cnt["texts"] += 1
        for i, s in enumerate(t["sentences"], 1):
            out.append({"source": tag, "item": t["id"], "i": i, "text": s["text"], "facts": s["facts"]})
    return out, dict(cnt)


def dedup(rs):
    """(kept rows, counts): identical (sentence, gold) once; a sentence with two golds removed with every copy"""
    golds = {}
    for r in rs:
        golds.setdefault(S5.norm(r["text"]), set()).add(S5.gold_key(r["facts"]))
    conflict = {k for k, v in golds.items() if len(v) > 1}
    seen, kept = set(), []
    for r in rs:
        k = S5.norm(r["text"])
        if k in conflict:
            continue
        key = (k, S5.gold_key(r["facts"]))
        if key in seen:
            continue
        seen.add(key)
        kept.append(r)
    return kept, {"in": len(rs), "kept": len(kept), "duplicates": len(rs) - len(kept) - sum(1 for r in rs if S5.norm(r["text"]) in conflict),
                  "conflict_strings": len(conflict), "conflict_rows": sum(1 for r in rs if S5.norm(r["text"]) in conflict)}


def need(path, pin_name=None):
    p = Path(path)
    if not p.is_file():
        refuse(f"missing input: {p.name}")
    if pin_name and C.sha256(p) != S5.SPENT_PINS[pin_name]:
        refuse(f"{pin_name} is not the pinned file")
    return S5.rows(p)


def audit_map(path, writer, pin_name=None):
    return {a["id"]: a["audit"] for a in need(path, pin_name) if a["writer"] == writer}


def wrapper_source():
    return (HERE / "train_s5.py").read_bytes()


def kit(out, name, rows_, system, revision, runtime, counts, inputs, extra):
    d = out / f"kit_{name}"
    if d.exists():
        refuse(f"{d.name} exists already")
    (d / "split").mkdir(parents=True)
    rs = sorted(rows_, key=lambda r: (r["source"], r["item"], r["i"]))
    random.Random(f"{S5.TRAIN_SEED}:rows:{name}").shuffle(rs)
    data = S5.dump([S5.train_row(system, r["text"], r["facts"]) for r in rs])
    (d / "split" / "train.jsonl").write_bytes(data)
    shas = {}
    for f in RUNTIME_FILES:
        shutil.copyfile(runtime / f, d / f)
        shas[f] = C.sha256(d / f)
    (d / "train_s5.py").write_bytes(wrapper_source())
    shas["train_s5.py"] = C.sha256(d / "train_s5.py")
    run = {"base_model": "Qwen/Qwen3-0.6B", "base_revision": revision, "arm": name, "seeds": list(S5.RUN_SEEDS[name]),
           "smoke_seed": S5.SMOKE_SEED, "smoke_steps": S5.SMOKE_STEPS, "hyper": S5.HYPER, "rows": len(rs),
           "rows_by_source": dict(sorted(Counter(r["source"] for r in rs).items())),
           "rows_by_facts": {str(k): v for k, v in S5.fact_counts(rs).items()}, "dedup": counts, "train_sha256": S5.sha256_bytes(data),
           "files_sha256": shas, "inputs_sha256": inputs, "prereg": "PREREG_qread3_stage5"} | extra
    (d / "run.json").write_text(json.dumps(run, indent=1, sort_keys=True) + "\n")
    return {k: run[k] for k in ("rows", "rows_by_source", "rows_by_facts", "train_sha256")} | {"run_json_sha256": C.sha256(d / "run.json")}


def build(a):
    pkg_path, calls, wdir, qdir, s2, s2_audit, s3, s4, runtime, revision, out = (a[0], a[1], Path(a[2]), Path(a[3]), Path(a[4]), a[5],
                                                                                  Path(a[6]), Path(a[7]), Path(a[8]), a[9], Path(a[10]))
    C.load_pkg(pkg_path)
    if C.sha256(calls) != S5.CALLS_SHA:
        refuse("the stage-1 call file is not its pin")
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        refuse("REVISION is not a 40-hex commit")
    system = S5.heads(S5.rows(calls))[0][0]
    tr = {w["id"]: w for w in need(wdir / "worlds_train.jsonl")}
    srcs, notes = {}, {}
    for tag in ("Q", "Q3"):
        srcs[tag], notes[tag] = checked(need(qdir / f"texts_{tag}.jsonl"), tr, audit_map(qdir / f"audit_{tag}.jsonl", tag), tag)
    w2 = {w["id"]: w for w in need(s2 / "worlds.jsonl", "s2_worlds")}
    srcs["K"], notes["K"] = checked(need(s2 / "texts_K.jsonl", "s2_texts_K"), w2, audit_map(s2_audit, "K", "s2_audit"), "K")
    ws, wn = [], {}
    for st, d, wpin, tpin, apin, apath in (("s2", s2, "s2_worlds", "s2_texts_W", "s2_audit", s2_audit),
                                           ("s3", s3, "s3_worlds", "s3_texts_W", "s3_audit", s3 / "audit.jsonl"),
                                           ("s4", s4, "s4_worlds", "s4_texts_W", "s4_audit", s4 / "audit.jsonl")):
        wmap = {w["id"]: w for w in need(d / "worlds.jsonl", wpin)}
        got, wn[st] = checked(need(d / "texts_W.jsonl", tpin), wmap, audit_map(apath, "W", apin), "Wspent")
        ws += got
    srcs["Wspent"], notes["Wspent"] = ws, wn
    arms = {"Tq": ("Q", "Q3", "K"), "Tw": ("Q", "Q3", "K", "Wspent")}
    kept, dd = {}, {}
    for arm, ss in arms.items():
        kept[arm], dd[arm] = dedup([r for s in ss for r in srcs[s]])
    report = {"sources": {s: {"sentences": len(srcs[s]), "by_facts": S5.fact_counts(srcs[s])} for s in SOURCES}, "texts": notes,
              "dedup": dd, "test_counts": S5.TEST_COUNTS}
    for arm in arms:
        c = S5.fact_counts(kept[arm])
        report[f"{arm}_by_facts"] = c
        if not S5.shares_hold(c):
            print(json.dumps(report, indent=1, sort_keys=True))
            refuse(f"arm {arm}: the multi-fact shares are below the test's ({c}); write more Q3")
    out.mkdir(parents=True, exist_ok=True)
    runtime_sha = {f: C.sha256(runtime / f) for f in RUNTIME_FILES}
    inputs = {"calls_qread3": S5.CALLS_SHA, "worlds_train": C.sha256(wdir / "worlds_train.jsonl"),
              **{f"{x}_{t}": C.sha256(qdir / f"{x}_{t}.jsonl") for t in ("Q", "Q3") for x in ("texts", "audit")}, **S5.SPENT_PINS}
    report["kits"] = {arm: kit(out, arm, kept[arm], system, revision, runtime, dd[arm], inputs, {})
                      for arm in arms}
    report["runtime_sha256"] = runtime_sha
    (out / "build_report.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return report


def main():
    a = sys.argv[1:]
    if a[:1] == ["sample"] and len(a) == 4:
        res = sample(Path(a[1]), Path(a[2]), int(a[3]))
    elif a[:1] == ["audit-report"] and len(a) >= 3:
        res = audit_report(Path(a[1]), a[2:])
    elif a[:1] == ["build"] and len(a) == 12:
        res = build(a[1:])
    else:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
