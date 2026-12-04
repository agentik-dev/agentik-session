"""Packet ux3-run-starter: setup asks once for the restart loop (R1), `run` under starter says
what is missing (R2), `run --profile` (R3), and a starter chain is told nothing of the loop
(R4). Every test runs under its own temp home, state root and repo (the made-up `crate` and
`fresh`); none reads the live state or home, and none starts `claude`: a stub on PATH,
`--dry-run`, or the launcher's TTY refusal.
"""
import builtins
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

from claude_session import chain, cli, hooks, resolver

ROOT = Path(__file__).resolve().parents[1]
QUESTION = "Restart from a written plan instead of compacting?"
BARE = "/usr/bin:/bin"


# ---- R1: setup asks once ------------------------------------------------------------------

@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    h.mkdir()
    for k in ("CLAUDE_CONFIG_DIR", "CLAUDE_SESSION_PROFILE", "CLAUDE_SESSION_CHAIN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("HOME", str(h))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return h


def _user(home):
    return home / ".claude" / "agentik" / "profiles.yaml"


def _setup(monkeypatch, *argv, tty=True, answer=None):
    """`setup` in process: `answer` is what the terminal types (None: input must not run)."""
    asked = []

    def typed(prompt=""):
        asked.append(prompt)
        if answer is None:
            raise AssertionError("setup asked")
        return answer
    monkeypatch.setattr(chain, "on_tty", lambda: tty)
    monkeypatch.setattr(builtins, "input", typed)
    rc = cli.main(["setup", *argv])
    return rc, asked


def test_r1_yes_writes_frontier_into_the_user_file(home, monkeypatch, capsys):
    rc, asked = _setup(monkeypatch, answer="y")
    assert rc == 0 and len(asked) == 1 and QUESTION in asked[0]
    assert resolver.user_profile(dict(os.environ)) == "frontier"
    assert "frontier" in capsys.readouterr().out


def test_r1_yes_keeps_every_other_line(home, monkeypatch):
    _user(home).parent.mkdir(parents=True)
    _user(home).write_text("# mine\ntiers:\n  build: {model: \"opus\"}\ndefaults:\n"
                           "  admission: {window: 5h}\n")
    assert _setup(monkeypatch, answer="yes")[0] == 0
    text = _user(home).read_text()
    assert text.startswith("# mine\ntiers:\n  build: {model: \"opus\"}\ndefaults:\n")
    assert "  admission: {window: 5h}\n" in text
    assert resolver.user_profile(dict(os.environ)) == "frontier"


def test_r1_no_writes_nothing_in_the_user_file(home, monkeypatch, capsys):
    rc, asked = _setup(monkeypatch, answer="n")
    assert rc == 0 and len(asked) == 1
    assert not _user(home).exists()
    assert "starter" in capsys.readouterr().out


@pytest.mark.parametrize("first", ["y", "n", ""])
def test_r1_a_second_setup_does_not_ask(home, monkeypatch, capsys, first):
    _setup(monkeypatch, answer=first)
    before = _user(home).read_text() if _user(home).exists() else None
    rc, asked = _setup(monkeypatch, answer=None)
    assert rc == 0 and asked == []
    assert (_user(home).read_text() if _user(home).exists() else None) == before


def test_r1_off_a_terminal_prints_the_how_to_and_asks_nothing(home, monkeypatch, capsys):
    rc, asked = _setup(monkeypatch, tty=False)
    out = capsys.readouterr().out
    assert rc == 0 and asked == []
    assert len(out.strip().splitlines()) == 1, out
    assert QUESTION in out and "agentik session setup --yes" in out
    assert not _user(home).exists()
    rc, asked = _setup(monkeypatch, tty=True, answer="n")    # the how-to is no answer
    assert asked


def test_r1_the_flags_answer_off_a_terminal(home, monkeypatch):
    assert _setup(monkeypatch, "--yes", tty=False)[0] == 0
    assert resolver.user_profile(dict(os.environ)) == "frontier"
    assert _setup(monkeypatch, tty=True)[1] == []


def test_r1_a_user_file_that_names_a_profile_is_not_asked(home, monkeypatch):
    _user(home).parent.mkdir(parents=True)
    _user(home).write_text("defaults:\n  profile: balanced\n")
    rc, asked = _setup(monkeypatch, answer=None)
    assert rc == 0 and asked == []
    assert _user(home).read_text() == "defaults:\n  profile: balanced\n"


def test_r1_yes_replaces_a_named_starter(home, monkeypatch):
    _user(home).parent.mkdir(parents=True)
    _user(home).write_text("defaults:\n  profile: starter\n  burst: {line: 0.5}\n")
    assert _setup(monkeypatch, "--yes", tty=False)[0] == 0
    assert _user(home).read_text() == "defaults:\n  profile: frontier\n  burst: {line: 0.5}\n"
