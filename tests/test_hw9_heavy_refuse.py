"""Packet hw9-heavy-refuse: a tree's heavy tellings are logged, and once its log is read clean
(`helpers.heavy_read` of twenty or more, every entry hit in the lines read) a helper's direct
heavy run is refused under `helpers.wait: refuse`; `agentik session heavy` reads the log.

Every state is under the per-test temp roots (conftest); no test starts a `claude` or a `make`.
The trees are made-up folders under the test's temp path.
"""
import hashlib
import io
import json
import os
import stat
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

from claude_session import cli, hooks, plug, resolver, store
from claude_session.resolver import ResolveError, resolve

SID = "hw9-session-0001"
HELPER = "agent-hw9-a"
LIST = ["make *", "go test ./..."]
RULE = ("Queue the run with agentik session gate run <dir> --label <row> -- <command> (add "
        "--within 100 to wait once), write gate | <id> running in your hand-back and end your "
        "turn; the result reaches the coordinator.")
HEAVY = ("agentik-session: this run is listed as heavy for this repo: queue it with agentik "
         "session gate run")
TOLD = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": HEAVY}}
KEYS = {"at", "tree", "session", "agent", "entries", "line", "cwd", "act"}


def refused(entry):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason":
                                   f"agentik-session: a helper's heavy run is refused ({entry}). "
                                   + RULE},
            "systemMessage": "agentik-session: denied a helper's heavy run."}


def _env():
    return {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}


def _sdir(sid=SID):
    return resolver.session_dir(resolver.state_dir(os.environ), sid)


def _log(tree):
    real = os.path.realpath(str(tree))
    key = hashlib.sha256(real.encode()).hexdigest()[:16]
    return resolver.state_dir(os.environ) / "heavy" / f"{key}.jsonl"


def _session(value, tree, heavy=LIST, read=None, sid=SID, request=True):
    s = {"profile": "frontier", "posture": "signal", "helpers": {"wait": value}}
    if heavy is not None:
        s["helpers"]["heavy"] = heavy
    if read is not None:
        s["helpers"]["heavy_read"] = read
    store._write_private(_sdir(sid) / "resolved.json", json.dumps({"session": s}))
    if request:
        resolver.save_request(_sdir(sid), tree, "frontier", None)


_N = [0]


def call(command, agent=HELPER, background=None, sid=SID, cwd="/tmp"):
    _N[0] += 1
    ti = {"command": command}
    if background is not None:
        ti["run_in_background"] = background
    p = {"session_id": sid, "tool_name": "Bash", "tool_use_id": f"toolu_hw9_{_N[0]:04d}",
         "tool_input": ti, "cwd": cwd}
    if agent:
        p["agent_id"] = agent
    return hooks.pre_tool_use(p, _env())


def _line(entries, act="told"):
    return json.dumps({"at": 1.0, "tree": "/t", "session": SID, "agent": HELPER,
                       "entries": entries, "line": "make check", "cwd": "/t", "act": act})


def _fill(tree, rows):
    """The tree's log holding `rows`, each a list of entries or a raw text."""
    p = _log(tree)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join((r if isinstance(r, str) else _line(r)) + "\n" for r in rows))
    return p


def _judged(tree):
    """Twenty lines that hit each entry of LIST."""
    return _fill(tree, [["make *"]] * 19 + [["go test ./..."]])


def _lines(p):
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


@pytest.fixture
def tree(tmp_path):
    t = tmp_path / "trees" / "alpha"
    t.mkdir(parents=True)
    return t


# ---- line 1, H2: a telling is logged ---------------------------------------------------------

def test_h2_log_a_telling_is_logged(tree):
    _session("refuse", tree, read=0)
    cmd = "make check && go test ./... && make lint ARG=" + "y" * 400
    assert call(cmd, cwd=str(tree)) == TOLD
    p = _log(tree)
    (d,) = _lines(p)
    assert set(d) == KEYS and d["act"] == "told" and d["entries"] == LIST
    assert d["line"] == cmd[:300] and d["tree"] == os.path.realpath(tree)
    assert d["session"] == SID and d["agent"] == HELPER and d["cwd"] == str(tree)
    assert stat.S_IMODE(p.parent.stat().st_mode) == 0o700
    assert stat.S_IMODE(p.stat().st_mode) == 0o600


# ---- line 2, H1: one tree, one log -----------------------------------------------------------

def test_h1_tree_one_log_for_one_tree(tree, tmp_path):
    link = tmp_path / "link-alpha"
    link.symlink_to(tree)
    other = tmp_path / "trees" / "beta"
    other.mkdir()
    _session("refuse", tree, sid="hw9-session-000a")
    _session("refuse", link, sid="hw9-session-000b")
    _session("refuse", other, sid="hw9-session-000c")
    for sid in ("hw9-session-000a", "hw9-session-000b", "hw9-session-000c"):
        assert call("make check", sid=sid) == TOLD
    assert [d["session"] for d in _lines(_log(tree))] == ["hw9-session-000a", "hw9-session-000b"]
    assert [d["session"] for d in _lines(_log(other))] == ["hw9-session-000c"]
    assert len(list(_log(tree).parent.iterdir())) == 2


# ---- line 3, H1: no tree, no hit, the main thread, allow -------------------------------------

def test_h1_none_logs_nothing(tree):
    _session("refuse", tree, request=False)
    assert call("make check") == TOLD
    _session("refuse", tree)
    assert call("echo make check") == {}
    assert call("make check", agent=None) == {}
    _session("allow", tree)
    assert call("make check") == {}
    assert not (resolver.state_dir(os.environ) / "heavy").exists()


# ---- line 4, H4: the key ---------------------------------------------------------------------

@pytest.fixture
def world(tmp_path):
    home, repo, state = tmp_path / "home", tmp_path / "repo", tmp_path / "state"
    for d in (home, repo, state):
        d.mkdir()
    env = {"HOME": str(home), "XDG_STATE_HOME": str(state)}

    def put(body):
        p = repo / ".claude/agentik/config.yaml"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
    return env, repo, put


def test_h4_key_resolves_from_a_layer(world):
    env, repo, put = world
    put("session:\n  helpers:\n    wait: refuse\n    heavy: [make *]\n    heavy_read: 20\n")
    assert resolve(repo, "hw9", env).sections["session"]["helpers"] == {
        "wait": "refuse", "heavy": ["make *"], "heavy_read": 20}


@pytest.mark.parametrize("value", ["true", "1.5", "'20'", "-1"])
def test_h4_key_a_bad_value_is_refused(world, value):
    env, repo, put = world
    put(f"session:\n  helpers:\n    wait: refuse\n    heavy_read: {value}\n")
    with pytest.raises(ResolveError,
                       match=r"helpers\.heavy_read must be a whole number of 0 or more"):
        resolve(repo, "hw9", env)


def test_h4_key_has_its_type_and_summary():
    assert "heavy_read" in resolver.HELPERS_KEYS
    assert plug.TYPES["helpers.heavy_read"] == "integer"
    assert len(plug.SUMMARIES["helpers.heavy_read"]) < 100


# ---- line 5, H5: a judged tree refuses -------------------------------------------------------

def test_h5_refused_over_a_judged_log(tree):
    _session("refuse", tree, read=20)
    p = _judged(tree)
    assert call("go test ./... && make check") == refused("make *")
    d = _lines(p)
    assert len(d) == 21 and d[-1]["act"] == "refused" and d[-1]["entries"] == LIST


# ---- line 6, H3: near a judgment, told -------------------------------------------------------

NEAR = {
    "19 of 19": (19, [["make *"]] * 18 + [["go test ./..."]], LIST),
    "20 over 19": (20, [["make *"]] * 18 + [["go test ./..."]], LIST),
    "hit at 21": (20, [["make *"]] * 20 + [["go test ./..."]], LIST),
    "added after": (20, [["make *"]] * 19 + [["go test ./..."]], LIST + ["cargo test*"]),
    "line 7 spoilt": (20, [["make *"]] * 6 + ["{not json"] + [["make *"]] * 12
                      + [["go test ./..."]], LIST),
}


@pytest.mark.parametrize("case", sorted(NEAR))
def test_h3_near_is_told_and_logged(tree, case):
    n, rows, heavy = NEAR[case]
    _session("refuse", tree, heavy=heavy, read=n)
    p = _fill(tree, rows)
    assert call("make check") == TOLD
    lines = p.read_text().splitlines()
    assert len(lines) == len(rows) + 1 and json.loads(lines[-1])["act"] == "told"


def test_h3_near_the_judgment_is_pure():
    good = [_line(["make *"])] * 19 + [_line(["go test ./..."])]
    assert hooks.heavy_judged(good, 20, LIST) is None
    assert hooks.heavy_judged(good, 25, LIST) == "the log holds 20 lines, under 25"
    assert hooks.heavy_judged(good, 19, LIST) == "helpers.heavy_read is 19, under 20"
    assert hooks.heavy_judged(good[:6] + ["x"] + good[7:], 20, LIST) == "line 7 does not parse"
    assert hooks.heavy_judged(good, 20, LIST + ["b*"]) == "b* is hit in none of the first 20 lines"
    assert hooks.heavy_judged(None, 20, LIST) == "the log is unreadable"


# ---- lines 7 and 8: `say`, and a wait clause first -------------------------------------------

def test_h5_say_tells_over_a_judged_log(tree):
    _session("say", tree, read=20)
    p = _judged(tree)
    assert call("make check") == TOLD and _lines(p)[-1]["act"] == "told"


def test_h5_wait_first_denies_as_at_the_pin(tree):
    _session("refuse", tree, read=20)
    p = _judged(tree)
    before = p.read_text()
    out = call("make check", background=True)
    assert out["hookSpecificOutput"]["permissionDecisionReason"] == (
        f"agentik-session: an agent is never the wait (a background shell). {RULE}")
    assert out["systemMessage"] == "agentik-session: denied a helper's wait."
    assert p.read_text() == before


# ---- line 9: a gate line is no heavy run -----------------------------------------------------

@pytest.mark.parametrize("cmd", [
    "agentik session gate run /tmp/wt-alpha --label r -- make check",
    "agentik session gate run /tmp/wt-alpha --label r --within 100 -- /bin/sh -c "
    "'make stamp > /tmp/r-stamp-1.log 2>&1'"])
def test_h5_gate_line_passes_untold(tree, cmd):
    _session("refuse", tree, heavy=["make *"], read=20)
    p = _fill(tree, [["make *"]] * 20)
    before = p.read_text()
    assert call(cmd) == {} and p.read_text() == before


# ---- line 10: a fault passes -----------------------------------------------------------------

@pytest.mark.parametrize("kind", ["folder", "fifo", "unreadable"])
def test_h5_fault_passes(tree, kind):
    _session("refuse", tree, read=20)
    p = _log(tree)
    p.parent.mkdir(parents=True, exist_ok=True)
    if kind == "folder":
        p.mkdir()
    elif kind == "fifo":
        os.mkfifo(p)
    else:
        _judged(tree)
        p.chmod(0)
    try:
        assert call("make check") == TOLD
    finally:
        if kind == "unreadable":
            p.chmod(0o600)


# ---- line 11, H2: the cap --------------------------------------------------------------------

def test_h2_cap_appends_nothing(tree):
    _session("refuse", tree)
    p = _log(tree)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"x" * (2 * 1024 * 1024 - 1))
    assert call("make check") == TOLD and p.stat().st_size > 2 * 1024 * 1024
    size = p.stat().st_size
    assert call("make check") == TOLD and p.stat().st_size == size


# ---- line 12, H6: the read -------------------------------------------------------------------

def _cli(argv, env_sid=None, monkeypatch=None):
    if env_sid:
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", env_sid)
    else:
        monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = cli.main(argv)
    return rc, out.getvalue(), err.getvalue()


def test_h6_read_prints_the_log(tree, monkeypatch):
    _session("refuse", tree, read=20)
    p = _fill(tree, [["make *"]] * 19 + [["go test ./..."]] + [["make *"]] * 3)
    rc, out, _ = _cli(["heavy"], SID, monkeypatch)
    assert rc == 0
    lines = out.splitlines()
    assert lines[0] == f"tree: {os.path.realpath(tree)}"
    assert lines[1] == f"log: {p}, 23 lines"
    assert lines[2] == "read: 20, judged"
    assert "make *: 19 in the first 20, 22 in all" in lines
    assert "go test ./...: 1 in the first 20, 1 in all" in lines
    assert lines[-3:] == [f"  {k} told make *: make check" for k in (21, 22, 23)]
    rc, out, _ = _cli(["heavy", "--json"], SID, monkeypatch)
    d = json.loads(out)
    assert rc == 0 and d["schema"] == "agentik.session.heavy/1" and d["judged"] is True
    assert d["lines"] == 23 and d["read"] == 20 and len(d["after"]) == 3
    assert d["entries"] == [{"pattern": "make *", "read": 19, "all": 22},
                            {"pattern": "go test ./...", "read": 1, "all": 1}]


def test_h6_read_not_judged_says_why(tree, monkeypatch):
    _session("refuse", tree)
    _fill(tree, [["make *"]] * 50)
    rc, out, _ = _cli(["heavy"], SID, monkeypatch)
    assert rc == 0
    assert "read: 0, not judged: helpers.heavy_read is 0, under 20" in out.splitlines()
    assert len([x for x in out.splitlines() if x.startswith("  ")]) == 40


def test_h6_read_no_session_exits_1(tree, monkeypatch):
    rc, out, err = _cli(["heavy"], None, monkeypatch)
    assert rc == 1 and out == "" and len(err.strip().splitlines()) == 1
    _session("refuse", tree, request=False)
    rc, out, err = _cli(["heavy"], SID, monkeypatch)
    assert rc == 1 and out == "" and len(err.strip().splitlines()) == 1
