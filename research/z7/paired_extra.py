"""Z7 paired test — POST HOC extra, outside the frozen plan (asked by the Z7 strand after the run, 01.12.2026; its prediction was written
before this run: without the server rows U drops towards the E1 level, ≤ 0.65, and the instance indicator stays close to the pooled AUC).

U as in the plan (unfiltered labels), trained on rows before the reconstructed holdout start of the 12:11:46Z production training
(2026-11-24T17:34:58.570Z); scored on that holdout window (to 2026-12-01T12:11:46Z) three ways: all rows, without server-class rows,
only the coding agent's rows (instance claude-code). Plus: scorer.label against the raw ok tag on the window, per direction.

usage: python3 research/z7/paired_extra.py COPY.db EXPECTED_SHA WORK_DIR OUT.json"""
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np  # noqa: E402

import paired_infra as P  # noqa: E402
from vi_mcp import memory as g  # noqa: E402

START, END = "2026-11-24T17:34:58.570", "2026-12-01T12:11:46"
CODING = "claude-code"


def main():
    copy, expected, work_dir, out = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
    t0 = time.time()
    res = {"post_hoc": True, "outside_plan": "docs/PLAN_Z7_ROUTER_INFRA_PAIRED.md (vi-mcp-z7 1c0c71b6)",
           "prediction_by_z7_before_run": "without server rows U drops towards the E1 level (<= 0.65); instance indicator close to pooled",
           "code_commit": subprocess.run(["git", "-C", str(Path(__file__).resolve().parents[2]), "rev-parse", "HEAD"], capture_output=True,
                                         text=True).stdout.strip(), "window": [START, END]}
    res["copy_sha_before"] = P.sha256(copy)
    assert res["copy_sha_before"] == expected, "copy sha mismatch"
    work_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(work_dir, 0o700)
    work = work_dir / "vi.db"
    shutil.copy2(copy, work)
    os.chmod(work, 0o600)
    res["work_copy_sha_at_start"] = P.sha256(work)
    g.open_db(work)
    try:
        md = P.meta()
        U, ips_u = P.stream(())
        ts = lambda r: md[r[2]][0]  # noqa: E731
        tr = [(r, i) for r, i in zip(U, ips_u) if ts(r) < START]
        win = [r for r in U if START <= ts(r) <= END]
        res["window_rows"] = len(win)
        m = P.fit([r for r, _ in tr], [i for _, i in tr])
        res["fit"] = {"n_train": m["n_train"], "C": m["C"], "off_policy": m["off_policy"]}
        p_all = P.score(m, win)
        y = np.array([yy for _f, yy, _o, _w in win])
        conv = [md[o][1] for _f, _y, o, _w in win]
        inst = np.array([md[o][2] for _f, _y, o, _w in win])
        cls = np.array([md[o][3] for _f, _y, o, _w in win])
        for name, mask in (("all", np.ones(len(win), bool)), ("without_server", cls != "server"), ("coding_agent_only", inst == CODING)):
            idx = np.where(mask)[0]
            rows = [win[i] for i in idx]
            ys, ps, gs = y[idx], p_all[idx], [conv[i] for i in idx]
            a = P.auc(ys, ps)
            ci, nb = P.boot(gs, lambda j, ys=ys, ps=ps: None if len(set(ys[j].tolist())) < 2 else float(P.roc_auc_score(ys[j], ps[j])))
            sec = P.secondary(m, rows, ps, md)
            res[name] = {"rows": len(rows), "failures": int(len(ys) - ys.sum()), "conversations": len(set(gs)),
                         "auc": None if a is None else round(a, 4), "auc_ci95": ci, "resamples_used": nb,
                         "within_instance_auc": sec["within_instance_auc"], "instance_indicator_auc": sec["instance_indicator_auc"],
                         "instances": dict(Counter(inst[idx].tolist()).most_common(8))}
        res["classes_in_window"] = dict(Counter(cls.tolist()))
        res["codex_rows_in_window"] = int((inst == "codex").sum())
        # scorer.label against the raw ok tag, per observation and per experience
        with g.reading() as con:
            ok_yes = {r[0] for r in con.execute("SELECT object_id FROM tag WHERE tag = 'ok:yes'")}
        d_obs, d_exp = Counter(), {}
        for _f, yy, o, _w in win:
            raw = 1 if o in ok_yes else 0
            d_obs[f"raw_{raw}_label_{yy}"] += 1
            d_exp.setdefault(o, set()).add((raw, yy))
        e = Counter()
        for o, pairs in d_exp.items():
            raw = next(iter(pairs))[0]
            labels = {lab for _r, lab in pairs}
            e[f"raw_{raw}_labels_{''.join(str(x) for x in sorted(labels))}"] += 1
        res["label_vs_raw"] = {"per_observation": dict(d_obs), "per_experience": dict(e),
                               "failures_raw_tag": int(sum(1 for _f, _y, o, _w in win if o not in ok_yes)),
                               "failures_label": int(len(y) - y.sum())}
    finally:
        g.close_db()
        for x in list(work_dir.iterdir()):
            x.unlink()
        work_dir.rmdir()
        res["work_copy_deleted_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    res["copy_sha_after"] = P.sha256(copy)
    res["seconds"] = round(time.time() - t0, 1)
    out.write_text(json.dumps(res, indent=1, default=str) + "\n")
    os.chmod(out, 0o600)
    print(json.dumps({k: res[k] for k in ("all", "without_server", "coding_agent_only", "label_vs_raw", "fit", "window_rows")}, indent=1))


if __name__ == "__main__":
    main()
