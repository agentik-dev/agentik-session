---
adr: 13
title: A gate job's result follows the chain
status: imported
area: The gate
date: 2026-11-22
source: amended 2026-11-26, the owner's answer to decision 19, the owner's answer to hq question 83, given in hq sitting 2026-11-25-1's one batch
---
# ADR 13: A gate job's result follows the chain

## Context
(2026-11-22; amended 2026-11-26, the owner's answer to decision 19, the owner's answer to hq question 83, given in hq sitting 2026-11-25-1's one batch)

## Decision
- 13.0 A job queued by a chain's sitting or by its helper, through any verb, is addressed to the chain. Its line is taken by a sitting of that chain that has not closed, so a result that lands at or after a close reaches the successor. A job queued outside a chain is addressed to the session that queued it. A respawn never waits for a gate job. A helper's own wait on one holds a restart no longer than the ceiling.

## Consequences
