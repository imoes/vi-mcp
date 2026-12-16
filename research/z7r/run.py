"""Private, slot-bound Z7R-S driver. See RUN_Z7RS.md for the handoff contract."""
from __future__ import annotations

import os
import platform
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from . import blind_client as client, offline as io, stages, teacher as t
from .offline import check, put, read, require, sha

BASE = Path(__file__).resolve().parents[2]
FREEZE = "6cd79b9f203947aaffcc4a88754781db3826485ad02ed1b7e1ef5858609af5f7"
DRAFT = "90229dcd23f2c0d9373c88bf50d3ebf28f1b0316f8d352991fc716e30721c05e"
PACKAGE = "a5a1684a7dd3f5fd7df32c246ec7bfff0eb55cd7294f0c0928a0d28689775e8f"
CODE = ("offline.py", "stages.py", "run.py", "blind_client.py")
OUTPUT = {
    "prepare": "design.json sources.jsonl pool.npy",
    "generate": "generation.jsonl queries.jsonl yield.json",
    "embed": "vectors.npy",
    "supervise": "supervision.jsonl agreement.json",
    "fit": "fit-start.json fit.json coefficients.npy direction.npy",
    "blind": "seed-lock.json sealed/seed.json sealed/key.jsonl blind/tasks.jsonl pool-size.json",
    "join": "blind/grades.jsonl grade-lock.json sealed/paired.jsonl decision.json",
    "lock": "alpha-lock.json",
}
STEPS = ("prepare", "train.generate", "train.embed", "train.supervise", "train.fit",
         "dev.generate", "dev.embed", "dev.blind", "dev.join", "dev.lock",
         "test.generate", "test.embed", "test.blind", "test.join")


def check_code(m):
    folder = BASE / "research/z7r"
    check(folder / "PREREG_Z7RS.FROZEN", FREEZE)
    draft = folder / "PREREG_Z7RS_DRAFT.md"
    check(draft, DRAFT)
    for digest, path in re.findall(r"^([0-9a-f]{64})  (\S+)$", draft.read_text(), re.M):
        check(BASE / path, digest)
    for name in CODE:
        check(folder / name, m["code"][name])
    check(BASE / "vi_mcp/anonymize.py", m["code"]["anonymize.py"])


def check_fit(root):
    import pip
    import scipy
    import sklearn
    from sklearn.svm import _liblinear
    require(Path(sys.executable) == Path.home() / ".cache/vi-audit-20261209/env/bin/python" and
            Path(sys.executable).resolve() == Path("/usr/bin/python3.12") and
            platform.python_implementation() == "CPython" and
            (platform.python_version(), np.__version__, sklearn.__version__, scipy.__version__, pip.__version__)
            == ("3.12.3", "2.5.4", "1.4.2", "1.18.1", "24.0"), "fit environment")
    check(Path(sys.executable).resolve(), "e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f")
    check(Path(_liblinear.__file__), "4dd6a61aaa74e9feea204ff8225d010612e85cd568ddba96c9507c90fc483340")
    check(root / "packages.txt", PACKAGE)


def deadline(grant, reserve=0):
    now = datetime.now(timezone.utc)
    client.window(now)
    require(datetime.fromisoformat(grant["start"]) <= now and
            now + timedelta(seconds=reserve) < datetime.fromisoformat(grant["until"]), "slot closed")


def verify(root, step, grant):
    require(step in STEPS and grant["stage"] == step and grant["approved"] is True, "wrong slot")
    require(root.is_absolute() and root.resolve() == root and root.stat().st_mode & 0o077 == 0
            and not root.is_relative_to(BASE), "private root required")
    require(all(os.environ.get(k + "_NUM_THREADS") == "1" for k in ("OPENBLAS", "OMP", "MKL")),
            "thread limits")
    deadline(grant)
    check(root / "input-manifest.json", grant["manifest_sha"])
    m = read(root / "input-manifest.json")
    check_code(m)
    require(m["freeze_sha"] == FREEZE and m["census"] and m["exclusion_rules"]
            and m["teacher"]["api_id"] == t.TEACHER and m["teacher"]["parameters"] == 55518065792
            and m["rater"]["api_id"] == client.RATER and m["rater"]["parameters"] == 35505251456
            and m["encoder"]["dimension"] == io.DIM and m["encoder"]["pooling"]
            and m["encoder"]["api_id"] and "request_model" in m["encoder"], "incomplete manifest")
    for role in ("teacher", "rater", "encoder"):
        pin = m[role]
        require(all(pin[k] for k in ("weights", "build", "tokenizer", "template_sha", "props_sha"))
                and pin["verified"] is True, "unresolved role")
    check(root / "cleared.txt", m["clear_sha"])
    if step.startswith("test."):
        lock = read(root / "dev/alpha-lock.json")
        require(lock["alpha"] in t.ALPHAS[1:], "TEST blocked")
        check(root / "dev/recount.json", lock["recount"])
    previous = grant["manifest_sha"]
    for prior in STEPS[:STEPS.index(step)]:
        path = root / "receipts" / (prior + ".json")
        receipt = read(path)
        require(receipt["previous"] == previous and receipt["stage"] == prior, "broken chain")
        for file in outputs(prior):
            check(root / file, receipt["files"][file])
        previous = sha(path)
    require(grant["previous"] == previous, "slot does not match last seal")
    return m


def outputs(step):
    phase, _, action = step.rpartition(".")
    return [str(Path(phase) / f) for f in OUTPUT[action].split()]


def journal(folder, key, payload, request):
    """Reuse a sealed response only with the same input. A lone intent needs human review."""
    request_sha = t.digest(io.canonical(payload))
    intent, done = folder / (key + ".intent"), folder / (key + ".json")
    if done.exists():
        record = read(done)
        require(read(intent) == record["request"] == request_sha, "request changed")
        return record["value"]
    put(intent, request_sha)
    value = request()
    put(done, dict(request=request_sha, value=value))
    return value


def dispatch(root, step, m, grant):
    phase, _, action = step.rpartition(".")
    path = root / phase
    book = path / "journal" / action

    def send(role, body):
        url = m[role]["url"]
        require(url.endswith("/v1/embeddings" if role == "encoder" else "/v1/chat/completions"),
                "wrong endpoint")
        deadline(grant, client.TIMEOUT + 60)
        return client.post(url, body)

    def call(key, messages, generate):
        def fetch():
            value, errors = client.chat(lambda body: send("teacher", body), t.TEACHER, messages,
                                        generate=generate)
            return [io.without_secrets(value), errors]
        deadline(grant, 2 * client.TIMEOUT + 60)
        return journal(book, key, messages, fetch)

    def encode(key, q):
        def fetch():
            return stages.embedding(lambda body: send("encoder", body), m["encoder"], q).tolist()
        deadline(grant, client.TIMEOUT + 60)
        return np.asarray(journal(book, key, q, fetch), dtype=np.float32)

    alpha = read(root / "dev/alpha-lock.json")["alpha"] if phase == "test" else None
    if phase == "test":
        require(alpha in t.ALPHAS[1:], "TEST blocked")
    if action == "prepare":
        io.prepare(root, m)
    elif action == "generate":
        stages.generate(root, phase, call)
    elif action == "embed":
        stages.embed(path, encode)
    elif action == "supervise":
        stages.supervise(root, call)
    elif action == "fit":
        check_fit(root)
        stages.fit(root, t.digest(io.canonical(m["encoder"])))
    elif action == "blind":
        stages.blind(root, phase, alpha)
    elif action == "join":
        stages.join(root, phase, grant["grades_sha"], alpha)
    elif action == "lock":
        decision = read(path / "decision.json")
        check(path / "decision.json", grant["decision_sha"])
        check(path / "recount.json", grant["recount_sha"])
        require(grant["recount_agrees"] is True and grant["alpha"] == decision["alpha"], "DEV review")
        put(path / "alpha-lock.json", dict(**decision, approved_utc=datetime.now(timezone.utc).isoformat(),
                                           decision=grant["decision_sha"], recount=grant["recount_sha"]))


def run(root, step, grant_path):
    grant = read(grant_path)
    m = verify(root, step, grant)
    receipt = root / "receipts" / (step + ".json")
    require(not receipt.exists(), "stage sealed")
    slot = t.digest(io.canonical(grant))
    put(root / "slots" / (slot + ".json"), grant)
    db = root / "copy/vi.db"
    check(db, m["db_sha"])
    try:
        dispatch(root, step, m, grant)
        deadline(grant)
        check(root / "input-manifest.json", grant["manifest_sha"])
        files = {f: sha(root / f) for f in outputs(step)}
    except Exception as exc:
        put(root / "interruptions" / (slot + ".json"), dict(stage=step, reason=type(exc).__name__))
        raise
    finally:
        check(db, m["db_sha"])
    put(receipt, dict(stage=step, slot=slot, previous=grant["previous"], files=files))
    print(step, sha(receipt))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        root_arg, stage_arg, slot_arg = sys.argv[1:]
        run(Path(root_arg), stage_arg, Path(slot_arg))
    except Exception as exc:
        sys.exit("private stage stopped: " + type(exc).__name__)
