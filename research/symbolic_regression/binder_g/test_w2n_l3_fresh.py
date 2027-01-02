"""Test of w2n_l3_fresh.py on made-up tasks with a made-up interpreter (real systemd scopes, no learner code runs).

Cases (coordinating session, 2027-01-01): 2 consecutive crashes do not pause, 3 do; a ruled crash is rerun once and an unruled one
is not; rule refuses without a reason, on a job whose last label is not a crash, and twice for one open ruling; low free space
pauses before any launch; the end line says paused=True/False. Also: jobs writes 800 rows once and refuses a wrong sha.
usage: test_w2n_l3_fresh.py SCRATCH_DIR      (the directory must not exist; it is left for inspection)
"""
import contextlib
import hashlib
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import w2n_l3_fresh as m  # noqa: E402

FAKEPY = """#!/bin/sh
# made-up interpreter: $1=-I $2=launcher $3=tasks $4=task $5=seed $6=res
case "$4" in
  *flaky*) if [ -e "$6.flaky" ]; then echo '{"solved": true, "evals": 10}' > "$6"; exit 0; fi; : > "$6.flaky"; exit 3 ;;
  *crash*) exit 3 ;;
  *) echo '{"solved": true, "evals": 10}' > "$6"; exit 0 ;;
esac
"""
results = []


def check(name, cond, detail=""):
    results.append(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}{'  ' + detail if detail else ''}")


def refused(fn, *a):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            fn(*a)
    except SystemExit as e:
        return str(e)
    return None


def lines(p):
    return open(p).read().splitlines() if os.path.isfile(p) else []


def main(scratch):
    os.makedirs(scratch)
    names = [f"t{i:02d}_ok" for i in range(34)] + ["t34_flaky", "t35_crash", "t36_crash", "t37_crash", "t38_crash", "t39_ok"]
    tasks = os.path.join(scratch, "tasks.py")
    with open(tasks, "w") as f:
        f.write("TASKS = {" + ", ".join(f"{n!r}: None" for n in names) + "}\n")
    fake = os.path.join(scratch, "fakepy")
    with open(fake, "w") as f:
        f.write(FAKEPY)
    os.chmod(fake, 0o755)
    os.environ["W2N_Z2F_TASKS"] = tasks
    os.environ["W2N_Z2F_SHA"] = hashlib.sha256(open(tasks, "rb").read()).hexdigest()
    out = os.path.join(scratch, "out")

    with contextlib.redirect_stdout(io.StringIO()):
        m.jobs(out)
    check("jobs: 800 rows", len(lines(os.path.join(out, "jobs.txt"))) == 800)
    check("jobs: second write refused", "written once" in (refused(m.jobs, out) or ""))
    os.environ["W2N_Z2F_SHA"], good = "0" * 64, os.environ["W2N_Z2F_SHA"]
    check("jobs: wrong sha refused", "frozen set" in (refused(m.jobs, out + "_x") or ""))
    os.environ["W2N_Z2F_SHA"] = good

    # one worker, a fixed order: flaky(crash), crash, ok, crash, crash, crash, ok
    seq = [("l3", "z2f", "t34_flaky", "0"), ("l3", "z2f", "t35_crash", "0"), ("p", "z2f", "t00_ok", "0"),
           ("l3", "z2f", "t36_crash", "0"), ("p", "z2f", "t37_crash", "0"), ("l3", "z2f", "t38_crash", "0"),
           ("l3", "z2f", "t39_ok", "0")]
    with open(os.path.join(out, "jobs.txt"), "w") as f:
        f.writelines(" ".join(j) + "\n" for j in seq)
    m.run(out, fake, 1)
    ex = [line.split()[:5] for line in lines(os.path.join(out, "exits.txt"))]
    st = lines(os.path.join(out, "stamps.txt"))
    pauses = [s for s in st if s.startswith("PAUSE")]
    check("2 consecutive crashes do not pause (the 3rd job still launched and ran)", len(ex) >= 3 and ex[2][4] == "ok",
          f"labels {[e[4] for e in ex]}")
    check("3 consecutive crashes pause", len(pauses) == 1 and "3 consecutive crash labels" in pauses[0], pauses[0] if pauses else "")
    check("after the pause nothing new is launched", len(ex) == 6 and ("l3", "z2f", "t39_ok", "0") not in
          {tuple(line.split()[:4]) for line in lines(os.path.join(out, "launched.txt"))})
    check("end line paused=True", st[-1].startswith("end ") and st[-1].endswith("paused=True"), st[-1])
    check("every crash is in crashes.txt with rc and journal", len(lines(os.path.join(out, "crashes.txt"))) == 5 and all(
        "rc=3" in c and "journal=" in c for c in lines(os.path.join(out, "crashes.txt"))))

    check("rule without a reason refused", "reason" in (refused(m.rule, out, "l3", "z2f", "t34_flaky", "0") or ""))
    check("rule on an ok job refused", "no crash" in (refused(m.rule, out, "p", "z2f", "t00_ok", "0", "made-up reason") or ""))
    with contextlib.redirect_stdout(io.StringIO()):
        m.rule(out, "l3", "z2f", "t34_flaky", "0", "made-up", "test:", "journal", "shows", "a", "host", "cause")
    check("second rule on an open ruling refused",
          "open ruling" in (refused(m.rule, out, "l3", "z2f", "t34_flaky", "0", "again") or ""))
    check("the ruling is open", m.open_rulings(out) == [("l3", "z2f", "t34_flaky", "0")])

    m.run(out, fake, 1)
    ex2 = [line.split()[:5] for line in lines(os.path.join(out, "exits.txt"))]
    lab = {}
    for e in ex2:
        lab.setdefault(tuple(e[:4]), []).append(e[4])
    la = lines(os.path.join(out, "launched.txt"))
    fl = lab[("l3", "z2f", "t34_flaky", "0")]
    check("a ruled crash is rerun once", len(fl) == 2 and fl[0].startswith("exit3") and fl[1] == "ok"
          and sum(1 for x in la if x.startswith("l3 z2f t34_flaky 0 ") and x.endswith(" ruled1")) == 1, str(fl))
    check("an unruled crash is not rerun", all(len(lab[("l3", "z2f", t, "0")]) == 1 for t in ("t35_crash", "t36_crash", "t38_crash"))
          and len(lab[("p", "z2f", "t37_crash", "0")]) == 1)
    check("the unlaunched job ran after the restart", lab.get(("l3", "z2f", "t39_ok", "0")) == ["ok"])
    check("the old files of the ruled job moved to .ruled1",
          os.path.isfile(os.path.join(out, "l3", "z2f", "t34_flaky_0.json.log.ruled1")))
    check("no open ruling after the rerun", m.open_rulings(out) == [])
    st = lines(os.path.join(out, "stamps.txt"))
    check("end line paused=False", st[-1].endswith("paused=False"), st[-1])

    # low free space: pause before any launch
    out2 = os.path.join(scratch, "out_disk")
    os.makedirs(out2)
    with open(os.path.join(out2, "jobs.txt"), "w") as f:
        f.write("l3 z2f t00_ok 5\n")
    keep, m.MIN_FREE = m.MIN_FREE, 10 ** 18
    m.run(out2, fake, 1)
    m.MIN_FREE = keep
    st = lines(os.path.join(out2, "stamps.txt"))
    check("low free space pauses before any launch", any(s.startswith("PAUSE") and "free space" in s for s in st)
          and not lines(os.path.join(out2, "launched.txt")) and st[-1].endswith("paused=True"))

    print(f"{sum(results)} of {len(results)} checks PASS" + ("" if all(results) else "  -- FAILURES"))
    return all(results)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(0 if main(sys.argv[1]) else 1)
