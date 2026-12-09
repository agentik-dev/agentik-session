---
adr: 17
title: One check proves a landing
status: imported
area: The gate
date: 2026-11-23
source: amended 2026-11-28, the owner's answer to decision 21, the owner's answer to design/36 section 8 question 3, given in hq sitting 2026-11-28-5 through the selector
---
# ADR 17: One check proves a landing

## Context
(2026-11-23; amended 2026-11-28, the owner's answer to decision 21, the owner's answer to design/36 section 8 question 3, given in hq sitting 2026-11-28-5 through the selector)

## Decision
- 17.0 A landing is proved by one green `make check` of the tree that lands, run by the gate's check function in that branch's worktree with main where the landing reads it: the landing's own run, or one kept for the same tree with no commit since but the landing's own. A train's landings are proved together: one green `make check` of the last merge's tree, run by the same function in a scratch worktree at main's head, proves each merge under it, though each was tested only as part of that tree; a red train voids no car's own kept check.

## Consequences
