---
adr: 12
title: A declared watcher that is not running is said at session start
status: imported
area: The session's start
date: 2026-11-17
source: the owner's answer to decision 12, the owner's answer to hq's decision 55 on 2026-11-17
---
# ADR 12: A declared watcher that is not running is said at session start

## Context
(2026-11-17; the owner's answer to decision 12, the owner's answer to hq's decision 55 on 2026-11-17)

## Decision
- 12.0 Where a watcher the user file declares is not running, a session says so when it starts: one line, printed only while something declared is missing, on the person's screen and to the session itself, which can act on it. When every declared watcher runs, nothing is printed. The prompt band carries no mark for it.

## Consequences
