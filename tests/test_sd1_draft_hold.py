"""Packet sd1-draft-hold: a respawn never cuts the owner's unsent prompt. The launcher holds
its signal while the mod's `draft.json` has text and was written inside the quiet window, up
to `hold_max` (D2); the chain names the predecessor, whose draft `mod start` hands to the
successor's mod (D3, the launcher's and the tool's half; the mod's half is session.test.ts).

Every case runs on stand-ins: the fake effects of test_chain, a temp state folder, made-up
sessions; no launcher of this machine is read or signalled."""
import json
import os
import uuid

import pytest

from claude_session import chain, gate, hooks, mod, resolver
from test_chain import G, T0, TERM, _frun, _fx, _state, end, fake, respawn_seq  # noqa: F401

HELD = "respawn held: a draft in the box"


def draft(length, text=None, at=None):
    """The mod's write, at the fake clock's time unless `at` says otherwise."""
    def act(fx, p):
        sdir = resolver.session_dir(_state(), p.sid)
        sdir.mkdir(parents=True, exist_ok=True)
        doc = {"at": fx.t if at is None else at, "length": length,
               "text": "x" * length if text is None else text}
        (sdir / chain.DRAFT).write_text(json.dumps(doc))
    return act


def _signal(fx):
    ((t, sig),) = fx.procs[0].signals
    assert sig == TERM
    return t - T0


def _run(fake, monkeypatch, seq, **guards):
    fx = _fx(monkeypatch, [respawn_seq(fake.charter) + seq + [end(9000)], [end(1)]])
    assert _frun(fx, {**G, **guards}) == 0
    return fx


# ---- D2: the hold ------------------------------------------------------------------------

def test_d2_no_draft_signals_after_settle(fake, monkeypatch):
    fx = _run(fake, monkeypatch, [])
    assert 74 <= _signal(fx) <= 76 and HELD not in fx.said


def test_d2_a_fresh_draft_holds_for_the_quiet_window(fake, monkeypatch):
    fx = _run(fake, monkeypatch, [(40, draft(5))])
    assert 160 <= _signal(fx) <= 163
    assert fx.said.count(HELD) == 1


def test_d2_an_empty_box_holds_nothing(fake, monkeypatch):
    fx = _run(fake, monkeypatch, [(40, draft(0))])
    assert 74 <= _signal(fx) <= 76 and HELD not in fx.said


def test_d2_typing_holds_until_it_goes_quiet(fake, monkeypatch):
    fx = _run(fake, monkeypatch, [(t, draft(t)) for t in range(20, 1000, 30)])
    assert 980 + 120 <= _signal(fx) <= 980 + 123


def test_d2_hold_max_ends_the_hold(fake, monkeypatch):
    fx = _run(fake, monkeypatch, [(t, draft(t)) for t in range(20, 3000, 30)], hold_max=300)
    assert 300 <= _signal(fx) <= 320
    assert fx.said.count(HELD) == 1


def test_d2_the_quiet_window_is_a_guard(fake, monkeypatch):
    fx = _run(fake, monkeypatch, [(60, draft(5))], draft_quiet=30)
    assert 90 <= _signal(fx) <= 93


@pytest.mark.parametrize("doc", [{"at": "now", "length": 5}, {"length": 5},
                                 {"at": T0 + 50, "length": "5"}, [1, 2], "x"])
def test_d2_a_draft_that_does_not_parse_holds_nothing(doc, fake, monkeypatch):
    def bad(fx, p):
        sdir = resolver.session_dir(_state(), p.sid)
        (sdir / chain.DRAFT).write_text(json.dumps(doc))
    fx = _run(fake, monkeypatch, [(40, bad)])
    assert 74 <= _signal(fx) <= 76


def test_d2_a_stamp_far_ahead_holds_nothing(tmp_path):
    (tmp_path / chain.DRAFT).write_text(json.dumps({"at": T0 + 10_000, "length": 3, "text": "abc"}))
    assert not chain.draft_holds(tmp_path, T0, 120)
    (tmp_path / chain.DRAFT).write_text(json.dumps({"at": T0 - 10, "length": 3, "text": "abc"}))
    assert chain.draft_holds(tmp_path, T0, 120) and not chain.draft_holds(tmp_path, T0, 5)


def test_d2_draft_quiet_is_a_respawn_key(fake):
    assert "draft_quiet" in resolver.RESPAWN_KEYS
    assert chain.run_guards(fake.work, dict(os.environ), {})["draft_quiet"] == 120
    assert chain.run_guards(fake.work, dict(os.environ), {"draft_quiet": 30})["draft_quiet"] == 30
    assert "draft_quiet" not in chain.guards(fake.work, dict(os.environ), {})


# ---- D3: the chain names the predecessor; `mod start` hands its draft on ------------------

def test_d3_the_chain_names_the_predecessor(fake, monkeypatch):
    seen = []

    def look(fx, p):
        seen.append(gate.predecessor(_state(), "c1", p.sid))
    fx = _fx(monkeypatch, [respawn_seq(fake.charter) + [end(9000)], [(1, look), end(2)]])
    assert _frun(fx, G) == 0
    assert seen == [fx.procs[0].sid]
    assert gate.predecessor(_state(), "c1", fx.procs[0].sid) is None


def _chain_env(**over):
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDE_SESSION_DEPTH", "RELAY_ROW", "CLAUDE_SESSION_HELPER")}
    env[hooks.CHAIN_VAR] = "c1"
    env.update(over)
    return env


def _two(env, write=True):
    a, b = str(uuid.uuid4()), str(uuid.uuid4())
    root = resolver.state_dir(env)
    gate.write_sitting(root, "c1", b, T0, prev=a)
    if write:
        sdir = resolver.session_dir(root, a)
        sdir.mkdir(parents=True, exist_ok=True)
        (sdir / chain.DRAFT).write_text(json.dumps({"at": T0, "length": 2, "text": "hi"}))
    return root, a, b


def test_d3_mod_start_names_the_predecessors_draft():
    env = _chain_env()
    root, a, b = _two(env)
    assert mod.draft_from(b, env) == str(resolver.session_dir(root, a).resolve() / chain.DRAFT)


@pytest.mark.parametrize("case", ["no-chain", "a-helper-depth", "another-sitting", "no-file",
                                  "first-start"])
def test_d3_never_outside_the_chain(case):
    env = _chain_env()
    root, a, b = _two(env, write=case != "no-file")
    sid = b
    if case == "no-chain":
        env.pop(hooks.CHAIN_VAR)
    elif case == "a-helper-depth":
        env["CLAUDE_SESSION_DEPTH"] = "1"
    elif case == "another-sitting":
        sid = str(uuid.uuid4())
    elif case == "first-start":
        gate.write_sitting(root, "c1", b, T0)
    assert mod.draft_from(sid, env) is None


def test_d3_cmd_mod_prints_the_draft(capsys, monkeypatch):
    env = _chain_env()
    root, a, b = _two(env)
    resolver.session_dir(root, b).mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv(hooks.CHAIN_VAR, "c1")
    for k in ("CLAUDE_SESSION_DEPTH", "RELAY_ROW", "CLAUDE_SESSION_HELPER"):
        monkeypatch.delenv(k, raising=False)
    from claude_session import cli
    assert cli.main(["mod", "start", "--session", b]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["draft"] == str(resolver.session_dir(root, a).resolve() / chain.DRAFT)
    monkeypatch.delenv(hooks.CHAIN_VAR)
    assert cli.main(["mod", "start", "--session", b]) == 0
    assert "draft" not in json.loads(capsys.readouterr().out)
