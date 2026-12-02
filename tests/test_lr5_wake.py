"""Packet lr5-wake: a line wakes an idle session by itself (design/42 §3 E, items 17 and 18).

Every case runs in the per-test temp HOME and state root (conftest) with temp checkouts under
`tmp_path`; no live state, box or map is read, no `claude` is started and no real interval is
slept: the waiter's clock and sleep are arguments. The names are made up: `alpha` is the checkout
the session sits in, `beta` a sender, `gamma` a repo alpha answers for."""

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from claude_session import answers, cli, doctor, gate, hooks, lines, plug, resolver, standing  # noqa: F401

from test_in3_line import SID, call, ctx, forge, send, start_payload, state, two, worktree  # noqa: F401
from test_lr2_answers import map_file, three, write_map  # noqa: F401
from test_lr3_standing import (DAY, HOUR, dead_pid, made_up, mine, one_line, plain, rec_file,  # noqa: F401
                               started, verb)

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"
HOOKS_JSON = PLUGIN / "hooks" / "hooks.json"
WAIT_CMD = "\"${CLAUDE_PLUGIN_ROOT}/hooks/run\" line-wait"


# ---- A4: the key ------------------------------------------------------------------------------

def repo_file(co, body, name="config.yaml"):
    d = co / resolver.REPO_DIR
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(body)


def user_file(body):
    f = resolver._user_file(os.environ)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(body)


def key_of(co, profile=None):
    return resolver.resolve(co, "lr5-key", dict(os.environ), profile=profile).sections["session"][
        "lines"]


ON = "session:\n  lines: {wake: on}\n"


def test_a4_shipped_off_in_every_profile_the_frontier_s_block_included(tmp_path):
    defaults, profiles = resolver.load_profiles({"HOME": "/nonexistent"})
    assert defaults["lines"] == {"wake": "off"} and profiles["frontier"]["lines"] == {"wake": "off"}
    for name in profiles:
        assert key_of(tmp_path, name) == {"wake": "off"}, name
    assert plug._choices("lines.wake", None) == ["on", "off"] and plug.SUMMARIES["lines.wake"]


def test_a4_the_repo_s_file_the_local_one_and_the_user_s_hold_it(two):
    alpha, beta = two
    user_file("defaults:\n  lines: {wake: on}\n")
    assert key_of(alpha) == {"wake": "on"}
    repo_file(alpha, "session:\n  lines: {wake: off}\n")
    assert key_of(alpha) == {"wake": "off"}
    repo_file(alpha, ON, "config.local.yaml")
    assert key_of(alpha) == {"wake": "on"}
    user_file("profiles:\n  frontier:\n    lines: {wake: on}\n")
    assert key_of(beta, "frontier") == {"wake": "on"}


def test_a4_a_named_launch_leaves_the_repo_s_word(two):
    alpha, beta = two
    repo_file(alpha, ON)
    assert key_of(alpha, "frontier") == {"wake": "on"}
    user_file("profiles:\n  frontier:\n    lines: {wake: on}\n")
    repo_file(alpha, "session:\n  lines: {wake: off}\n")
    assert key_of(alpha, "frontier") == {"wake": "off"}


def test_a4_describe_says_the_layer_that_holds(two, monkeypatch):
    alpha, beta = two
    repo_file(alpha, ON)
    monkeypatch.setenv("CLAUDE_SESSION_PROFILE", "frontier")
    d, rc = plug.config_read(str(alpha), dict(os.environ), "lines.wake")
    [row] = d["settings"]
    assert rc == 0 and row["value"] == "on" and "repo" in json.dumps(row), row


@pytest.mark.parametrize("body,words", [
    ("{wake: maybe}", "lines.wake must be one of on, off"),
    ("{wake: true}", "lines.wake must be one of on, off"),
    ("{wake: 1}", "lines.wake must be one of on, off"),
    ("{wake: null}", "lines.wake must be one of on, off"),
    ("{wakes: on}", "lines must be a mapping of wake"),
    ("on", "lines must be a mapping of wake")])
def test_a4_an_unknown_value_is_refused(two, body, words):
    repo_file(two[0], f"session:\n  lines: {body}\n")
    with pytest.raises(resolver.ResolveError) as e:
        key_of(two[0])
    assert words in str(e.value)


def test_a4_set_save_refuses_it(two):
    r = subprocess.run([str(PLUGIN / "bin/agentik-session"), "set", "lines.wake", "on", "--save"],
                       capture_output=True, text=True, cwd=str(two[0]), env=dict(os.environ))
    assert r.returncode != 0, (r.returncode, r.stdout, r.stderr)
    f = resolver._user_file(os.environ)
    assert not f.exists() or "wake" not in f.read_text()
