---
adr: 8
title: checkpoint --commit takes named paths only
status: imported
area: The verbs that write
date: 2026-11-17
source: the owner's answer to decision 8, the owner's answer to hq's decision 40 on 2026-11-12, moved here by the owner's answer to hq's decision 43
---
# ADR 8: checkpoint --commit takes named paths only

## Context
(2026-11-17; the owner's answer to decision 8, the owner's answer to hq's decision 40 on 2026-11-12, moved here by the owner's answer to hq's decision 43)

## Decision
- 8.0 `agentik session checkpoint --commit` commits the paths named on its line and nothing else. With no path it refuses with exit 2 and names the form. No flag brings back the sweep of every tracked file, because several sittings write in one checkout and a sweep commits another's files.

## Consequences
