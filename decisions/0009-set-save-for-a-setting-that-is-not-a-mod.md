---
adr: 9
title: set --save for a setting that is not a model tier
status: imported
area: The verbs that write
date: 2026-11-17
source: the owner's answer to decision 9, the owner's answer to hq's decision 41 on 2026-11-12, moved here by the owner's answer to hq's decision 43
---
# ADR 9: set --save for a setting that is not a model tier

## Context
(2026-11-17; the owner's answer to decision 9, the owner's answer to hq's decision 41 on 2026-11-12, moved here by the owner's answer to hq's decision 43)

## Decision
- 9.0 A session setting that is not a model tier is kept by a hand edit of the user's profiles file. `agentik session set <key> <value> --save` writes a model tier alone, to the user's file or the repo's. For any other key it refuses with exit 2 and names the file and the block to edit, so no command an agent can run changes posture for later sessions.

## Consequences
