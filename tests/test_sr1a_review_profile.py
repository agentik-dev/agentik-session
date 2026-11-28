"""Packet sr1a-review-profile: the `security-review` profile (A1), the key `helpers.model`
(A2), `describe config` (A2), and the verb `security-review` (A3 to A7): its dry line, its
refusals, the run's folder, and the names every start of its chain carries. No test starts
the engine: `-n` and a stub `claude` on a temp PATH, or `chain.Chain` replaced by a recorder,
or a Chain on `tests/test_chain.py`'s fake effects. Every test runs under its own temp home
and state root, in the made-up repo `crate`.
"""
import json
import os
import re
import shlex
import stat
import subprocess
import time
from pathlib import Path

import pytest

from claude_session import chain, cli, config, resolver
from claude_session.resolver import ResolveError, resolve
from test_akt_run import MODEL, PROMPT, _argv, _git_init, _run, box  # noqa: F401
from test_chain import G, _frun, _fx, end, fake, respawn_seq  # noqa: F401

SID = "sr1a-sess-0000-1111"
PIN = "claude-opus-4-8"
LEAD = "claude-opus-5-5"
# A5's opening words, as `security.TASK` holds them (written out: the module is new).
TASK = ("This is a defensive security review of the owner's own repository, "
        "at the owner's request.")
SKILL = "session:security-review"
NAMES = ("CLAUDE_SESSION_PROFILE", "CLAUDE_CODE_SUBAGENT_MODEL",
         "CLAUDE_CODE_SUBAGENT_MODEL_FORCE", "AGENTIK_SECURITY_RUN")
A2_WORDS = "helpers.model must be a full model id, such as claude-opus-4-8"
REAL_CHAIN = chain.Chain
UUID = re.compile(r"--session-id [0-9a-f-]{36} ")


def _repo(tmp_path, name="crate"):
    repo = tmp_path / name
    repo.mkdir()
    _git_init(repo)
    return repo


def _layer(repo, text):
    p = repo / ".claude" / "agentik" / "config.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def _env(tmp_path):
    return {"HOME": str(tmp_path / "home"), "XDG_STATE_HOME": str(tmp_path / "state")}


def _today():
    return time.strftime("%Y-%m-%d")


# ---- line 1: the profile (A1) --------------------------------------------------------------

def test_a1_profile_resolves(tmp_path):
    repo, env = _repo(tmp_path), _env(tmp_path)
    s = resolve(repo, SID, env, profile="security-review").sections["session"]
    d = resolve(repo, SID, env).sections["session"]
    assert s["profile"] == "security-review"
    assert s["model"] == LEAD and s["run"]["model"] == LEAD and s["effort"] == "high"
    assert s["run"]["prompt"] == d["run"]["prompt"] == PROMPT
    assert s["tiers"]["build"]["model"] == PIN
    assert s["tiers"]["design"] == d["tiers"]["design"]          # ruling 3: build alone
    assert s["posture"] == "signal" and s["charter"]["required"] is False
    assert s["helpers"]["wait"] == "refuse" and s["helpers"]["model"] == PIN
    known = resolver.load_profiles(env)[1]                     # as stated, not per window
    sr, oo = known["security-review"], known["orchestrator-opus"]
    assert sr["ceilings"] == oo["ceilings"] and sr["ceilings_1m"] == oo["ceilings_1m"]


# ---- line 2: the key (A2) ------------------------------------------------------------------

@pytest.mark.parametrize("value", ["opus", '""', "5", '"claude-opus-4-8[1m]"'])
def test_a2_key_refuses_what_is_not_a_full_id(tmp_path, value):
    repo, env = _repo(tmp_path), _env(tmp_path)
    _layer(repo, f"session:\n  helpers:\n    model: {value}\n")
    with pytest.raises(ResolveError, match=re.escape(A2_WORDS)):
        resolve(repo, SID, env)


def test_a2_key_from_a_layer_and_unset_elsewhere(tmp_path):
    repo, env = _repo(tmp_path), _env(tmp_path)
    for name in resolver.load_profiles(env)[1]:
        if name == "security-review":
            continue
        s = resolve(repo, SID, env, profile=name).sections["session"]
        assert "model" not in s["helpers"], name
    _layer(repo, f"session:\n  helpers:\n    model: {PIN}\n")
    assert resolve(repo, SID, env).sections["session"]["helpers"]["model"] == PIN


# ---- line 3: describe config (A2) ----------------------------------------------------------

def test_a3_plug_lists_the_key(box):
    env = {**box["env"], "CLAUDE_SESSION_PROFILE": "security-review"}
    p = subprocess.run([*_py(), "describe", "config", "--json", "helpers.model"],
                       cwd=box["crate"], env=env, capture_output=True, text=True, timeout=60,
                       stdin=subprocess.DEVNULL)
    d = json.loads(p.stdout)
    (row,) = [s for s in d["settings"] if s["key"] == "helpers.model"]
    assert row["type"] == "string" and row["value"] == PIN
    assert 0 < len(row["summary"]) < 100 and "model" in row["summary"]


def _py():
    import sys
    return [sys.executable, "-m", "claude_session"]


# ---- line 4: the dry line (A3 to A5) -------------------------------------------------------

def test_a4_dry_line(box):
    rc, out, err = _run(box, box["crate"], "security-review", "-n")
    assert rc == 0, err
    assert len(out.strip().splitlines()) == 1, out
    words = shlex.split(out.strip())
    assert [w.split("=", 1)[0] for w in words[:5]] == [*NAMES, "CLAUDE_SESSION_CHAIN"]
    assert words[:3] == ["CLAUDE_SESSION_PROFILE=security-review",
                         f"CLAUDE_CODE_SUBAGENT_MODEL={PIN}",
                         "CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1"]
    assert words[4] == "CLAUDE_SESSION_CHAIN=crate-security-review"
    folder = Path(words[3].split("=", 1)[1])
    root = config.state_dir(box["env"])
    assert folder.parent.parent == root / "security" and folder.name == f"{_today()}-1"
    assert folder.parent.name.startswith("crate-")
    assert not (root / "security").exists()                     # ruling 6: nothing made
    argv = _argv(out)
    assert argv[argv.index("--model") + 1] == LEAD
    assert argv[argv.index("--effort") + 1] == "high"
    assert argv[argv.index("--add-dir") + 1] == str(folder)
    prompt = argv[-1]
    assert prompt.startswith(TASK) and "\n" not in prompt
    for part in (SKILL, str(folder), "all", "report"):
        assert part in prompt, part
    assert chain.prompt_gap(argv[3:]) is None


# ---- line 5: the refusals (A3) -------------------------------------------------------------

def _one_refusal(rc, out, err):
    assert rc == 2 and out == "", (rc, out, err)
    lines = err.strip().splitlines()
    assert len(lines) == 1 and "security-review" in lines[0], err
    return lines[0]


def test_a4_refuse_outside_a_repo(box):
    assert "git" in _one_refusal(*_run(box, box["loose"], "security-review", "-n"))


def test_a4_refuse_a_first_prompt(box):
    _one_refusal(*_run(box, box["crate"], "security-review", "-n", "--", "look around"))


def test_a4_refuse_bad_areas(box):
    _one_refusal(*_run(box, box["crate"], "security-review", "-n", "--areas", "a,,b"))


def test_a4_refuse_no_helpers_model(box):
    # the user's layer of the profile: a launch profile sits above the repo's files
    user = box["home"] / ".claude" / "agentik" / "profiles.yaml"
    user.parent.mkdir(parents=True)
    user.write_text("profiles:\n  security-review:\n    helpers:\n      model: null\n")
    line = _one_refusal(*_run(box, box["crate"], "security-review", "-n"))
    assert "helpers.model" in line


# ---- line 6: the run's folder (A6, A7) -----------------------------------------------------

class _Rec:
    """`chain.Chain`'s stand-in: it records its arguments and the environment at `run()`."""
    seen = []

    def __init__(self, name, args, state, fx, guards, **kw):
        self.name, self.args = name, list(args)

    def run(self):
        _Rec.seen.append({"name": self.name, "args": self.args, "env": dict(os.environ),
                          "cwd": os.getcwd()})
        return 0


@pytest.fixture
def live(tmp_path, monkeypatch):
    """In-process: a git repo as the cwd, a stub `claude` on PATH, a terminal, the recorder,
    and the four names restored after the test."""
    repo = _repo(tmp_path)
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    (stubs / "claude").write_text("#!/bin/sh\nexit 0\n")
    (stubs / "claude").chmod(0o755)
    monkeypatch.setenv("PATH", f"{stubs}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    for k in NAMES:
        monkeypatch.setenv(k, "x")
        monkeypatch.delenv(k)
    monkeypatch.chdir(repo)
    monkeypatch.setattr(chain, "on_tty", lambda: True)
    monkeypatch.setattr(chain, "Chain", _Rec)
    _Rec.seen = []
    return repo


def _main(*argv):
    try:
        return cli.main(list(argv))
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 1


def test_a6_folder_twice_in_a_day(live, capsys):
    assert _main("security-review") == 0
    assert _main("security-review", "--harden", "--areas", "trust,secrets") == 0
    one, two = (Path(r["env"]["AGENTIK_SECURITY_RUN"]) for r in _Rec.seen)
    assert one.name == f"{_today()}-1" and two.name == f"{_today()}-2"
    root = config.state_dir(dict(os.environ))
    for d in (root / "security", one.parent, one, two):
        assert stat.S_IMODE(d.stat().st_mode) == 0o700, d
    for d, harden, areas in ((one, False, []), (two, True, ["trust", "secrets"])):
        f = d / "run.json"
        assert stat.S_IMODE(f.stat().st_mode) == 0o600
        doc = json.loads(f.read_text())
        assert doc["harden"] is harden and doc["areas"] == areas
        assert doc["helpers_model"] == PIN and doc["repo"] == str(live.resolve())
        assert {"key", "started"} <= set(doc)
    assert "harden" in _Rec.seen[1]["args"][-1] and "trust,secrets" in _Rec.seen[1]["args"][-1]
    assert "--harden" in capsys.readouterr().err


# ---- line 7: the names reach every start (A4) ----------------------------------------------

def test_a4_env_reaches_every_start(live, fake, monkeypatch):
    sub = live / "deep"
    sub.mkdir()
    monkeypatch.chdir(sub)
    assert _main("security-review") == 0
    (r,) = _Rec.seen
    assert r["cwd"] == str(live.resolve())                     # A3: from the repo's top
    assert r["env"]["CLAUDE_SESSION_PROFILE"] == "security-review"
    assert r["env"]["CLAUDE_CODE_SUBAGENT_MODEL"] == PIN
    assert r["env"]["CLAUDE_CODE_SUBAGENT_MODEL_FORCE"] == "1"
    assert r["env"]["AGENTIK_SECURITY_RUN"] == r["args"][r["args"].index("--add-dir") + 1]
    monkeypatch.setattr(chain, "Chain", REAL_CHAIN)
    monkeypatch.chdir(fake.work)
    fx = _fx(monkeypatch, [respawn_seq(fake.charter) + [end(7200)], [end(1)]])
    assert _frun(fx, G) == 0
    assert len(fx.procs) == 2
    for p in fx.procs:
        assert {k: p.env.get(k) for k in NAMES} == {k: r["env"][k] for k in NAMES}


# ---- line 8: `run` unchanged ---------------------------------------------------------------

def test_a4_run_same(box, monkeypatch, tmp_path):
    rc, out, err = _run(box, box["crate"], "run", "-n")
    assert rc == 0 and err == "", err
    program = str(box["stubs"] / "claude")
    want = (f"CLAUDE_SESSION_CHAIN=crate-none {shlex.quote(program)} --session-id U "
            + shlex.join(["--model", MODEL, PROMPT]) + "\n")
    assert UUID.sub("--session-id U ", out) == want
