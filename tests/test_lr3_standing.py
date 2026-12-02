"""Packet lr3-standing: the sender is told how the addressee stands, and a request stays in view
(design/42 §3 B, items 6 to 9), and lr2-answers' review 2, F1 and notes 1 and 2.

Every case runs in the per-test temp HOME and state root (conftest) with temp checkouts under
`tmp_path`; no live state, box or map is read. The names are made up: `alpha` is the addressee,
`beta` a sender, `gamma` a repo alpha answers for."""

import json
import os
import shutil
import subprocess
import sys
import time

import pytest

from claude_session import answers, cli, doctor, gate, hooks, lines, resolver

from test_in3_line import (SID, call, checkout, ctx, forge, plain, results, said, send,  # noqa: F401
                           start_payload, state, two, worktree)
from test_lr2_answers import alarm, files, map_file, three, write_map  # noqa: F401

DAY = 86400
HOUR = 3600


def routed_back(gamma, beta) -> str:
    """gamma's line to beta, closed there: the close-back's id, in alpha's box, its file gamma's."""
    back, why = lines.close(state(), str(beta.resolve()), send(gamma, beta), "done")
    assert why is None
    return back


def verb(capsys, *argv):
    capsys.readouterr()
    try:
        rc = cli.main(["line", *argv])
    except SystemExit as e:
        rc = e.code
    got = capsys.readouterr()
    return rc, got.out, got.err


# Acceptance 5, A5: review 2's F1 and notes 1 and 2.

@pytest.mark.parametrize("config", [False, True])
def test_a5_a_folder_that_cannot_be_searched_is_a_fault(three, tmp_path, monkeypatch, capsys,
                                                        config):
    alpha, beta, gamma = three
    d = map_file().parent
    if config:
        d = tmp_path / "ccd" / "agentik"
        d.mkdir(parents=True)
        shutil.move(str(map_file()), str(d / "answers.yaml"))
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "ccd"))
    assert len(answers.read(os.environ)[0]) == 1
    os.chmod(d, 0)
    try:
        whom, fault = answers.read(os.environ)
        assert whom == {} and "Permission denied" in fault and str(d) in fault
        row = doctor._check_answers(os.environ)
        assert row.ok is False and "Permission denied" in row.detail
        send(beta, gamma)
        assert "Permission denied" in capsys.readouterr().err
    finally:
        os.chmod(d, 0o755)


def test_a5_a_loop_at_the_folder_is_a_fault_and_a_missing_file_is_none(three):
    d = map_file().parent
    map_file().unlink()
    assert answers.read(os.environ) == ({}, None) and doctor._check_answers(os.environ) is None
    shutil.rmtree(d)
    d.write_text("a file where the folder would be")
    assert answers.read(os.environ) == ({}, None) and doctor._check_answers(os.environ) is None
    d.unlink()
    os.symlink(d, d)
    assert "unreadable" in answers.read(os.environ)[1]
    assert doctor._check_answers(os.environ).ok is False


def _break(how):
    f = map_file()
    if how == "tab":
        f.write_text("answer:\n\tcheckout: x\n")
    elif how == "mode0":
        os.chmod(f, 0)
    elif how == "fifo":
        f.unlink()
        os.mkfifo(f)
    elif how == "folder":
        os.chmod(f.parent, 0)


@pytest.mark.parametrize("how", ["tab", "mode0", "fifo", "folder"])
def test_a5_a_fault_at_the_take_makes_a_routed_close_back_wait(three, how):
    alpha, beta, gamma = three
    back = routed_back(gamma, beta)
    text = map_file().read_text()
    _break(how)
    try:
        with alarm(10):
            for event in ("SessionStart", "UserPromptSubmit", "PostToolUse"):
                assert back not in ctx(call(event, alpha))
        assert files(alpha)[back][0] == "" and files(beta).keys() == {files(alpha)[back][1]["closes"]}
        assert [(it["id"], it["state"]) for it in lines.listing(state(), str(alpha.resolve()))["to"]] \
            == [(back, "waiting")]
    finally:
        os.chmod(map_file().parent, 0o755)
    os.chmod(map_file(), 0o600)
    map_file().unlink()
    map_file().write_text(text)
    assert back in ctx(call("UserPromptSubmit", alpha))


def test_a5_a_fault_widens_nothing(three):
    alpha, beta, gamma = three
    forge(alpha, beta, closes="aaaaaaaaaaaa", file="/nowhere/x.md",
          **{"for": str(gamma.resolve())})
    _break("tab")
    assert "0123456789ab" not in ctx(call("UserPromptSubmit", alpha))
    forge(alpha, beta, name="0123456789ac", file="/nowhere/x.md")        # no routed close-back
    call("UserPromptSubmit", alpha)
    assert files(alpha)["0123456789ac"][0] == "aside"


@pytest.mark.parametrize("how", ["tab", "folder", "dropped", "gone"])
def test_a5_a_printed_pointer_is_never_set_aside_for_the_map(three, how, capsys, monkeypatch):
    alpha, beta, gamma = three
    back = routed_back(gamma, beta)
    assert back in ctx(call("UserPromptSubmit", alpha))
    if how == "dropped":
        write_map({"answer": (alpha, [beta / "other"])})
    elif how == "gone":
        map_file().unlink()
    else:
        _break(how)
    try:
        assert files(alpha)[back][0] == "taken"
        call("SessionStart", alpha)
        assert files(alpha)[back][0] in ("taken", "again")
        assert len(files(beta)) == 1                                     # no report to the closer
        monkeypatch.chdir(alpha)
        rc, out, _ = verb(capsys, "list")
        assert rc == 0 and f"{back}  printed" in out and "set aside" not in out
        rc, out, _ = verb(capsys, "close", back, "--as", "done")
        assert rc == 0 and files(alpha)[back][0] == "closed"
        rc, out, _ = verb(capsys, "list")
        assert f"{back}  closed as done" in out
    finally:
        os.chmod(map_file().parent, 0o755)
