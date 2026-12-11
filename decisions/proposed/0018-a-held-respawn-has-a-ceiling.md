---
adr: 18
title: A held respawn has a ceiling
status: proposed
area: The helpers
date: 2026-11-26
source: the owner's answer to decision 18, the owner's answer to hq question 83, given in hq sitting 2026-11-25-1's one batch
---
# ADR 18: A held respawn has a ceiling

## Context
(2026-11-26; the owner's answer to decision 18, the owner's answer to hq question 83, given in hq sitting 2026-11-25-1's one batch)

A helper that never goes quiet would hold a marked session's respawn without end, so the hold has a ceiling. A helper still working at the ceiling loses the item it had not committed, and the next session reads its branch; the launcher records each call it cut with `ceiling` set. Evidence: `run_guards`, `first_mark`, `mark_until`, `Chain._ready`, `Chain._until` and `Chain._past_ceiling` in `chain.py`; `respawn` under `defaults` in `profiles.yaml`.

## Decision
- 18.1 `profiles.yaml` MUST set `respawn.hold_max` to 1800 seconds under `defaults`.
- 18.2 `Chain._ready` MUST hold a marked session while `helper_hold` finds a helper's call open or its stamp under `settle`, until `Chain._past_ceiling` holds.
- 18.3 `Chain._until` MUST give the session's first confirmed mark, as `first_mark` reads it, plus `hold_max`.
- 18.4 `Chain._past_ceiling` MUST hold once the wall-clock time reaches `Chain._until`.
- 18.5 `Chain._until` MUST give no ceiling where `hold_max` is 0.

## Consequences
A contributor who starts a helper in a marked session expects it to be cut at the ceiling, so a helper commits each item as it finishes it.

## Coverage
- 18.1 to 18.5: The launcher restarts a marked sitting once its helpers are quiet, and thirty minutes after the sitting's first confirmed mark whatever helper is still out (respawn.hold_max, 1800 seconds; 0 means none).
- context: A helper still working then loses the item it had not committed, and the successor reads its branch.
