"""Packet rs2-start-launcher: `agentik session start` under the launcher. The chain runs on
test_chain's fake effects and a start with no launcher ends in a captured exec, so no test
starts claude. One section for each acceptance line."""
import fcntl
import io
import os
import shlex
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

from claude_session import chain, cli, launch, resolver, sessionconfig
from test_chain import OPUS, _fx, _state, end, fake, meter_says, respawn_seq  # noqa: F401

PROMPT = "Read the newest charter under history/sittings and act from its Next act."
FIRST = "do the first thing"
TWO = ("orchestrator", "orchestrator-opus")
DEPTH, PROFILE, CHAIN = "CLAUDE_SESSION_DEPTH", "CLAUDE_SESSION_PROFILE", "CLAUDE_SESSION_CHAIN"


@pytest.fixture
def desk(fake, monkeypatch):                                                  # noqa: F811
    """A person's terminal: the fake `claude` first on PATH, exec captured, no chain yet."""
    for k in ("RELAY_ROW", "CLAUDE_SESSION_HELPER", DEPTH, PROFILE, CHAIN, "CLAUDECODE"):
        monkeypatch.setenv(k, "x")                  # so that a name the verb sets is undone
        monkeypatch.delenv(k)
    # every plugin a profile names resolves, so a start of one prints no warning of its own
    monkeypatch.setattr(launch, "resolve_plugin", lambda name: fake.bin / name)
    fake.execs, fake.tty, fake.chains = [], True, []
    monkeypatch.setattr(launch.os, "execvpe",
                        lambda prog, argv, env: fake.execs.append((prog, argv, dict(env))))
    monkeypatch.setattr(chain, "on_tty", lambda: fake.tty)
    real = chain.Chain

    def build(*a, **kw):
        assert fake.fx is not None, "a chain was started"
        fake.chains.append(real(*a, **kw))
        return fake.chains[-1]
    fake.fx = None
    monkeypatch.setattr(chain, "Chain", build)

    def plans(*p):
        fake.fx = _fx(monkeypatch, list(p))
        monkeypatch.setattr(chain, "Effects", lambda: fake.fx)
        return fake.fx
    fake.plans = plans
    return fake


def _start(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            rc = cli.main(["start", *argv])
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else 1
    return rc, out.getvalue(), err.getvalue()


def _built(name, *extra):
    """What launch.build makes of the profile, as `start` asks for it at the pin."""
    cfg = sessionconfig.from_profile(name, os.getcwd(), os.environ)
    if any(a == "--model" or a.startswith("--model=") for a in extra):
        cfg.model = cfg.effort = None
    return launch.build(cfg, list(extra))


def _close(f, *before):
    return list(before) + respawn_seq(f.charter) + [end(7200)]


def _tree(root):
    return {str(p.relative_to(root)): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file()
                                       else None) for p in sorted(Path(root).rglob("*"))}


# ---- A1: the first start ---------------------------------------------------------------------

@pytest.mark.parametrize("name", [*TWO, "frontier", "mine"])
def test_a1_the_first_start_is_launch_s_under_a_chain(desk, temp_state_roots, monkeypatch, name):
    (temp_state_roots / ".claude" / "agentik" / "profiles.yaml").write_text(
        "profiles:\n  mine:\n    charter: {required: true}\n")
    monkeypatch.setenv("CLAUDE_SESSION_MAX_TURNS", "99")     # a parent's: scrubbed, then laid over
    monkeypatch.setenv(PROFILE, "builder")                   # the profile started wins
    monkeypatch.setenv(DEPTH, "0")
    want = _built(name, FIRST)
    fx = desk.plans([end(1, 3)])
    rc, out, err = _start(name, "--max-turns", "5", "--", FIRST)
    assert (rc, out, err, desk.execs) == (3, "", "", [])      # Chain.run()'s code, and no word
    (p,) = fx.procs
    assert p.argv[:2] == [want.program, "--session-id"]
    assert p.argv[3:] == [*want.argv, "--max-turns", "5"]
    assert want.env["CLAUDE_SESSION_CONFIG"] == name and want.env["CLAUDE_CODE_SUBAGENT_MODEL"]
    named = {**want.env, PROFILE: name, CHAIN: f"work-{name}", "CLAUDE_SESSION_MAX_TURNS": "5"}
    assert {k: p.env.get(k) for k in named} == named
    assert DEPTH not in p.env and "RELAY_ROW" not in p.env
    assert sessionconfig.last_started() == name


def test_a1_no_ceiling_of_a_parent_reaches_the_child(desk, monkeypatch):
    monkeypatch.setenv("CLAUDE_SESSION_MAX_TURNS", "99")
    fx = desk.plans([end(1)])
    assert _start("frontier")[0] == 0
    assert "CLAUDE_SESSION_MAX_TURNS" not in fx.procs[0].env
    assert fx.procs[0].argv[3:] == _built("frontier").argv    # no prompt, as at the pin


def test_a1_names_are_laid_over_but_never_the_chain_s_own(desk):
    fx = desk.plans([end(1)])
    c = chain.Chain("c1", ["go"], _state(), fx, {}, names={"CLAUDE_PID": "7", CHAIN: "other"})
    assert c.run() == 0
    assert fx.procs[0].env["CLAUDE_PID"] == "7" and fx.procs[0].env[CHAIN] == "c1"


# ---- A2: a restart ---------------------------------------------------------------------------

QUOTED = "it's \"one\" first thing"
GIVEN = {                           # what is typed after --, and what of it a restart sends
    "no-prompt": ([], []),
    "list-last": (["--add-dir", "a", "b"], ["--add-dir", "a", "b"]),
    "prompt-then-list": ([FIRST, "--add-dir", "a", "b"], ["--add-dir", "a", "b"]),
    "prompt-before-an-option": ([FIRST, "--effort", "low"], ["--effort", "low"]),
    "quoted": (["--verbose", QUOTED], ["--verbose"]),
    "two-words": (["--add-dir=a", FIRST, "--model", "opus", QUOTED],
                  ["--add-dir=a", "--model", "opus"]),
}


@pytest.mark.parametrize("turns", [[], ["--max-turns", "5"]], ids=["", "max-turns"])
@pytest.mark.parametrize("case", sorted(GIVEN))
def test_a2_a_restart_sends_run_prompt_and_the_same_options(desk, case, turns):
    given, kept = GIVEN[case]
    cfg_own = _built("orchestrator-opus", *given).argv
    own = cfg_own[:len(cfg_own) - len(given)]
    if "--effort" in given:                        # the line's effort wins over the profile's
        i = own.index("--effort")
        own = own[:i] + own[i + 2:]
    fx = desk.plans(_close(desk), _close(desk), [end(1)])
    rc, out, err = _start("orchestrator-opus", *turns, *(["--", *given] if given else []))
    assert rc == 0 and len(fx.procs) == 3 and desk.execs == [], (err, fx.said)
    first, *rest = fx.procs
    assert first.argv[3:] == [*own, *given, *turns]
    for p in rest:
        assert p.argv[3:] == [*own, PROMPT, *kept, *turns]
        assert own[-2:] == ["--name", "orchestrator-opus"]    # the prompt follows a lone value
        assert p.argv.count(PROMPT) == 1 and FIRST not in p.argv and QUOTED not in p.argv
        assert chain.prompt_gap(p.argv[3:]) is None
        assert p.env == first.env
    assert len({p.sid for p in fx.procs}) == 3
    assert desk.chains[0].args == first.argv[3:]


def test_a2_the_model_the_sitting_ended_on_is_carried(desk):
    own = _built("orchestrator").argv
    assert own[:2] == ["--model", "fable"]
    fx = desk.plans(_close(desk, (5, meter_says(OPUS))), _close(desk), [end(1)])
    assert _start("orchestrator", "--", FIRST)[0] == 0
    sent = [p.argv[3:] for p in fx.procs]
    assert sent == [[*own, FIRST], ["--model", f"{OPUS}[1m]", *own[2:], PROMPT], [*own, PROMPT]]


def test_a2_the_person_s_own_model_is_carried_too(desk):
    own = _built("orchestrator", "--model=fable").argv[:-1]
    fx = desk.plans(_close(desk, (5, meter_says(OPUS))), [end(1)])
    assert _start("orchestrator", "--", FIRST, "--model=fable")[0] == 0
    assert fx.procs[1].argv[3:] == [*own, PROMPT, f"--model={OPUS}[1m]"]


@pytest.mark.parametrize("args,kept", [
    ([], []), (["go"], []), (["go", ""], []),
    (["--model", "m", "go"], ["--model", "m"]),
    (["--model=m", "go", "--verbose", "on"], ["--model=m", "--verbose"]),
    (["--add-dir", "a", "b", "--effort", "low", "go"], ["--add-dir", "a", "b", "--effort", "low"]),
    (["--system-prompt-snapshot", "on", "go"], ["--system-prompt-snapshot", "on"]),
])
def test_a2_options_drops_the_positional_words_alone(args, kept):
    assert chain.options(args) == kept


# ---- A3: the line that starts it again --------------------------------------------------------

def _parsed(line, name):
    words = shlex.split(line)
    assert words[:4] == [f"{PROFILE}={name}", "agentik", "session", "start"], line
    return words, cli.build_parser().parse_args(words[3:])


def test_a3_before_a_restart_the_line_is_the_one_typed(desk):
    typed = ["frontier", "--max-turns", "5", "--", QUOTED, "--add-dir", "a", "b"]
    fx = desk.plans([end(1)])
    assert _start(*typed)[0] == 0
    words, args = _parsed(fx.said[-1], "frontier")
    assert words[4:] == typed
    assert args.func is cli.cmd_start and args.claude_args == typed[4:]


def test_a3_after_one_it_holds_run_prompt(desk):
    fx = desk.plans(_close(desk), [end(1)])
    assert _start("frontier", "--nested", "--max-turns", "5", "--", QUOTED, "--add-dir", "a",
                  "b")[0] == 0
    words, args = _parsed(fx.said[-1], "frontier")
    assert "after 1 restart(s)" in fx.said[-2]
    assert words.count(PROMPT) == 1 and QUOTED not in words
    assert args.func is cli.cmd_start and (args.config, args.max_turns, args.nested,
                                           args.dry_run) == ("frontier", 5, True, False)
    assert args.claude_args == [PROMPT, "--add-dir", "a", "b"]
    # run again, its first start is what each restart sent
    assert fx.procs[1].argv[3:] == [*_built("frontier", *args.claude_args).argv,
                                    "--max-turns", "5"]


def test_a3_a_chain_with_no_again_keeps_its_line(desk):
    fx = desk.plans(_close(desk), [end(1)])
    c = chain.Chain("c1", ["--model", "m", FIRST], _state(), fx, {"floor": 0})
    assert c.run() == 0 and [p.argv[3:] for p in fx.procs] == [["--model", "m", FIRST]] * 2
    assert shlex.split(fx.said[-1])[-1] == FIRST


# ---- A4: the starts no launcher holds ---------------------------------------------------------

def _lane(d, m):
    (d.bin / "agentik-agents").write_text("#!/bin/sh\nexit 1\n")
    (d.bin / "agentik-agents").chmod(0o755)
    _user("profiles:\n" + "".join(f"  {n}: {{lane: local}}\n" for n in (*TWO, "frontier")))


def _user(text):
    (Path(os.environ["HOME"]) / ".claude" / "agentik" / "profiles.yaml").write_text(text)


def _no_guards(d, m):
    def bad(*a):
        raise resolver.ResolveError("respawn.cap is not a guard")
    m.setattr(chain, "run_guards", bad)


def _env(**kw):
    return lambda d, m: [m.setenv(k, v) for k, v in kw.items()]


# case: (start's options, claude's arguments, what is done first, the reason's words, the depth)
CASES = {
    "no-launcher": (["--no-launcher"], [FIRST], None, None, 1),
    "local-lane": ([], [FIRST], _lane, "the local lane", 1),
    "helper": ([], [FIRST], _env(CLAUDE_SESSION_HELPER="1"), "no main sitting", 1),
    "relay-row": ([], [FIRST], _env(RELAY_ROW="r1"), "no main sitting", 1),
    "nested": (["--nested"], [FIRST], _env(CLAUDE_SESSION_DEPTH="1"), "no main sitting", 2),
    "claude-code": ([], [FIRST], _env(CLAUDECODE="1"), "CLAUDECODE", 1),
    "in-a-chain": ([], [FIRST], _env(CLAUDE_SESSION_CHAIN="other"), "inside a chain", 1),
    "print": ([], ["-p", "x"], None, None, 1),
    "print-long": ([], ["go", "--print"], None, None, 1),
    "print-after-continue": ([], ["-c", "-p", "x"], None, None, 1),
    "resume": ([], ["--resume", "x"], None, "--resume", 1),
    "a-value-that-reads-as-print": ([], ["--append-system-prompt", "-p"], None,
                                    "--append-system-prompt", 1),
    "compact": ([], ["/compact"], None, "/compact", 1),
    "no-terminal": ([], [FIRST], lambda d, m: setattr(d, "tty", False), "not a terminal", 1),
    "chain-name": ([], [FIRST], lambda d, m: m.setattr(chain, "default_name",
                                                       lambda *a: "a/b"), "'a/b'", 1),
    "guards": ([], [FIRST], _no_guards, "respawn.cap is not a guard", 1),
    "run-prompt": ([], [FIRST], lambda d, m: _user('defaults:\n  run: {prompt: "-p go"}\n'),
                   "run.prompt", 1),
}


def _runs_as_at_the_pin(desk, name, opts, given, why, depth):
    want = _built(name, *given)
    env = {**launch.scrub(os.environ), **want.env, DEPTH: str(depth)}
    rc, out, err = _start(name, *opts, *(["--", *given] if given else []))
    assert rc == 0 and out == "" and desk.chains == [], err
    assert desk.execs == [(want.program, [want.program, *want.argv], env)]
    assert sessionconfig.last_started() == name
    if name in TWO and why:
        assert err.startswith("warning: ") and err.count("warning:") == 1
        assert len(err.splitlines()) == 1 and why in err and "RESPAWN" in err
        assert "session run" not in err and "akt" not in err
    else:
        assert err == ""


@pytest.mark.parametrize("name", [*TWO, "frontier"])
@pytest.mark.parametrize("case", sorted(CASES))
def test_a4_a_start_no_launcher_holds_runs_as_at_the_pin(desk, monkeypatch, case, name):
    opts, given, before, why, depth = CASES[case]
    if before:
        before(desk, monkeypatch)
    _runs_as_at_the_pin(desk, name, opts, given, why, depth)
    assert not (_state() / "respawn").exists()


@pytest.mark.parametrize("name", [*TWO, "frontier"])
def test_a4_a_held_lock(desk, name):
    lock = _state() / "respawn" / f"work-{name}" / "lock"
    lock.parent.mkdir(parents=True)
    with open(lock, "a") as held:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        _runs_as_at_the_pin(desk, name, [], [FIRST], "already runs", 1)
    desk.plans([end(1)])
    assert _start(name, "--", FIRST)[0] == 0 and len(desk.chains) == 1        # free again


def test_a4_the_reasons_come_in_order(desk, monkeypatch):
    """Each reason stands over the ones after it: undone one by one, the next is given."""
    cfg = sessionconfig.from_profile("orchestrator", os.getcwd(), os.environ)
    args = cli.build_parser().parse_args(["start", "orchestrator", "--no-launcher", "--", "-p"])
    cfg.lane, desk.tty = "local-only", False
    env = {**os.environ, "CLAUDE_SESSION_HELPER": "1"}
    lock = _state() / "respawn" / chain.default_name(os.getcwd(), env) / "lock"
    lock.parent.mkdir(parents=True)
    got = []
    with open(lock, "a") as held:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for undo in (lambda: setattr(args, "no_launcher", False),
                     lambda: setattr(cfg, "lane", "seat"),
                     lambda: env.pop("CLAUDE_SESSION_HELPER"),
                     lambda: args.claude_args.clear(),
                     lambda: setattr(desk, "tty", True)):
            got.append(cli.no_launcher(args, cfg, env))
            undo()
        got.append(cli.no_launcher(args, cfg, env))
    want = ("--no-launcher", "local-only lane", "no main sitting", "-p", "not a terminal",
            "already runs")
    assert len(got) == len(want)
    for words, why in zip(want, got):
        assert words in why
    assert cli.no_launcher(args, cfg, env) is None


@pytest.mark.parametrize("args,prints", [
    (["-p", "x"], True), (["go", "--print"], True), (["--model=m", "-p"], True),
    (["-c", "-p"], True), (["-cp", "x"], True), (["--add-dir", "a", "-p"], True),
    (["--append-system-prompt", "-p"], False), (["--", "-p"], False),
    (["-c", "--", "--print"], False), (["--print=x"], False), (["go -p"], False),
    (["--permission-mode", "plan"], False), ([], False),
])
def test_a4_print_mode_is_read_by_the_scan(args, prints):
    """n520: an option's value, a word after `--` and `--print=x` are not print mode."""
    assert chain.prints(args) is prints


# ---- A5: the dry run -------------------------------------------------------------------------

def test_a5_the_launched_form_and_nothing_made(desk, temp_state_roots):
    desk.tty = False                                  # the one check a dry run skips
    _start("-n", "--no-launcher", "orchestrator")     # what a first read of a fresh home makes
    want = _built("orchestrator", FIRST)
    before, env = _tree(temp_state_roots), dict(os.environ)
    rc, out, err = _start("-n", "orchestrator", "--max-turns", "5", "--", FIRST)
    assert rc == 0 and err == "" and desk.execs == desk.chains == []
    assert _tree(temp_state_roots) == before and dict(os.environ) == env
    words = shlex.split(out)
    at = words.index(want.program)
    assert dict(w.split("=", 1) for w in words[:at]) == {
        **want.env, "CLAUDE_SESSION_MAX_TURNS": "5", PROFILE: "orchestrator",
        CHAIN: "work-orchestrator"}
    assert words[at + 1] == "--session-id" and len(words[at + 2]) == 36
    assert words[at + 3:] == [*want.argv, "--max-turns", "5"]


def test_a5_no_launcher_prints_the_pin_s_form(desk):
    want = _built("orchestrator", FIRST)
    want.env[DEPTH] = "1"
    assert _start("-n", "--no-launcher", "orchestrator", "--", FIRST) == (
        0, want.shell_preview() + "\n", "")


@pytest.mark.parametrize("case", ["claude-code", "helper", "resume", "guards", "local-lane"])
def test_a5_every_other_reason_holds_on_a_dry_run(desk, monkeypatch, case):
    _, given, before, why, depth = CASES[case]
    if before:
        before(desk, monkeypatch)
    want = _built("orchestrator", *given)
    want.env[DEPTH] = str(depth)
    rc, out, err = _start("-n", "orchestrator", "--", *given)
    assert (rc, out) == (0, want.shell_preview() + "\n") and why in err
    assert desk.execs == desk.chains == []


# ---- R4, R7: the words -----------------------------------------------------------------------

def test_r4_the_help_says_it(desk, capsys):
    with pytest.raises(SystemExit):
        cli.main(["start", "--help"])
    text = " ".join(capsys.readouterr().out.split())
    assert "--no-launcher" in text and "RESPAWN close" in text
