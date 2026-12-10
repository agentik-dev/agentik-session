"""Wish-list row n239: `unattended.unbounded` refuses a make line held in a tool's own option
that runs its text (`agentik session commit --check "make check"`), behind a runner too; a
tool's option that holds no make, and a make word in another tool's option, keep today's result.
"""
from claude_session.unattended import unbounded

REFUSED = [
    'agentik session commit --check "make check" --message-file m.txt a.py',
    'agentik-session commit --check "make check" a.py',
    'claude-session commit --check "make check" a.py',
    'agentik-session commit --check="make check" a.py',
    '/opt/x/bin/agentik session commit --check "gmake -j2 test" a.py',
    'xargs agentik session commit --check "make check"',
    'timeout 60 agentik session commit --check "make check" a.py',
    "agentik session commit --check \"sh -c 'make lint'\" a.py",
    'cd sub && agentik session commit --message-file m --check "make check" a b',
]

PASSED = [
    'agentik session commit --check "scripts/bounded --wall 60 -- true" a.py',
    'agentik session commit --check "python3 -m pytest -q" --message-file m a.py',
    'agentik session status',
    'printf "%s" "make check"',
    'grep -n "make check" Makefile',
]


def test_option_make_refused():
    for line in REFUSED:
        why = unbounded(line)
        assert why, line
        assert "make" in why, (line, why)


def test_option_without_make_passes():
    for line in PASSED:
        assert unbounded(line) == "", line


# Fix 1 (review 1 F1): the commit verb's parser takes any unambiguous prefix of `--check`, so
# the reader takes the value the parser takes, not the literal spelling.
ABBREVIATED = [
    'agentik session commit --che "make check" --message-file m x',
    'agentik session commit --chec="make check" --message-file m x',
    'agentik-session commit --c "make check" x',
    'agentik session commit --message-file m --check "true" --ch "make check" x',
]

# Fix 1 (review 1 F2): this Mac's file system is case-insensitive, so the tool's name in
# another case runs the same launcher.
CASED = [
    'Agentik session commit --check "make check" --message-file m x',
    'AGENTIK-SESSION commit --check "make check" --message-file m x',
    'Claude-Session commit --check "make check" --message-file m x',
    '/opt/x/bin/AGENTIK session commit --chec "make check" x',
]


def test_abbreviated_check_refused():
    for line in ABBREVIATED:
        why = unbounded(line)
        assert why and "make" in why, (line, why)


def test_tool_name_case_blind():
    for line in CASED:
        why = unbounded(line)
        assert why and "make" in why, (line, why)


def test_mirror_holds_commit_parser():
    """The reader's copy of commit's options is the CLI parser's own."""
    from claude_session import cli, unattended
    act = cli.build_parser()._subparsers._group_actions[0]
    real = sorted(s for a in act.choices["commit"]._actions for s in a.option_strings
                  if s not in ("-h", "--help"))
    assert sorted(unattended._COMMIT_OPTIONS) == real


# Fix 2 (review 2 F1): a malformed `--check` the reader cannot parse reads as main read it
# (no make, ""), never an exception; on 3.9 argparse once handed `--check=--` back as a list.
MALFORMED = [
    "agentik session commit --check=-- --message-file m x",
    "agentik session commit --che=-- --message-file m x",
    "agentik session commit --check= --message-file m x",
    "agentik session commit --message-file m x --check",
    "agentik session commit --check",
    "agentik session commit --check --",
    "agentik-session commit --check=-- x",
    "agentik session commit --check -- -- x",
]


def test_malformed_check_reads_as_main():
    for line in MALFORMED:
        assert unbounded(line) == "", line


def test_malformed_check_value():
    """The reader takes a lone `--` as `--check`'s value, as the CLI's parser takes it."""
    from claude_session import unattended
    assert unattended._commit_check(["--check=--", "x"]) == "--"
    assert unattended._commit_check(["--check"]) is None
