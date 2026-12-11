---
adr: 17
title: One check proves a landing
status: proposed
area: The gate
date: 2026-11-23
source: amended 2026-11-28, the owner's answer to decision 21, the owner's answer to design/36 section 8 question 3, given in hq sitting 2026-11-28-5 through the selector
---
# ADR 17: One check proves a landing

## Context
(2026-11-23; amended 2026-11-28, the owner's answer to decision 21, the owner's answer to design/36 section 8 question 3, given in hq sitting 2026-11-28-5 through the selector)

A full `make check` runs for about half an hour, so a landing takes the builder's green check of the same tree instead of running a second, and a train of branches runs one check for all of them. Evidence: `run_check`, `check_main`, `kept_check`, `newer_red` and `SessionChecks` in `plugin/lib/claude_session/land.py`; `land` (its check step, through the seam's `kept` and `run`) in the vendored `agentik_runner/land.py`; `train` and `scratch_add` in the vendored `agentik_runner/train.py`. `kept_check` is the function that decides a kept check proves a landing.

## Decision
- 17.1 `check_main` and `SessionChecks.run` MUST each run `make check` through `run_check`, the one function both `gate run --check` and a landing use.
- 17.2 `run_check` MUST write `check.json` in the gate job's folder at its start, with `exit` null and the tree, head, main and worktree it runs in, and again at its end with the exit code.
- 17.3 `land` MUST skip its own `make check` where `checks.kept` returns a record's id and `--fresh` is not given.
- 17.4 `kept_check` MUST take a record only where its `exit` is 0, it is `clean` and not `cut`, and it is of the landing's head or a head that only the job's own trailed commits follow.
- 17.5 `kept_check` MUST take a record only where it ran in the landing's worktree, with `main` at the commit the landing read, the same links and the same environment digest, within `gate.check_age` of its end.
- 17.6 `kept_check` MUST refuse a record that `newer_red` finds a red after, of that worktree or naming the branch.
- 17.7 `train` MUST run `checks.run` once, after the last merge, in a scratch worktree added detached at main's head, and read no kept check.
- 17.8 `newer_red` MUST NOT count the red of a `train` run against the kept record of one of that run's branches.

## Consequences
A contributor who adds a field a check depends on (a link, an environment name) records it in `check.json` and tests it in `kept_check` in the same change, so a kept record is never taken for a tree it did not prove.

## Coverage
- 17.1 to 17.6: A landing is proved by one green `make check` of the tree that lands, run by the gate's check function in that branch's worktree with main where the landing reads it: the landing's own run, or one kept for the same tree with no commit since but the landing's own.
- 17.7 to 17.8: A train's landings are proved together: one green `make check` of the last merge's tree, run by the same function in a scratch worktree at main's head, proves each merge under it, though each was tested only as part of that tree; a red train voids no car's own kept check.
