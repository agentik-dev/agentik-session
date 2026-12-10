"""Row sw2b-shellreader: wish-list rows n185, n186, n187, n188, n424 and n556 of the shell reader.

n185: one line's deep folders cost the guard one look each: `_top` and the real path are kept
in the call's cache (`instructionguard`, since the reader itself reads the 100 KB line in a
tenth of a second).
n186: the loose reading splits at a separator after an even run of backslashes, and at the
`&` of `\\>&` only after an odd one.
n187: `ln` is read as a writer, as `cp` is.
"""
import os

import pytest

from claude_session import instructionguard, shellreader

E = {"HOME": "/sw2b/home"}


def _strict(line, cwd="/sw2b/r"):
    return sorted({p for _, p in shellreader.bash_targets(line, cwd, E) if p})


def _loose(line):
    return {w for _, w in shellreader.loose_targets(line)}


@pytest.fixture
def gate(monkeypatch):
    held: set = set()
    monkeypatch.setattr(instructionguard, "gated", lambda p, env, cache=None: p in held)
    monkeypatch.setattr(instructionguard, "_removes_list", lambda p, env, cache: None)
    monkeypatch.setattr(instructionguard, "before", lambda *a, **k: None)

    def run(line, cwd, gated):
        held.clear()
        held.update(gated)
        return instructionguard._bash_gated({"tool_input": {"command": line}, "cwd": cwd}, E)
    return run


# ---- n185: a line's deep folders, one look each ------------------------------------------

def _deep(n):
    return "".join("cd d%d; echo x > f%d; " % (i, i) for i in range(n))


def test_n185_deep_folders_cost_one_look_each(tmp_path, monkeypatch):
    home, box = tmp_path / "home", tmp_path / "home" / "box"
    (box / ".git").mkdir(parents=True)
    env = {"HOME": str(home)}
    calls = [0]
    real_lstat = os.lstat

    def lstat(p, *a, **k):
        calls[0] += 1
        return real_lstat(p, *a, **k)
    monkeypatch.setattr(os, "lstat", lstat)
    n = 300
    got = instructionguard._bash_gated({"tool_input": {"command": _deep(n)},
                                        "cwd": str(box)}, env)
    assert got is None
    assert calls[0] < 60 * n           # 12,312 now (linear); 241,650 at the pin (by level)


def _tree(tmp_path):
    (tmp_path / "a" / "b").mkdir(parents=True)
    (tmp_path / "a" / "f").write_text("x")
    os.symlink(str(tmp_path / "a"), str(tmp_path / "ln"))
    os.symlink(str(tmp_path / "nowhere"), str(tmp_path / "dangle"))
    os.symlink("b", str(tmp_path / "a" / "rel"))
    return [str(tmp_path / x) for x in (
        "a", "a/b", "a/f", "a/f/g", "ln", "ln/b", "ln/b/c/d/e", "ln/rel/x/y", "dangle",
        "dangle/x/y", "missing", "missing/x/y/z", "a/b/missing/q")] + [
        "rel/x", str(tmp_path / "a/../ln/b"), str(tmp_path / "a/b/")]


def test_n185_the_kept_real_path_is_realpath(tmp_path):
    cache: dict = {}
    for p in _tree(tmp_path) * 2:
        assert instructionguard._real(p, cache) == os.path.realpath(p), p


def test_n185_the_kept_top_is_the_nearest_checkout(tmp_path):
    (tmp_path / "o" / ".git").mkdir(parents=True)
    (tmp_path / "o" / "s" / ".git").mkdir(parents=True)
    cache: dict = {}
    for p, top in (("o/s/x/y/f", "o/s"), ("o/x/y/f", "o"), ("o/s/f", "o/s"), ("o/f", "o"),
                   ("q/f", None)):
        for c in (cache, None):
            got = instructionguard._top(str(tmp_path / p), cache=c)
            assert got == (str(tmp_path / top) if top else instructionguard._top(
                str(tmp_path / p))), p
    assert instructionguard._top(str(tmp_path / "o" / "s"), True, cache) == str(tmp_path / "o/s")


# ---- n186: the loose reading counts the backslashes before a separator --------------------

C = "/sw2b/r/CLAUDE.md"
N186 = [r"eval 'echo x \\>& CLAUDE.md'",          # review 3 F1: `\\>&` is a redirect
        r"eval 'echo \\>&CLAUDE.md'",
        r"eval 'echo a\\>&./CLAUDE.md'",
        r"eval 'echo \\& cp a CLAUDE.md'",         # lead 3: `\\&`, `\\;`, `>\\&` split
        r"eval 'echo \\; cp a CLAUDE.md'",
        r"eval 'echo x >\\& cp a CLAUDE.md'",
        r"eval 'echo \\\\\\\\; cp a CLAUDE.md'"]


@pytest.mark.parametrize("line", N186, ids=[str(i) for i in range(len(N186))])
def test_n186_an_even_run_escapes_nothing(line, gate):
    assert shellreader.bash_targets(line, "/sw2b/r", E) == []     # `eval`: the loose alone
    assert gate(line, "/sw2b/r", {C}) == (C, instructionguard.LOOSE)


@pytest.mark.parametrize("line", [r"eval 'echo a\; cp a CLAUDE.md'",
                                  r"eval 'echo a\\\; cp a CLAUDE.md'",
                                  r"eval 'echo a\& cp a CLAUDE.md'"])
def test_n186_an_odd_run_escapes_the_separator(line, gate):
    assert "CLAUDE.md" not in _loose(line)
    assert gate(line, "/sw2b/r", {C}) is None


def test_n186_an_escaped_redirect_still_runs_the_next_command(gate):
    for line in (r"eval 'echo \\\>& cp a CLAUDE.md'", r"eval 'cp a \>& cp b CLAUDE.md'"):
        assert gate(line, "/sw2b/r", {C}) == (C, instructionguard.LOOSE)
    assert _loose("echo x >&2; echo y >& CLAUDE.md") == {"CLAUDE.md"}
    assert _loose("cat a 2>&1 | tee b") == {"b"}


# ---- n187: `ln` writes its link --------------------------------------------------------

N187 = ["ln -f a CLAUDE.md", "ln -sf /x/CLAUDE.md", "ln -s ../a CLAUDE.md",
        "ln -sfn a CLAUDE.md", "ln -t . /x/CLAUDE.md", "ln --target-directory=. /x/CLAUDE.md",
        r"cp a \>& ln -f a CLAUDE.md", r"tee \<& ln -f a CLAUDE.md",
        r"bash -lc 'cp a \>& ln -f a CLAUDE.md'", "cd /sw2b/r && ln -S .b -f a CLAUDE.md"]


@pytest.mark.parametrize("line", N187, ids=[str(i) for i in range(len(N187))])
def test_n187_ln_is_a_writer(line, gate):
    assert C in _strict(line)
    assert gate(line, "/sw2b/r", {C}) == (C, instructionguard.STRICT)


def test_n187_ln_in_a_line_no_reading_splits(gate):
    line = "eval 'ln -f a CLAUDE.md'"
    assert _loose(line) == {"CLAUDE.md"}
    assert gate(line, "/sw2b/r", {C}) == (C, instructionguard.LOOSE)


def test_n187_ln_elsewhere_passes(gate):
    for line in ("ln -s a b", "ln -sf /x/CLAUDE.md sub/", "ln a sub/CLAUDE.md"):
        assert gate(line, "/sw2b/r", {C}) is None, line
    assert _strict("ln -s a b c") == ["/sw2b/r/c"]
