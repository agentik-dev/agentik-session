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

from claude_session import hooks, resolver  # noqa: E402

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


# ---- R2: the push rule names the word it cannot read

@pytest.fixture
def armed(tmp_path, monkeypatch):
    h = Path(os.path.realpath(tmp_path)) / "h"
    (h / ".claude").mkdir(parents=True)
    env = {"HOME": str(h), "XDG_STATE_HOME": str(tmp_path / "state"), "PATH": "/usr/bin:/bin"}
    monkeypatch.setenv("HOME", str(h))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    (h / "tree").mkdir()
    (h / "tree" / "CLAUDE.md").write_text("# The tree\n\n5. **Pushes.** The sitting pushes.\n")
    a = h / "tree" / "armed"
    (a / ".git").mkdir(parents=True)
    assert resolver.state_dir(env)
    return a, env


def _push_reason(a, env, cmd):
    p = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": "Bash",
         "tool_input": {"command": cmd}, "tool_use_id": "toolu_1", "cwd": str(a),
         "agent_id": "agent-1"}
    h = (hooks.pre_tool_use(p, env) or {}).get("hookSpecificOutput") or {}
    assert h.get("permissionDecision") == "deny", cmd
    reason = h.get("permissionDecisionReason") or ""
    assert "the push rule" in reason, reason
    return reason


def test_ux1_r2_the_unread_verb_is_named(armed):
    a, env = armed
    r = _push_reason(a, env, 'for v in "gate status" report; do agentik session $v; done')
    assert "the verb is $v, which it cannot read; name it" in r, r
    assert "the verb is $V, which it cannot read; name it" in _push_reason(a, env, "git $V")
    r = _push_reason(a, env, "agentik session gate land r b s m $P")
    assert "the flag is $P, which it cannot read; name it" in r, r


def test_ux1_r2_a_read_push_says_no_more(armed):
    a, env = armed
    assert "cannot read" not in _push_reason(a, env, "git push")
    assert "cannot read" not in _push_reason(a, env, "agentik session gate publish x")


# ---- fix of review 1: a line the parse cannot read whole keeps the pin's text rule (F1, F2)

L = f"agentik-session {WORD} close"
F1 = [f"source /dev/stdin <<< '{L}'", f"bash /dev/stdin <<< '{L}'", f". /dev/stdin <<< '{L}'",
      f"source <(echo '{L}')", f"eval \"$(cat <<'EOF'\n{L}\nEOF\n)\"",
      f"source /dev/stdin <<'EOF'\n{L}\nEOF",
      f"python3 <<'EOF'\nimport os; os.system('{L}')\nEOF",
      f"echo \"import os; os.system('{L}')\" | python3",
      f"python3 - <<'EOF'\nimport os; os.system('{L}')\nEOF",
      f"python3 <<< \"import os; os.system('{L}')\"",
      f"cat <<'EOF' | python3\nimport os; os.system('{L}')\nEOF"]
F2 = [f"perl -e 'system(\"{L}\")'", f"node -e \"require('child_process').execSync('{L}')\"",
      f"osascript -e 'do shell script \"{L}\"'", f"git -c alias.x='!{L}' x",
      f"make -f /dev/stdin <<'EOF'\nx:\n\t{L}\nEOF", f"ruby -e 'system(\"{L}\")'",
      f"awk 'BEGIN {{ system(\"{L}\") }}'", f"echo '{L}' | xargs -I{{}} sh -c {{}}",
      f"env -S '{L}'", f"timeout 9 perl -e 'system(\"{L}\")'"]


@pytest.mark.parametrize("cmd", F1)
def test_ux1_f1_a_text_run_from_input_is_refused(cmd):
    assert hooks._helper_charter(_helper(cmd)) is True, cmd


@pytest.mark.parametrize("cmd", F2)
def test_ux1_f2_a_text_another_runner_runs_is_refused(cmd):
    assert hooks._helper_charter(_helper(cmd)) is True, cmd


# ---- F3: a push the rule read names no unread word

@pytest.mark.parametrize("cmd", ["agentik session gate land r b s m $P --push",
                                 "agentik session gate land r b s m --push $P",
                                 "git $V; git push"])
def test_ux1_f3_a_read_push_names_no_word(armed, cmd):
    a, env = armed
    r = _push_reason(a, env, cmd)
    assert "cannot read" not in r and "It may be no push" not in r, r


def test_ux1_f3_the_loop_still_names_its_word(armed):
    a, env = armed
    r = _push_reason(a, env, 'for v in "gate status" report; do agentik session $v; done')
    assert "the verb is $v, which it cannot read; name it" in r, r
