"""Tests for ei_sample.py (PREREG_CT_EI_DRAFT P9). The real gpt.py of the CT S1A kit is used when it is on this host (a randomly
initialised model of the scored size class is enough: the tests check decoding, not quality); otherwise the tests skip.
Run: python -m pytest -q test_ei_sample.py"""
import importlib.util
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
import ei_sample as S  # noqa: E402

KIT = Path.home() / "Dev/data/ct/watch/kits/ct-s1a/gpt.py"


@pytest.fixture(scope="module")
def gpt_mod():
    if not KIT.exists():
        pytest.skip("no CT S1A kit gpt.py on this host")
    spec = importlib.util.spec_from_file_location("gpt", KIT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def model(gpt_mod):
    torch.manual_seed(0)
    m = gpt_mod.GPT(40, d=32, layers=2, heads=4, maxlen=256, pe="rope")
    with torch.no_grad():
        m.head.weight.mul_(40)  # a peaked random model, so greedy is not decided by ties
    return m.eval()


PROMPTS = [[1, 5, 6, 7, 4], [1, 9, 4], [1, 12, 13, 14, 15, 16, 4]]


def test_temperature_zero_is_greedy_token_for_token(gpt_mod, model):
    g = gpt_mod.greedy(model, PROMPTS, 2, 30)
    s, hit, _ = S.sample(model, PROMPTS, 2, 30, temperature=0)
    assert s == g
    assert hit == [len(x) >= 30 for x in g]


def test_tiny_temperature_reproduces_greedy(gpt_mod, model):
    g = gpt_mod.greedy(model, PROMPTS, 2, 30)
    s, _, _ = S.sample(model, PROMPTS, 2, 30, temperature=1e-4, seed=7)
    assert s == g


def test_seeded_sampling_is_reproducible_and_diverse(model):
    a = S.sample(model, PROMPTS * 4, 2, 30, temperature=3.0, seed=1)
    b = S.sample(model, PROMPTS * 4, 2, 30, temperature=3.0, seed=1)
    assert a == b
    assert len({tuple(x) for x in a[0]}) > len(PROMPTS)  # T = 3 on a random model: copies of one prompt differ


def test_entropy_rises_with_temperature(model):
    _, _, e0 = S.sample(model, PROMPTS, 2, 20, temperature=0)
    _, _, e3 = S.sample(model, PROMPTS, 2, 20, temperature=3.0, seed=2)
    assert all(x >= 0 for x in e0 + e3)
    assert sum(e3) > sum(e0)


def test_sample_k_shape(model):
    r = S.sample_k(model, PROMPTS, 2, 15, k=8, temperature=1.0, seed=3, batch=5)
    assert [len(x) for x in r] == [8, 8, 8]
    assert all(isinstance(e, float) for x in r for _, _, e in x)
