"""Packet sq4-tree-proof (hq design/36 item 12): `gate publish` takes a green check record of
main's head tree where no result proves main's head, bound to the head it checked or that
head's merge onto the main it ran with. Lines 1, 2 and line 3's last are red at 3ee0cf78
(alpha.193), where nothing reads a record; lines 3 to 8 are red proof at both; lines 9 to 11
are the pin's. Every record is a real `gate run <worktree> --check --fresh` job in the test's
temp state root (`Box`), a field is set by rewriting `check.json`, and the push goes to a bare
repo in the test's temp folder."""
import json
import os
import subprocess
import sys
import time

import pytest

from claude_session import gate, land, publish

from test_nw5_check_proof import RUNNER, Box, box, git, run   # noqa: F401  (box: the fixture)

MARKS = ("CLAUDE_SESSION_HELPER", "CLAUDE_SESSION_DEPTH", "RELAY_ROW", "CLAUDE_SESSION_PROFILE",
         gate.JOB_MARK)


@pytest.fixture
def pub(box, monkeypatch):
    """The box with `scratch.git` beside it as origin, main's upstream; a main sitting."""
    for name in MARKS:
        monkeypatch.delenv(name, raising=False)
    box.bare = box.tmp / "scratch.git"
    git(box.tmp, "clone", "-q", "--bare", str(box.path), str(box.bare))
    git(box.path, "remote", "add", "origin", str(box.bare))
    git(box.path, "fetch", "-q", "origin")
    git(box.path, "branch", "-q", "-u", "origin/main", "main")
    return box


def publish_(box):
    """`gate publish` in its own process, as a main sitting's shell starts it."""
    p = subprocess.run([sys.executable, str(RUNNER), "gate", "publish", str(box.path)],
                       capture_output=True, text=True, cwd=str(box.tmp), env=dict(os.environ),
                       timeout=100)
    return p.returncode, p.stdout, p.stderr


def merge(box):
    """Main merges the branch by hand, no landing: S's parents main and the branch's head."""
    git(box.path, "merge", "-q", "--no-ff", "-m", "Merge work by hand", "work")
    return box.main()


def forward(box):
    git(box.path, "merge", "-q", "--ff-only", "work")
    return box.main()


def bare_main(box):
    return git(box.bare, "rev-parse", "refs/heads/main")


def pushed(box, s, out, err):
    return out == "publish scratch: ok %s, pushed to origin\n" % s and bare_main(box) == s


def red_proof(box, out, before):
    return out == "publish scratch: red proof exit 1\n" and bare_main(box) == before


def result(box, gid):
    return json.loads(gate.result_path(box.root, gid).read_text())


# 1 and 2. A green record of main's tree proves main's head in its two head forms.

def test_p1_merge_a_green_record_proves_its_heads_merge(pub):
    gid = pub.check()
    s = merge(pub)
    assert git(pub.path, "rev-parse", s + "^{tree}") == git(pub.path, "rev-parse",
                                                           pub.sha + "^{tree}")
    rc, out, err = publish_(pub)
    assert rc == 0 and pushed(pub, s, out, err), err
    assert ("publish-step: proof: the check record %s of main's tree, main's head its head's "
            "merge onto its main\n" % gid) in err


def test_p1_head_a_green_record_proves_its_head(pub):
    gid = pub.check()
    s = forward(pub)
    assert s == pub.sha
    rc, out, err = publish_(pub)
    assert rc == 0 and pushed(pub, s, out, err), err
    assert ("publish-step: proof: the check record %s of main's tree, main's head its "
            "checked head\n" % gid) in err


# 3. A newer red voids it; an older red voids nothing.

def test_p2_newest_a_newer_red_record_of_the_tree_in_another_worktree(pub):
    pub.check()
    side = pub.path / ".claude" / "worktrees" / "side"
    git(pub.path, "worktree", "add", "-q", "--detach", str(side), pub.sha)
    later = pub.check(side)
    pub.rewrite(later, exit=2)
    before, _ = bare_main(pub), merge(pub)
    rc, out, err = publish_(pub)
    assert rc == 1 and red_proof(pub, out, before), err


def test_p2_newest_a_newer_red_result_of_its_worktree(pub):
    pub.check()
    rc, _, _ = run("gate", "run", str(pub.tree), "--", "/bin/sh", "-c", "exit 3")
    before, _ = bare_main(pub), merge(pub)
    rc, out, err = publish_(pub)
    assert rc == 1 and red_proof(pub, out, before), err


def test_p2_newest_a_newer_red_make_check_of_the_main_checkout_on_s(pub):
    pub.check()
    before, s = bare_main(pub), merge(pub)
    pub.flag("red")
    rc, qout, _ = run("gate", "run", str(pub.path), "--", "make", "check")
    pub.flag("red", False)
    red = qout.split()[1]
    assert result(pub, red)["exit"] != 0 and result(pub, red)["head"] == s
    rc, out, err = publish_(pub)
    assert rc == 1 and red_proof(pub, out, before), err


def test_p2_newest_an_older_red_before_the_newest_green_voids_nothing(pub):
    pub.flag("red")
    old = pub.check()
    pub.flag("red", False)
    assert pub.record(old)["exit"] != 0
    gid = pub.check()
    s = merge(pub)
    rc, out, err = publish_(pub)
    assert rc == 0 and pushed(pub, s, out, err) and "the check record %s " % gid in err, err


# 4 to 6. The record's form, its cut and its age.

@pytest.mark.parametrize("case", ["clean", "make_env", "env"])
def test_p1_form(pub, monkeypatch, case):
    gid = pub.check()
    if case == "clean":
        pub.rewrite(gid, clean=False)
    elif case == "make_env":
        gate.result_path(pub.root, gid).write_text(json.dumps(
            {**result(pub, gid), "make_env": ["MAKEFLAGS"]}))
    else:
        monkeypatch.setenv("SQ4_SET_AFTER_THE_CHECK", "later")
    before, _ = bare_main(pub), merge(pub)
    rc, out, err = publish_(pub)
    assert rc == 1 and red_proof(pub, out, before), err


def test_p1_cut(pub):
    gid = pub.check()
    pub.rewrite(gid, cut=gate.CUT_CALLER)
    assert pub.record(gid)["exit"] == 0
    before, _ = bare_main(pub), merge(pub)
    rc, out, err = publish_(pub)
    assert rc == 1 and red_proof(pub, out, before), err


def test_p1_age(pub):
    gid = pub.check()
    pub.rewrite(gid, ended=time.time() - land.check_config()[2] - 60)
    before, _ = bare_main(pub), merge(pub)
    rc, out, err = publish_(pub)
    assert rc == 1 and red_proof(pub, out, before), err


# 7 and 8. The head bound and one file.

@pytest.mark.parametrize("form", ["on_the_branch", "on_main"])
def test_p1_head_bound(pub, form):
    pub.check()
    before = bare_main(pub)
    if form == "on_the_branch":
        git(pub.tree, "commit", "-q", "--allow-empty", "-m", "work: empty")
        s = forward(pub)
        assert git(pub.path, "rev-list", "--parents", "-n", "1", s).split()[1:] == [pub.sha]
    else:
        git(pub.path, "commit", "-q", "--allow-empty", "-m", "main: empty")
        s = merge(pub)
    assert git(pub.path, "rev-parse", s + "^{tree}") == git(pub.path, "rev-parse",
                                                           pub.sha + "^{tree}")
    rc, out, err = publish_(pub)
    assert rc == 1 and red_proof(pub, out, before), err


def test_p1_one_file(pub):
    pub.commit("more.txt", "more\n", cwd=pub.path)
    gid = pub.check()
    assert pub.record(gid)["main"] == pub.main()
    before = bare_main(pub)
    s = merge(pub)
    assert git(pub.path, "rev-parse", s + "^{tree}") != git(pub.path, "rev-parse",
                                                           pub.sha + "^{tree}")
    rc, out, err = publish_(pub)
    assert rc == 1 and red_proof(pub, out, before), err


# 9 to 11. Results first, and the pin's red.

def test_p3_landing(pub):
    gid = pub.check()
    rc, out, _ = pub.land()
    assert rc == 0 and out.endswith(", check %s\n" % gid)
    (lid, _), = [(n, d) for n, d in publish.results(pub.root)
                 if gate.land_branch(d.get("command"))]
    s = pub.main()
    rc, out, err = publish_(pub)
    assert rc == 0 and pushed(pub, s, out, err), err
    assert "publish-step: proof: the landing %s, main's head its merge\n" % lid in err


def test_p3_check_job(pub):
    pub.check()
    s = forward(pub)
    rc, qout, _ = run("gate", "run", str(pub.path), "--", "make", "check")
    cid = qout.split()[1]
    rc, out, err = publish_(pub)
    assert rc == 0 and pushed(pub, s, out, err), err
    assert "publish-step: proof: the check %s on %s\n" % (cid, s) in err


def test_p3_red(pub):
    before, s = bare_main(pub), forward(pub)
    rc, out, err = publish_(pub)
    assert (rc, out) == (1, "publish scratch: red proof exit 1\n") and bare_main(pub) == before
    assert err == ("publish-step: no gate result proves %s checked green; on a clean main: "
                   "agentik session gate run %s -- make check, with none of MAKEFLAGS, MFLAGS, "
                   "GNUMAKEFLAGS, MAKEFILES set\n" % (s, os.path.realpath(pub.path)))
