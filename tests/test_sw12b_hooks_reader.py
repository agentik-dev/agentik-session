"""Row sw12b-session-hooks-reader: wish-list rows n428 and n188.

n428 (sw5-hooks review 2, F1 to F3): a `case` in a nested `$(` marks the enclosing frame too,
so a loop or a long sleep after it is read; an `eval`'s or a shell's script is searched for
such frames; a frame's sleeps the reader missed reach the line's sum once. The hw2 review 2
F1 and F2 lines stay refused. n188: the reader's state cap keeps the followed state, so a
line past it that reaches a gated file through a failed `cd` is still denied, and repeats of
`cd pK && make > lK && cd ..` still pass.

Every state is under the per-test temp roots (conftest); no test starts a `claude` or a `make`.
"""
import json
import os

import pytest

from claude_session import hooks, resolver, store

SID = "sw12b-session-0001"
HELPER = "agent-sw12b-a"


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
    p = {"session_id": SID, "tool_name": "Bash", "tool_use_id": f"toolu_sw12b_{_N[0]:04d}",
         "tool_input": {"command": command}, "cwd": str(_sdir().parent)}
    if agent:
        p["agent_id"] = agent
    return hooks.pre_tool_use(p, _env())


def reason(out):
    if not out or "permissionDecision" not in json.dumps(out):
        return None
    return out["hookSpecificOutput"]["permissionDecisionReason"]


def clause(out):
    r = reason(out)
    return r and r.split("(", 1)[1].split(")", 1)[0]


# ---- n428 ---------------------------------------------------------------------------------

N428 = [
    # hw2 review 2 F1 and F2: held since sw5, kept here
    ('echo "$(echo `until agentik session gate status | grep -q done; do sleep 5; done`)"',
     "a sleep in a loop"),
    ('x="`echo $(while :; do sleep 5; done)`"', "a sleep in a loop"),
    ('x="$(case a in a) echo;; esac; while :; do sleep 5; done)"', "a sleep in a loop"),
    # sw5 review 2 F1: the case in a nested `$(`, the loop or sleep in the enclosing frame
    ('x="$(echo $( (case a in a) echo;; esac)); while :; do sleep 5; done)"',
     "a sleep in a loop"),
    ('x="$(y=$( (case a in a) echo;; esac)); while :; do sleep 5; done)"',
     "a sleep in a loop"),
    ('x="$(echo $( (case a in a) echo;; esac)); sleep 90)"', "a sleep of 90 s"),
    # sw5 review 2 F2: the cased group inside an `eval`'s or a shell's script
    ('eval \'x="$( (case a in a) echo;; esac); while :; do sleep 5; done)"\'',
     "a sleep in a loop"),
    ('bash -c \'x="$( (case a in a) echo;; esac); while :; do sleep 5; done)"\'',
     "a sleep in a loop"),
    ('bash -c \'x="$( (case a in a) echo;; esac); sleep 90)"\'', "a sleep of 90 s"),
    # sw5 review 2 F3: a reread frame's sleeps reach the sum once
    ('x="$( (case a in a) echo;; esac); sleep 30; sleep 40)"', "sleeps of 70 s"),
    ('x="$( (case a in a) echo;; esac); sleep 35)"; sleep 30', "sleeps of 65 s"),
    # the plain form is counted once, not twice
    ('x="$(case a in a) echo;; esac; sleep 30; sleep 40)"', "sleeps of 70 s"),
]


@pytest.mark.parametrize("command,said", N428)
def test_n428_refused(command, said):
    _session()
    assert clause(call(command)) == said


N428_PASSED = [
    'x="$(case a in a) sleep 35;; esac)"; sleep 20',
    'x="$(case a in a) echo;; esac; sleep 20; sleep 20)"',
    'x="$( (case a in a) echo;; esac); sleep 25)"; sleep 25',
    'x="$(echo $( (case a in a) sleep 20;; esac)); sleep 20)"',
    'x="$(sleep 1)"',
    'echo "$(sleep 1)"',
    'x="$(case $1 in a) sleep 1;; esac)"',
    'x="$( (case a in a) sleep 1;; esac); echo ok)"',
    'eval "$(ssh-agent -s)"; sleep 1',
    'make test ARGS="$(case $OS in Darwin) echo -x;; esac)"; sleep 1',
    'bash -c \'x="$( (case a in a) echo;; esac); echo ok)"\'; sleep 1',
]


@pytest.mark.parametrize("command", N428_PASSED)
def test_n428_passes(command):
    _session()
    assert reason(call(command)) is None


def test_n428_frames_outermost():
    """A `case` marks each open frame; the nested one is not the outermost."""
    frames = []
    hooks._unquoted('x="$(echo $( (case a in a) echo;; esac)); sleep 5)"', frames)
    assert len(frames) == 2
    again, outer = hooks._frames_again(
        ['x="$(echo $( (case a in a) echo;; esac)); sleep 5)"'], None, _env())
    assert [c.name for c, o in zip(again, outer) if o].count("sleep") == 1
