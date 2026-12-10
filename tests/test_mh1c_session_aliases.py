"""Row mh1c-session-aliases (design/48 section 1.1): the standard term beside the old spelling.
`gate batch-merge` is `gate train` (R1), `--timeout` is `--wall` on gate run, land and train
(R2), `--handoff` is `--charter` on checkpoint (R3). The old spelling parses as before; giving
both spellings of one option exits 2. Parsing only: no command runs, nothing is read under HOME.
"""
import pytest

from claude_session import cli, lineguard

CARS = ["crate", "b1", "s1", "m1", "b2", "s2", "m2"]


def _parse(*argv):
    return vars(cli.build_parser().parse_args(list(argv)))


def _refused(capsys, *argv):
    with pytest.raises(SystemExit) as e:
        cli.build_parser().parse_args(list(argv))
    return e.value.code, capsys.readouterr().err


# ---- R1: gate batch-merge is gate train ---------------------------------------------------

def test_r1_batch_merge_parses_as_train():
    for extra in ([], ["--push"], ["--wall", "60", "--install"], ["--session", "sid"]):
        old = _parse("gate", "train", *CARS, *extra)
        new = _parse("gate", "batch-merge", *CARS, *extra)
        assert new == old
        assert new["gate_verb"] == "train"


def test_r1_help_names_both(capsys, monkeypatch):
    monkeypatch.setenv("COLUMNS", "200")
    with pytest.raises(SystemExit):
        cli.build_parser().parse_args(["gate", "--help"])
    out = capsys.readouterr().out
    assert "batch-merge" in out and "train" in out
    line = next(ln for ln in out.splitlines() if "batch-merge" in ln and "land two" in ln)
    assert "train" in line


def test_r1_guard_reads_batch_merge_as_train():
    for tail in (["--push"], ["--pu"], ["--wall", "9", "--push"]):
        old = lineguard._pushing_verb(["gate", "train", *CARS, *tail])
        new = lineguard._pushing_verb(["gate", "batch-merge", *CARS, *tail])
        assert new == old == ["crate"]
    assert lineguard._pushing_verb(["gate", "batch-merge", *CARS]) is None
    assert lineguard._loose_push("agentik session gate batch-merge %s --push" % " ".join(CARS))
    assert not lineguard._loose_push("agentik session gate batch-merge %s" % " ".join(CARS))
