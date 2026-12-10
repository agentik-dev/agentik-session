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


# ---- R2: --timeout is --wall on gate run, land and train ----------------------------------

WALLED = (["gate", "run", "/tmp/crate", "--label", "x"],
          ["gate", "land", "crate", "b1", "s1", "m1"],
          ["gate", "train", *CARS],
          ["gate", "batch-merge", *CARS])


@pytest.mark.parametrize("head", WALLED, ids=lambda h: h[1])
def test_r2_timeout_parses_as_wall(head):
    tail = ["--", "make", "check"] if head[1] == "run" else []
    old = _parse(*head, "--wall", "600", *tail)
    new = _parse(*head, "--timeout", "600", *tail)
    assert new == old
    assert new["wall"] == 600 and "timeout" not in new
    assert _parse(*head, *tail)["wall"] is None


@pytest.mark.parametrize("head", WALLED, ids=lambda h: h[1])
def test_r2_both_given_exit_2(capsys, head):
    code, err = _refused(capsys, *head, "--wall", "600", "--timeout", "600")
    assert code == 2 and "--timeout" in err and "--wall" in err
    code, _ = _refused(capsys, *head, "--timeout", "0")
    assert code == 2                        # the same type as --wall: a positive integer


def test_r2_guard_takes_timeouts_operand():
    """A `gate run`'s repo is the word after --timeout's value, as after --wall's."""
    for flag in ("--wall", "--timeout"):
        words = ["gate", "run", flag, "9", "/tmp/crate", "--", "git", "push"]
        assert lineguard._run_repo(words) == "/tmp/crate"


# ---- R3: --handoff is --charter on checkpoint ----------------------------------------------

@pytest.mark.parametrize("extra", [[], ["--state", "s.md"], ["-m", "act 2"]])
def test_r3_handoff_parses_as_charter(extra):
    old = _parse("checkpoint", "--respawn", "--charter", "next.md", *extra)
    new = _parse("checkpoint", "--respawn", "--handoff", "next.md", *extra)
    assert new == old
    assert new["charter"] == "next.md" and "handoff" not in new
    assert _parse("checkpoint", *extra)["charter"] is None


def test_r3_both_given_exit_2(capsys):
    code, err = _refused(capsys, "checkpoint", "--respawn", "--charter", "a.md",
                         "--handoff", "b.md")
    assert code == 2 and "--handoff" in err and "--charter" in err
