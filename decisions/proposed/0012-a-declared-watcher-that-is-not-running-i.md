---
adr: 12
title: A declared watcher that is not running is said at session start
status: proposed
area: The session's start
date: 2026-11-17
source: the owner's answer to decision 12, the owner's answer to hq's decision 55 on 2026-11-17
---
# ADR 12: A declared watcher that is not running is said at session start

## Context
(2026-11-17; the owner's answer to decision 12, the owner's answer to hq's decision 55 on 2026-11-17)

A watcher that is declared but not running fails silently, so a session is told at its start, while a band mark would cost every prompt. The plugin does not read the declarations itself: it asks the suite's launcher, `~/.local/bin/agentik-suite status --check`, which exits 1 with one line per missing watcher; a helper's start is told nothing. Evidence: `WATCH_WALL`, `WATCH_ARGS`, `WATCH_MORE`, `_watch_run`, `watcher_share`, `_with_watcher` and `_start_said` in `plugin/lib/claude_session/hooks.py`.

## Decision
- 12.1 `watcher_share` MUST run `~/.local/bin/agentik-suite` with `WATCH_ARGS`, `status --check`, under a wall of `WATCH_WALL`, 2.0 seconds, and return its first non-blank stdout line, with `WATCH_MORE` naming how many lines follow, only when it exits 1.
- 12.2 `_with_watcher` MUST put that line first in both the SessionStart hook's `systemMessage`, on the person's screen, and its `additionalContext`, to the session.
- 12.3 `watcher_share` MUST return nothing when the launcher exits with any code but 1, prints no text, or runs past `WATCH_WALL`.
- 12.4 `watcher_share` MUST be called by the SessionStart hook's `_start_said` alone, never by the prompt band's code.

## Consequences
A contributor keeps the watcher's line out of the prompt band and out of every hook but SessionStart, and keeps the plugin's start bounded by `WATCH_WALL` whatever the launcher does.

## Coverage
- 12.1 to 12.2: Where a watcher the user file declares is not running, a session says so when it starts: one line, printed only while something declared is missing, on the person's screen and to the session itself, which can act on it.
- 12.3: When every declared watcher runs, nothing is printed.
- 12.4: The prompt band carries no mark for it.
