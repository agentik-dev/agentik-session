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
