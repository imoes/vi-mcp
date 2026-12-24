"""Z13 small X trainer on fake data: a tiny random BERT built in the test, a few fake train rows, CPU. No real model, no dev row."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

import z13small_dev_train as tr  # noqa: E402
import z13small_teacher as t1  # noqa: E402


def tiny_model(d: Path) -> Path:
    from transformers import BertConfig, BertForSequenceClassification, BertTokenizerFast
    words = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "how", "many", "guests", "does", "list", "count", "all", "none", "of",
             "these", "keiner", "davon", "the", "only", "stopped", "kx", "-", "3a", "4a", "number", "containers", "on", "host", "?"]
    d.mkdir(parents=True, exist_ok=True)
    (d / "vocab.txt").write_text("\n".join(words) + "\n")
    tok = BertTokenizerFast(vocab_file=str(d / "vocab.txt"), do_lower_case=True)
    torch.manual_seed(0)
    cfg = BertConfig(vocab_size=len(words), hidden_size=16, num_hidden_layers=1, num_attention_heads=2, intermediate_size=32,
                     max_position_embeddings=256, num_labels=1)
    BertForSequenceClassification(cfg).save_pretrained(d)
    tok.save_pretrained(d)
    return d


def fake_inputs(tmp: Path, long_q: bool = False) -> tuple[Path, Path]:
    tmp.mkdir(parents=True, exist_ok=True)
    fams = tmp / "families.json"
    fams.write_text(json.dumps(t1.families()))
    rows = tmp / "rows.jsonl"
    with open(rows, "w") as f:
        for n in ("kx-3a", "kx-4a"):
            f.write(json.dumps({"family": "count_guests.en.0.plain", "split": "train", "lang": "en", "source": "phrasing",
                                "question": f"How many guests does {n} list?", "label": {"kind": "count_guests", "node": n}}) + "\n")
        f.write(json.dumps({"family": "x", "split": "dev", "lang": "en", "source": "phrasing", "question": "dev row never read",
                            "label": {"kind": "none"}}) + "\n")
        if long_q:
            f.write(json.dumps({"family": "count_guests.en.0.plain", "split": "train", "lang": "en", "source": "phrasing",
                                "question": "How many guests does kx-3a list " + "of " * 200 + "?",
                                "label": {"kind": "count_guests", "node": "kx-3a"}}) + "\n")
    return fams, rows


def run(tmp, out, seed=1, long_q=False, dry=False):
    fams, rows = fake_inputs(tmp, long_q)
    model = tiny_model(tmp / "tiny")
    argv = ["train", "X1", str(out), "--seed", str(seed), "--rows", str(rows), "--families", str(fams), "--device", "cpu"]
    rc = tr.main(argv + (["--dry-run"] if dry else []), model_dir=model)
    return rc, json.loads((out / f"X1_seed{seed}" / "train_meta.json").read_text())


def test_dry_run_counts_train_pairs_only(tmp_path):
    rc, meta = run(tmp_path, tmp_path / "o", dry=True)
    assert rc == 0 and meta["dry_run"] and meta["dev_rows_used_for_training"] == 0 and meta["non_train_rows_skipped"] == 1
    assert meta["pair_counts"]["rows"] == 2 and meta["pair_counts"]["skipped_gold_not_in_candidates"] == 0
    assert meta["pair_counts"]["rows_with_pairs_by_split"] == {"train": 2}
    assert meta["pairs_encoded"] == 20 and meta["pairs_too_long"] == 0 and meta["device"] == "cpu (dry run)"
    assert meta["loading_info"]["missing_keys"] == [] and meta["loading_info"]["mismatched_keys"] == []
    assert not (tmp_path / "o" / "X1_seed1" / "model.safetensors").exists()
    # per row: 4 atoms + has_unit 0 + none = 5 candidates × 2 renderings; 1 positive candidate = 2 positive pairs
    assert meta["pair_counts"]["positives"] == 4 and meta["pairs"] == 20
    assert meta["hyper"] == {"epochs": 3, "lr": 2e-5, "batch": 32, "max_len": 128, "precision": "float32",
                             "optimizer": "AdamW(lr only; torch defaults)", "loss": "BCEWithLogitsLoss", "num_labels": 1}


def test_training_logs_every_step_and_saves_the_model(tmp_path):
    rc, meta = run(tmp_path, tmp_path / "o")
    d = tmp_path / "o" / "X1_seed1"
    assert rc == 0 and meta["stop"] is None and meta["oom"] == 0
    log = [json.loads(x) for x in open(d / "train_log.jsonl")]
    assert len(log) == meta["steps"] == 3          # 20 pairs, batch 32 → 1 step per epoch, 3 epochs
    assert all(r["oom"] == 0 and r["loss"] is not None for r in log) and [r["epoch"] for r in log] == [0, 1, 2]
    assert meta["seeds"]["cudnn_deterministic"] is True and meta["seeds"]["cudnn_benchmark"] is False
    assert meta["seeds"]["cublas_workspace_config"] == ":4096:8" and "deterministic_algorithms_enabled" in meta["seeds"]
    assert "model.safetensors" in meta["files_sha256"]


def test_same_seed_same_weights_other_seed_other_weights(tmp_path):
    a = run(tmp_path / "a", tmp_path / "a" / "o", seed=1)[1]["files_sha256"]["model.safetensors"]
    b = run(tmp_path / "b", tmp_path / "b" / "o", seed=1)[1]["files_sha256"]["model.safetensors"]
    c = run(tmp_path / "c", tmp_path / "c" / "o", seed=2)[1]["files_sha256"]["model.safetensors"]
    assert a == b and a != c


def test_a_long_pair_is_left_out_and_counted_never_truncated(tmp_path):
    rc, meta = run(tmp_path, tmp_path / "o", long_q=True)
    assert rc == 0 and meta["pairs_too_long"] == 10 and meta["pairs_encoded"] == 20


def test_refuses_an_existing_output_and_a_seed_outside_the_prereg(tmp_path):
    run(tmp_path, tmp_path / "o", dry=True)
    with pytest.raises(FileExistsError):
        run(tmp_path, tmp_path / "o", dry=True)
    fams, rows = fake_inputs(tmp_path)
    with pytest.raises(SystemExit):
        tr.main(["train", "X1", str(tmp_path / "p"), "--seed", "4", "--rows", str(rows), "--families", str(fams), "--dry-run"])


def test_no_token_cap_and_no_truncation():
    src = (ROOT / "scripts/z13small_dev_train.py").read_text()
    assert "max_tokens" not in src and "truncation=True" not in src


def test_loading_problem_rules():
    assert tr.loading_problem("X1", {"missing_keys": [], "mismatched_keys": []}) is None
    assert tr.loading_problem("X1", {"missing_keys": ["classifier.weight"], "mismatched_keys": []}) == "new_weights_in_X1"
    assert tr.loading_problem("X1", {"missing_keys": [], "mismatched_keys": [("classifier.weight", (2, 4), (1, 4))]}) == \
        "mismatched_keys"
    assert tr.loading_problem("X2", {"missing_keys": ["classifier.weight", "classifier.bias", "pooler.dense.weight"],
                                     "mismatched_keys": []}) is None
    assert tr.loading_problem("X2", {"missing_keys": ["encoder.layer.0.attention.self.query.weight"], "mismatched_keys": []}) == \
        "new_weights_outside_the_head"


def test_a_base_model_without_head_is_refused_for_x1_and_allowed_for_x2(tmp_path):
    from transformers import BertConfig, BertModel
    d = tiny_model(tmp_path / "tiny")
    base = tmp_path / "base"
    BertModel(BertConfig.from_pretrained(d)).save_pretrained(base)
    for f in ("vocab.txt", "tokenizer_config.json", "special_tokens_map.json", "tokenizer.json"):
        if (d / f).exists():
            (base / f).write_bytes((d / f).read_bytes())
    fams, rows = fake_inputs(tmp_path)
    argv = ["train", "X1", str(tmp_path / "o1"), "--seed", "1", "--rows", str(rows), "--families", str(fams), "--device", "cpu",
            "--dry-run"]
    assert tr.main(argv, model_dir=base) == 6
    m1 = json.loads((tmp_path / "o1" / "X1_seed1" / "train_meta.json").read_text())
    assert m1["stop"] == "loading_info" and m1["problem"] == "new_weights_in_X1"
    argv2 = ["train", "X2", str(tmp_path / "o2"), "--seed", "1", "--rows", str(rows), "--families", str(fams), "--device", "cpu",
             "--dry-run"]
    assert tr.main(argv2, model_dir=base) == 0
    m2 = json.loads((tmp_path / "o2" / "X2_seed1" / "train_meta.json").read_text())
    assert m2["loading_info"]["missing_keys"] and all(k.startswith("classifier.") for k in m2["loading_info"]["missing_keys"])


def test_a_non_finite_loss_stops_by_name_at_its_step(tmp_path):
    d = tiny_model(tmp_path / "tiny")
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(d)
    model = AutoModelForSequenceClassification.from_pretrained(d, num_labels=1)
    with torch.no_grad():
        model.classifier.bias.fill_(float("nan"))
    data, _ = tr.encode_pairs(tok, [("how many guests", "count all guests", 1)] * 40)
    res = tr.train(model, tok, data, 1, "cpu", tmp_path / "log.jsonl")
    assert res["stop"] == "non_finite_loss" and res["steps"] == 0 and res["at_step"] == 1
    log = [json.loads(x) for x in open(tmp_path / "log.jsonl")]
    assert log == [{"epoch": 0, "step": 1, "loss": "nan", "oom": 0}]


def test_dry_run_saves_the_tokenizer_and_reports_unexpected_keys_by_prefix(tmp_path):
    rc, meta = run(tmp_path, tmp_path / "o", dry=True)
    assert rc == 0 and "tokenizer.json" in meta["tokenizer_files_sha256"]
    assert isinstance(meta["unexpected_keys_by_prefix"], dict)
    assert tr.key_prefixes(["cls.predictions.bias", "cls.predictions.transform.dense.weight", "lm_predictions.lm_head.bias"]) == \
        {"cls.predictions": 2, "lm_predictions.lm_head": 1}


def test_the_scorer_loads_only_the_saved_tokenizer_and_weights_listed_in_train_meta(tmp_path):
    import z13small_dev_models as M
    rc, meta = run(tmp_path, tmp_path / "o")
    d = tmp_path / "o" / "X1_seed1"
    assert rc == 0 and "tokenizer.json" in meta["files_sha256"] and "model.safetensors" in meta["files_sha256"]
    assert M.verified_x_dir(d) == d
    (d / "tokenizer.json").write_text((d / "tokenizer.json").read_text() + " ")
    with pytest.raises(SystemExit) as e:
        M.verified_x_dir(d)
    assert "tokenizer.json" in str(e.value)


def test_smoke_stops_after_max_steps_saves_no_model_and_says_smoke(tmp_path):
    fams, rows = fake_inputs(tmp_path)
    model = tiny_model(tmp_path / "tiny")
    out = tmp_path / "runs" / "smoke"
    rc = tr.main(["train", "X1", str(out), "--seed", "1", "--rows", str(rows), "--families", str(fams), "--device", "cpu",
                  "--max-steps", "1"], model_dir=model)
    meta = json.loads((out / "X1_seed1" / "train_meta.json").read_text())
    assert rc == 0 and meta["smoke"] is True and meta["stop"] == "max_steps" and meta["steps"] == 1
    assert len(open(out / "X1_seed1" / "train_log.jsonl").readlines()) == 1
    assert not (out / "X1_seed1" / "model.safetensors").exists() and "files_sha256" not in meta


def test_max_steps_is_refused_outside_runs_smoke(tmp_path):
    fams, rows = fake_inputs(tmp_path)
    for bad in (tmp_path / "runs" / "real", tmp_path / "smoke", tmp_path / "runs" / "smoke" / "x"):
        with pytest.raises(SystemExit) as e:
            tr.main(["train", "X1", str(bad), "--seed", "1", "--rows", str(rows), "--families", str(fams), "--device", "cpu",
                     "--max-steps", "1"], model_dir=tmp_path)
        assert "runs/smoke" in str(e.value)
    assert not any((tmp_path / "runs").glob("real*"))


def test_a_real_run_is_not_a_smoke(tmp_path):
    rc, meta = run(tmp_path, tmp_path / "o")
    assert rc == 0 and meta["smoke"] is False and meta["stop"] is None


# ---- D7: --grad-checkpoint (memory only; the same math up to float rounding) ----

GC_TOL = 1e-6      # absolute, float32: the checkpointed backward recomputes the same ops; only summation order could differ


def tiny_pair(d: Path, layers: int = 2):
    """Two copies of one tiny random BERT (two layers, dropout 0.1 active in train mode) and a fixed batch of 6 pairs."""
    from transformers import BertConfig, BertForSequenceClassification
    tok_dir = tiny_model(d)
    tok = transformers.AutoTokenizer.from_pretrained(tok_dir)
    torch.manual_seed(0)
    cfg = BertConfig(vocab_size=tok.vocab_size, hidden_size=16, num_hidden_layers=layers, num_attention_heads=2,
                     intermediate_size=32, max_position_embeddings=256, num_labels=1)
    BertForSequenceClassification(cfg).save_pretrained(d / "m")
    a = BertForSequenceClassification.from_pretrained(d / "m").train()
    b = BertForSequenceClassification.from_pretrained(d / "m").train()
    b.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": tr.GC_USE_REENTRANT})
    qs = ["how many guests does kx-3a list ?", "count all containers on host kx-4a ?", "the only stopped guests ?"]
    enc = tok([q for q in qs for _ in (0, 1)], ["none of these", "kx-3a"] * 3, padding=True, return_tensors="pt")
    y = torch.tensor([0.0, 1.0] * 3)
    return a, b, enc, y


def step(model, enc, y, opt=None):
    loss = torch.nn.BCEWithLogitsLoss()(model(**enc).logits.view(-1), y)
    if opt is not None:
        opt.zero_grad(set_to_none=True)
    loss.backward()
    if opt is not None:
        opt.step()
    return float(loss)


def test_grad_checkpoint_gives_the_same_gradient_and_the_same_weights(tmp_path):
    a, b, enc, y = tiny_pair(tmp_path)
    assert b.is_gradient_checkpointing and not a.is_gradient_checkpointing
    # the checkpointed run must really recompute: a layer's query projection runs twice per step. (Counted on a submodule: the
    # non-reentrant recomputation stops once the saved tensors are back, before the whole layer's forward hook would fire.)
    calls = {"a": 0, "b": 0}
    a.bert.encoder.layer[0].attention.self.query.register_forward_hook(lambda *_: calls.__setitem__("a", calls["a"] + 1))
    b.bert.encoder.layer[0].attention.self.query.register_forward_hook(lambda *_: calls.__setitem__("b", calls["b"] + 1))
    torch.manual_seed(7)
    la = step(a, enc, y)
    torch.manual_seed(7)
    lb = step(b, enc, y)
    assert calls == {"a": 1, "b": 2}
    assert la == lb
    ga, gb = dict(a.named_parameters()), dict(b.named_parameters())
    worst = max(float((ga[n].grad - gb[n].grad).abs().max()) for n in ga)
    assert worst <= GC_TOL, worst
    # dropout is active: another seed gives another loss, so equal losses above are not a dropout-free accident
    torch.manual_seed(8)
    assert step(a, enc, y) != la
    # three optimizer steps from fresh copies, same seed: the weights agree within the tolerance
    a, b, enc, y = tiny_pair(tmp_path / "w")
    for m in (a, b):
        opt = torch.optim.AdamW(m.parameters(), lr=tr.LR)
        torch.manual_seed(7)
        for _ in range(3):
            step(m, enc, y, opt)
    pa, pb = dict(a.named_parameters()), dict(b.named_parameters())
    assert max(float((pa[n] - pb[n]).abs().max()) for n in pa) <= GC_TOL
    assert any(float((pa[n] - p0).abs().max()) > 0 for n, p0 in
               transformers.BertForSequenceClassification.from_pretrained(tmp_path / "w" / "m").named_parameters())


def test_grad_checkpoint_flag_lands_in_meta_and_the_run_matches_the_default_run(tmp_path):
    fams, rows = fake_inputs(tmp_path)
    model = tiny_model(tmp_path / "tiny")
    base = ["train", "X1", None, "--seed", "1", "--rows", str(rows), "--families", str(fams), "--device", "cpu"]
    metas = {}
    for name, extra in (("plain", []), ("gc", ["--grad-checkpoint"])):
        argv = list(base)
        argv[2] = str(tmp_path / name)
        assert tr.main(argv + extra, model_dir=model) == 0
        metas[name] = json.loads((tmp_path / name / "X1_seed1" / "train_meta.json").read_text())
    assert metas["gc"]["grad_checkpoint"] is True and metas["gc"]["grad_checkpoint_use_reentrant"] is False
    assert "grad_checkpoint" not in metas["plain"] and "grad_checkpoint_use_reentrant" not in metas["plain"]
    assert set(metas["gc"]) - set(metas["plain"]) == {"grad_checkpoint", "grad_checkpoint_use_reentrant"}
    assert metas["gc"]["hyper"] == metas["plain"]["hyper"]
    # the saved model definition is the same file (the scorer loads it unchanged); the weights agree within the tolerance
    assert metas["gc"]["files_sha256"]["config.json"] == metas["plain"]["files_sha256"]["config.json"]
    from safetensors.torch import load_file
    wa = load_file(str(tmp_path / "plain" / "X1_seed1" / "model.safetensors"))
    wb = load_file(str(tmp_path / "gc" / "X1_seed1" / "model.safetensors"))
    assert wa.keys() == wb.keys() and max(float((wa[k] - wb[k]).abs().max()) for k in wa) <= GC_TOL


def test_the_default_path_never_enables_checkpointing(tmp_path, monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("gradient_checkpointing_enable called without --grad-checkpoint")
    monkeypatch.setattr(transformers.PreTrainedModel, "gradient_checkpointing_enable", refuse)
    rc, meta = run(tmp_path, tmp_path / "o")
    assert rc == 0 and meta["stop"] is None and "grad_checkpoint" not in meta
    rc, meta = run(tmp_path / "d", tmp_path / "d" / "o", dry=True)
    assert rc == 0 and "grad_checkpoint" not in meta
