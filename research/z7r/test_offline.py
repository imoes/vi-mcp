"""Synthetic-only Z7R-S integration tests. No network, server, or real snapshot."""
import builtins
import hashlib
import io as streams
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

from research.z7r import blind_client as client, offline as io, run, stages, teacher as t


def database(root, n=20):
    file = root / "copy/vi.db"
    file.parent.mkdir()
    db = sqlite3.connect(file)
    db.executescript("""
        CREATE TABLE object(id TEXT PRIMARY KEY,mode,visibility,kind,text,data);
        CREATE TABLE vector(id TEXT PRIMARY KEY,model,dim,raw,text_sha);
    """)
    rng = np.random.default_rng(42)
    for i in range(n):
        title = f"Document {i}"
        body = f"Evidence{i} " + "synthetic material " * 7
        db.execute("INSERT INTO object VALUES (?, 'active', ?, 'page', ?, ?)",
                   (str(i), "internal" if i % 2 else "shared", title,
                    json.dumps({"content": body, "qa": "must stay out"})))
        v = rng.normal(size=1024).astype(np.float32)
        db.execute("INSERT INTO vector VALUES (?, 'embed', 1024, ?, ?)",
                   (str(i), v.tobytes(), t.digest(title)))
    db.commit()
    db.close()
    (root / "cleared.txt").write_text("".join(f"{i}\n" for i in range(n-1)))
    return file


def inputs(root):
    return {"db_sha": io.sha(root / "copy/vi.db"), "clear_sha": io.sha(root / "cleared.txt")}


@pytest.fixture
def small(monkeypatch):
    monkeypatch.setattr(t, "MAX_SOURCES", (6, 5, 5))
    monkeypatch.setattr(t, "TARGETS", (5, 4, 4))
    monkeypatch.setattr(t, "MINIMUM", (3, 3, 3))


def test_projection(tmp_path, small):
    file = database(tmp_path, 24)
    db = sqlite3.connect(file)
    db.executescript("""
        UPDATE object SET visibility='private' WHERE id='0';
        UPDATE object SET mode='deleted' WHERE id='1';
        UPDATE object SET kind='evaluation' WHERE id='2';
        UPDATE object SET data=(SELECT data FROM object WHERE id='3') WHERE id='4';
        UPDATE vector SET model='different' WHERE id='5';
        UPDATE object SET data='{}' WHERE id='6';
    """)
    db.close()
    m = inputs(tmp_path)
    with io.snapshot(tmp_path, m["db_sha"]) as db, pytest.raises(sqlite3.OperationalError):
        db.execute("DELETE FROM object")
    counts = io.prepare(tmp_path, m)
    assert counts["unique"] == 17 and counts["duplicate"] == counts["short"] == 1
    assert counts["outside_scope_or_no_vector"] == 4 and counts["background"] == 1
    assert inputs(tmp_path) == m
    records = list(io.rows(tmp_path / "sources.jsonl"))
    assert "must stay out" not in str(records)
    assert not {r["source"]["key"] for r in records} & {"0", "1", "2", "5", "6", "23"}
    split = t.split_sources([t.Source(**r["source"]) for r in records])
    for phase in t.PHASES:
        assert split[phase] == io.pool(tmp_path, phase, True)
        src, matrix = io.pool(tmp_path, phase)
        assert len(src) == 6 and matrix.dtype == np.float32
        assert np.allclose(np.linalg.norm(matrix, axis=1), 1)
    with pytest.raises(ValueError):
        io.prepare(tmp_path, dict(m, clear_sha="wrong"))


@pytest.mark.parametrize("change", ["text_sha='wrong'", "raw=zeroblob(4096)", "raw=zeroblob(100)"])
def test_bad_provenance(tmp_path, small, change):
    file = database(tmp_path)
    db = sqlite3.connect(file)
    db.execute("UPDATE vector SET " + change + " WHERE id='2'")
    db.commit()
    db.close()
    with pytest.raises(ValueError):
        io.prepare(tmp_path, inputs(tmp_path))


@pytest.mark.parametrize("model", [None, "alias"])
def test_encoder(model):
    pin = dict(api_id="encoder", dimension=1024, pooling="mean", request_model=model)

    def send(payload):
        assert payload == ({"input": ["abc"], "model": model} if model else {"input": ["abc"]})
        return {"data": [{"embedding": [1.] * 1024, "index": 0}], "model": "encoder"}
    assert np.all(stages.embedding(send, pin, "abc") == 1/32)
    with pytest.raises(ValueError):
        stages.embedding(send, dict(pin, api_id="other"), "abc")
    with pytest.raises(ValueError):
        stages.embedding(lambda _: {"data": [{"embedding": [1.]}]}, pin, "abc")


def reply(obj):
    return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(obj)}}]}


def messages():
    return t.grade_messages("query", [t.Source(str(i), "rev", "title", str(i)) for i in range(4)])


def test_only_two_grader_paths(tmp_path, monkeypatch):
    tasks, out = tmp_path / "tasks.jsonl", tmp_path / "empty"
    out.mkdir()
    io.lines(tasks, [dict(ticket="a"*32, messages=messages())])
    opened = []

    def spy(fn):
        def wrap(path, *args, **kwargs):
            opened.append(Path(path))
            return fn(path, *args, **kwargs)
        return wrap

    def fake(url, payload):
        assert payload["messages"] == messages() and payload["model"] == client.RATER
        assert payload["temperature"] == 0 and payload["chat_template_kwargs"] == {"enable_thinking": False}
        return reply({"grades": [1, 0, 3, 2]})

    with monkeypatch.context() as patch:
        for module in (streams, builtins, os):
            patch.setattr(module, "open", spy(module.open))
        patch.setattr(client, "post", fake)
        client.run(tasks, out, "/v1/chat/completions")
    assert opened == [tasks, out / "grades.jsonl"]
    assert io.read(opened[1])["grades"] == [1, 0, 3, 2]
    with pytest.raises(ValueError):
        client.run(tasks, out, "/v1/chat/completions")


def test_retry_policy():
    sent = []

    def bad(payload):
        sent.append(json.dumps(payload))
        if len(sent) == 1:
            raise client.Oversize()
        return reply({"grades": [True]*4})

    assert client.chat(bad, client.RATER, messages(), blind=True) == (None, ["context", "invalid"])
    assert len(sent) == 2 and sent[0] == sent[1]
    with pytest.raises(ValueError):
        client.strict('{"grades":[],"grades":[]}')
    with pytest.raises(RuntimeError):
        client.chat(lambda _: {"model": "other"}, t.TEACHER, messages())
    with pytest.raises(TimeoutError):
        client.chat(lambda _: (_ for _ in ()).throw(TimeoutError()), t.TEACHER, messages())


def test_journal(tmp_path):
    sent = []
    for _ in range(2):
        run.journal(tmp_path, "one", "hello", lambda: sent.append(1))
    assert sent == [1]
    with pytest.raises(ValueError):
        run.journal(tmp_path, "one", "changed", lambda: None)
    with pytest.raises(ZeroDivisionError):
        run.journal(tmp_path, "two", "hello", lambda: 1/0)
    with pytest.raises(FileExistsError):
        run.journal(tmp_path, "two", "hello", lambda: None)


def test_windows():
    for day, hour, minute in [(15, 16, 0), (16, 6, 0), (16, 15, 59), (17, 6, 58), (17, 8, 0), (17, 15, 59)]:
        with pytest.raises(RuntimeError):
            client.window(datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc))
    client.window(datetime(2026, 12, 16, 16, tzinfo=timezone.utc))
    client.window(datetime(2026, 12, 17, 6, tzinfo=timezone.utc))
    client.window(datetime(2026, 12, 17, 16, tzinfo=timezone.utc))


def fake_teacher(key, msg, generate):
    data = json.loads(msg[1]["content"])
    if generate:
        i = data["passage"].split()[1]
        return dict(query=f"How to find item {i}", evidence=f"Evidence{i}"), []
    i = data["query"].split()[-1]
    return dict(grades=[3 if s.split()[1] == i else 0 for s in data["passages"]]), []


def test_pipeline(tmp_path, small, monkeypatch):
    database(tmp_path)
    io.prepare(tmp_path, inputs(tmp_path))
    rng = np.random.default_rng(1)
    for phase in t.PHASES:
        path = tmp_path / phase
        stages.generate(tmp_path, phase, fake_teacher)
        stages.embed(path, lambda *_: io.unit(rng.normal(size=1024)))
        if phase == "train":
            stages.supervise(tmp_path, fake_teacher)
            stages.fit(tmp_path, "encoder")
            src, matrix = io.pool(tmp_path, phase)
            cases = [(q, set(item["positive"]), set(item["negative"]))
                     for (_, q), item in zip(stages.cases(path), io.rows(path / "supervision.jsonl"))]
            ref = t.fit_direction(src, matrix, cases[:5], "encoder")
            assert np.array_equal(ref, np.load(path / "direction.npy"))
            with pytest.raises(FileExistsError):
                stages.fit(tmp_path, "encoder")
            continue
        alpha = None if phase == "dev" else .125
        stages.blind(tmp_path, phase, alpha)
        tasks = path / "blind/tasks.jsonl"
        batch = list(io.rows(tasks))
        assert len(batch) == 4
        assert all(set(r) == {"ticket", "messages"} for r in batch)
        out = path / "output"
        out.mkdir()
        monkeypatch.setattr(client, "post", lambda *_: reply({"grades": []}))
        client.run(tasks, out, "/v1/chat/completions")
        file = tasks.with_name("grades.jsonl")
        (out / file.name).rename(file)
        with pytest.raises(ValueError):
            stages.join(tmp_path, phase, "wrong", alpha)
        assert not (path / "grade-lock.json").exists()
        if phase == "dev":
            # Tiny fixture only. Production choice and minimum are tested in test_direction.
            monkeypatch.setattr(stages.d, "choose", lambda *_: 0.)
        stages.join(tmp_path, phase, io.sha(file), alpha)
        result = io.read(path / "decision.json")
        assert result["unknown_union"] >= 16
        assert result["unknown_rank1_top4"] == [[4, 16]] * (5 if phase == "dev" else 2)
        assert len(list(io.rows(path / "sealed/paired.jsonl"))) == 4
        if phase == "dev":
            io.put(path / "alpha-lock.json", dict(alpha=0.))
            with pytest.raises(ValueError, match="TEST blocked"):
                run.dispatch(tmp_path, "test.generate", {}, {})


def test_private_driver(tmp_path, small, monkeypatch):
    for name in ("OMP", "OPENBLAS", "MKL"):
        monkeypatch.setenv(name + "_NUM_THREADS", "1")
    monkeypatch.setattr(run, "deadline", lambda *_: None)
    database(tmp_path)
    folder = run.BASE / "research/z7r"
    code = {name: io.sha(folder / name) for name in run.CODE}
    code["anonymize.py"] = io.sha(run.BASE / "vi_mcp/anonymize.py")
    pin = dict(verified=True, weights="fixture", build="fixture", tokenizer="fixture",
               template_sha="a"*64, props_sha="b"*64)
    manifest = dict(**inputs(tmp_path), code=code, freeze_sha=run.FREEZE, census={"n": 20},
                    exclusion_rules="fixture",
                    teacher=dict(**pin, api_id=t.TEACHER, parameters=55518065792, url="/v1/chat/completions"),
                    rater=dict(**pin, api_id=client.RATER, parameters=35505251456),
                    encoder=dict(**pin, api_id="encoder", pooling="mean", dimension=1024, request_model=None))
    io.put(tmp_path / "input-manifest.json", manifest)
    digest = io.sha(tmp_path / "input-manifest.json")
    grant = dict(stage="prepare", approved=True, manifest_sha=digest, previous=digest)
    with pytest.raises(ValueError, match="wrong slot"):
        run.verify(tmp_path, "prepare", dict(grant, approved=False))
    io.put(tmp_path / "grant", grant)
    run.run(tmp_path, "prepare", tmp_path / "grant")
    previous = io.sha(tmp_path / "receipts/prepare.json")
    grant.update(stage="train.generate", previous=previous)
    io.put(tmp_path / "slot", grant)

    def fake(url, payload):
        return reply(fake_teacher(None, payload["messages"], True)[0])

    monkeypatch.setattr(client, "post", fake)
    run.run(tmp_path, "train.generate", tmp_path / "slot")
    assert len(list(io.rows(tmp_path / "train/queries.jsonl"))) == 6
    with pytest.raises(ValueError, match="stage sealed"):
        run.run(tmp_path, "train.generate", tmp_path / "slot")
    (tmp_path / "design.json").write_text("{}")
    with pytest.raises(ValueError, match="digest mismatch"):
        run.verify(tmp_path, "train.generate", grant)


def test_wrong_grade_receipt(tmp_path):
    task = dict(ticket="c"*32, messages=messages())
    io.lines(tmp_path / "blind/tasks.jsonl", [task])
    file = tmp_path / "blind/grades.jsonl"
    io.lines(file, [dict(ticket=task["ticket"], task_sha=hashlib.sha256(b"wrong").hexdigest(),
                        grades=[3]*4, errors=[])])
    with pytest.raises(ValueError, match="wrong blind response"):
        stages.grades(tmp_path, io.sha(file))
    assert not (tmp_path / "grade-lock.json").exists()
