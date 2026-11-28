"""Packet sq2b-train-publish: a cut during one car's cleanup runs every later car's (R5);
`gate publish` takes a train's result as its proof (R2); the push guard reads `gate train
--push` as `gate land --push` (R3); `gate train --push --install` publishes once a train (R1).
Each case is a made-up repo `crate` in a temp folder with its own HOME, state root and git
identity, pushed only to a bare remote of its own."""

import pytest

from test_sq2a_train import Train, cut_at, git_stub, plain_cars


# R5. A cut in car 1's cleanup: car 2's cleanup still runs, each car has its line, the train's
# line is the last.

@pytest.mark.parametrize("case", ["worktree remove {tree}", "branch -D b1"])
def test_r5_a_cut_in_car_ones_cleanup_runs_car_twos(tmp_path, case):
    t = Train(tmp_path, stamp=False)
    plain_cars(t)
    mark = tmp_path / "in-cleanup"
    words = case.format(tree=t.trees["b1"])
    env = git_stub(tmp_path, 'if [ "$*" = "%s" ] && [ ! -e %s ]; then touch %s; sleep 30; fi'
                   % (words, mark, mark))
    rc, out, err = cut_at(t, mark, env)
    s = t.main()
    assert t.rev("main^2") == t.shas["b2"] and t.rev("main^1^2") == t.shas["b1"]
    assert (rc, out) == (124, "land crate: red cut exit 124\n"
                         + "land crate: ok %s, main readied, check %s\n" % (t.shas["b2"], t.gid)
                         + "train crate: red cut exit 124, at b1, main at %s, check %s\n"
                         % (s, t.gid)), err
    assert t.branches() == ["b1"] and not t.trees["b2"].exists()
    assert t.trees["b1"].exists() == case.startswith("worktree")
    assert not t.scratch().exists()
