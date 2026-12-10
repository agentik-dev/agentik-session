"""Wish-list row n512, the plain forms (sw10a): `guard`, `gates` and `charter show` print a path
that stdout cannot hold under `LC_ALL=en_US.ISO8859-1` (a folder named U+65E5) without a
traceback, that character escaped and every other one kept; under UTF-8 the text is as it was.
A temp HOME under the folder, no session id, nothing of the live state read.
"""
import io
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = str(ROOT / "plugin" / "bin" / "agentik-session")
sys.path.insert(0, str(ROOT / "plugin" / "lib"))

from claude_session import plug  # noqa: E402

LATIN = "en_US.ISO8859-1"
UTF8 = "en_US.UTF-8"


def _tree(tmp_path):
    """`日` is no git repo (so `charter show` names the cwd as the OS gives it); `日/repo` is a
    checkout whose CLAUDE.md arms the push rule, so `guard` names that file's path."""
    top = tmp_path / "日"
    repo = top / "repo"
    (top / "home").mkdir(parents=True, exist_ok=True)
    repo.mkdir(exist_ok=True)
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    (repo / "CLAUDE.md").write_text(
        "# demo\n\n5. **Pushes.** A helper never pushes; the session that started it does. "
        "(2026-01-01)\n", encoding="utf-8")
    return top, repo


def _run(tmp_path, cwd, locale, *words):
    home = tmp_path / "日" / "home"
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("CLAUDE", "AGENTIK", "RELAY", "XDG_", "LC_", "PYTHON", "GIT_"))
           and k not in ("LANG", "HOME")}
    env.update(HOME=str(home), XDG_STATE_HOME=str(home / "state"),
               XDG_CONFIG_HOME=str(home / "config"), LC_ALL=locale, PYTHONUTF8="0",
               PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([LAUNCHER, *words], cwd=str(cwd), env=env, capture_output=True,
                          timeout=60)


def _latin(out):
    err = out.stderr.decode("latin-1")
    assert out.returncode == 0, err
    assert "Traceback" not in err, err
    text = out.stdout.decode("latin-1")
    assert "\\u65e5" in text, text
    return text


def _utf8(out):
    assert out.returncode == 0, out.stderr.decode(errors="replace")
    text = out.stdout.decode("utf-8")
    assert "日" in text and "\\u65e5" not in text, text
    return text


def test_guard_latin1(tmp_path):
    _, repo = _tree(tmp_path)
    text = _latin(_run(tmp_path, repo, LATIN, "guard"))
    assert "push: armed, entry 5 of " in text and "CLAUDE.md, line 3" in text


def test_gates_latin1(tmp_path):
    _, repo = _tree(tmp_path)
    text = _latin(_run(tmp_path, repo, LATIN, "gates"))
    assert "edit-gates (this checkout's list" in text


def test_charter_show_latin1(tmp_path):
    top, _ = _tree(tmp_path)
    text = _latin(_run(tmp_path, top, LATIN, "charter", "show"))
    assert text == "skipped (no charter): \\u65e5\n"


def test_utf8_keeps(tmp_path):
    top, repo = _tree(tmp_path)
    _utf8(_run(tmp_path, repo, UTF8, "guard"))
    _utf8(_run(tmp_path, repo, UTF8, "gates"))
    assert _utf8(_run(tmp_path, top, UTF8, "charter", "show")) == "skipped (no charter): 日\n"


class _Out(io.StringIO):
    def __init__(self, encoding):
        super().__init__()
        self._enc = encoding

    @property
    def encoding(self):
        return self._enc


def test_plain_escapes_only_what_stdout_cannot_hold(monkeypatch):
    text = "café 日 \x1b[0m end\n"
    monkeypatch.setattr(sys, "stdout", _Out("utf-8"))
    assert plug.plain(text) is text
    monkeypatch.setattr(sys, "stdout", _Out("iso8859-1"))
    assert plug.plain(text) == "café \\u65e5 \x1b[0m end\n"
    monkeypatch.setattr(sys, "stdout", _Out(None))
    assert plug.plain(text) is text
    monkeypatch.setattr(sys, "stdout", _Out("no-such-codec"))
    assert plug.plain(text) == "caf\\xe9 \\u65e5 \x1b[0m end\n"
