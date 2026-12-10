"""r1-m2-launch: the launch module is the runner core's, vendored by sha into plugin/lib.

One module object serves the CLI, the chain and the tests (a test that rebinds a global
of it reaches every caller); the core's LaunchConfig protocol names nothing SessionConfig
lacks; scripts/runner.sha256 lists exactly the vendored files and their digests hold; and
no claude_session module imports a launch module of its own.

r1-m3-chain-args: chain's argument reader and process layer are the core's claude_args and
process; chain re-exports each name as the same object, chain.Effects takes the eleven
process methods from ProcessEffects, no other session module binds a moved name by a
`from` import of chain (a patch on chain.<name> reaches every caller), and no core
function calls a name tests patch on chain.
"""

import ast
import dataclasses
import subprocess
from pathlib import Path

from agentik_runner import claude_args, launch, process
from claude_session import chain, cli
from claude_session.sessionconfig import SessionConfig

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "plugin" / "lib"
LIST = ROOT / "scripts" / "runner.sha256"


def test_one_module_object():
    assert cli.launch is launch
    assert chain.launch is launch
    assert Path(launch.__file__).resolve() == LIB / "agentik_runner" / "launch.py"


def test_session_config_has_every_name_launch_config_lists():
    fields = {f.name for f in dataclasses.fields(SessionConfig)}
    attrs = set(launch.LaunchConfig.__annotations__)
    methods = {n for n, v in vars(launch.LaunchConfig).items()
               if callable(v) and not n.startswith("_")}
    assert "name" in attrs and "validate" in methods
    assert sorted(attrs - fields) == []
    assert [m for m in sorted(methods) if not callable(getattr(SessionConfig, m, None))] == []


def test_the_pin_list_is_exact_and_holds():
    listed = sorted(line.split("  ", 1)[1] for line in LIST.read_text().splitlines() if line)
    on_disk = sorted(str(p.relative_to(ROOT)) for p in (LIB / "agentik_runner").rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts)
    assert listed == on_disk
    assert "plugin/lib/agentik_runner/launch.py" in listed
    subprocess.run(["shasum", "-a", "256", "-c", "--status", str(LIST.relative_to(ROOT))],
                   cwd=ROOT, check=True)
    pin = (LIB / "agentik_runner" / "PIN").read_text().split()
    import agentik_runner
    assert pin[:2] == ["agentik-runner", agentik_runner.__version__] and len(pin[2]) == 40


def _imports_own_launch(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            own = node.level > 0 or (node.module or "").split(".")[0] == "claude_session"
            mod = (node.module or "").split(".")
            if own and ("launch" in mod or (any(a.name == "launch" for a in node.names))):
                return node.lineno
        if isinstance(node, ast.Import) and any(a.name == "claude_session.launch" for a in node.names):
            return node.lineno
    return None


def test_no_session_module_imports_a_launch_of_its_own():
    hits = []
    for path in sorted((LIB / "claude_session").rglob("*.py")):
        line = _imports_own_launch(ast.parse(path.read_text(encoding="utf-8"), str(path)))
        if line:
            hits.append(f"{path.relative_to(ROOT)}:{line}")
    assert hits == []
    assert not (LIB / "claude_session" / "launch.py").exists()
    # the probe itself catches each form
    for text in ("from . import gate, launch\n", "from .launch import build\n",
                 "from claude_session import launch\n", "import claude_session.launch\n"):
        assert _imports_own_launch(ast.parse(text)) == 1, text
    assert _imports_own_launch(ast.parse("from agentik_runner import launch\n")) is None


MOVED = {
    claude_args: ("ALLOWED", "FORBIDDEN", "_BARE", "_LISTS", "_PRINT", "_COMPACT", "_LOOP",
                  "_EVERY", "_MINUTES", "_scan", "prompt_gap", "options", "prints", "long_loop"),
    process: ("termios", "on_tty", "_lstart", "_status"),
}
ELEVEN = ("now", "monotonic", "sleep", "uuid", "environ", "spawn", "wait", "send", "say",
          "tty_save", "tty_restore")
SIX = ("gate_start", "append", "halt", "reconcile", "restarts", "processes")
PATCHED = {"on_tty", "_lstart", "_status"}


def test_every_moved_name_is_one_object_in_chain_and_the_core():
    assert chain.process is process
    for mod, names in MOVED.items():
        for name in names:
            assert getattr(chain, name) is getattr(mod, name), name
    assert Path(process.__file__).resolve() == LIB / "agentik_runner" / "process.py"
    assert Path(claude_args.__file__).resolve() == LIB / "agentik_runner" / "claude_args.py"


def test_effects_takes_the_eleven_from_process_effects_and_keeps_its_six():
    assert process.ProcessEffects in chain.Effects.__mro__
    own = vars(chain.Effects)
    assert [m for m in ELEVEN if m in own] == []
    for m in ELEVEN:
        assert getattr(chain.Effects, m) is getattr(process.ProcessEffects, m), m
    assert [m for m in SIX if m not in own] == []


def _moved_from_chain(tree):
    names = {n for ns in MOVED.values() for n in ns}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if (node.level == 1 and mod == "chain") or mod == "claude_session.chain":
                if any(a.name in names or a.name == "*" for a in node.names):
                    return node.lineno
    return None


def test_no_session_module_binds_a_moved_name_from_chain():
    hits = []
    for path in sorted((LIB / "claude_session").rglob("*.py")):
        if path.name == "chain.py":
            continue
        line = _moved_from_chain(ast.parse(path.read_text(encoding="utf-8"), str(path)))
        if line:
            hits.append(f"{path.relative_to(ROOT)}:{line}")
    assert hits == []
    for text in ("from .chain import on_tty\n", "from claude_session.chain import prints\n",
                 "from .chain import *\n"):
        assert _moved_from_chain(ast.parse(text)) == 1, text
    assert _moved_from_chain(ast.parse("from . import chain\n")) is None


def _calls_patched(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            if name in PATCHED:
                return node.lineno
    return None


def test_no_core_function_calls_a_name_tests_patch_on_chain():
    hits = []
    for path in sorted((LIB / "agentik_runner").rglob("*.py")):
        line = _calls_patched(ast.parse(path.read_text(encoding="utf-8"), str(path)))
        if line:
            hits.append(f"{path.relative_to(ROOT)}:{line}")
    assert hits == []
    assert _calls_patched(ast.parse("x = _status(rc)\n")) == 1
    assert _calls_patched(ast.parse("process.on_tty()\n")) == 1
