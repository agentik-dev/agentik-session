"""`agentik session security-review` (packet sr1a-review-profile A3 to A7): a defensive,
read-only security review of the repo it runs in, started as `run` starts a chain, under the
`security-review` profile, with every helper pinned to `helpers.model` by the engine's own
variables and the review's files kept in a run's folder under the state root, outside every
repo. The task is said plainly in the first prompt: nothing here words a request to pass a
classifier or hides what the task is (design/38 §1, §4)."""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

PROFILE = "security-review"
SKILL = "session:security-review"
# A5: the first prompt's opening words, the task as it is.
TASK = ("This is a defensive security review of the owner's own repository, "
        "at the owner's request.")
RUN_VAR = "AGENTIK_SECURITY_RUN"
MODEL_VAR = "CLAUDE_CODE_SUBAGENT_MODEL"
FORCE_VAR = "CLAUDE_CODE_SUBAGENT_MODEL_FORCE"
# Ruling 4: the shape alone; the names are the review skill's (trust, secrets, input, supply,
# automation).
AREAS_RE = re.compile(r"[a-z0-9-]+(,[a-z0-9-]+)*")
HARDEN_LINE = ("security-review: --harden is recorded in the run (its run.json and the first "
               "prompt); the fixes it asks for are not built by this version")


class Refused(Exception):
    """One line the verb prints before exit 2."""


def areas(text) -> list:
    """`--areas` as a list of distinct slugs; [] where none was given. Raises Refused."""
    if text is None:
        return []
    parts = str(text).split(",")
    if not AREAS_RE.fullmatch(str(text)) or len(set(parts)) != len(parts):
        raise Refused(f"--areas {str(text)[:80]!r} is refused; give one or more distinct "
                      "names of a-z 0-9 - joined by commas, such as trust,secrets")
    return parts


def top(cwd) -> str:
    """The git top of `cwd`. Raises Refused outside a git repo."""
    from . import gitinfo
    rc, out = gitinfo._git(str(cwd), "rev-parse", "--show-toplevel")
    if rc != 0 or not out.strip():
        raise Refused("not inside a git repo; run it in the repo to review")
    return out.strip()


def folder_name(repo: str) -> str:
    """Ruling 2: `<the repo top's basename>-<dev>-<ino>`, `gate.repo_key`'s ':' as '-', cut
    to a file name's alphabet."""
    from . import gate
    raw = f"{Path(repo).name}-{gate.repo_key(repo).replace(':', '-')}"
    return re.sub(r"[^A-Za-z0-9._-]", "-", raw)[:120]


def _day_numbers(parent: Path, day: str) -> list:
    try:
        names = os.listdir(parent)
    except OSError:
        return []
    return [int(n[len(day) + 1:]) for n in names
            if n.startswith(day + "-") and n[len(day) + 1:].isdigit()]


def planned(state, repo: str, day: str | None = None) -> Path:
    """The run's folder this start would make: `<state>/security/<name>/<day>-<n>`, `n` one
    past the day's highest. Makes nothing (ruling 6)."""
    day = day or time.strftime("%Y-%m-%d")
    parent = Path(state) / "security" / folder_name(repo)
    return parent / f"{day}-{max(_day_numbers(parent, day), default=0) + 1}"


def _private_dir(path: Path) -> None:
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass
    os.chmod(path, 0o700)


def make(state, repo: str, key: str, picked: list, harden: bool, helpers_model: str,
         day: str | None = None) -> Path:
    """A6: make the run's folder, each of its three folders 0700, `n` one past the day's
    highest (one that exists takes the next), and its `run.json`, 0600."""
    day = day or time.strftime("%Y-%m-%d")
    Path(state).mkdir(parents=True, exist_ok=True)
    sec = Path(state) / "security"
    _private_dir(sec)
    parent = sec / folder_name(repo)
    _private_dir(parent)
    n = max(_day_numbers(parent, day), default=0) + 1
    while True:
        run = parent / f"{day}-{n}"
        try:
            os.mkdir(run, 0o700)
            break
        except FileExistsError:
            n += 1
    os.chmod(run, 0o700)
    doc = {"repo": repo, "key": key, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "areas": picked, "harden": bool(harden), "helpers_model": helpers_model}
    fd = os.open(run / "run.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(json.dumps(doc, indent=2) + "\n")
    os.chmod(run / "run.json", 0o600)
    return run


def prompt(folder, picked: list, harden: bool) -> str:
    """A5: the verb's first prompt, one line, the task's words first."""
    return (f"{TASK} Run the skill {SKILL} on it. The run's folder, outside the repository, "
            f"is {folder}; go on from its INDEX.md where one is there. "
            f"Areas: {','.join(picked) or 'all'}. Mode: {'harden' if harden else 'report'}.")


def names(helpers_model: str, folder) -> dict:
    """A4: what every start of the chain carries, in the dry line's order (the profile first)."""
    return {"CLAUDE_SESSION_PROFILE": PROFILE, MODEL_VAR: helpers_model, FORCE_VAR: "1",
            RUN_VAR: str(folder)}


def claude_args(given: list, folder, effort, first_prompt: str) -> list:
    """A4: `--add-dir <folder>` first, the owner's arguments, `--effort <effort>` where they
    name none, the verb's prompt last. Raises Refused where the owner's arguments carry a first
    prompt, or an option would read the prompt as its value."""
    from . import chain
    gap = chain.prompt_gap(given)
    if gap is None:
        raise Refused("a first prompt after -- is refused; the review's own prompt is its "
                      "sitting's; give claude's options alone")
    if gap:
        raise Refused(f"{gap} takes every argument after it as its value; write "
                      f"{gap}=<value>")
    named = any(str(a) == "--effort" or str(a).startswith("--effort=") for a in given)
    out = ["--add-dir", str(folder), *given,
           *([] if named or not effort else ["--effort", str(effort)])]
    if chain.prompt_gap([*out, "x"]) is not None:
        raise Refused("claude's options would read the review's prompt as a value; write "
                      "each list option as --name=<value>")
    return out + [first_prompt]
