"""Packet ux-answers-hooks: the house rules gain one off setting (R1); a brief outranks the
helper paragraph (R2).

R1: the user file's `defaults.house_rules: off` turns off the Workflow denial and the family
rule, unless the session's profile states `house_rules: keep`. R2: SubagentStart's paragraph no
longer says it overrides a brief, and a read-only helper type gets none.

Every state is under the per-test temp roots (conftest); no test starts a `claude` or a `make`.
"""
import json
import os
from pathlib import Path

import pytest

from claude_session import hooks, resolver, rules

SID = "uxah-session-0001"
WORKFLOW = {"tool_name": "Workflow", "session_id": SID, "tool_input": {"script": "x"}}


def _user_file(text):
    p = Path(os.environ["HOME"]) / ".claude" / "agentik" / "profiles.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def _resolve(tmp_path, profile, setting=None, repo=None):
    """Resolve the session under `profile`, the user file's `defaults.house_rules` set to
    `setting` (none: no user file), the repo's config.yaml to `repo`; write it as SessionStart
    does and return its `session` section."""
    if setting is not None:
        _user_file(f"defaults:\n  house_rules: {setting}\n")
    if repo is not None:
        d = tmp_path / ".claude" / "agentik"
        d.mkdir(parents=True, exist_ok=True)
        (d / "config.yaml").write_text(repo)
    r = resolver.resolve(tmp_path, SID, dict(os.environ), profile=profile)
    resolver.write(r, resolver.state_dir(os.environ))
    return r.sections["session"]


def _parent(model):
    d = hooks._session_dir(SID, os.environ)
    d.mkdir(parents=True, exist_ok=True)
    for name in ("model.json", "meter.json"):
        (d / name).write_text(json.dumps({"model": model}))


def _denied(out):
    return (out.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"


def _workflow():
    return hooks.pre_tool_use(dict(WORKFLOW))


def _opus_under_sonnet():
    _parent("claude-sonnet-5")
    return hooks.pre_tool_use({"tool_name": "Agent", "session_id": SID,
                               "tool_input": {"prompt": "p", "description": "d",
                                              "model": "opus"}})


# ---- R1: the setting, and the profiles that keep the rules ----------------------------------

def test_r1_the_rules_hold_with_no_resolved_file():
    assert _denied(_workflow())
    assert _denied(_opus_under_sonnet())


@pytest.mark.parametrize("profile", ["frontier", "starter", "orchestrator"])
def test_r1_the_rules_hold_with_no_setting(tmp_path, profile):
    s = _resolve(tmp_path, profile)
    assert s["house_rules"] == "on"
    assert _denied(_workflow())
    assert _denied(_opus_under_sonnet())


@pytest.mark.parametrize("profile", ["frontier", "starter"])
def test_r1_off_turns_both_off_under_a_profile_that_honours_it(tmp_path, profile):
    s = _resolve(tmp_path, profile, "off")
    assert s["house_rules"] == "off"
    assert not _denied(_workflow())
    assert not _denied(_opus_under_sonnet())


@pytest.mark.parametrize("profile", ["orchestrator", "orchestrator-opus", "builder", "packets",
                                     "review", "security-review"])
def test_r1_a_profile_that_keeps_them_outranks_off(tmp_path, profile):
    s = _resolve(tmp_path, profile, "off")
    assert s["house_rules"] == "on" and "keep" in s["house_rules_source"]
    assert _denied(_workflow())
    if profile != "security-review":         # its own pin rule denies any call naming a model
        assert _denied(_opus_under_sonnet())


def test_r1_the_six_profiles_state_keep_and_no_other_does():
    shipped = resolver._read_shipped([])["profiles"]
    keep = sorted(n for n, b in shipped.items() if (b or {}).get("house_rules") == "keep")
    assert keep == sorted(["orchestrator", "orchestrator-opus", "builder", "packets", "review",
                           "security-review"])


def test_r1_on_is_the_same_as_no_setting(tmp_path):
    s = _resolve(tmp_path, "frontier", "on")
    assert s["house_rules"] == "on"
    assert _denied(_workflow())


def test_r1_a_repos_file_cannot_turn_them_off(tmp_path):
    s = _resolve(tmp_path, "frontier", repo="session:\n  house_rules: off\n")
    assert s["house_rules"] == "on"
    assert _denied(_workflow())


def test_r1_a_bad_value_refuses_the_resolve(tmp_path):
    with pytest.raises(resolver.ResolveError, match="house_rules"):
        _resolve(tmp_path, "frontier", "maybe")


def test_r1_rules_says_which_is_in_force_and_why(tmp_path):
    text = rules.render(_resolve(tmp_path, "frontier", "off"))
    assert "house rules: off (the user file's defaults.house_rules: off)" in text
    text = rules.render(_resolve(tmp_path, "orchestrator", "off"))
    assert "house rules: on (profile orchestrator states house_rules: keep)" in text
    (Path(os.environ["HOME"]) / ".claude" / "agentik" / "profiles.yaml").unlink()
    text = rules.render(_resolve(tmp_path, "frontier"))
    assert "house rules: on (the default; the user file's defaults.house_rules: off turns" in text
