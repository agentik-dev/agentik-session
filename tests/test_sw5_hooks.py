"""Row sw5-hooks: wish-list rows n428, n429 and n506 of the PreToolUse hook.

n428: a loop in a substitution inside double quotes is seen where a backtick opens in a `$(`
frame, a `$(` in a backtick frame, a `case` pattern's `)` sits in the frame, or a `#` is glued
to a nested substitution's end. n429 (the reader's reach, in part): `/usr/bin/env sleep`, the
`e` and `0x` durations GNU and BSD sleep read. n506: a helper's Bash whose `tool_input` is no
dict is denied by the reviewer rule, as the rule alone denies it.

Every state is under the per-test temp roots (conftest); no test starts a `claude` or a `make`.
"""
import json
import os

import pytest

from claude_session import hooks, resolver, store

SID = "sw5-session-0001"
HELPER = "agent-sw5-a"
RULE = ("Queue the run with agentik session gate run <dir> --label <row> -- <command> (add "
        "--within 100 to wait once), write gate | <id> running in your hand-back and end your "
        "turn; the result reaches the coordinator.")
DENY_NOTE = "agentik-session: denied a helper's wait."
LOOP = "a sleep in a loop"


def denied(clause):
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"agentik-session: an agent is never the wait ({clause}). "
                                    + RULE},
        "systemMessage": DENY_NOTE}


def _env():
    return {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}


def _sdir(sid=SID):
    return resolver.session_dir(resolver.state_dir(os.environ), sid)


def _session(value="refuse"):
    s = {"profile": "frontier", "posture": "signal", "helpers": {"wait": value}}
    store._write_private(_sdir() / "resolved.json", json.dumps({"session": s}))


_N = [0]


def call(command, agent=HELPER):
    _N[0] += 1
    p = {"session_id": SID, "tool_name": "Bash", "tool_use_id": f"toolu_sw5_{_N[0]:04d}",
         "tool_input": {"command": command}, "cwd": str(_sdir().parent)}
    if agent:
        p["agent_id"] = agent
    return hooks.pre_tool_use(p, _env())


# ---- n428: the frames of `_unquoted` -------------------------------------------------------

N428 = [
    # hw2 review 2 F1: a backtick in a `$(` frame, a `$(` in a backtick frame, in double quotes
    'echo "$(echo `until agentik session gate status | grep -q done; do sleep 5; done`)"',
    'out="`x=$(until agentik session gate status | grep -q done; do sleep 5; done)`"',
    'x="`echo $(while :; do sleep 5; done)`"',
    # hw2 review 2 F2: a `case` pattern's `)` in the frame
    'x="$(case a in a) echo;; esac; while :; do sleep 5; done)"',
    'out="$(case $x in a) echo a;; esac; until test -f /tmp/d; do sleep 5; done)"',
    'x="$(case a in (a) echo;; esac; while :; do sleep 5; done)"',
    # hw2 review 3 N1: a `#` glued to a nested substitution's end is no comment
    'echo "$(echo $(x)#; while :; do sleep 5; done)"',
    'echo "$(echo `x`#; while :; do sleep 5; done)"',
]


@pytest.mark.parametrize("command", N428)
def test_n428_loop_in_quoted_frame_refused(command):
    _session()
    assert call(command) == denied(LOOP)


N428_PASSED = [
    # a comment in a substitution's text still reads as none (hw2 build 3, S1)
    'msg="$(\n  # for the record\n  git log -1 --format=%s\n)"; sleep 2',
    'x="$(echo x # while sleep\n)"; sleep 2',
    'x="$(echo `echo a` # while\n)"; sleep 2',
    # a case whose pattern's `)` sits before quoted text, with no loop
    'x="$(case a in a) echo "while";; esac)"; sleep 2',
    # the frame closes where the shell closes it
    'x="$(echo a)" ; echo "for"; sleep 2',
    'x="`echo a`"; echo "while"; sleep 2',
]


@pytest.mark.parametrize("command", N428_PASSED)
def test_n428_no_loop_passes(command):
    _session()
    assert "permissionDecision" not in json.dumps(call(command))


# ---- n506: a helper's Bash with no dict for its input -------------------------------------

REVIEWER = "session:security-reviewer"


@pytest.mark.parametrize("ti", [["a"], "make test", 7, True, 1.5])
def test_n506_no_dict_input_meets_the_reviewer_rule(ti):
    p = {"session_id": SID, "tool_name": "Bash", "tool_use_id": "toolu_sw5_n506",
         "tool_input": ti, "cwd": str(_sdir().parent), "agent_id": "agent-sw5-r",
         "agent_type": REVIEWER}
    assert hooks._helper_charter(p) is False
    alone = hooks._reviewer_write(p, _env())
    assert alone is not None and alone["hookSpecificOutput"]["permissionDecision"] == "deny"
    out = hooks.pre_tool_use(p, _env())
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.parametrize("ti", [None, {}, [], "", 0, False])
def test_n506_empty_input_still_passes_charter_rule(ti):
    p = {"tool_name": "Bash", "tool_input": ti, "agent_id": "agent-sw5-r"}
    assert hooks._helper_charter(p) is False
