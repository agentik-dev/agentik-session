"""Row bs5-burst-words: the burst's CHECKPOINT names its trigger (W1) and keeps within MAX_OUT,
else goes as before (W2). The state is bs4b's, in the test's own temp state root."""
import json
import os

import pytest

from claude_session import hooks, store
from test_b1 import transcript
from test_bs4a_burst_line import BURST, M, NOW, SID, _ctx, _prompt, _stop_p
from test_bs4b_burst_checkpoint import _state, fixed_now, launched  # noqa: F401


def _today(sdir, m):
    """The line as `_speaking` gives it, the PostToolUse's words."""
    resolved = json.loads((sdir / "resolved.json").read_text())
    return hooks._speaking({"session_id": SID}, os.environ, sdir, m, resolved, None)


@pytest.mark.parametrize("burst, pct, line", [(None, 30.0, "25"), ({"line": 0.3}, 35.0, "30")])
@pytest.mark.parametrize("turn", ["prompt", "stop"])
def test_w1_the_head_names_burst_line(burst, pct, line, turn, launched, tmp_path):
    sdir, m = _state(pct, burst=burst)
    said = _ctx(_today(sdir, m))
    assert said.startswith(f"CHECKPOINT: {pct}% context ("), said
    if turn == "stop":
        store._write_private(sdir / BURST, json.dumps({"at": (NOW - 60 * M).timestamp()}))
    ctx = _ctx(_prompt()) if turn == "prompt" else hooks.stop(_stop_p(), os.environ)["reason"]
    assert ctx.endswith(f"ALL IN: none out\n\nCHECKPOINT at a burst's end (ALL IN past burst.line "
                        f"{line}% context): " + said[len("CHECKPOINT: "):]), ctx
    p = {"session_id": SID, "tool_name": "Read",
         "transcript_path": str(transcript(tmp_path, 144000))}
    assert _ctx(hooks.post_tool_use(p, os.environ)).startswith("CHECKPOINT: 80.0% context (14")


@pytest.mark.parametrize("spare, named", [(0, True), (-1, False)])
def test_w2_past_max_out_the_line_goes_as_before(spare, named, launched, monkeypatch):
    sdir, m = _state(30.0)
    today = _today(sdir, m)
    grow = len("CHECKPOINT at a burst's end (ALL IN past burst.line 25% context): ") - 12
    monkeypatch.setattr(hooks, "MAX_OUT", len(json.dumps(today)) + grow + spare)
    assert _today(sdir, m) == today                  # the line itself, as at MAX_OUT 640
    said = _ctx(today)
    ctx = _ctx(_prompt())
    assert ctx.endswith("ALL IN: none out\n\n" + (
        "CHECKPOINT at a burst's end (ALL IN past burst.line 25% context): "
        + said[len("CHECKPOINT: "):] if named else said)), ctx
