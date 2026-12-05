"""lg-rewrite-edges: the line guard's rewrites and new-folder reading close ux2's leftovers
(session NICE n576, n578 to n581).

Every case is a payload through `hooks.pre_tool_use` under a temp home H: A is `H/a`, a checkout.
S and T are variables no test sets.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugin" / "lib"))

from claude_session import hooks, lineguard  # noqa: E402

HEAD = "agentik-session: refused by"
GENERIC = "git -C <folder> init"


@pytest.fixture
def a(tmp_path, monkeypatch):
    h = Path(os.path.realpath(tmp_path)) / "h"
    (h / ".claude").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(h))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    (h / "a" / ".git").mkdir(parents=True)
    env = {"HOME": str(h), "XDG_STATE_HOME": str(tmp_path / "state"), "PATH": "/usr/bin:/bin"}
    return env, h / "a"


def _answer(a, command):
    env, cwd = a
    p = {"session_id": "s1", "transcript_path": "/t.jsonl", "hook_event_name": "PreToolUse",
         "tool_name": "Bash", "tool_input": {"command": command}, "tool_use_id": "toolu_1",
         "cwd": str(cwd)}
    h = hooks.pre_tool_use(p, env).get("hookSpecificOutput") or {}
    return h.get("permissionDecision"), h.get("permissionDecisionReason") or ""


def _refused(a, command):
    d, reason = _answer(a, command)
    assert d == "deny" and reason.startswith(HEAD), (command, reason)
    return reason


def _passed(a, command):
    d, reason = _answer(a, command)
    assert d is None, (command, reason)


# R1 (n576): `--separate-git-dir`'s operand is a folder word, so `_made` is never consulted
R1_REFUSED = ["mkdir new && cd new && git init --separate-git-dir ../x",
              "mkdir new && cd new && git init --separate-git-dir=../x",
              "mkdir -p new && cd new && git init -q --separate-git-dir ../x"]


def test_r1_separate_git_dir_names_a_folder(a):
    for line in R1_REFUSED:
        _refused(a, line)
    assert not lineguard._no_folder(["--separate-git-dir", "../x"])
    assert not lineguard._no_folder(["--separate-git-dir=../x"])
    assert not lineguard._no_folder(["-q", "--separate-git-dir", "x"])


def test_r1_other_init_options_keep_their_reading(a):
    assert lineguard._no_folder(["-b", "main"])
    assert lineguard._no_folder(["--template", "t", "-q"])
    assert lineguard._no_folder(["--initial-branch=main"])
    assert '`git -C "new" init -q -b main`' in _refused(a, "mkdir new && cd new && git init -b main")
    _passed(a, "mkdir new && cd new && git init")


# R2 (n578): a cd word that is the folder the shell stands in, read lexically, gets no rewrite
R2_HERE = [".", "./", "./.", '"."', "'./'", ".//."]


def test_r2_a_cd_into_where_the_shell_stands_gets_the_generic_line(a):
    for w in R2_HERE:
        reason = _refused(a, f"cd {w} && git init")
        assert "`git -C \"" not in reason and "`git -C ." not in reason, (w, reason)
        assert GENERIC in reason, (w, reason)
    reason = _refused(a, "cd . && git init -b main")
    assert "`git -C \"" not in reason and GENERIC in reason, reason


def test_r2_other_cd_words_keep_their_rewrite(a):
    assert '`git -C "new" init -q`' in _refused(a, "cd new && git init")
    assert '`git -C "${S:?}/.." init -q`' in _refused(a, "cd $S/.. && git init")
    assert '`git -C "./new" init -q`' in _refused(a, "cd ./new && git init")
