---
adr: 18
title: A held respawn has a ceiling
status: imported
area: The helpers
date: 2026-11-26
source: the owner's answer to decision 18, the owner's answer to hq question 83, given in hq sitting 2026-11-25-1's one batch
---
# ADR 18: A held respawn has a ceiling

## Context
(2026-11-26; the owner's answer to decision 18, the owner's answer to hq question 83, given in hq sitting 2026-11-25-1's one batch)

## Decision
- 18.0 The launcher restarts a marked sitting once its helpers are quiet, and thirty minutes after the sitting's first confirmed mark whatever helper is still out (respawn.hold_max, 1800 seconds; 0 means none). A helper still working then loses the item it had not committed, and the successor reads its branch.

## Consequences
