"""train: two or more ready branches of one repo landed as one gate job (packet sq2a-train; hq
design/36 items 5 to 7 and 9).

  agentik session gate train <repo> <branch> <sha> <merge-file> <branch> <sha> <merge-file>...
  agentik session gate train --in-job <repo> <branch> <sha> <merge-file> ...   the job itself

Each car is a branch, its head's sha and its merge file, in the order given; a train of one is
`gate land` of that car. The job calls land.py's functions and edits none of them. Its steps:

1. The reads, each red naming its car: each merge file (`require_merge_text`); main
   (`require_main`), then its commit, M0; each car's worktree, on one `worktrees` read, and its
   sha (`require_sha`: the branch's head, not on main).
2. A scratch worktree, `git worktree add -q --detach <repo>/.claude/worktrees/train-<job id> M0`,
   and in it a link to each name of `check_links` the main checkout holds; a name it lacks is
   not linked, and the check record's `links` say so. At the job's end, green, red or cut, the
   links go, then `git worktree remove --force`, the folder if it stays, `git worktree prune`.
3. Each car readied as a detached copy C, T the scratch head (M0 for car 1, the last merge
   after): where the main checkout's Makefile has `stamp`, the car's sha checked out detached,
   `plan_merge` and `do_merge` against T, then `do_stamp` with `STAMP_BASE` T, so car k is
   stamped above car k-1; C is the head that gives. Its commits are a landing's, closing
   `Gate-Land: <sha>`. No commit is made on a car's branch and no ref is written. With no
   `stamp` target C is the car's sha and the merge is a true merge: none of a ready step's
   work is done there, so a conflict is red merge and a version that does not step is the
   check's red; the cars then land one at a time.
4. The merge, in the scratch at T: `git merge --no-ff --commit -F <merge-file> C`, confirmed as
   `land.merge` confirms one; in a stamped repo its tree must be C's, else red merge.
5. Once, after the last merge, in the scratch: `scripts/plugin-version-check` where the tree
   holds it and the manifest (stamped repos), the tree's scan and the range's of
   `M0..<scratch head>`, then `run_check` once, the note `check: runs its own (a train)`; no kept
   check is looked for, and a train is never a flake.
6. Green: `require_main`, main still M0, each car's branch at its sha and its worktree clean,
   `require_no_overlap` of the scratch head, then `git merge --ff-only <scratch head>` in the
   main checkout, which refuses a moved main and loses no commit.
7. Each car's `.venv` link, worktree and branch go, as a landing's.

Stdout, green: one line a car, then the train's, exit 0:

  land <repo>: ok <sha>, main readied[, as <C>[, plugin <v>]], check <job id>
  train <repo>: ok <S>, <n> cars[, range not scanned], check <job id>

A red before the fast-forward lands nothing: main, every branch, ref and worktree as they were,
the copies objects no ref names. Its one line, exit its code:

  train <repo>: red <step> exit <code>[, unrun <why>][, at <branch>], none landed

A red after it (a car's `remove` or `branch`, or a cut) leaves main at S: that car's line is
`land <repo>: red remove|branch exit <code>`, the others' land lines stand, and the train's line
is `train <repo>: red <step> exit <code>, at <branch>, main at <S>, check <job id>`, the first
such red's, exit its code. Notes go to stderr as `train-step: ...`, land's own as `land-step:`.
"""

import os
import signal
import subprocess
import sys

from . import land

USAGE = ("usage: agentik session gate train <repo> <branch> <sha> <merge-file> <branch> <sha> "
         "<merge-file> [<branch> <sha> <merge-file>]...")
STEP = "usage"      # the step reached, for an error that is no Red
CAR = ""            # the car that step is of, for `, at <branch>`
MOVED = ""          # S, once main is fast-forwarded to it: a red then says main stands there
FIRST = ""          # the first car's branch, for a red after the fast-forward that names none


class Car:
    def __init__(self, branch, sha, message):
        self.branch, self.sha, self.message = branch, sha, message
        self.full = self.tree = self.copy = None
        self.plugin = ""


def note(text):
    print("train-step: " + text, file=sys.stderr, flush=True)


def at(step, car=None):
    global STEP, CAR
    STEP, CAR = step, car.branch if car else ""
    land.at(step)


def shape(words):
    """R1: why `words` (repo, then triples) are no train's, or "": a count other than 1 + 3n,
    an empty word, or a branch named twice."""
    if len(words) < 4 or (len(words) - 1) % 3:
        return "%d words, not a repo and triples of branch, sha and merge file" % len(words)
    if not all(isinstance(w, str) and w for w in words):
        return "an empty word"
    branches = words[1::3]
    twice = sorted({b for b in branches if branches.count(b) > 1})
    return "a branch named twice: " + ", ".join(twice) if twice else ""


def head_of(tree):
    return land.read(tree, "rev-parse", "-q", "--verify", "HEAD")[1]


def reads(repo, cars):
    """R3's reads, in order; M0, main's commit."""
    for car in cars:
        at("merge-file", car)
        if not (os.path.isfile(car.message) and os.access(car.message, os.R_OK)):
            raise land.Red("merge-file", note="cannot read " + car.message)
        land.require_merge_text(car.message, car.branch)
    at("main")
    land.require_main(repo)
    code, m0 = land.read(repo, "rev-parse", "--verify", "-q", land.MAIN + "^{commit}")
    if code != 0:
        raise land.Red("main", note="cannot read " + land.MAIN)
    blocks = land.worktrees(repo)
    for car in cars:
        at("worktree", car)
        car.tree = land.require_worktree(blocks, car.branch)
    for car in cars:
        at("sha", car)
        car.full = land.require_sha(repo, car.branch, car.sha)
    return m0


def scratch_add(repo, gid, m0):
    """R3: the scratch worktree at M0 and the links: (its path, the names linked)."""
    at("worktree")
    word = gid if isinstance(gid, str) and gid else "pid-%d" % os.getpid()
    path = os.path.join(repo, ".claude", "worktrees", "train-" + word)
    if os.path.lexists(path):
        raise land.Red("worktree", note="%s is there already" % path)
    code = land.run(repo, "git", "worktree", "add", "-q", "--detach", path, m0)
    if code != 0:
        raise land.Red("worktree", code, "git worktree add exit %d: no scratch worktree" % code)
    linked = []
    for name in land.check_config()[1]:
        src, dst = os.path.join(repo, name), os.path.join(path, name)
        if os.path.lexists(src) and not os.path.lexists(dst):
            os.symlink(os.path.realpath(src), dst)
            linked.append(name)
    return path, linked


def scratch_remove(repo, path, linked):
    """R3: the links, the worktree, the folder if it stays, then the prune (rerun's finally)."""
    for name in linked:
        if os.path.islink(os.path.join(path, name)):
            os.unlink(os.path.join(path, name))
    land.read(repo, "worktree", "remove", "--force", path)
    if os.path.isdir(path):
        subprocess.run(("rm", "-rf", "--", path), stdin=land.DEVNULL)
    land.read(repo, "worktree", "prune")


def ready_car(scratch, car, ours, stamped):
    """R4: the car as a detached copy above T, its head C; no ref written."""
    if not stamped:
        car.copy = car.full
        return
    at("behind", car)
    code = land.run(scratch, "git", "checkout", "-q", "--detach", car.full)
    if code != 0:
        raise land.Red("behind", code, "git checkout exit %d in %s" % (code, scratch))
    plan = land.plan_merge(scratch, car.full, ours)
    for text in (plan or {}).get("notes", []):
        note(text)
    if plan is not None:
        note("ready: merge %s into a copy of %s in %s" % (ours, car.branch, scratch))
        land.do_merge(scratch, car.branch, car.full, ours, plan)
    land.do_stamp(scratch, car.branch, car.full, ours)
    car.copy = head_of(scratch)
    if car.copy != car.full:
        car.plugin = land.version_in(scratch)


def merge_car(scratch, car, ours, stamped):
    """R5: the copy merged --no-ff at T with the car's merge file, confirmed; the new head."""
    at("merge", car)
    code = land.run(scratch, "git", "checkout", "-q", "--detach", ours)
    if code != 0:
        raise land.Red("merge", code, "git checkout exit %d in %s" % (code, scratch))
    note("merge: %s into %s in %s" % (car.copy, ours, scratch))
    land.merge(scratch, car.copy, car.message)
    land.STANDS = ""        # the scratch's merge is no main's
    new = head_of(scratch)
    if stamped and land.read(scratch, "rev-parse", new + "^{tree}")[1] != \
            land.read(scratch, "rev-parse", car.copy + "^{tree}")[1]:
        raise land.Red("merge", note="the merge of %s makes a tree other than its own" % car.copy)
    return new


def version_step(scratch):
    """R6: the version check once, under `ready`'s rule."""
    at("version")
    script = os.path.join(scratch, land.VERSION_CHECK)
    if os.path.lexists(script) and not os.path.lexists(os.path.join(scratch, land.MANIFEST)):
        note("version: skipped, no %s in %s" % (land.MANIFEST, scratch))
    elif os.path.lexists(script):
        note("version: %s in %s" % (land.VERSION_CHECK, scratch))
        code = land.run(scratch, script)
        if code != 0:
            raise land.Red("version", code)


def scans(scratch, span):
    """R6: the tree's scan, then the range's; "range not scanned" where it has no road."""
    at("hygiene")
    scan = land.tree_scan(scratch)
    if scan is not None:
        shown, argv, env = scan
        note("hygiene: %s in %s" % (shown, scratch))
        code = land.run_scan(scratch, "hygiene", argv, env)
        if code != 0:
            raise land.Red("hygiene", code)
    road = land.range_scan(scratch)
    if road is not None:
        shown, argv, env = road(span)
        note("hygiene: %s in %s" % (shown, scratch))
        code = land.run_scan(scratch, "hygiene", argv, env)
        if code != 0:
            raise land.Red("hygiene", code)
    elif scan is not None:
        note(land.unscanned(scratch, span))
        return "range not scanned"
    return ""


def after_check(repo, cars, m0, s):
    """R7's reads, nothing written."""
    at("main")
    land.require_main(repo)
    at("sha")
    land.require_main_unmoved(repo, m0, s, cars[0].branch)
    blocks = land.worktrees(repo)
    for car in cars:
        at("sha", car)
        land.require_sha(repo, car.branch, car.full)
        at("worktree", car)
        land.require_worktree(blocks, car.branch)
    at("main")
    ours, _ = land.require_no_overlap(repo, s, cars[0].branch)
    at("sha")
    if ours != m0:
        land.require_main_unmoved(repo, m0, s, cars[0].branch)


def forward(repo, s):
    """R7: main fast-forwarded to the scratch head; True once main is there."""
    at("merge")
    note("merge: main fast-forwarded to %s in %s" % (s, repo))
    code = land.run(repo, "git", "merge", "--ff-only", "-q", s)
    if code != 0 or head_of(repo) != s:
        raise land.Red("merge", code or 1, "git merge --ff-only %s exit %d; main as it was"
                       % (s, code))


def cleanup(repo, car, name, gid):
    """R8: one car's worktree and branch, as a landing's; its land line."""
    at("remove", car)
    land.drop_venv_link(car.tree)
    code = land.run(repo, "git", "worktree", "remove", car.tree)
    if code != 0:
        raise land.Red("remove", code, car.tree + " stays")
    at("branch", car)
    if land.read(repo, "merge-base", "--is-ancestor", car.full, land.MAIN)[0] != 0:
        raise land.Red("branch", note="%s is not on main; %s stays" % (car.full, car.branch))
    if land.read(repo, "rev-parse", "--verify", "-q", "refs/heads/" + car.branch)[1] != car.full:
        raise land.Red("branch", note="%s has moved past %s; it stays" % (car.branch, car.full))
    code = land.run(repo, "git", "branch", "-D", car.branch)
    if code != 0:
        raise land.Red("branch", code, car.branch + " stays")
    copy = ", as %s%s" % (car.copy, car.plugin and ", plugin " + car.plugin) \
        if car.copy != car.full else ""
    print("land %s: ok %s, main readied%s, check %s" % (name, car.sha, copy, gid), flush=True)


def train(repo, cars, name, log=None, root=None, gid=None):
    """The steps; the exit."""
    m0 = reads(repo, cars)
    stamped = land.stamps(repo)
    global MOVED
    scratch, linked, s = None, [], m0
    try:
        scratch, linked = scratch_add(repo, gid, m0)
        for car in cars:
            ready_car(scratch, car, s, stamped)
            s = merge_car(scratch, car, s, stamped)
        if stamped:
            version_step(scratch)
        unscanned = scans(scratch, "%s..%s" % (m0, s))
        at("check")
        note("check: runs its own (a train)")
        code, begin = land.run_check(scratch, root, gid, log)
        if code != 0:
            raise land.Red("check", code,
                           unrun=land.refused(log, begin) if begin is not None else "")
        after_check(repo, cars, m0, s)
        try:
            forward(repo, s)
        finally:
            if land.read(repo, "rev-parse", "-q", "--verify", land.MAIN)[1] == s:
                MOVED = s
    finally:
        if scratch:
            scratch_remove(repo, scratch, linked)
    first = None
    for car in cars:
        try:
            cleanup(repo, car, name, gid)
        except land.Red as red:
            if red.step == "cut":
                raise
            if red.note:
                note(red.note)
            print("land %s: red %s exit %d" % (name, red.step, red.code), flush=True)
            first = first or (red, car.branch)
    if first:
        red, branch = first
        print("train %s: red %s exit %d, at %s, main at %s, check %s"
              % (name, red.step, red.code, branch, s, gid), flush=True)
        return red.code
    print("train %s: ok %s, %d cars%s, check %s" % (
        name, s, len(cars), unscanned and ", " + unscanned, gid), flush=True)
    return 0


def red_after(name, red, branch, s, gid):
    """R8: a red once main has moved; main stands at S."""
    if red.note:
        note(red.note)
    print("train %s: red %s exit %d, at %s, main at %s, check %s"
          % (name, red.step, red.code, branch, s, gid), flush=True)


def log_lines(path, gid, name):
    """R8: the job log's lines that open `land <name>: ` or `train <name>: `, in order, from
    its last 64 KiB, the gate's own `gate <gid>: ` lines skipped; [] where it is unreadable."""
    try:
        with open(path, "rb") as fh:
            fh.seek(max(0, os.path.getsize(path) - 65536))
            lines = [ln.strip() for ln in fh.read().decode(errors="replace").splitlines()]
    except (OSError, ValueError, TypeError):
        return []
    skip, opens = "gate %s: " % gid, ("land %s: " % name, "train %s: " % name)
    return [ln for ln in lines if ln.startswith(opens) and not ln.startswith(skip)]


def main(argv, log=None, root=None, gid=None):
    global FIRST
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    signal.signal(signal.SIGTERM, land.on_cut)
    for drop in land.DROPPED:
        os.environ.pop(drop, None)
    name = "?"
    try:
        why = shape(argv)
        if why or len(argv) < 7:
            raise land.Red("usage", 2, (why or "one car: gate land lands it") + "; " + USAGE)
        at("repo")
        name = os.path.basename(os.path.normpath(argv[0]))
        repo = land.resolve_repo(argv[0])
        name = os.path.basename(repo)
        cars = [Car(argv[i], argv[i + 1], os.path.abspath(argv[i + 2]))
                for i in range(1, len(argv), 3)]
        FIRST = cars[0].branch
        return train(repo, cars, name, log, root, gid)
    except Exception as err:
        red = err if isinstance(err, land.Red) else land.Red(STEP, 1, "%s: %s"
                                                             % (type(err).__name__, err))
        if MOVED:
            note("main stands at %s, fast-forwarded before this red" % MOVED)
            red_after(name, red, CAR or FIRST, MOVED, gid)
            return red.code
        if red.note:
            note(red.note)
        print("train %s: red %s exit %d%s%s, none landed"
              % (name, red.step, red.code, red.unrun and ", unrun " + red.unrun,
                 CAR and ", at " + CAR), flush=True)
        return red.code
