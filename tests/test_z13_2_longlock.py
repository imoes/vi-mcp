"""The long-prompt lock wrapper (scripts/z13_2_longlock.py): the lock is taken only above the threshold, and released after."""
import fcntl
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("z13_2_longlock", Path(__file__).parent.parent / "scripts" / "z13_2_longlock.py")
ll = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ll)


def held(path):
    """True if another open file description cannot take the lock now."""
    with open(path, "a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        fcntl.flock(f, fcntl.LOCK_UN)
        return False


def test_lock_only_for_long_prompts_and_released(tmp_path):
    lock = tmp_path / "lock"
    seen = []

    def fake_chat(url, messages, grammar=None, timeout=300):
        seen.append(held(lock))
        return "ok", 0.1, None, 1, "stop"

    chat = ll.wrap(fake_chat, lock, log=lambda m: None)
    chat("u", [{"role": "user", "content": "x" * ll.LONG_CHARS}])                                   # exactly at the bound: no lock
    chat("u", [{"role": "system", "content": "s" * 100}, {"role": "user", "content": "x" * ll.LONG_CHARS}])  # above: lock
    assert seen == [False, True]
    assert not held(lock)                                                                            # released after the call


def test_lock_released_when_the_call_fails(tmp_path):
    lock = tmp_path / "lock"

    def failing(url, messages, grammar=None, timeout=300):
        raise OSError("down")

    chat = ll.wrap(failing, lock, log=lambda m: None)
    with pytest.raises(OSError):
        chat("u", [{"role": "user", "content": "x" * (ll.LONG_CHARS + 1)}])
    assert not held(lock)
