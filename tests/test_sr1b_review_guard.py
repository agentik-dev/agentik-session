"""Packet sr1b-review-guard: in a session whose profile pins its helpers, an Agent call starts
only a type on the pin, in an engine started with it, after every earlier helper ran on it
(G1 to G4); `agentik session security-review models` prints that reading (P1 to P4).

Every test runs in conftest's temp HOME and state root. The session's `resolved.json`, the
user's config folder with a made-up plugin's `installed_plugins.json`, and a transcript with
its helpers' files are written under tmp_path; no engine is started. Payloads are built as
`tests/test_wfg.py` and `tests/test_h6_every_family.py` build them.
"""
import json
import os
from types import SimpleNamespace

import pytest

from claude_session import cli, config, hooks, security

SID = "sr1b-sess-0000-1111-2222"
PIN = "claude-opus-4-8"
TYPE = "revkit:reviewer"
ENV3 = (security.MODEL_VAR, security.FORCE_VAR, security.RUN_VAR)


@pytest.fixture(autouse=True)
def world(tmp_path, monkeypatch):
    for k in ("CLAUDE_SESSION_CONFIG", "CLAUDE_SESSION_PROFILE", "CLAUDE_PROJECT_DIR", *ENV3):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SID)
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(cfg))
    config.ensure_dirs()
    tp = tmp_path / "projects" / "-made-up" / f"{SID}.jsonl"
    tp.parent.mkdir(parents=True)
    tp.write_text("")
    w = SimpleNamespace(tmp=tmp_path, cfg=cfg, tp=tp, mp=monkeypatch)
    install(w, {"reviewer": PIN, "drafter": "opus"})
    return w


def sdir():
    d = hooks._session_dir(SID, os.environ)
    d.mkdir(parents=True, exist_ok=True)
    return d


def pinned(model=PIN):
    helpers = {"wait": "say"} if model is None else {"model": model}
    (sdir() / "resolved.json").write_text(json.dumps({"session": {"helpers": helpers}}))


def install(w, types):
    root = w.tmp / "cache" / "revkit-made-up" / "0"
    for name, model in types.items():
        p = root / "agents" / f"{name}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"---\nname: {name}\ndescription: d\nmodel: {model}\n---\nbody\n")
    rec = w.cfg / "plugins" / "installed_plugins.json"
    rec.parent.mkdir(parents=True, exist_ok=True)
    rec.write_text(json.dumps({"version": 2, "plugins": {
        "revkit@made-up": [{"scope": "user", "installPath": str(root), "version": "1.0"}]}}))


def engine(w, **over):
    vals = {security.MODEL_VAR: PIN, security.FORCE_VAR: "1", security.RUN_VAR: str(w.tmp / "run")}
    vals.update(over)
    for k, v in vals.items():
        if v is None:
            w.mp.delenv(k, raising=False)
        else:
            w.mp.setenv(k, v)


def helper(w, agent, *models):
    sub = w.tp.parent / SID / "subagents"
    sub.mkdir(parents=True, exist_ok=True)
    lines = [{"type": "user", "message": {"role": "user", "content": "go"}}]
    lines += [{"type": "assistant", "message": {"model": m, "id": f"m{i}", "content": []}}
              for i, m in enumerate(models)]
    (sub / f"agent-{agent}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines))


def spawn(w, typ=TYPE, ti=None, tool="Agent"):
    t = {"prompt": "p", "description": "d", **({"subagent_type": typ} if typ else {}), **(ti or {})}
    return hooks.pre_tool_use({"tool_name": tool, "session_id": SID, "tool_input": t,
                               "transcript_path": str(w.tp)}, os.environ)


def denied(out):
    return (out.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"


def reason(out):
    hso = out["hookSpecificOutput"]
    assert hso["permissionDecision"] == "deny"
    r = hso["permissionDecisionReason"]
    assert "\n" not in r and len(r) < 900, r
    assert r.startswith("agentik-session: ")
    assert security.TASK in r and PIN in r and "agentik session security-review" in r, r
    assert "Name model" not in r and "model: '" not in r and "model argument" not in r, r
    return r


# --- line 1: the pin, and no engine variables -----------------------------------------------

def test_g1_deny_without_the_three_names(world):
    pinned()
    r = reason(spawn(world))
    assert security.MODEL_VAR in r


def test_g1_deny_a_security_run_with_no_pin_read(world):
    engine(world)
    r = spawn(world)["hookSpecificOutput"]["permissionDecisionReason"]
    assert r.startswith("agentik-session: ") and "\n" not in r, r
    assert "helpers.model" in r and security.TASK in r and "agentik session security-review" in r
    assert "Name model" not in r and "model: '" not in r, r


def test_g1_deny_a_payload_with_no_transcript(world):
    pinned()
    engine(world)
    out = hooks.pre_tool_use({"tool_name": "Agent", "session_id": SID, "tool_input": {
        "prompt": "p", "description": "d", "subagent_type": TYPE}}, os.environ)
    assert "names no transcript" in reason(out)


# --- line 2: each condition alone -----------------------------------------------------------

@pytest.mark.parametrize("case,said", [
    ("no force", security.FORCE_VAR),
    ("another model", security.MODEL_VAR),
    ("no run", security.RUN_VAR),
    ("call names opus", "the call names"),
    ("type names opus", "revkit:drafter"),
    ("Explore", "Explore"),
    ("no type", "agent type"),
])
def test_g1_each_condition_alone_denies(world, case, said):
    pinned()
    engine(world, **{"no force": {security.FORCE_VAR: None},
                     "another model": {security.MODEL_VAR: "claude-opus-5-5"},
                     "no run": {security.RUN_VAR: None}}.get(case, {}))
    typ = {"type names opus": "revkit:drafter", "Explore": "Explore", "no type": None}.get(case, TYPE)
    ti = {"model": "opus"} if case == "call names opus" else None
    r = reason(spawn(world, typ, ti))
    assert said in r, r


def test_g1_each_task_alone_denies_too(world):
    pinned()
    engine(world, **{security.FORCE_VAR: "0"})
    assert security.FORCE_VAR in reason(spawn(world, tool="Task"))


# --- line 3: all right passes ---------------------------------------------------------------

def test_g1_pass_all_right(world):
    pinned()
    engine(world)
    out = spawn(world)
    assert not denied(out)
    assert "model" not in json.dumps(out).replace(PIN, "")


def test_g1_pass_workflow_first_and_unchanged(world):
    pinned()
    out = spawn(world, tool="Workflow")
    assert out["hookSpecificOutput"]["permissionDecisionReason"] == hooks.WORKFLOW_DENY


# --- line 4: the proof in the rule ----------------------------------------------------------

def test_g2_proof_a_helper_on_another_model_denies_the_next(world):
    pinned()
    engine(world)
    helper(world, "a1b2", PIN)
    helper(world, "c3d4", "claude-opus-5-5")
    r = reason(spawn(world))
    assert "c3d4" in r and "claude-opus-5-5" in r


@pytest.mark.parametrize("ids", [(PIN,), (PIN + "-20261101", "<synthetic>", PIN), ()])
def test_g2_proof_helpers_on_the_pin_or_a_dated_pin_pass(world, ids):
    pinned()
    engine(world)
    helper(world, "a1b2", *ids)
    assert not denied(spawn(world))


def test_g2_proof_past_the_bound_denies_unread(world, monkeypatch):
    pinned()
    engine(world)
    helper(world, "a1b2", PIN)
    monkeypatch.setattr(security, "HELPER_BOUND", 16)
    assert "not read whole" in reason(spawn(world))


def test_g2_proof_a_lookalike_id_differs(world):
    pinned()
    engine(world)
    helper(world, "a1b2", PIN + "x")
    assert "a1b2" in reason(spawn(world))


# --- lines 6 and 7: the verb ----------------------------------------------------------------

def _main(*argv):
    try:
        return cli.main(list(argv))
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 1


def test_p2_read_two_on_the_pin_exit_0(world, capsys):
    pinned()
    helper(world, "a1b2", PIN, "<synthetic>")
    helper(world, "c3d4", PIN + "-20261101")
    assert _main("security-review", "models", "--transcript", str(world.tp)) == 0
    out = capsys.readouterr().out.splitlines()
    assert out == ["a1b2 claude-opus-4-8: ok", "c3d4 claude-opus-4-8-20261101: ok",
                   "pin claude-opus-4-8: 2 helpers, 0 differ"]


def test_p2_read_one_differs_exit_1_naming_it(world, capsys):
    pinned()
    helper(world, "a1b2", PIN)
    helper(world, "c3d4", PIN, "claude-opus-5-5")
    assert _main("security-review", "models", "--transcript", str(world.tp)) == 1
    out = capsys.readouterr().out.splitlines()
    assert "c3d4 claude-opus-4-8,claude-opus-5-5: differs" in out
    assert out[-1] == "pin claude-opus-4-8: 2 helpers, 1 differ"


def test_p2_read_none_found_exit_1(world, capsys):
    pinned()
    assert _main("security-review", "models", "--transcript", str(world.tp)) == 1
    assert capsys.readouterr().out.splitlines() == ["pin claude-opus-4-8: 0 helpers, 0 differ"]


def test_p2_read_the_session_s_own_transcript_from_its_meter(world, capsys):
    pinned()
    (sdir() / "meter.json").write_text(json.dumps({"transcript": {"path": str(world.tp)}}))
    helper(world, "a1b2", PIN)
    assert _main("security-review", "models") == 0
    assert capsys.readouterr().out.splitlines()[-1] == "pin claude-opus-4-8: 1 helpers, 0 differ"


def _two(rc, capsys, said):
    err = capsys.readouterr().err.strip().splitlines()
    assert rc == 2 and len(err) == 1, (rc, err)
    assert err[0].startswith("error: security-review models: ") and said in err[0], err


def test_p4_exit_no_session_id(world, capsys, monkeypatch):
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID")
    _two(_main("security-review", "models"), capsys, "no session")


def test_p4_exit_no_transcript(world, capsys):
    pinned()
    _two(_main("security-review", "models"), capsys, "no transcript")
    _two(_main("security-review", "models", "--transcript", str(world.tmp / "gone.jsonl")),
         capsys, "no transcript")


def test_p4_exit_no_pin(world, capsys):
    pinned(None)
    _two(_main("security-review", "models", "--transcript", str(world.tp)), capsys, "no pin")


def test_p4_exit_transcript_without_models(world, capsys):
    rc = _main("security-review", "--transcript", str(world.tp))
    err = capsys.readouterr().err
    assert rc == 2 and "--transcript" in err and "models" in err, err


def test_p1_models_only_as_the_first_word_after_the_verb(world, capsys, monkeypatch):
    pinned()
    monkeypatch.chdir(world.tmp)                        # no repo: the start path refuses
    rc = _main("security-review", "--", "models")
    err = capsys.readouterr().err
    assert rc == 2 and "security-review models:" not in err, err
