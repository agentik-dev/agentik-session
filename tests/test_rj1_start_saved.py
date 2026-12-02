"""Packet rj1-start-saved (design/43 items 1, 2, 3, 10 and 11): the launcher saves how it was
started, a sitting's process is on record, and a sitting resumed outside its chain is told.

Every case runs in the per-test temp HOME and state root (conftest); the chain runs on
test_chain's fake effects, so no test starts claude. The process a hook finds is made up, since
the suite may itself run under one."""
import fcntl
import json
import os
import signal
import stat
import time
from pathlib import Path

import pytest

from claude_session import chain, harness, hooks, ledger, resolver, store

from test_chain import (FAST, RESPAWN_TEXT, _chain, _cli, _frun, _fx, _lines, _state, end,
                        fake, respawn_seq)  # noqa: F401
from test_rs2_start_launcher import CHAIN, PROFILE, PROMPT, _start, desk  # noqa: F401

FIELDS = {"format", "launched", "cwd", "argv", "argv_again", "args", "args_again", "names",
          "profile", "config_dir", "flags"}
LEFT = ("this sitting belongs to the chain {}, and its launcher is gone: nothing restarts it and "
        "its gate results wait. ")
REJOIN = LEFT + "To rejoin: exit, then agentik session run --rejoin {}"
OWN = LEFT + "The chain is started again by its own start line"
SID = "11111111-2222-3333-4444-555555555555"


@pytest.fixture(autouse=True)
def plain(monkeypatch):
    for k in ("CLAUDE_CODE_ENTRYPOINT", "CLAUDE_PROJECT_DIR", "CLAUDE_SESSION_HELPER", "RELAY_ROW"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(harness, "claude_process", lambda *a, **kw: os.getpid())


def home(name="c1") -> Path:
    return _state() / "respawn" / name


def doc(name, where="c1"):
    return json.loads((home(where) / name).read_text())


def mode(name, where="c1"):
    return stat.S_IMODE(os.stat(home(where) / name).st_mode)


def both(where="c1"):
    return [(home(where) / n).read_bytes() for n in (chain.LAUNCHER, chain.START)]


# ---- A1: the two files -----------------------------------------------------------------------

def test_a1_run_saves_its_start(desk, monkeypatch):                            # noqa: F811
    monkeypatch.setenv(PROFILE, "frontier")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(desk.work / "ccd"))
    fx = desk.plans([end(1)])
    rc, _, err = _cli("run", "--chain", "c1", "--cap", "5", "--", "--model", "opus", "go")
    assert rc == 0, err
    assert doc("launcher.json") == {"pid": os.getpid(), "started": chain.proc_started(os.getpid())}
    d = doc("start.json")
    assert set(d) == FIELDS
    assert d["format"] == 1 and d["cwd"] == os.getcwd() and d["flags"] == {"cap": 5}
    words = ["agentik", "session", "run", "--chain", "c1", "--cap", "5", "--", "--model", "opus", "go"]
    assert d["argv"] == d["argv_again"] == words
    assert d["args"] == d["args_again"] == fx.procs[0].argv[3:]
    assert (d["names"], d["profile"], d["config_dir"]) == ({}, "frontier", str(desk.work / "ccd"))
    assert mode("launcher.json") == mode("start.json") == 0o600
    assert chain.saved_start(_state(), "c1") == d


def test_a1_an_absent_profile_and_folder_are_absent_and_an_empty_one_is_not(desk, monkeypatch):   # noqa: F811
    desk.plans([end(1)])
    assert _cli("run", "--chain", "c1", "--", "--model", "opus", "go")[0] == 0
    assert (doc("start.json")["profile"], doc("start.json")["config_dir"]) == (None, None)
    monkeypatch.setenv(PROFILE, "")
    assert _cli("run", "--chain", "c1", "--", "--model", "opus", "go")[0] == 0
    assert (doc("start.json")["profile"], doc("start.json")["config_dir"]) == ("", None)


def test_a1_start_saves_its_start(desk):                                       # noqa: F811
    fx = desk.plans([end(1)])
    rc, _, err = _start("orchestrator-opus", "--max-turns", "5", "--", "do the first thing")
    assert rc == 0, err
    c = desk.chains[0]
    d = doc("start.json", c.name)
    assert set(d) == FIELDS and mode("start.json", c.name) == mode("launcher.json", c.name) == 0o600
    assert d["argv"] == ["agentik", "session", "start", "orchestrator-opus", "--max-turns", "5", "--",
                         "do the first thing"]
    assert d["argv_again"] == c.argv_again and PROMPT in d["argv_again"]
    assert d["args"] == fx.procs[0].argv[3:] and d["args_again"] == c.again
    assert d["names"] == c.names and d["names"]["CLAUDE_SESSION_MAX_TURNS"] == "5"
    assert all(fx.procs[0].env[k] == v for k, v in d["names"].items())
    assert (d["profile"], d["flags"]) == ("orchestrator-opus", {})


def test_a1_the_names_a_review_adds_are_saved(desk):                           # noqa: F811
    from types import SimpleNamespace
    from claude_session import cli
    desk.plans([end(1)])
    ns = SimpleNamespace(chain="c1", claude_args=["--model", "opus", "go"], dry_run=False,
                         raw_argv=["run"])
    os.environ["RJ1_NAME"] = ""
    try:
        assert cli.cmd_run(ns, extra_env={"RJ1_NAME": "v"}) == 0
    finally:
        del os.environ["RJ1_NAME"]
    assert doc("start.json")["names"] == {"RJ1_NAME": "v"}


def test_a1_a_refused_launch_leaves_a_running_chain_s_two(desk, tmp_path, monkeypatch):   # noqa: F811
    fx = desk.plans([end(1)])
    assert _cli("run", "--chain", "c1", "--", "--model", "opus", "go")[0] == 0
    was = both()
    other = tmp_path / "other"
    other.mkdir()
    monkeypatch.chdir(other)
    with open(home() / "lock", "a") as held:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rc = _cli("run", "--chain", "c1", "--", "--model", "opus", "another")[0]
    assert rc == 2 and "already runs" in fx.said[-1] and both() == was


@pytest.mark.parametrize("how", ["lock", "guards"])
def test_a1_a_refused_first_launch_writes_neither(desk, monkeypatch, how):     # noqa: F811
    fx = desk.plans([end(1)])
    home().mkdir(parents=True)

    def broken():
        raise resolver.ResolveError("no")
    held = open(home() / "lock", "a")
    try:
        if how == "lock":
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        c = chain.Chain("c1", ["go"], _state(), fx, broken if how == "guards" else dict(FAST))
        assert c.run() == 2
    finally:
        held.close()
    assert not (home() / "launcher.json").exists() and not (home() / "start.json").exists()


@pytest.mark.parametrize("name", ["start.json", "launcher.json"])
def test_a1_a_failed_write_removes_the_old_file_and_goes_on(fake, monkeypatch, name):   # noqa: F811
    fx = _fx(monkeypatch, [[end(1)]])
    assert _frun(fx, FAST) == 0 and (home() / name).exists()
    real = store._write_private

    def full(path, text):
        if Path(path).name == name:
            raise OSError(28, "No space left on device")
        return real(path, text)
    monkeypatch.setattr(store, "_write_private", full)
    fx = _fx(monkeypatch, [[end(1)]])
    assert _frun(fx, FAST) == 0 and len(fx.procs) == 1
    said = [l for l in fx.said if name in l]
    assert len(said) == 1 and said[0].startswith(f"c1: {name} was not written (") \
        and "No space left" in said[0]
    assert not (home() / name).exists()
    other = {"start.json": "launcher.json", "launcher.json": "start.json"}[name]
    assert (home() / other).exists()


def test_a1_a_folder_that_is_gone_is_a_failed_write(fake, monkeypatch):        # noqa: F811
    fx = _fx(monkeypatch, [[end(1)]])

    def gone():
        raise FileNotFoundError(2, "No such file or directory")
    monkeypatch.setattr(chain.os, "getcwd", gone)
    fx.said.clear()
    c = _chain(fx, dict(FAST))
    c._save_start({})
    assert len(fx.said) == 1 and "start.json was not written" in fx.said[0]
    assert (home() / "launcher.json").exists()


def test_a1_no_verb_prints_a_saved_value(desk, monkeypatch, capsys):           # noqa: F811
    fx = desk.plans([end(1)])
    secret = "zz-made-up-value"
    c = chain.Chain("c1", ["--settings", secret, "go"], _state(), fx, dict(FAST),
                    argv=["agentik", "session", "run"], names={"RJ1_NAME": secret})
    assert c.run() == 0
    assert secret in (home() / "start.json").read_text()
    assert not any(secret in l for l in fx.said)
    for verb in (["report", "--chains"], ["status"], ["doctor"]):
        _, out, err = _cli(*verb)
        assert secret not in out + err, verb
    assert secret not in ledger.path(_state()).read_text()


# ---- A2: the launch time ---------------------------------------------------------------------

def test_a2_the_launch_time_ties_the_three(fake, monkeypatch):                 # noqa: F811
    fx = _fx(monkeypatch, [respawn_seq(fake.charter) + [end(7200)], [end(9)]])
    assert _frun(fx, FAST) == 0 and len(fx.procs) == 2
    at = doc("start.json")["launched"]
    sit = doc("sitting.json")
    assert isinstance(at, float) and sit["launched"] == at < sit["at"]          # a restart's too
    assert [r["launched"] for r in _lines("stop")] == [at]
    assert "launched" not in _lines("restart")[0]


def test_a2_a_hangup_s_stop_line_carries_it(fake, monkeypatch):                # noqa: F811
    box = {}
    fx = _fx(monkeypatch, [[(5, lambda f, p: box["c"].got.append(signal.SIGHUP)), end(9)]])
    box["c"] = c = _chain(fx, dict(FAST))
    c.run()
    (stop,) = _lines("stop")
    assert (stop["reason"], stop["launched"]) == ("hangup", doc("start.json")["launched"])


def test_a2_the_writer_knows_the_key_on_a_stop_alone():
    entry = {"kind": "stop", "chain": "c1", "launched": 5.5}
    ledger.append_chain(_state(), entry)
    assert _lines("stop")[0]["launched"] == 5.5
    with pytest.raises(ledger.LedgerError):
        ledger.append_chain(_state(), {**entry, "kind": "restart"})
