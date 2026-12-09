---
adr: 15
title: A helper is never the wait
status: imported
area: The refusals
date: 2026-11-22
source: amended 2 times, 2026-11-28 to 2026-11-28; amended 2026-12-03, the owner's answer to decision 27, the owner's word, given in hq sitting 2026-12-03-2 and recorded in agentik-hq's history/sittings/2026-12-03-2.md
---
# ADR 15: A helper is never the wait

## Context
(2026-11-22; amended 2 times, 2026-11-28 to 2026-11-28; amended 2026-12-03, the owner's answer to decision 27, the owner's word, given in hq sitting 2026-12-03-2 and recorded in agentik-hq's history/sittings/2026-12-03-2.md)

## Decision
- 15.0 Under the profile key `helpers.wait: refuse` the plugin refuses a helper's background shell, each wait on a gate job but one of 100 seconds or less, and a helper's `sleep` of a minute or more or inside a loop, and its refusal says to queue the run, record its id and hand back. The shipped default allows all of them. Once a tree's telling log holds twenty tellings that name every entry of its `helpers.heavy` list and its sitting has read them clean (`helpers.heavy_read`), under `refuse` the plugin also refuses a helper's direct run of a listed command. Where the plugin's standing text to a helper and the helper's brief disagree, the brief wins: the standing text tells no helper to set a brief aside, and read-only helper types are not given its queue paragraph; where the brief is silent, the rule that a helper never waits holds.

## Consequences
