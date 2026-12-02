"""Packet sw1-window-at-start: a sitting is metered on its real window from its first line.

W1: a declared `opus[1m]` is taken before SessionStart's unmarked `claude-opus-5-5`; a helper
keeps its 200k rule. W2: no CHECKPOINT, the 80% one or the burst's, fires against a ceiling
resolved from a guessed window, and the meter's line says `window: guessed`. W3: the burst's
end reads the percent and the line against one ceiling. W4: the percent line names the burst
line. Every test works in its own temp state root with made-up values; no test starts a
`claude`, a `make` or a launcher."""
import json
import os

import pytest

from claude_session import hooks, meter, models
from test_bs4a_burst_line import (M, NOW, SID, _ctx, _done, _ended, _ledger, _prompt, _session, _spawn,
                                  _stop_p, fixed_now)  # noqa: F401
from test_bs4b_burst_checkpoint import _meter as _meter180
from test_models import TABLE, sitting
from test_window import repo, start  # noqa: F401
from test_window import sdir as window_sdir

OPUS = "claude-opus-5-5"
K180 = {"context": 180000, "turns": 400}
K400 = {"context": 400000, "turns": 400}
WINDOWS = {"200k": {**K180, "source": "role:frontier"}, "1m": {**K400, "source": "role:frontier"}}
CHAIN = "sw1-chain"


@pytest.fixture
def launched(monkeypatch):
    monkeypatch.setenv(hooks.CHAIN_VAR, CHAIN)


# ---- W1: the declared mark before an unmarked session model of its family ------------------

@pytest.mark.parametrize("observed", [None, OPUS])
def test_w1_pick_takes_the_marked_declared(observed):
    assert models.pick(TABLE, observed, OPUS, "opus[1m]") == (1000000, "declared:opus[1m]")


def test_w1_pick_keeps_the_session_of_another_family():
    assert models.pick(TABLE, None, "claude-sonnet-5", "opus[1m]") == \
        (200000, "session:claude-sonnet-5")


def test_w1_session_start_meters_0_of_400000_on_1m(repo):
    start(repo, model=OPUS)
    s = json.loads((window_sdir() / "resolved.json").read_text())["session"]
    assert (s["window"], s["ceilings"]["context"], s["window_source"]) == \
        (1000000, 400000, "declared:opus[1m]")
    m = meter.load(window_sdir())
    assert (m["context"], m["ceilings"]["context"], m["window"]) == (0, 400000, 1000000), m
    assert "(0/400000)" in meter.one_line(m)


def test_w1_first_meter_line_is_on_1m(tmp_path, monkeypatch):
    m = sitting(tmp_path, monkeypatch, "frontier", OPUS, OPUS, context=144000)
    assert (m["window"], m["ceilings"], m["pct_context"]) == (1000000, K400, 36.0)
    assert m["window_guessed"] is False


def test_w1_a_helper_keeps_its_200k_rule(tmp_path, monkeypatch):
    m = sitting(tmp_path, monkeypatch, "frontier", OPUS, OPUS, context=144000,
                extra={"CLAUDE_SESSION_HELPER": "1", "CLAUDE_SESSION_DEPTH": "1"})
    assert (m["ceilings"], m["pct_context"]) == (K180, 80.0)
    assert m["window_guessed"] is False


# ---- W2: a guessed window holds both checkpoints ----------------------------------------------

@pytest.mark.parametrize("source,want", [
    ("session:claude-opus-5-5", True), ("model:claude-opus-5-5", True),
    ("declared:opus", True), ("default", True),
    ("declared:opus[1m]", False), ("session:claude-opus-5-5[1m]", False),
    ("engine:1000000", False), ("engine:200000", False), ("model:claude-fable-5-1", False),
])
def test_w2_guessed(source, want):
    assert models.guessed(source, TABLE) is want


def _limits(**kw):
    return {"windows": WINDOWS, "models": TABLE, "model": "opus", "session_model": OPUS,
            "checkpoint_at": 0.8, **kw}


def _parsed(tmp_path, context, **kw):
    from test_models import transcript
    return meter.parse(transcript(tmp_path, OPUS, context), {}, _limits(**kw))


def test_w2_a_guessed_window_holds_the_80_checkpoint(tmp_path):
    m = _parsed(tmp_path, 150000)
    assert (m.window, m.ceilings, m.window_guessed) == (200000, K180, True)
    assert m.pct_context >= 80.0
    assert hooks._signal(m) is False
    assert "window: guessed" in hooks._meter_words(m.as_dict())


def test_w2_the_engine_measure_lets_it_speak(tmp_path):
    m = _parsed(tmp_path, 150000, engine_window=200000)
    assert (m.window, m.window_guessed) == (200000, False)
    assert hooks._signal(m) is True
    assert "guessed" not in hooks._meter_words(m.as_dict())


def test_w2_equal_ceilings_are_never_guessed(tmp_path):
    same = {"200k": {**K180, "source": "defaults"}, "1m": {**K180, "source": "defaults"}}
    m = meter.parse(__import__("test_models").transcript(tmp_path, OPUS, 150000), {},
                    _limits(windows=same))
    assert m.window_guessed is False and hooks._signal(m) is True


def test_w2_the_100_line_still_speaks(tmp_path):
    m = _parsed(tmp_path, 180000)
    assert m.window_guessed is True and hooks._signal(m) is True


def _burst_state(context, **session):
    """bs4b's state, resolved.json carrying both windows' ceilings; meter.json at 180000."""
    sdir = _session()
    r = json.loads((sdir / "resolved.json").read_text())
    r["session"].update({"windows": WINDOWS, "models": TABLE, "model": "opus[1m]",
                         "session_model": OPUS, "window": 1000000, "ceilings": K400,
                         "window_source": "declared:opus[1m]", **session})
    (sdir / "resolved.json").write_text(json.dumps(r))
    _ledger([_spawn(NOW - 30 * M, "agent-a", "build 1 of row-a"), _done(NOW - 2 * M, "agent-a", 28)])
    _ended("agent-a", NOW - 2 * M)
    m = _meter180(context / 1800)
    m.context = context
    (sdir / "meter.json").write_text(json.dumps(m.as_dict()))
    return sdir


def test_w2_a_guessed_window_holds_the_burst_checkpoint(launched):
    sdir = _burst_state(91800, model="opus", window=200000, ceilings=K180,
                        window_source="session:claude-opus-5-5")
    assert hooks._burst_checkpoint({"session_id": SID}, os.environ, sdir) == ""


# ---- W3: one ceiling at the burst's end -------------------------------------------------------

def test_w3_meter_180000_and_resolved_400000_give_one_answer(launched):
    sdir = _burst_state(91850)              # 51.0% of 180000, 22.96% of 400000
    assert hooks._burst_checkpoint({"session_id": SID}, os.environ, sdir) == ""
    m = meter.load(sdir)
    assert (m["ceilings"]["context"], m["window"]) == (400000, 1000000), m


def test_w3_past_the_line_on_400000_names_400000(launched):
    sdir = _burst_state(120000)             # 30% of 400000
    said = hooks._burst_checkpoint({"session_id": SID}, os.environ, sdir)
    assert "(120000/400000)" in said and "30.0% context" in said, said


def test_w3_a_transcript_is_read_again_against_the_ceiling(launched, tmp_path):
    from test_models import transcript
    sdir = _burst_state(91850)
    tp = transcript(tmp_path, OPUS, 120000)
    said = hooks._burst_checkpoint({"session_id": SID, "transcript_path": str(tp)}, os.environ,
                                   sdir)
    assert "(120000/400000)" in said, said
    m = meter.load(sdir)
    assert (m["context"], m["ceilings"]["context"]) == (120000, 400000), m


# ---- W4: the percent line names the burst line -----------------------------------------------

def test_w4_the_words():
    m = {"pct_context": 31.2, "pct_turns": 4.0, "checkpoint_at": 0.8}
    assert hooks._meter_words(m) == \
        "session meter: 31% of context, 4% of turns; the checkpoint comes at 80%"
    assert hooks._meter_words(m, burst=0.5) == (
        "session meter: 31% of context, 4% of turns; the checkpoint comes at 80%, "
        "or at a burst's end past 50%")
    assert hooks._meter_words(m, burst=0.25).endswith("or at a burst's end past 25%")


def test_w4_under_a_launcher_the_prompt_line_names_it(launched):
    sdir = _session()
    r = json.loads((sdir / "resolved.json").read_text())
    r["session"]["burst"] = {"line": 0.5}
    (sdir / "resolved.json").write_text(json.dumps(r))
    (sdir / "meter.json").write_text(json.dumps(
        {"session_id": SID, "turns": 9, "pct_context": 85.0, "pct_turns": 4.0,
         "checkpoint_at": 0.8}))
    ctx = _ctx(_prompt(prompt="go on"))
    assert "the checkpoint came at 80%, or at a burst's end past 50%" in ctx, ctx


def test_w4_off_a_launcher_the_line_is_as_it_was(monkeypatch):
    monkeypatch.delenv(hooks.CHAIN_VAR, raising=False)
    sdir = _session()
    (sdir / "meter.json").write_text(json.dumps(
        {"session_id": SID, "turns": 9, "pct_context": 85.0, "pct_turns": 4.0,
         "checkpoint_at": 0.8}))
    ctx = _ctx(_prompt(prompt="go on"))
    assert "the checkpoint came at 80%" in ctx and "burst" not in ctx, ctx

