"""Packet ux1-charter-reads: the helper-charter rule judges the words the reader parses, so a read
and `--help` pass (R1); the push rule names a verb or flag it cannot read (R2).

R1's cases are payloads through `hooks._helper_charter` and `hooks.pre_tool_use`; R2's through
`hooks.pre_tool_use` under the g10 box (a temp home whose `CLAUDE.md` arms `Pushes`). The paths
are made up and never run.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugin" / "lib"))

from claude_session import hooks  # noqa: E402

WORD = "chart" + "er"           # spelled apart, so this file's own lines never trip the rule


def _helper(cmd):
    return {"agent_id": "a1", "tool_name": "Bash", "tool_input": {"command": cmd}}


# ---- R1: the words, not the text

PASSES = [f"agentik session {WORD} --help", f"agentik-session {WORD} -h",
          f"agentik-session {WORD} show x --json", f"agentik-session --x {WORD} check f.md",
          f'grep -rn "{WORD} open" lib/', f"sed -n 1,5p lib/claude_session/{WORD}.py",
          f"wc -l lib/claude_session/{{{WORD},hooks}}.py",
          f'grep -n "agentik-session {WORD} open" x.md',
          f'agentik session checkpoint --commit a.py -m "the {WORD} close keeps the sum"',
          f"cat <<'EOF'\nagentik-session {WORD} close\nEOF",
          f"for v in 'gate status' report; do agentik session $v; done"]
REFUSED = [f"agentik session {WORD} open x", f'bash -c "agentik session {WORD} close"',
           f"python -m claude_session.cli {WORD} open x", f"sh -c 'agentik-session {WORD} open g'",
           f"/x/plugin/lib/claude_session {WORD} close", f"python3 /x/lib/claude_session {WORD} close",
           f"timeout 9 agentik-session {WORD} close", f"eval 'agentik-session {WORD} close'",
           f"bash -c \"bash -c 'agentik-session {WORD} close'\"",
           f"agentik session {WORD} $V", f"for v in '{WORD} open x'; do agentik session $v; done",
           f"agentik-session {WORD} show; agentik-session {WORD} open g"]


@pytest.mark.parametrize("cmd", PASSES)
def test_ux1_r1_a_read_passes(cmd):
    assert hooks._helper_charter(_helper(cmd)) is False, cmd


@pytest.mark.parametrize("cmd", REFUSED)
def test_ux1_r1_an_open_or_close_is_refused(cmd):
    assert hooks._helper_charter(_helper(cmd)) is True, cmd


def test_ux1_r1_through_the_hook(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path / "h"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    deny = hooks.pre_tool_use(_helper(f"agentik session {WORD} open x"))
    assert deny["hookSpecificOutput"]["permissionDecision"] == "deny"
    out = hooks.pre_tool_use(_helper(f"agentik session {WORD} --help"))
    assert (out or {}).get("hookSpecificOutput", {}).get("permissionDecision") != "deny"
